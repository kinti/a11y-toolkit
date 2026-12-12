#!/usr/bin/env python3
"""Express WCAG 2.2 audit over HTML (heuristics, zero dependencies).

a11y_audit_url / audit_html check automatic signals mapped to concrete WCAG
2.2 criteria. Every finding carries concrete remediation.

Criteria covered (static): 1.1.1, 1.2.2, 1.3.1, 1.4.4, 2.1.1, 2.2.1, 2.4.1,
2.4.2, 2.4.3, 3.1.1, 3.2.5, 3.3.2, 4.1.2 (+ 1.3.5, 1.4.2, 2.4.4 and ARIA
value validation since v3.1+).

Automation covers ~one third of WCAG: manual review remains irreplaceable.
This tool is a filter, not a verdict.

CLI:
  a11yaudit.py --url https://example.com [--lang es]
  a11yaudit.py --file page.html
"""

import argparse
import json
import math
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
from urllib.parse import unquote, urlsplit
from html.parser import HTMLParser
from . import a11yi18n

MAX_HTML = 3_000_000

# alt_quality (1.1.1): alt que "existe" pero no comunica. La mina de
# patentes lo confirma (el plugin alt-text de GitHub): filenames, palabras
# genéricas y marcadores PASAN el chequeo de presencia y aun así fallan.
_ALT_EXT_RX = re.compile(r'\.(jpe?g|png|gif|webp|svg|avif|bmp)$', re.I)
_ALT_DUMP_RX = re.compile(
    r'^(dsc[f]?[-_ ]?\d+|img[-_ ]?\d+|imagen\d*|foto\d*|screenshot[\w-]*)$', re.I)
_ALT_GENERIC = {
    'image', 'imagen', 'photo', 'foto', 'picture', 'pic', 'img',
    'grafico', 'gráfico', 'grafica', 'gráfica', 'graphic', 'chart',
    'icon', 'icono', 'logo', 'logotipo', 'spacer', 'banner', 'avatar',
    'drawing', 'dibujo', 'figure', 'figura', 'media', 'button', 'botón',
    'boton', 'link', 'enlace', 'svg', 'png', 'jpg', 'jpeg',
    # artefactos de plantilla JS: «pasan» el chequeo de presencia de alt y
    # no describen nada en ningún idioma
    'null', 'undefined', 'none', 'n/a', 'nan', 'nil', 'string',
}

# icon_font_name (4.1.2): glifos del Área de Uso Privado Unicode
# (U+E000–U+F8FF y los planos 15/16). Las icon fonts mapean ahí sus
# pictogramas: un «nombre» de glifos privados no significa nada para
# ningún lector (anuncia el glifo, o nada). También vale para alt.
_PUA_RX = re.compile(
    r'^[\ue000-\uf8ff\U000F0000-\U000FFFFD\U00100000-\U0010FFFD]+$')

# Campos de formulario que necesitan etiqueta visible o nombre accesible
_FIELDS = {'text', 'email', 'tel', 'url', 'search', 'password', 'number',
           'date', 'time', 'datetime-local', 'month', 'week', 'checkbox',
           'radio', 'file', 'range', 'color'}
_CONTROLS = ('a', 'button', 'summary')

# elementos vacíos: sin endtag en HTML — no empujan pila de visibilidad ni profundidad
_VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link',
         'meta', 'param', 'source', 'track', 'wbr'}

# object_no_name (1.1.1, regla ACT 8fc3b6): un <object> que incrusta un
# recurso de imagen, audio o vídeo necesita nombre accesible. En estático el
# MIME del recurso no se conoce: se decide por el atributo type y, si no lo
# hay, por la extensión del data (o el mediatipo de una URI data:). Sin type
# y sin extensión reconocida NO se acusa (puede ser un HTML incrustado).
_OBJECT_MEDIA_PREFIX = ('image/', 'audio/', 'video/')
_OBJECT_IMAGE_EXT = frozenset((
    'png', 'jpg', 'jpeg', 'jpe', 'jfif', 'gif', 'svg', 'webp', 'bmp', 'ico',
    'tif', 'tiff', 'avif', 'apng', 'heic', 'heif',
))
_OBJECT_MEDIA_EXT = _OBJECT_IMAGE_EXT | frozenset((
    'mp3', 'wav', 'ogg', 'oga', 'opus', 'm4a', 'aac', 'flac', 'weba',
    'mp4', 'm4v', 'webm', 'ogv', 'mov',
))


def _object_renders_nontext(a, *, images_only=False):
    """¿El <object> incrusta contenido NO textual (imagen/audio/vídeo)?"""
    data = (a.get('data') or '').strip()
    if not data:
        return False   # sin recurso no hay nada incrustado: se ve la reserva
    prefix = 'image/' if images_only else _OBJECT_MEDIA_PREFIX
    extensions = _OBJECT_IMAGE_EXT if images_only else _OBJECT_MEDIA_EXT
    mime = (a.get('type') or '').split(';', 1)[0].strip().lower()
    if mime:
        return mime.startswith(prefix)
    if data[:5].lower() == 'data:':
        return data[5:].split(',', 1)[0].split(';', 1)[0].strip().lower() \
            .startswith(prefix)
    # sin urlsplit: un data hostil («http://[») levanta ValueError
    path = data.split('#', 1)[0].split('?', 1)[0].replace('\\', '/').rsplit('/', 1)[-1]
    return '.' in path and path.rsplit('.', 1)[1].lower() in extensions

# ── kernel de anotación por elemento (a11yannotate) ────────────────────────
# Fuente única de la identidad de elemento: la comparten el auditor (que
# graba rutas mientras parsea) y el localizador de a11yannotate (que vuelve a
# parsear el MISMO html para inyectar marcas). Mismo algoritmo, mismo orden.
VOID_TAGS = _VOID


def path_segment(tag, nth):
    """Segmento de ruta CSS determinista (nth SIEMPRE: los id duplicados no
    pueden romper la identidad)."""
    return f'{tag}:nth-of-type({nth})'


_CSS_IDENT = re.compile(r'^[A-Za-z][A-Za-z0-9_-]*$')


def _css_string(value):
    """Valor entre comillas CSS (selector válido para cualquier atributo)."""
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\a ') + '"'


def _stable_anchor(attrs):
    """Selector ESTABLE de un elemento cuando lo tiene — id, data-testid o un
    nombre ARIA (aria-label / aria-labelledby) —; None si solo cabe
    identificarlo por posición. No sustituye a `paths` (la ruta determinista
    tag:nth-of-type que comparten annotate/locate): la acompaña para quien
    necesite una identidad que sobreviva a insertar un hermano delante, como
    el presupuesto (revisión 2026-11-25). Degradación honesta: sin atributo
    estable no se inventa nada."""
    value = (attrs.get('id') or '').strip()
    if value:
        return '#' + value if _CSS_IDENT.match(value) else '[id=' + _css_string(value) + ']'
    value = (attrs.get('data-testid') or '').strip()
    if value:
        return '[data-testid=' + _css_string(value) + ']'
    for name in ('aria-label', 'aria-labelledby'):
        value = (attrs.get(name) or '').strip()
        if value:
            return '[' + name + '=' + _css_string(value) + ']'
    return None


class _ElementPaths:
    """Store one segment and parent index per distinct route."""

    def __init__(self, implicit_tbody=True):
        self.stack = []
        self._root_siblings = {}
        self._implicit_tbody = implicit_tbody
        self._nodes = [None]
        self._node_ids = {}

    def _child(self, tag):
        if self.stack:
            _, parent, siblings = self.stack[-1]
        else:
            parent, siblings = 0, self._root_siblings
        nth = siblings[tag] = siblings.get(tag, 0) + 1
        key = (parent, path_segment(tag, nth))
        index = self._node_ids.get(key)
        if index is None:
            index = self._node_ids[key] = len(self._nodes)
            self._nodes.append(key)
        return index

    def start(self, tag):
        # Browsers insert a tbody for a row directly inside a table.
        if self._implicit_tbody and tag == 'tr' and self.stack and self.stack[-1][0] == 'table':
            self.stack.append(('tbody', self._child('tbody'), {}))
        index = self._child(tag)
        if tag not in VOID_TAGS:
            self.stack.append((tag, index, {}))
        return index

    def end(self, tag):
        if tag in VOID_TAGS:
            return
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break

    def format(self, index):
        segments = []
        while index:
            index, segment = self._nodes[index]
            segments.append(segment)
        return '>'.join(reversed(segments))

    def lookup(self, path):
        index = 0
        for segment in path.split('>'):
            index = self._node_ids.get((index, segment))
            if index is None:
                break
        return index


class _Table:
    def __init__(self, attrs, counted, hidden=False):
        self.attrs = attrs
        self.counted = counted
        # ACT a25f45: los headers= solo se juzgan si la tabla es visible, está
        # en el árbol de accesibilidad y su rol semántico (el primer rol válido
        # del atributo, o table si no hay) es table, grid o treegrid
        self.headers_apply = bool(counted and not hidden) and next(
            (_role for _role in (attrs.get('role') or '').lower().split()
             if _role in _ROLES_ARIA), 'table') in ('table', 'grid', 'treegrid')
        border = (attrs.get('border') or '0').strip()
        bordered = counted and border.isdecimal() and any(int(digit) for digit in border)
        self.suspect_layout = not bordered and bool(
            {'cellpadding', 'cellspacing', 'width', 'border'} & attrs.keys())
        self.data = bordered or 'summary' in attrs
        self.has_th = False
        self.header_ids = set()
        self.visible_header_ids = set()
        self.references = []
        self.has_scope = False
        self.header_rows = 0
        self.multilevel = False
        self.row_number = 0
        self.row_headers = 0
        self.row_has_data = False
        self.row_span_end = 0
        self.active_row_span_end = 0

    def finish_row(self):
        if self.row_has_data:
            # Las cabeceras de borde sencillas tienen como máximo un nivel
            # arriba y uno a la izquierda, aunque haya TH en muchas filas.
            self.multilevel |= (self.header_rows > 1 or self.row_headers > 1
                                or (self.row_headers > 0
                                    and self.row_number < self.active_row_span_end))
            self.active_row_span_end = max(self.active_row_span_end, self.row_span_end)
            self.header_rows = 0
        elif self.row_headers:
            self.header_rows += 1
        self.row_headers = 0
        self.row_has_data = False
        self.row_span_end = 0

    def add_visible_cell(self, header, attrs):
        if not header:
            self.row_has_data = True
        elif not self.row_has_data:
            self.row_headers += 1
            span = re.match(r'[0-9]{1,5}(?![0-9])', (attrs.get('rowspan') or '').lstrip())
            if span:
                # HTML: rowspan=0 abarca el resto del grupo de filas.
                length = int(span.group())
                self.row_span_end = max(self.row_span_end,
                                        self.row_number + length if length else float('inf'))
        if header and (attrs.get('scope') or '').strip().lower() in ('row', 'col', 'rowgroup', 'colgroup'):
            self.has_scope = True


# roles que convierten cualquier elemento en campo etiquetable (e086e5).
# OJO: 'search' NO está — es un LANDMARK (WAI-ARIA 1.2), no un widget: un
# <form role="search"> sin aria-label es un landmark sin etiqueta, no un
# campo sin label (el patrón del tutorial W3C no puede dar HIGH 3.3.2)
_ROLE_FIELDS = {'textbox', 'searchbox', 'spinbutton', 'combobox', 'listbox',
                'checkbox', 'radio', 'switch'}

# Subetiquetas BCP-47 REGISTRADAS (validación contra el registro IANA
# language-subtag-registry, File-Date 2026-11-18 — la fuente canónica de
# BCP-47): los 8275 subtags de idioma de 2 y 3 letras (190 + 8085), los 258 de
# idioma extendido con su prefijo, los 224 de escritura (ISO 15924, 4 letras:
# nunca son región), las 301 regiones (ISO 3166-1 alfa-2 y ONU M49, como
# es-419), las 141 variantes y las 26 etiquetas «grandfathered». Deprecados
# incluidos (in/iw/ji/jw/mo/sh siguen vivos en páginas reales): BCP-47 los
# sigue dando por válidos. Quedan fuera, a propósito, los rangos reservados a
# uso privado (idiomas qaa–qtz, escrituras Qaaa–Qzzz, regiones AA, QM–QZ,
# XA–XZ, ZZ).
# La lista corta de la era v3 (77 códigos) rechazaba válidos como gd/eo/yi —
# FP de la revisión externa de 2026-11; la de 5.35 rechazaba ast/fil, tomaba
# una escritura (zh-Hans) por región y había perdido 32 regiones (jp, pt, sk…).
_LANG_CODES = set('''aa ab ae af ak am an ar as av ay az ba be bg bh bi bm bn
    bo br bs ca ce ch co cr cs cu cv cy da de dv dz ee el en eo es et eu fa ff
    fi fj fo fr fy ga gd gl gn gu gv ha he hi ho hr ht hu hy hz ia id ie ig ii
    ik in io is it iu iw ja ji jv jw ka kg ki kj kk kl km kn ko kr ks ku kv kw
    ky la lb lg li ln lo lt lu lv mg mh mi mk ml mn mo mr ms mt my na nb nd ne
    ng nl nn no nr nv ny oc oj om or os pa pi pl ps pt qu rm rn ro ru rw sa sc
    sd se sg sh si sk sl sm sn so sq sr ss st su sv sw ta te tg th ti tk tl tn
    to tr ts tt tw ty ug uk ur uz ve vi vo wa wo xh yi yo za zh zu aaa aab aac
    aad aae aaf aag aah aai aak aal aam aan aao aap aaq aas aat aau aav aaw aax
    aaz aba abb abc abd abe abf abg abh abi abj abl abm abn abo abp abq abr abs
    abt abu abv abw abx aby abz aca acb acd ace acf ach aci ack acl acm acn acp
    acq acr acs act acu acv acw acx acy acz ada adb add ade adf adg adh adi adj
    adl adn ado adp adq adr ads adt adu adw adx ady adz aea aeb aec aed aee aek
    ael aem aen aeq aer aes aeu aew aey aez afa afb afd afe afg afh afi afk afn
    afo afp afs aft afu afz aga agb agc agd age agf agg agh agi agj agk agl agm
    agn ago agp agq agr ags agt agu agv agw agx agy agz aha ahb ahg ahh ahi ahk
    ahl ahm ahn aho ahp ahr ahs aht aia aib aic aid aie aif aig aih aii aij aik
    ail aim ain aio aip aiq air ais ait aiw aix aiy aja ajg aji ajn ajp ajs ajt
    aju ajw ajz akb akc akd ake akf akg akh aki akj akk akl akm ako akp akq akr
    aks akt aku akv akw akx aky akz ala alc ald ale alf alg alh ali alj alk all
    alm aln alo alp alq alr als alt alu alv alw alx aly alz ama amb amc ame amf
    amg ami amj amk aml amm amn amo amp amq amr ams amt amu amv amw amx amy amz
    ana anb anc and ane anf ang anh ani anj ank anl anm ann ano anp anq anr ans
    ant anu anv anw anx any anz aoa aob aoc aod aoe aof aog aoh aoi aoj aok aol
    aom aon aor aos aot aou aox aoz apa apb apc apd ape apf apg aph api apj apk
    apl apm apn apo app apq apr aps apt apu apv apw apx apy apz aqa aqc aqd aqg
    aqk aql aqm aqn aqp aqr aqt aqz arb arc ard are arh ari arj ark arl arn aro
    arp arq arr ars art aru arv arw arx ary arz asa asb asc asd ase asf asg ash
    asi asj ask asl asn aso asp asq asr ass ast asu asv asw asx asy asz ata atb
    atc atd ate atg ath ati atj atk atl atm atn ato atp atq atr ats att atu atv
    atw atx aty atz aua aub auc aud aue auf aug auh aui auj auk aul aum aun auo
    aup auq aur aus aut auu auw aux auy auz avb avd avi avk avl avm avn avo avs
    avt avu avv awa awb awc awd awe awg awh awi awk awm awn awo awr aws awt awu
    awv aww awx awy axb axe axg axk axl axm axx aya ayb ayc ayd aye ayg ayh ayi
    ayk ayl ayn ayo ayp ayq ayr ays ayt ayu ayx ayy ayz aza azb azc azd azg azj
    azm azn azo azt azz baa bab bac bad bae baf bag bah bai baj bal ban bao bap
    bar bas bat bau bav baw bax bay baz bba bbb bbc bbd bbe bbf bbg bbh bbi bbj
    bbk bbl bbm bbn bbo bbp bbq bbr bbs bbt bbu bbv bbw bbx bby bbz bca bcb bcc
    bcd bce bcf bcg bch bci bcj bck bcl bcm bcn bco bcp bcq bcr bcs bct bcu bcv
    bcw bcy bcz bda bdb bdc bdd bde bdf bdg bdh bdi bdj bdk bdl bdm bdn bdo bdp
    bdq bdr bds bdt bdu bdv bdw bdx bdy bdz bea beb bec bed bee bef beg beh bei
    bej bek bem beo bep beq ber bes bet beu bev bew bex bey bez bfa bfb bfc bfd
    bfe bff bfg bfh bfi bfj bfk bfl bfm bfn bfo bfp bfq bfr bfs bft bfu bfw bfx
    bfy bfz bga bgb bgc bgd bge bgf bgg bgi bgj bgk bgl bgm bgn bgo bgp bgq bgr
    bgs bgt bgu bgv bgw bgx bgy bgz bha bhb bhc bhd bhe bhf bhg bhh bhi bhj bhk
    bhl bhm bhn bho bhp bhq bhr bhs bht bhu bhv bhw bhx bhy bhz bia bib bic bid
    bie bif big bih bij bik bil bim bin bio bip biq bir bit biu biv biw bix biy
    biz bja bjb bjc bjd bje bjf bjg bjh bji bjj bjk bjl bjm bjn bjo bjp bjq bjr
    bjs bjt bju bjv bjw bjx bjy bjz bka bkb bkc bkd bkf bkg bkh bki bkj bkk bkl
    bkm bkn bko bkp bkq bkr bks bkt bku bkv bkw bkx bky bkz bla blb blc bld ble
    blf blg blh bli blj blk bll blm bln blo blp blq blr bls blt blv blw blx bly
    blz bma bmb bmc bmd bme bmf bmg bmh bmi bmj bmk bml bmm bmn bmo bmp bmq bmr
    bms bmt bmu bmv bmw bmx bmy bmz bna bnb bnc bnd bne bnf bng bni bnj bnk bnl
    bnm bnn bno bnp bnq bnr bns bnt bnu bnv bnw bnx bny bnz boa bob boe bof bog
    boh boi boj bok bol bom bon boo bop boq bor bot bou bov bow box boy boz bpa
    bpb bpc bpd bpe bpg bph bpi bpj bpk bpl bpm bpn bpo bpp bpq bpr bps bpt bpu
    bpv bpw bpx bpy bpz bqa bqb bqc bqd bqf bqg bqh bqi bqj bqk bql bqm bqn bqo
    bqp bqq bqr bqs bqt bqu bqv bqw bqx bqy bqz bra brb brc brd brf brg brh bri
    brj brk brl brm brn bro brp brq brr brs brt bru brv brw brx bry brz bsa bsb
    bsc bse bsf bsg bsh bsi bsj bsk bsl bsm bsn bso bsp bsq bsr bss bst bsu bsv
    bsw bsx bsy bta btb btc btd bte btf btg bth bti btj btk btl btm btn bto btp
    btq btr bts btt btu btv btw btx bty btz bua bub buc bud bue buf bug buh bui
    buj buk bum bun buo bup buq bus but buu buv buw bux buy buz bva bvb bvc bvd
    bve bvf bvg bvh bvi bvj bvk bvl bvm bvn bvo bvp bvq bvr bvt bvu bvv bvw bvx
    bvy bvz bwa bwb bwc bwd bwe bwf bwg bwh bwi bwj bwk bwl bwm bwn bwo bwp bwq
    bwr bws bwt bwu bww bwx bwy bwz bxa bxb bxc bxd bxe bxf bxg bxh bxi bxj bxk
    bxl bxm bxn bxo bxp bxq bxr bxs bxu bxv bxw bxx bxz bya byb byc byd bye byf
    byg byh byi byj byk byl bym byn byo byp byq byr bys byt byv byw byx byy byz
    bza bzb bzc bzd bze bzf bzg bzh bzi bzj bzk bzl bzm bzn bzo bzp bzq bzr bzs
    bzt bzu bzv bzw bzx bzy bzz caa cab cac cad cae caf cag cah cai caj cak cal
    cam can cao cap caq car cas cau cav caw cax cay caz cba cbb cbc cbd cbe cbg
    cbh cbi cbj cbk cbl cbn cbo cbq cbr cbs cbt cbu cbv cbw cby cca ccc ccd cce
    ccg cch ccj ccl ccm ccn cco ccp ccq ccr ccs cda cdc cdd cde cdf cdg cdh cdi
    cdj cdm cdn cdo cdr cds cdy cdz cea ceb ceg cek cel cen cet cey cfa cfd cfg
    cfm cga cgc cgg cgk chb chc chd chf chg chh chj chk chl chm chn cho chp chq
    chr cht chw chx chy chz cia cib cic cid cie cih cik cim cin cip cir ciw ciy
    cja cje cjh cji cjk cjm cjn cjo cjp cjr cjs cjv cjy cka ckb ckh ckl ckm ckn
    cko ckq ckr cks ckt cku ckv ckx cky ckz cla clc cld cle clh cli clj clk cll
    clm clo cls clt clu clw cly cma cmc cme cmg cmi cmk cml cmm cmn cmo cmr cms
    cmt cna cnb cnc cng cnh cni cnk cnl cno cnp cnq cnr cns cnt cnu cnw cnx coa
    cob coc cod coe cof cog coh coj cok col com con coo cop coq cot cou cov cow
    cox coy coz cpa cpb cpc cpe cpf cpg cpi cpn cpo cpp cps cpu cpx cpy cqd cqu
    cra crb crc crd crf crg crh cri crj crk crl crm crn cro crp crq crr crs crt
    crv crw crx cry crz csa csb csc csd cse csf csg csh csi csj csk csl csm csn
    cso csp csq csr css cst csu csv csw csx csy csz cta ctc ctd cte ctg cth ctl
    ctm ctn cto ctp cts ctt ctu cty ctz cua cub cuc cug cuh cui cuj cuk cul cum
    cuo cup cuq cur cus cut cuu cuv cuw cux cuy cvg cvn cwa cwb cwd cwe cwg cwt
    cxh cya cyb cyo czh czk czn czo czt daa dac dad dae daf dag dah dai daj dak
    dal dam dao dap daq dar das dau dav daw dax day daz dba dbb dbd dbe dbf dbg
    dbi dbj dbl dbm dbn dbo dbp dbq dbr dbt dbu dbv dbw dby dcc dcr dda ddd dde
    ddg ddi ddj ddn ddo ddr dds ddw dec ded dee def deg deh dei dek del dem den
    dep deq der des dev dez dga dgb dgc dgd dge dgg dgh dgi dgk dgl dgn dgo dgr
    dgs dgt dgu dgw dgx dgz dha dhd dhg dhi dhl dhm dhn dho dhr dhs dhu dhv dhw
    dhx dia dib dic did dif dig dih dii dij dik dil dim din dio dip diq dir dis
    dit diu diw dix diy diz dja djb djc djd dje djf dji djj djk djl djm djn djo
    djr dju djw dka dkg dkk dkl dkr dks dkx dlg dlk dlm dln dma dmb dmc dmd dme
    dmf dmg dmk dml dmm dmn dmo dmr dms dmu dmv dmw dmx dmy dna dnd dne dng dni
    dnj dnk dnn dno dnr dnt dnu dnv dnw dny doa dob doc doe dof doh doi dok dol
    don doo dop doq dor dos dot dov dow dox doy doz dpp dra drb drc drd dre drg
    drh dri drl drn dro drq drr drs drt dru drw dry dsb dse dsh dsi dsk dsl dsn
    dso dsq dsz dta dtb dtd dth dti dtk dtm dtn dto dtp dtr dts dtt dtu dty dua
    dub duc dud due duf dug duh dui duj duk dul dum dun duo dup duq dur dus duu
    duv duw dux duy duz dva dwa dwk dwl dwr dws dwu dww dwy dwz dya dyb dyd dyg
    dyi dyl dym dyn dyo dyr dyu dyy dza dzd dze dzg dzl dzn eaa ebc ebg ebk ebo
    ebr ebu ecr ecs ecy eee efa efe efi ega egl egm ego egx egy ehs ehu eip eit
    eiv eja eka ekc eke ekg eki ekk ekl ekm eko ekp ekr eky ele elh eli elk elm
    elo elp elu elx ema emb eme emg emi emk emm emn emo emp emq ems emu emw emx
    emy emz ena enb enc end enf enh enl enm enn eno enq enr enu env enw enx eot
    epi era erg erh eri erk ero err ers ert erw ese esg esh esi esk esl esm esn
    eso esq ess esu esx esy etb etc eth etn eto etr ets ett etu etx etz eud euq
    eve evh evn ewo ext eya eyo eza eze faa fab fad faf fag fah fai faj fak fal
    fam fan fap far fat fau fax fay faz fbl fcs fer ffi ffm fgr fia fie fif fil
    fip fir fit fiu fiw fkk fkv fla flh fli fll fln flr fly fmp fmu fnb fng fni
    fod foi fom fon for fos fox fpe fqs frc frd frk frm fro frp frq frr frs frt
    fse fsl fss fub fuc fud fue fuf fuh fui fuj fum fun fuq fur fut fuu fuv fuy
    fvr fwa fwe gaa gab gac gad gae gaf gag gah gai gaj gak gal gam gan gao gap
    gaq gar gas gat gau gav gaw gax gay gaz gba gbb gbc gbd gbe gbf gbg gbh gbi
    gbj gbk gbl gbm gbn gbo gbp gbq gbr gbs gbu gbv gbw gbx gby gbz gcc gcd gce
    gcf gcl gcn gcr gct gda gdb gdc gdd gde gdf gdg gdh gdi gdj gdk gdl gdm gdn
    gdo gdq gdr gds gdt gdu gdx gea geb gec ged gef geg geh gei gej gek gel gem
    geq ges gev gew gex gey gez gfk gft gfx gga ggb ggd gge ggg ggk ggl ggn ggo
    ggr ggt ggu ggw gha ghc ghe ghh ghk ghl ghn gho ghr ghs ght gia gib gic gid
    gie gig gih gii gil gim gin gio gip giq gir gis git giu giw gix giy giz gji
    gjk gjm gjn gjr gju gka gkd gke gkn gko gkp gku glb glc gld glh gli glj glk
    gll glo glr glu glw gly gma gmb gmd gme gmg gmh gml gmm gmn gmq gmr gmu gmv
    gmw gmx gmy gmz gna gnb gnc gnd gne gng gnh gni gnj gnk gnl gnm gnn gno gnq
    gnr gnt gnu gnw gnz goa gob goc god goe gof gog goh goi goj gok gol gom gon
    goo gop goq gor gos got gou gov gow gox goy goz gpa gpe gpn gqa gqi gqn gqr
    gqu gra grb grc grd grg grh gri grj grk grm gro grq grr grs grt gru grv grw
    grx gry grz gse gsg gsl gsm gsn gso gsp gss gsw gta gti gtu gua gub guc gud
    gue guf gug guh gui guk gul gum gun guo gup guq gur gus gut guu guv guw gux
    guz gva gvc gve gvf gvj gvl gvm gvn gvo gvp gvr gvs gvy gwa gwb gwc gwd gwe
    gwf gwg gwi gwj gwm gwn gwr gwt gwu gww gwx gxx gya gyb gyd gye gyf gyg gyi
    gyl gym gyn gyo gyr gyy gyz gza gzi gzn haa hab hac had hae haf hag hah hai
    haj hak hal ham han hao hap haq har has hav haw hax hay haz hba hbb hbn hbo
    hbu hca hch hdn hds hdy hea hed heg heh hei hem hgm hgw hhi hhr hhy hia hib
    hid hif hig hih hii hij hik hil him hio hir hit hiw hix hji hka hke hkh hkk
    hkn hks hla hlb hld hle hlt hlu hma hmb hmc hmd hme hmf hmg hmh hmi hmj hmk
    hml hmm hmn hmp hmq hmr hms hmt hmu hmv hmw hmx hmy hmz hna hnd hne hng hnh
    hni hnj hnm hnn hno hns hnu hoa hob hoc hod hoe hoh hoi hoj hok hol hom hoo
    hop hor hos hot hov how hoy hoz hpo hps hra hrc hre hrk hrm hro hrp hrr hrt
    hru hrw hrx hrz hsb hsh hsl hsn hss hti hto hts htu htx hub huc hud hue huf
    hug huh hui huj huk hul hum huo hup huq hur hus hut huu huv huw hux huy huz
    hvc hve hvk hvn hvv hwa hwc hwo hya hyw hyx iai ian iap iar iba ibb ibd ibe
    ibg ibh ibi ibl ibm ibn ibr ibu iby ica ich icl icr ida idb idc idd ide idi
    idr ids idt idu ifa ifb ife iff ifk ifm ifu ify igb ige igg igl igm ign igo
    igs igw ihb ihi ihp ihw iin iir ijc ije ijj ijn ijo ijs ike ikh iki ikk ikl
    iko ikp ikr iks ikt ikv ikw ikx ikz ila ilb ilg ili ilk ill ilm ilo ilp ils
    ilu ilv ilw ima ime imi iml imn imo imr ims imt imy inb inc ine ing inh inj
    inl inm inn ino inp ins int inz ior iou iow ipi ipo iqu iqw ira ire irh iri
    irk irn iro irr iru irx iry isa isc isd ise isg ish isi isk ism isn iso isr
    ist isu isv itb itc itd ite iti itk itl itm ito itr its itt itv itw itx ity
    itz ium ivb ivv iwk iwm iwo iws ixc ixl iya iyo iyx izh izi izm izr izz jaa
    jab jac jad jae jaf jah jaj jak jal jam jan jao jaq jar jas jat jau jax jay
    jaz jbe jbi jbj jbk jbm jbn jbo jbr jbt jbu jbw jcs jct jda jdg jdt jeb jee
    jeg jeh jei jek jel jen jer jet jeu jgb jge jgk jgo jhi jhs jia jib jic jid
    jie jig jih jii jil jim jio jiq jit jiu jiv jiy jje jjr jka jkm jko jkp jkr
    jks jku jle jls jma jmb jmc jmd jmi jml jmn jmr jms jmw jmx jna jnd jng jni
    jnj jnl jns job jod jog jor jos jow jpa jpr jpx jqr jra jrb jrr jrt jru jsl
    jua jub juc jud juh jui juk jul jum jun juo jup jur jus jut juu juw juy jvd
    jvn jwi jya jye jyy kaa kab kac kad kae kaf kag kah kai kaj kak kam kao kap
    kaq kar kav kaw kax kay kba kbb kbc kbd kbe kbf kbg kbh kbi kbj kbk kbl kbm
    kbn kbo kbp kbq kbr kbs kbt kbu kbv kbw kbx kby kbz kca kcb kcc kcd kce kcf
    kcg kch kci kcj kck kcl kcm kcn kco kcp kcq kcr kcs kct kcu kcv kcw kcx kcy
    kcz kda kdc kdd kde kdf kdg kdh kdi kdj kdk kdl kdm kdn kdo kdp kdq kdr kdt
    kdu kdv kdw kdx kdy kdz kea keb kec ked kee kef keg keh kei kej kek kel kem
    ken keo kep keq ker kes ket keu kev kew kex key kez kfa kfb kfc kfd kfe kff
    kfg kfh kfi kfj kfk kfl kfm kfn kfo kfp kfq kfr kfs kft kfu kfv kfw kfx kfy
    kfz kga kgb kgc kgd kge kgf kgg kgh kgi kgj kgk kgl kgm kgn kgo kgp kgq kgr
    kgs kgt kgu kgv kgw kgx kgy kha khb khc khd khe khf khg khh khi khj khk khl
    khn kho khp khq khr khs kht khu khv khw khx khy khz kia kib kic kid kie kif
    kig kih kii kij kil kim kio kip kiq kis kit kiu kiv kiw kix kiy kiz kja kjb
    kjc kjd kje kjf kjg kjh kji kjj kjk kjl kjm kjn kjo kjp kjq kjr kjs kjt kju
    kjv kjx kjy kjz kka kkb kkc kkd kke kkf kkg kkh kki kkj kkk kkl kkm kkn kko
    kkp kkq kkr kks kkt kku kkv kkw kkx kky kkz kla klb klc kld kle klf klg klh
    kli klj klk kll klm kln klo klp klq klr kls klt klu klv klw klx kly klz kma
    kmb kmc kmd kme kmf kmg kmh kmi kmj kmk kml kmm kmn kmo kmp kmq kmr kms kmt
    kmu kmv kmw kmx kmy kmz kna knb knc knd kne knf kng kni knj knk knl knm knn
    kno knp knq knr kns knt knu knv knw knx kny knz koa koc kod koe kof kog koh
    koi koj kok kol koo kop koq kos kot kou kov kow kox koy koz kpa kpb kpc kpd
    kpe kpf kpg kph kpi kpj kpk kpl kpm kpn kpo kpp kpq kpr kps kpt kpu kpv kpw
    kpx kpy kpz kqa kqb kqc kqd kqe kqf kqg kqh kqi kqj kqk kql kqm kqn kqo kqp
    kqq kqr kqs kqt kqu kqv kqw kqx kqy kqz kra krb krc krd kre krf krh kri krj
    krk krl krm krn kro krp krr krs krt kru krv krw krx kry krz ksa ksb ksc ksd
    kse ksf ksg ksh ksi ksj ksk ksl ksm ksn kso ksp ksq ksr kss kst ksu ksv ksw
    ksx ksy ksz kta ktb ktc ktd kte ktf ktg kth kti ktj ktk ktl ktm ktn kto ktp
    ktq ktr kts ktt ktu ktv ktw ktx kty ktz kub kuc kud kue kuf kug kuh kui kuj
    kuk kul kum kun kuo kup kuq kus kut kuu kuv kuw kux kuy kuz kva kvb kvc kvd
    kve kvf kvg kvh kvi kvj kvk kvl kvm kvn kvo kvp kvq kvr kvs kvt kvu kvv kvw
    kvx kvy kvz kwa kwb kwc kwd kwe kwf kwg kwh kwi kwj kwk kwl kwm kwn kwo kwp
    kwq kwr kws kwt kwu kwv kww kwx kwy kwz kxa kxb kxc kxd kxe kxf kxh kxi kxj
    kxk kxl kxm kxn kxo kxp kxq kxr kxs kxt kxu kxv kxw kxx kxy kxz kya kyb kyc
    kyd kye kyf kyg kyh kyi kyj kyk kyl kym kyn kyo kyp kyq kyr kys kyt kyu kyv
    kyw kyx kyy kyz kza kzb kzc kzd kze kzf kzg kzh kzi kzj kzk kzl kzm kzn kzo
    kzp kzq kzr kzs kzt kzu kzv kzw kzx kzy kzz laa lab lac lad lae laf lag lah
    lai laj lak lal lam lan lap laq lar las lau law lax lay laz lba lbb lbc lbe
    lbf lbg lbi lbj lbk lbl lbm lbn lbo lbq lbr lbs lbt lbu lbv lbw lbx lby lbz
    lcc lcd lce lcf lch lcl lcm lcp lcq lcs lda ldb ldd ldg ldh ldi ldj ldk ldl
    ldm ldn ldo ldp ldq lea leb lec led lee lef leg leh lei lej lek lel lem len
    leo lep leq ler les let leu lev lew lex ley lez lfa lfb lfn lga lgb lgg lgh
    lgi lgk lgl lgm lgn lgo lgq lgr lgs lgt lgu lgz lha lhh lhi lhl lhm lhn lhp
    lhs lht lhu lia lib lic lid lie lif lig lih lii lij lik lil lio lip liq lir
    lis liu liv liw lix liy liz lja lje lji ljl ljp ljw ljx lka lkb lkc lkd lke
    lkh lki lkj lkl lkm lkn lko lkr lks lkt lku lky lla llb llc lld lle llf llg
    llh lli llj llk lll llm lln llo llp llq lls llu llx lma lmb lmc lmd lme lmf
    lmg lmh lmi lmj lmk lml lmm lmn lmo lmp lmq lmr lmu lmv lmw lmx lmy lmz lna
    lnb lnd lng lnh lni lnj lnl lnm lnn lno lns lnu lnw lnz loa lob loc loe lof
    log loh loi loj lok lol lom lon loo lop loq lor los lot lou lov low lox loy
    loz lpa lpe lpn lpo lpx lqr lra lrc lre lrg lri lrk lrl lrm lrn lro lrr lrt
    lrv lrz lsa lsb lsc lsd lse lsg lsh lsi lsl lsm lsn lso lsp lsr lss lst lsv
    lsw lsy ltc ltg lth lti ltn lto lts ltu lua luc lud lue luf luh lui luj luk
    lul lum lun luo lup luq lur lus lut luu luv luw luy luz lva lvi lvk lvl lvs
    lvu lwa lwe lwg lwh lwl lwm lwo lws lwt lwu lww lxm lya lyg lyn lzh lzl lzn
    lzz maa mab mad mae maf mag mai maj mak mam man map maq mas mat mau mav maw
    max maz mba mbb mbc mbd mbe mbf mbh mbi mbj mbk mbl mbm mbn mbo mbp mbq mbr
    mbs mbt mbu mbv mbw mbx mby mbz mca mcb mcc mcd mce mcf mcg mch mci mcj mck
    mcl mcm mcn mco mcp mcq mcr mcs mct mcu mcv mcw mcx mcy mcz mda mdb mdc mdd
    mde mdf mdg mdh mdi mdj mdk mdl mdm mdn mdp mdq mdr mds mdt mdu mdv mdw mdx
    mdy mdz mea meb mec med mee mef meg meh mei mej mek mel mem men meo mep meq
    mer mes met meu mev mew mey mez mfa mfb mfc mfd mfe mff mfg mfh mfi mfj mfk
    mfl mfm mfn mfo mfp mfq mfr mfs mft mfu mfv mfw mfx mfy mfz mga mgb mgc mgd
    mge mgf mgg mgh mgi mgj mgk mgl mgm mgn mgo mgp mgq mgr mgs mgt mgu mgv mgw
    mgx mgy mgz mha mhb mhc mhd mhe mhf mhg mhh mhi mhj mhk mhl mhm mhn mho mhp
    mhq mhr mhs mht mhu mhw mhx mhy mhz mia mib mic mid mie mif mig mih mii mij
    mik mil mim min mio mip miq mir mis mit miu miw mix miy miz mja mjb mjc mjd
    mje mjg mjh mji mjj mjk mjl mjm mjn mjo mjp mjq mjr mjs mjt mju mjv mjw mjx
    mjy mjz mka mkb mkc mke mkf mkg mkh mki mkj mkk mkl mkm mkn mko mkp mkq mkr
    mks mkt mku mkv mkw mkx mky mkz mla mlb mlc mld mle mlf mlh mli mlj mlk mll
    mlm mln mlo mlp mlq mlr mls mlu mlv mlw mlx mlz mma mmb mmc mmd mme mmf mmg
    mmh mmi mmj mmk mml mmm mmn mmo mmp mmq mmr mmt mmu mmv mmw mmx mmy mmz mna
    mnb mnc mnd mne mnf mng mnh mni mnj mnk mnl mnm mnn mno mnp mnq mnr mns mnt
    mnu mnv mnw mnx mny mnz moa moc mod moe mof mog moh moi moj mok mom moo mop
    moq mor mos mot mou mov mow mox moy moz mpa mpb mpc mpd mpe mpg mph mpi mpj
    mpk mpl mpm mpn mpo mpp mpq mpr mps mpt mpu mpv mpw mpx mpy mpz mqa mqb mqc
    mqe mqf mqg mqh mqi mqj mqk mql mqm mqn mqo mqp mqq mqr mqs mqt mqu mqv mqw
    mqx mqy mqz mra mrb mrc mrd mre mrf mrg mrh mrj mrk mrl mrm mrn mro mrp mrq
    mrr mrs mrt mru mrv mrw mrx mry mrz msb msc msd mse msf msg msh msi msj msk
    msl msm msn mso msp msq msr mss mst msu msv msw msx msy msz mta mtb mtc mtd
    mte mtf mtg mth mti mtj mtk mtl mtm mtn mto mtp mtq mtr mts mtt mtu mtv mtw
    mtx mty mua mub muc mud mue mug muh mui muj muk mul mum mun muo mup muq mur
    mus mut muu muv mux muy muz mva mvb mvd mve mvf mvg mvh mvi mvk mvl mvm mvn
    mvo mvp mvq mvr mvs mvt mvu mvv mvw mvx mvy mvz mwa mwb mwc mwd mwe mwf mwg
    mwh mwi mwj mwk mwl mwm mwn mwo mwp mwq mwr mws mwt mwu mwv mww mwx mwy mwz
    mxa mxb mxc mxd mxe mxf mxg mxh mxi mxj mxk mxl mxm mxn mxo mxp mxq mxr mxs
    mxt mxu mxv mxw mxx mxy mxz myb myc myd mye myf myg myh myi myj myk myl mym
    myn myo myp myq myr mys myt myu myv myw myx myy myz mza mzb mzc mzd mze mzg
    mzh mzi mzj mzk mzl mzm mzn mzo mzp mzq mzr mzs mzt mzu mzv mzw mzx mzy mzz
    naa nab nac nad nae naf nag nah nai naj nak nal nam nan nao nap naq nar nas
    nat naw nax nay naz nba nbb nbc nbd nbe nbf nbg nbh nbi nbj nbk nbm nbn nbo
    nbp nbq nbr nbs nbt nbu nbv nbw nbx nby nca ncb ncc ncd nce ncf ncg nch nci
    ncj nck ncl ncm ncn nco ncp ncq ncr ncs nct ncu ncx ncz nda ndb ndc ndd ndf
    ndg ndh ndi ndj ndk ndl ndm ndn ndp ndq ndr nds ndt ndu ndv ndw ndx ndy ndz
    nea neb nec ned nee nef neg neh nei nej nek nem nen neo neq ner nes net neu
    nev new nex ney nez nfa nfd nfl nfr nfu nga ngb ngc ngd nge ngf ngg ngh ngi
    ngj ngk ngl ngm ngn ngo ngp ngq ngr ngs ngt ngu ngv ngw ngx ngy ngz nha nhb
    nhc nhd nhe nhf nhg nhh nhi nhk nhm nhn nho nhp nhq nhr nht nhu nhv nhw nhx
    nhy nhz nia nib nic nid nie nif nig nih nii nij nik nil nim nin nio niq nir
    nis nit niu niv niw nix niy niz nja njb njd njh nji njj njl njm njn njo njr
    njs njt nju njx njy njz nka nkb nkc nkd nke nkf nkg nkh nki nkj nkk nkm nkn
    nko nkp nkq nkr nks nkt nku nkv nkw nkx nkz nla nlc nle nlg nli nlj nlk nll
    nlm nln nlo nlq nlr nlu nlv nlw nlx nly nlz nma nmb nmc nmd nme nmf nmg nmh
    nmi nmj nmk nml nmm nmn nmo nmp nmq nmr nms nmt nmu nmv nmw nmx nmy nmz nna
    nnb nnc nnd nne nnf nng nnh nni nnj nnk nnl nnm nnn nnp nnq nnr nns nnt nnu
    nnv nnw nnx nny nnz noa noc nod noe nof nog noh noi noj nok nol nom non noo
    nop noq nos not nou nov now noy noz npa npb npg nph npi npl npn npo nps npu
    npx npy nqg nqk nql nqm nqn nqo nqq nqt nqy nra nrb nrc nre nrf nrg nri nrk
    nrl nrm nrn nrp nrr nrt nru nrx nrz nsa nsb nsc nsd nse nsf nsg nsh nsi nsk
    nsl nsm nsn nso nsp nsq nsr nss nst nsu nsv nsw nsx nsy nsz ntd nte ntg nti
    ntj ntk ntm nto ntp ntr nts ntu ntw ntx nty ntz nua nub nuc nud nue nuf nug
    nuh nui nuj nuk nul num nun nuo nup nuq nur nus nut nuu nuv nuw nux nuy nuz
    nvh nvm nvo nwa nwb nwc nwe nwg nwi nwm nwo nwr nww nwx nwy nxa nxd nxe nxg
    nxi nxk nxl nxm nxn nxo nxq nxr nxu nxx nyb nyc nyd nye nyf nyg nyh nyi nyj
    nyk nyl nym nyn nyo nyp nyq nyr nys nyt nyu nyv nyw nyx nyy nza nzb nzd nzi
    nzk nzm nzr nzs nzu nzy nzz oaa oac oak oar oav obi obk obl obm obo obr obt
    obu oca och ocm oco ocu oda odk odt odu ofo ofs ofu ogb ogc oge ogg ogo ogu
    oht ohu oia oie oin ojb ojc ojg ojp ojs ojv ojw oka okb okc okd oke okg okh
    oki okj okk okl okm okn oko okr oks oku okv okx okz ola olb old ole olk olm
    olo olr olt olu oma omb omc ome omg omi omk oml omn omo omp omq omr omt omu
    omv omw omx omy ona onb one ong oni onj onk onn ono onp onr ons ont onu onw
    onx ood oog oon oor oos opa opk opm opo opt opy ora orc ore org orh orn oro
    orr ors ort oru orv orw orx ory orz osa osc osd osi osn oso osp ost osu osx
    ota otb otd ote oti otk otl otm otn oto otq otr ots ott otu otw otx oty otz
    oua oub oue oui oum oun ovd owi owl oyb oyd oym oyy ozm paa pab pac pad pae
    paf pag pah pai pak pal pam pao pap paq par pas pat pau pav paw pax pay paz
    pbb pbc pbe pbf pbg pbh pbi pbl pbm pbn pbo pbp pbr pbs pbt pbu pbv pby pbz
    pca pcb pcc pcd pce pcf pcg pch pci pcj pck pcl pcm pcn pcp pcr pcw pda pdc
    pdi pdn pdo pdt pdu pea peb ped pee pef peg peh pei pej pek pel pem peo pep
    peq pes pev pex pey pez pfa pfe pfl pga pgd pgg pgi pgk pgl pgn pgs pgu pgy
    pgz pha phd phg phh phi phj phk phl phm phn pho phq phr pht phu phv phw pia
    pib pic pid pie pif pig pih pii pij pil pim pin pio pip pir pis pit piu piv
    piw pix piy piz pjt pka pkb pkc pkg pkh pkn pko pkp pkr pks pkt pku pla plb
    plc pld ple plf plg plh plj plk pll pln plo plp plq plr pls plt plu plv plw
    ply plz pma pmb pmc pmd pme pmf pmh pmi pmj pmk pml pmm pmn pmo pmq pmr pms
    pmt pmu pmw pmx pmy pmz pna pnb pnc pnd pne png pnh pni pnj pnk pnl pnm pnn
    pno pnp pnq pnr pns pnt pnu pnv pnw pnx pny pnz poc pod poe pof pog poh poi
    pok pom pon poo pop poq pos pot pov pow pox poy poz ppa ppe ppi ppk ppl ppm
    ppn ppo ppp ppq ppr pps ppt ppu pqa pqe pqm pqw pra prb prc prd pre prf prg
    prh pri prk prl prm prn pro prp prq prr prs prt pru prw prx pry prz psa psc
    psd pse psg psh psi psl psm psn pso psp psq psr pss pst psu psw psy pta pth
    pti ptn pto ptp ptq ptr ptt ptu ptv ptw pty pua pub puc pud pue puf pug pui
    puj puk pum puo pup puq pur put puu puw pux puy puz pwa pwb pwg pwi pwm pwn
    pwo pwr pww pxm pye pym pyn pys pyu pyx pyy pze pzh pzn qua qub quc qud quf
    qug quh qui quk qul qum qun qup quq qur qus quv quw qux quy quz qva qvc qve
    qvh qvi qvj qvl qvm qvn qvo qvp qvs qvw qvy qvz qwa qwc qwe qwh qwm qws qwt
    qxa qxc qxh qxl qxn qxo qxp qxq qxr qxs qxt qxu qxw qya qyp raa rab rac rad
    raf rag rah rai raj rak ral ram ran rao rap raq rar ras rat rau rav raw rax
    ray raz rbb rbk rbl rbp rcf rdb rea reb ree reg rei rej rel rem ren rer res
    ret rey rga rge rgk rgn rgr rgs rgu rhg rhp ria rib rie rif ril rim rin rir
    rit riu rjg rji rjs rka rkb rkh rki rkm rkt rkw rma rmb rmc rmd rme rmf rmg
    rmh rmi rmk rml rmm rmn rmo rmp rmq rmr rms rmt rmu rmv rmw rmx rmy rmz rna
    rnb rnd rng rnl rnn rnp rnr rnw roa rob roc rod roe rof rog rol rom roo rop
    ror rou row rpn rpt rri rrm rro rrt rsb rsi rsk rsl rsm rsn rsw rtc rth rtm
    rts rtw rub ruc rue ruf rug ruh rui ruk ruo rup ruq rut ruu ruy ruz rwa rwk
    rwl rwm rwo rwr rxd rxw ryn rys ryu rzh saa sab sac sad sae saf sah sai saj
    sak sal sam sao sap saq sar sas sat sau sav saw sax say saz sba sbb sbc sbd
    sbe sbf sbg sbh sbi sbj sbk sbl sbm sbn sbo sbp sbq sbr sbs sbt sbu sbv sbw
    sbx sby sbz sca scb sce scf scg sch sci sck scl scn sco scp scq scs sct scu
    scv scw scx scz sda sdb sdc sde sdf sdg sdh sdj sdk sdl sdm sdn sdo sdp sdq
    sdr sds sdt sdu sdv sdx sdz sea seb sec sed see sef seg seh sei sej sek sel
    sem sen seo sep seq ser ses set seu sev sew sey sez sfb sfe sfm sfs sfw sga
    sgb sgc sgd sge sgg sgh sgi sgj sgk sgl sgm sgn sgo sgp sgr sgs sgt sgu sgw
    sgx sgy sgz sha shb shc shd she shg shh shi shj shk shl shm shn sho shp shq
    shr shs sht shu shv shw shx shy shz sia sib sid sie sif sig sih sii sij sik
    sil sim sio sip siq sir sis sit siu siv siw six siy siz sja sjb sjc sjd sje
    sjg sjk sjl sjm sjn sjo sjp sjr sjs sjt sju sjw ska skb skc skd ske skf skg
    skh ski skj skk skm skn sko skp skq skr sks skt sku skv skw skx sky skz sla
    slc sld sle slf slg slh sli slj sll slm sln slp slq slr sls slt slu slw slx
    sly slz sma smb smc smd smf smg smh smi smj smk sml smm smn smp smq smr sms
    smt smu smv smw smx smy smz snb snc sne snf sng snh sni snj snk snl snm snn
    sno snp snq snr sns snu snv snw snx sny snz soa sob soc sod soe sog soh soi
    soj sok sol son soo sop soq sor sos sou sov sow sox soy soz spb spc spd spe
    spg spi spk spl spm spn spo spp spq spr sps spt spu spv spx spy sqa sqh sqj
    sqk sqm sqn sqo sqq sqr sqs sqt squ sqx sra srb src sre srf srg srh sri srk
    srl srm srn sro srq srr srs srt sru srv srw srx sry srz ssa ssb ssc ssd sse
    ssf ssg ssh ssi ssj ssk ssl ssm ssn sso ssp ssq ssr sss sst ssu ssv ssx ssy
    ssz sta stb std ste stf stg sth sti stj stk stl stm stn sto stp stq str sts
    stt stu stv stw sty sua sub suc sue sug sui suj suk sul sum suo suq sur sus
    sut suv suw sux suy suz sva svb svc sve svk svm svr svs svx swb swc swf swg
    swh swi swj swk swl swm swn swo swp swq swr sws swt swu swv sww swx swy sxb
    sxc sxe sxg sxk sxl sxm sxn sxo sxr sxs sxu sxw sya syb syc syd syi syk syl
    sym syn syo syr sys syw syx syy sza szb szc szd sze szg szl szn szp szs szv
    szw szy taa tab tac tad tae taf tag tai taj tak tal tan tao tap taq tar tas
    tau tav taw tax tay taz tba tbb tbc tbd tbe tbf tbg tbh tbi tbj tbk tbl tbm
    tbn tbo tbp tbq tbr tbs tbt tbu tbv tbw tbx tby tbz tca tcb tcc tcd tce tcf
    tcg tch tci tck tcl tcm tcn tco tcp tcq tcs tct tcu tcw tcx tcy tcz tda tdb
    tdc tdd tde tdf tdg tdh tdi tdj tdk tdl tdm tdn tdo tdq tdr tds tdt tdu tdv
    tdx tdy tea teb tec ted tee tef teg teh tei tek tem ten teo tep teq ter tes
    tet teu tev tew tex tey tez tfi tfn tfo tfr tft tga tgb tgc tgd tge tgf tgg
    tgh tgi tgj tgn tgo tgp tgq tgr tgs tgt tgu tgv tgw tgx tgy tgz thc thd the
    thf thh thi thk thl thm thn thp thq thr ths tht thu thv thw thx thy thz tia
    tic tid tie tif tig tih tii tij tik til tim tin tio tip tiq tis tit tiu tiv
    tiw tix tiy tiz tja tjg tji tjj tjl tjm tjn tjo tjp tjs tju tjw tka tkb tkd
    tke tkf tkg tkk tkl tkm tkn tkp tkq tkr tks tkt tku tkv tkw tkx tkz tla tlb
    tlc tld tlf tlg tlh tli tlj tlk tll tlm tln tlo tlp tlq tlr tls tlt tlu tlv
    tlw tlx tly tma tmb tmc tmd tme tmf tmg tmh tmi tmj tmk tml tmm tmn tmo tmp
    tmq tmr tms tmt tmu tmv tmw tmy tmz tna tnb tnc tnd tne tnf tng tnh tni tnk
    tnl tnm tnn tno tnp tnq tnr tns tnt tnu tnv tnw tnx tny tnz tob toc tod toe
    tof tog toh toi toj tok tol tom too top toq tor tos tou tov tow tox toy toz
    tpa tpc tpe tpf tpg tpi tpj tpk tpl tpm tpn tpo tpp tpq tpr tpt tpu tpv tpw
    tpx tpy tpz tqb tql tqm tqn tqo tqp tqq tqr tqt tqu tqw tra trb trc trd tre
    trf trg trh tri trj trk trl trm trn tro trp trq trr trs trt tru trv trw trx
    try trz tsa tsb tsc tsd tse tsf tsg tsh tsi tsj tsk tsl tsm tsp tsq tsr tss
    tst tsu tsv tsw tsx tsy tsz tta ttb ttc ttd tte ttf ttg tth tti ttj ttk ttl
    ttm ttn tto ttp ttq ttr tts ttt ttu ttv ttw tty ttz tua tub tuc tud tue tuf
    tug tuh tui tuj tul tum tun tuo tup tuq tus tut tuu tuv tuw tux tuy tuz tva
    tvd tve tvg tvi tvk tvl tvm tvn tvo tvs tvt tvu tvw tvx tvy twa twb twc twd
    twe twf twg twh twl twm twn two twp twq twr twt twu tww twx twy txa txb txc
    txe txg txh txi txj txm txn txo txq txr txs txt txu txx txy tya tye tyh tyi
    tyj tyl tyn typ tyr tys tyt tyu tyv tyx tyy tyz tza tzh tzj tzl tzm tzn tzo
    tzx uam uan uar uba ubi ubl ubr ubu uby uda ude udg udi udj udl udm udu ues
    ufi uga ugb uge ugh ugn ugo ugy uha uhn uis uiv uji uka ukg ukh uki ukk ukl
    ukp ukq uks uku ukv ukw uky ula ulb ulc ule ulf uli ulk ull ulm uln ulu ulw
    uly uma umb umc umd umg umi umm umn umo ump umr ums umu una und une ung uni
    unk unm unn unp unr unu unx unz uok uon upi upv ura urb urc ure urf urg urh
    uri urj urk url urm urn uro urp urr urt uru urv urw urx ury urz usa ush usi
    usk usp uss usu uta ute uth utp utr utu uum uun uur uuu uve uvh uvl uwa uya
    uzn uzs vaa vae vaf vag vah vai vaj val vam van vao vap var vas vau vav vay
    vbb vbk vec ved vel vem veo vep ver vgr vgt vic vid vif vig vil vin vis vit
    viv vjk vka vki vkj vkk vkl vkm vkn vko vkp vkt vku vkz vlp vls vma vmb vmc
    vmd vme vmf vmg vmh vmi vmj vmk vml vmm vmp vmq vmr vms vmu vmv vmw vmx vmy
    vmz vnk vnm vnp vor vot vra vro vrs vrt vsi vsl vsn vsv vto vum vun vut vwa
    waa wab wac wad wae waf wag wah wai waj wak wal wam wan wao wap waq war was
    wat wau wav waw wax way waz wba wbb wbe wbf wbh wbi wbj wbk wbl wbm wbp wbq
    wbr wbs wbt wbv wbw wca wci wdd wdg wdj wdk wdt wdu wdy wea wec wed weg weh
    wei wem wen weo wep wer wes wet weu wew wfg wga wgb wgg wgi wgo wgu wgw wgy
    wha whg whk whu wib wic wie wif wig wih wii wij wik wil wim win wir wit wiu
    wiv wiw wiy wja wji wka wkb wkd wkl wkr wku wkw wky wla wlc wle wlg wlh wli
    wlk wll wlm wlo wlr wls wlu wlv wlw wlx wly wma wmb wmc wmd wme wmg wmh wmi
    wmm wmn wmo wms wmt wmw wmx wnb wnc wnd wne wng wni wnk wnm wnn wno wnp wnu
    wnw wny woa wob woc wod woe wof wog woi wok wom won woo wor wos wow woy wpc
    wra wrb wrd wrg wrh wri wrk wrl wrm wrn wro wrp wrr wrs wru wrv wrw wrx wry
    wrz wsa wsg wsi wsk wsr wss wsu wsv wtb wtf wth wti wtk wtm wtw wua wub wud
    wuh wul wum wun wur wut wuu wuv wux wuy wwa wwb wwo wwr www wxa wxw wya wyb
    wyi wym wyn wyr wyy xaa xab xac xad xae xag xai xaj xak xal xam xan xao xap
    xaq xar xas xat xau xav xaw xay xba xbb xbc xbd xbe xbg xbi xbj xbm xbn xbo
    xbp xbr xbw xbx xby xcb xcc xce xcg xch xcl xcm xcn xco xcr xct xcu xcv xcw
    xcy xda xdc xdk xdm xdo xdq xdy xeb xed xeg xel xem xep xer xes xet xeu xfa
    xga xgb xgd xgf xgg xgi xgl xgm xgn xgr xgu xgw xha xhc xhd xhe xhm xhr xht
    xhu xhv xia xib xii xil xin xip xir xis xiv xiy xjb xjt xka xkb xkc xkd xke
    xkf xkg xkh xki xkj xkk xkl xkn xko xkp xkq xkr xks xkt xku xkv xkw xkx xky
    xkz xla xlb xlc xld xle xlg xli xln xlo xlp xls xlu xly xma xmb xmc xmd xme
    xmf xmg xmh xmj xmk xml xmm xmn xmo xmp xmq xmr xms xmt xmu xmv xmw xmx xmy
    xmz xna xnb xnd xng xnh xni xnj xnk xnm xnn xno xnq xnr xns xnt xnu xny xnz
    xoc xod xog xoi xok xom xon xoo xop xor xow xpa xpb xpc xpd xpe xpf xpg xph
    xpi xpj xpk xpl xpm xpn xpo xpp xpq xpr xps xpt xpu xpv xpw xpx xpy xpz xqa
    xqt xra xrb xrd xre xrg xri xrm xrn xrq xrr xrt xru xrw xsa xsb xsc xsd xse
    xsh xsi xsj xsl xsm xsn xso xsp xsq xsr xss xsu xsv xsy xta xtb xtc xtd xte
    xtg xth xti xtj xtl xtm xtn xto xtp xtq xtr xts xtt xtu xtv xtw xty xtz xua
    xub xud xug xuj xul xum xun xuo xup xur xut xuu xve xvi xvn xvo xvs xwa xwc
    xwd xwe xwg xwj xwk xwl xwo xwr xwt xww xxb xxk xxm xxr xxt xya xyb xyj xyk
    xyl xyt xyy xzh xzm xzp yaa yab yac yad yae yaf yag yah yai yaj yak yal yam
    yan yao yap yaq yar yas yat yau yav yaw yax yay yaz yba ybb ybd ybe ybh ybi
    ybj ybk ybl ybm ybn ybo ybx yby ych ycl ycn ycp ycr yda ydd yde ydg ydk yds
    yea yec yee yei yej yel yen yer yes yet yeu yev yey yga ygi ygl ygm ygp ygr
    ygs ygu ygw yha yhd yhl yhs yia yif yig yih yii yij yik yil yim yin yip yiq
    yir yis yit yiu yiv yix yiy yiz yka ykg ykh yki ykk ykl ykm ykn yko ykr ykt
    yku yky yla ylb yle ylg yli yll ylm yln ylo ylr ylu yly yma ymb ymc ymd yme
    ymg ymh ymi ymk yml ymm ymn ymo ymp ymq ymr yms ymt ymx ymz yna ynb ynd yne
    yng ynh ynk ynl ynn yno ynq yns ynu yob yog yoi yok yol yom yon yos yot yox
    yoy ypa ypb ypg yph ypk ypm ypn ypo ypp ypz yra yrb yre yri yrk yrl yrm yrn
    yro yrs yrw yry ysc ysd ysg ysl ysm ysn yso ysp ysr yss ysy yta ytl ytp ytw
    yty yua yub yuc yud yue yuf yug yui yuj yuk yul yum yun yup yuq yur yut yuu
    yuw yux yuy yuz yva yvt ywa ywg ywl ywn ywq ywr ywt ywu yww yxa yxg yxl yxm
    yxu yxy yyr yyu yyz yzg yzk zaa zab zac zad zae zaf zag zah zai zaj zak zal
    zam zao zap zaq zar zas zat zau zav zaw zax zay zaz zba zbc zbe zbl zbt zbu
    zbw zca zcd zch zdj zea zeg zeh zem zen zga zgb zgh zgm zgn zgr zhb zhd zhi
    zhk zhn zhw zhx zia zib zik zil zim zin zir ziw ziz zka zkb zkd zkg zkh zkk
    zkn zko zkp zkr zkt zku zkv zkz zla zle zlj zlm zln zlq zls zlu zlw zma zmb
    zmc zmd zme zmf zmg zmh zmi zmj zmk zml zmm zmn zmo zmp zmq zmr zms zmt zmu
    zmv zmw zmx zmy zmz zna znd zne zng znk zns zoc zoh zom zoo zoq zor zos zpa
    zpb zpc zpd zpe zpf zpg zph zpi zpj zpk zpl zpm zpn zpo zpp zpq zpr zps zpt
    zpu zpv zpw zpx zpy zpz zqe zra zrg zrn zro zrp zrs zsa zsk zsl zsm zsr zsu
    zte ztg ztl ztm ztn ztp ztq zts ztt ztu ztx zty zua zuh zum zun zuy zwa zxx
    zyb zyg zyj zyn zyp zza zzj'''.split())

# Subtags de idioma extendido (extlang) → el idioma base con el que se usan
_EXTLANG_PREFIX = {pair.split(':')[1]: pair.split(':')[0] for pair in '''
    ar:aao ar:abh ar:abv ar:acm ar:acq ar:acw ar:acx ar:acy
    ar:adf ar:aeb ar:aec ar:afb ar:ajp ar:apc ar:apd ar:arb ar:arq
    ar:ars ar:ary ar:arz ar:auz ar:avl ar:ayh ar:ayl ar:ayn ar:ayp
    ar:bbz ar:pga ar:shu ar:ssh kok:gom kok:knn lv:ltg lv:lvs ms:bjn
    ms:btj ms:bve ms:bvu ms:coa ms:dup ms:hji ms:jak ms:jax ms:kvb
    ms:kvr ms:kxd ms:lce ms:lcf ms:liw ms:max ms:meo ms:mfa ms:mfb
    ms:min ms:mqg ms:msi ms:mui ms:orn ms:ors ms:pel ms:pse ms:tmw
    ms:urk ms:vkk ms:vkt ms:xmm ms:zlm ms:zmi ms:zsm sgn:ads sgn:aed
    sgn:aen sgn:afg sgn:ajs sgn:ase sgn:asf sgn:asp sgn:asq sgn:asw
    sgn:bfi sgn:bfk sgn:bog sgn:bqn sgn:bqy sgn:bvl sgn:bzs sgn:cds
    sgn:csc sgn:csd sgn:cse sgn:csf sgn:csg sgn:csl sgn:csn sgn:csq
    sgn:csr sgn:csx sgn:doq sgn:dse sgn:dsl sgn:dsz sgn:dyl sgn:ecs
    sgn:ehs sgn:esl sgn:esn sgn:eso sgn:eth sgn:fcs sgn:fse sgn:fsl
    sgn:fss sgn:gds sgn:gse sgn:gsg sgn:gsm sgn:gss sgn:gus sgn:hab
    sgn:haf sgn:hds sgn:hks sgn:hos sgn:hps sgn:hsh sgn:hsl sgn:icl
    sgn:iks sgn:ils sgn:inl sgn:ins sgn:ise sgn:isg sgn:isr sgn:jcs
    sgn:jhs sgn:jks sgn:jls sgn:jos sgn:jsl sgn:jus sgn:kgi sgn:kvk
    sgn:lbs sgn:lgs sgn:lls sgn:lsb sgn:lsc sgn:lsg sgn:lsl sgn:lsn
    sgn:lso sgn:lsp sgn:lst sgn:lsv sgn:lsw sgn:lsy sgn:lws sgn:mdl
    sgn:mfs sgn:mre sgn:msd sgn:msr sgn:mzc sgn:mzg sgn:mzy sgn:nbs
    sgn:ncs sgn:nsi sgn:nsl sgn:nsp sgn:nsr sgn:nzs sgn:okl sgn:pgz
    sgn:pks sgn:prl sgn:prz sgn:psc sgn:psd sgn:psg sgn:psl sgn:pso
    sgn:psp sgn:psr sgn:pys sgn:rib sgn:rms sgn:rnb sgn:rsi sgn:rsl
    sgn:rsm sgn:rsn sgn:sdl sgn:sfb sgn:sfs sgn:sgg sgn:sgx sgn:slf
    sgn:sls sgn:sqk sgn:sqs sgn:sqx sgn:ssp sgn:ssr sgn:svk sgn:swl
    sgn:syy sgn:szs sgn:tse sgn:tsm sgn:tsq sgn:tss sgn:tsy sgn:tza
    sgn:ugn sgn:ugy sgn:ukl sgn:uks sgn:vgt sgn:vsi sgn:vsl sgn:vsv
    sgn:wbs sgn:xki sgn:xml sgn:xms sgn:yds sgn:ygs sgn:yhs sgn:ysl
    sgn:ysm sgn:zhk sgn:zib sgn:zsl sw:swc sw:swh uz:uzn uz:uzs
    zh:cdo zh:cjy zh:cmn zh:cnp zh:cpx zh:csp zh:czh zh:czo zh:gan
    zh:hak zh:hnm zh:hsn zh:luh zh:lzh zh:mnp zh:nan zh:sjc zh:wuu
    zh:yue'''.split()}

_SCRIPTS = set('''adlm afak aghb ahom arab aran armi armn avst bali bamu bass
    batk beng berf bhks blis bopo brah brai bugi buhd cakm cans cari cham cher
    chis chrs cirt copt cpmn cprt cyrl cyrs deva diak dogr dsrt dupl egyd egyh
    egyp elba elym ethi gara geok geor glag gong gonm goth gran grek gujr gukh
    guru hanb hang hani hano hans hant hatr hebr hira hluw hmng hmnp hntl hrkt
    hung inds ital jamo java jpan jurc kali kana kawi khar khmr khoj kitl kits
    knda kore kpel krai kthi lana laoo latf latg latn leke lepc limb lina linb
    lisu loma lyci lydi mahj maka mand mani marc maya medf mend merc mero mlym
    modi mong moon mroo mtei mult mymr nagm nand narb nbat newa nkdb nkgb nkoo
    nshu ogam olck onao orkh orya osge osma ougr palm pauc pcun pelm perm phag
    phli phlp phlv phnx piqd plrd prti psin ranj rjng rohg roro runr samr sara
    sarb saur seal sgnw shaw shrd shui sidd sidt sind sinh sogd sogo sora soyo
    sund sunu sylo syrc syre syrj syrn tagb takr tale talu taml tang tavt tayo
    telu teng tfng tglg thaa thai tibt tirh tnsa todr tols toto tutg ugar vaii
    visp vith wara wcho wole xpeo xsux yezi yiii zanb zinh zmth zsye zsym zxxx
    zyyy zzzz'''.split())

_REGIONS = set('''001 002 003 005 009 011 013 014 015 017 018 019 021 029 030
    034 035 039 053 054 057 061 142 143 145 150 151 154 155 202 419 ac ad ae af
    ag ai al am an ao aq ar as at au aw ax az ba bb bd be bf bg bh bi bj bl bm
    bn bo bq br bs bt bu bv bw by bz ca cc cd cf cg ch ci ck cl cm cn co cp cq
    cr cs cu cv cw cx cy cz dd de dg dj dk dm do dz ea ec ee eg eh er es et eu
    ez fi fj fk fm fo fr fx ga gb gd ge gf gg gh gi gl gm gn gp gq gr gs gt gu
    gw gy hk hm hn hr ht hu ic id ie il im in io iq ir is it je jm jo jp ke kg
    kh ki km kn kp kr kw ky kz la lb lc li lk lr ls lt lu lv ly ma mc md me mf
    mg mh mk ml mm mn mo mp mq mr ms mt mu mv mw mx my mz na nc ne nf ng ni nl
    no np nr nt nu nz om pa pe pf pg ph pk pl pm pn pr ps pt pw py qa re ro rs
    ru rw sa sb sc sd se sg sh si sj sk sl sm sn so sr ss st su sv sx sy sz ta
    tc td tf tg th tj tk tl tm tn to tp tr tt tv tw tz ua ug um un us uy uz va
    vc ve vg vi vn vu wf ws yd ye yt yu za zm zr zw'''.split())

_VARIANTS = set('''1606nict 1694acad 1901 1959acad 1994 1995 1996 2026 abl1943
    akhmimic akuapem alalc97 aluku anpezo ao1990 aranes arevela arevmda arkaika
    asante auvern baku1926 balanka barla basiceng bauddha bciav bcizbl biscayan
    biske blasl bohairic bohoric boont bornholm cisaup colb1945 cornu creiss
    dajnko ekavsk emodeng fascia fayyumic fodom fonipa fonkirsh fonnapa fonupa
    fonxsamp gallo gascon gherd grclass grital grmistr hanoi hepburn heploc
    hognorsk hsistemo huett ijekavsk itihasa ivanchov jauer jyutping kkcor
    kleinsch kociewie kscor laukika leidentr lemosin lengadoc lipaw ltg1929
    ltg2007 luna1918 lycopol mdcegyp mdctrans mesokem metelko moderat monoton
    ndyuka nedis newfound nicard njiva nulik osojs oxendict pahawh2 pahawh3
    pahawh4 pamaka peano pehoeji petr1708 pinyin polyton provenc puter radikalt
    rigik rozaj rumgr sahidic saigon scotland scouse simple slepe solba sotav
    spanglis stadi surmiran sursilv sutsilv synnejyl taglish tailo tarask
    tongyong tunumiit uccor ucrcor ulster unifon vaidika valbadia valencia
    vallader vecdruka viennese vivaraup wadegile xsistemo'''.split())

# Las 26 etiquetas «grandfathered» (RFC 3066), válidas enteras aunque casi
# todas estén deprecadas (zh-min-nan → nan, sgn-BE-FR → sfb). Las 13 que
# empiezan por i- (i-klingon, i-lux…) no llevan subtag primario de idioma y el
# lector no sabe qué voz usar: de46e4 y bf051a las suspenden, aquí también
_GRANDFATHERED = set('''art-lojban cel-gaulish en-gb-oed i-ami i-bnn i-default
    i-enochian i-hak i-klingon i-lux i-mingo i-navajo i-pwn i-tao i-tay i-tsu
    no-bok no-nyn sgn-be-fr sgn-be-nl sgn-ch-de zh-guoyu zh-hakka zh-min
    zh-min-nan zh-xiang'''.split())
_GRANDFATHERED_NO_LANG = frozenset(t for t in _GRANDFATHERED if t.startswith('i-'))

# un subtag: 1-8 caracteres alfanuméricos ASCII (BCP-47 §2.1)
_LANG_PART_RX = re.compile(r'[a-z0-9]{1,8}')
_LANG_EXTLANG_RX = re.compile(r'[a-z]{3}')
_LANG_SCRIPT_RX = re.compile(r'[a-z]{4}')
_LANG_REGION_RX = re.compile(r'[a-z]{2}|[0-9]{3}')
_LANG_VARIANT_RX = re.compile(r'[a-z0-9]{5,8}|[0-9][a-z0-9]{3}')


def _lang_bad_subtag(value):
    """BCP-47 contra el registro IANA. `value` llega tal cual del atributo.
    Devuelve None si la etiqueta es válida, o vacía ("" no declara idioma y
    decide quien llama); si no, (subtag, es_idioma_base): True cuando el
    idioma base no se puede determinar (solo espacios, subtag principal sin
    registrar, «grandfathered» con i-), False para un subtag secundario sin
    registrar EN SU SITIO (idioma extendido, escritura, región, variante).

    No se acusa lo que no impide determinar el idioma (de46e4 solo pide eso):
    las subetiquetas repetidas (de-DE-1901-1901) o sobrantes detrás de las
    válidas (en-US-GB, de-1996-x1) y todo lo que va en extensiones o en uso
    privado (u-ca-gregory…, x-…). Tampoco se exige el campo Prefix de las
    variantes: RFC 5646 §2.2.9 no lo incluye en la validez. Lo reservado a uso
    privado registrado (idiomas qaa–qtz, escrituras Qaaa–Qzzz, regiones AA,
    QM–QZ, XA–XZ, ZZ) se marca como inválido: no identifica nada real."""
    raw = (value or '').strip()
    if not raw:
        # None = atributo ausente o vacío; (value, True) = solo espacios
        return (value, True) if value else None
    tag = raw.lower()
    if tag in _GRANDFATHERED:
        return (tag, True) if tag in _GRANDFATHERED_NO_LANG else None
    parts = tag.split('-')
    for index, part in enumerate(parts):
        if not _LANG_PART_RX.fullmatch(part):
            return (part, index == 0)
    if parts[0] == 'x':
        return None                      # uso privado entero
    first = parts[0]
    if not (first.isalpha() and first in _LANG_CODES):
        return (first, True)
    i = 1
    # idioma extendido: 3 letras justo detrás del idioma base, con su prefijo
    if i < len(parts) and _LANG_EXTLANG_RX.fullmatch(parts[i]):
        if _EXTLANG_PREFIX.get(parts[i]) != first:
            return (parts[i], False)
        i += 1
    if i < len(parts) and _LANG_SCRIPT_RX.fullmatch(parts[i]):
        if parts[i] not in _SCRIPTS:
            return (parts[i], False)
        i += 1
    if i < len(parts) and _LANG_REGION_RX.fullmatch(parts[i]):
        if parts[i] not in _REGIONS:
            return (parts[i], False)
        i += 1
    while i < len(parts) and _LANG_VARIANT_RX.fullmatch(parts[i]):
        if parts[i] not in _VARIANTS:
            return (parts[i], False)
        i += 1
    # lo que queda no cambia el idioma: extensiones, uso privado o subtags
    # sobrantes (en-US-GB) o repetidos (de-DE-1901-1901)
    return None

# Roles ARIA concretos (WAI-ARIA 1.2); doc- se admite como prefijo de DPUB.
# Fuera los ABSTRACTOS (command, composite, input, landmark, range, roletype,
# section, sectionhead, select, structure, widget, window): la especificación
# prohíbe usarlos y el navegador los ignora. sectionheader y sectionfooter sí
# están: son roles concretos del borrador 1.3, no el abstracto sectionhead.
_ROLES_ARIA = set('''alert alertdialog application article banner button caption cell
checkbox code columnheader combobox complementary contentinfo definition deletion dialog
directory document emphasis feed figure form generic grid gridcell group heading img image
insertion link list listbox listitem log main mark marquee math menu menubar menuitem
menuitemcheckbox menuitemradio meter navigation none note option paragraph presentation
progressbar radio radiogroup region row rowgroup rowheader scrollbar search searchbox
section sectionhead sectionheader sectionfooter select separator slider spinbutton status strong subscript superscript
switch tab table tablist tabpanel term textbox time timer toolbar tooltip tree treegrid
searchfield comment suggestion blockquote text
treeitem'''.split()) - {'input', 'section', 'sectionhead', 'select'}

# Texto de enlace sin propósito (2.4.4), es + en
_GENERIC_TEXT = {'more', 'read more', 'learn more', 'click here', 'here', 'this',
                   'this link', 'link', 'details', 'view', 'see more', 'continue',
                   'más', 'leer más', 'saber más', 'pincha aquí', 'aquí', 'ver más',
                   'seguir leyendo', 'detalle', 'detalles', 'enlace', 'continuar', 'ver'}

# 1.3.3: instructions that rely on position/shape alone (es + en, review-only)
_SENSORIAL = re.compile(
    r'(?:el|la|los|las)?\s*(?:bot[oó]n|enlace|icono)\s+(?:de|a|hacia)\s+(?:la\s+)?'
    r'(?:derecha|izquierda|arriba|abajo)|(?:pulsa|haz clic en)\s+(?:el|la)\s+'
    r'(?:redondo|verde|cuadrado)|(?:the\s+)?(?:button|link|icon)\s+(?:on|to)\s+(?:the\s+)?'
    r'(?:right|left|top|bottom)|(?:click|press)\s+(?:the\s+)?(?:round|green|square)', re.I)

# detección extendida de autocomplete (1.3.5)


# Campos que con frecuencia recogen datos personales (1.3.5)
_PERSONAL_DATA = re.compile(
    r'(^|[\W_])(full[_-]?name|first[_-]?name|last[_-]?name|name|nombre|email|correo|'
    r'phone|telefono|tel|address|direccion|postal|zip|city|ciudad|country|pais|'
    r'organi[sz]ation|company|empresa|street|user(name)?|usuario)([\W_]|$)', re.I)

# Tokens autofill válidos (HTML §7.5 — subconjunto práctico del estándar;
# one-time-code incluido: los campos OTP lo exigen y los lectores lo usan)
_AUTOFILL_TOKENS = {
    'name', 'honorific-prefix', 'given-name', 'additional-name', 'family-name',
    'nickname', 'username', 'new-password', 'current-password', 'one-time-code',
    'organization', 'street-address', 'address-line1', 'address-line2',
    'address-line3', 'address-level4', 'address-level3', 'address-level2',
    'address-level1', 'country', 'country-name', 'postal-code', 'cc-name',
    'cc-given-name', 'cc-family-name', 'cc-number', 'cc-exp', 'cc-exp-month',
    'cc-exp-year', 'cc-csc', 'cc-type', 'transaction-currency',
    'transaction-amount', 'language', 'bday', 'bday-day', 'bday-month',
    'bday-year', 'sex', 'url', 'photo',
    'tel', 'tel-country-code', 'tel-national', 'tel-area-code', 'tel-local',
    'email', 'impp',
    # esquemas de contacto (WHATWG §7.5: «work email», «mobile tel»…)
    'home', 'work', 'mobile', 'fax', 'pager',
    # nombres de campo que faltaban
    'cc-additional-name', 'tel-extension', 'webauthn',
}
# 1.3.5 contradicción de propósito: el type y el token de autocomplete que
# dicen cosas incompatibles (type=email con autocomplete="postal-code").
# Solo contradicciones DURAS por familia de dato del estándar; lo raro pero
# legal queda fuera (type=email + username es EL patrón de login por correo y
# es legítimo: username queda exento en todas las familias).
_AC_FAMILIA_TEL = {'tel', 'tel-country-code', 'tel-national', 'tel-area-code',
                   'tel-local', 'tel-extension'}
_AC_FAMILIA_ADDR = {'street-address', 'address-line1', 'address-line2',
                    'address-line3', 'address-level1', 'address-level2',
                    'address-level3', 'address-level4', 'country',
                    'country-name', 'postal-code'}
_AC_FAMILY_TEXT = {'name', 'given-name', 'additional-name', 'family-name',
                      'nickname', 'honorific-prefix', 'honorific-suffix',
                      'organization', 'cc-name', 'cc-given-name',
                      'cc-additional-name', 'cc-family-name'}
_AC_MISC = {'bday', 'bday-day', 'bday-month', 'bday-year', 'sex', 'language',
             'photo', 'impp', 'cc-number', 'cc-exp', 'cc-exp-month',
             'cc-exp-year', 'cc-csc', 'cc-type', 'transaction-currency',
             'transaction-amount'}
_AUTOCOMPLETE_CONTRA = {
    'email': _AC_FAMILIA_TEL | _AC_FAMILIA_ADDR | _AC_FAMILY_TEXT | _AC_MISC,
    'tel': {'email', 'url'} | _AC_FAMILIA_ADDR | _AC_FAMILY_TEXT | _AC_MISC,
    'url': {'email'} | _AC_FAMILIA_TEL | _AC_FAMILIA_ADDR | _AC_FAMILY_TEXT | _AC_MISC,
}

# sección-*: comodín del estándar (section-main, section-top…)
_SECTION = __import__('re').compile(r'^section-[a-z0-9-]+$')

# gramática de modificadores (WHATWG §7.5): el modificador exige un campo
# de su familia detrás — "work email" ✓, "work photo" ✗, "shipping" solo ✗
_MOD_CONTACT = {'home', 'work', 'mobile', 'fax', 'pager'}
_MOD_ADDRESS = {'shipping', 'billing'}
# el modificador de contacto solo vale pegado a estos campos (ABNF 73f2c2)
_FIELDS_AFTER_CONTACT = {'email', 'impp', 'tel', 'tel-country-code', 'tel-national',
                         'tel-area-code', 'tel-local', 'tel-extension'}
_FIELDS_AFTER_ADDRMOD = {'street-address', 'address-line1', 'address-line2', 'address-line3',
                         'address-level1', 'address-level2', 'address-level3', 'address-level4',
                         'country', 'country-name', 'postal-code'}
_AUTOFILL_FIELDS = _AUTOFILL_TOKENS - _MOD_CONTACT - _MOD_ADDRESS

# Cuántos elementos localiza y ejemplos lista cada hallazgo del pase estático:
# el total real va en count. Los scripts de medición los suben en memoria para
# comprobar nodo a nodo qué detecta el motor y qué solo localiza.
MAX_PATHS = 5
MAX_EXAMPLES = 5

# Validación de VALORES aria-* (estilo axe aria-valid-attr-value)
_ARIA_BOOL = {'aria-hidden', 'aria-expanded', 'aria-selected', 'aria-pressed',
              'aria-checked', 'aria-disabled', 'aria-required', 'aria-readonly',
              'aria-multiline', 'aria-multiselectable', 'aria-modal', 'aria-grabbed',
              'aria-atomic', 'aria-busy'}
_ARIA_INT = {'aria-level', 'aria-posinset', 'aria-setsize', 'aria-colcount',
             'aria-rowcount', 'aria-colindex', 'aria-rowindex', 'aria-colspan',
             'aria-rowspan'}
_ARIA_NUM = {'aria-valuenow', 'aria-valuemin', 'aria-valuemax'}
_ARIA_TOKENS = {
    'aria-sort': {'ascending', 'descending', 'none', 'other'},
    'aria-current': {'page', 'step', 'location', 'date', 'time', 'true', 'false', ''},
    'aria-autocomplete': {'inline', 'list', 'both', 'none', ''},
    'aria-live': {'off', 'polite', 'assertive'},
    'aria-orientation': {'horizontal', 'vertical', 'undefined'},
    'aria-haspopup': {'false', 'true', 'menu', 'listbox', 'tree', 'grid', 'dialog', ''},
    'aria-invalid': {'false', 'true', 'grammar', 'spelling', ''},
    # listas: se validan token a token
    'aria-relevant': {'additions', 'removals', 'text', 'all'},
    'aria-dropeffect': {'copy', 'move', 'link', 'execute', 'popup', 'none'},
}
_ARIA_TOKEN_LISTS = frozenset(('aria-relevant', 'aria-dropeffect'))
_INT_VALUE = re.compile(r'-?[0-9]+')
# los enteros empiezan en 1 (posición, nivel, índice y extensión de celda); el
# -1 de los tres totales significa «desconocido» (WAI-ARIA 1.2 §6.5)
_ARIA_INT_MIN = {'aria-level': 1, 'aria-posinset': 1, 'aria-colindex': 1, 'aria-rowindex': 1,
                 'aria-colspan': 1, 'aria-rowspan': 1, 'aria-setsize': -1,
                 'aria-colcount': -1, 'aria-rowcount': -1}
_ARIA_IDREFS = {'aria-labelledby', 'aria-describedby', 'aria-errormessage', 'aria-details'}
# referencias cuya validez depende de las demás y del estado del control
_ARIA_LINK_REFS = frozenset(('aria-controls', 'aria-activedescendant', 'aria-owns',
                             'aria-flowto'))
# atributos cuyo tipo tristate aún incluye 'undefined' en ARIA (casos 6a7281)
_ARIA_BOOL_UNDEFINED = {'aria-expanded', 'aria-selected', 'aria-grabbed'}

# ── Tablas de la especificación para las reglas ACT de roles y atributos ──────
# Estados y propiedades definidos en WAI-ARIA 1.2 (§6: 48 atributos). Los otros
# dos documentos que la regla 5f99a7 agrupa como «WAI-ARIA specifications»
# (Graphics ARIA 1.0 y DPUB ARIA 1.0) solo definen roles, ningún aria-*.
_ARIA_ATTRS = frozenset('''aria-activedescendant aria-atomic aria-autocomplete aria-busy
    aria-checked aria-colcount aria-colindex aria-colspan aria-controls aria-current
    aria-describedby aria-details aria-disabled aria-dropeffect aria-errormessage
    aria-expanded aria-flowto aria-grabbed aria-haspopup aria-hidden aria-invalid
    aria-keyshortcuts aria-label aria-labelledby aria-level aria-live aria-modal
    aria-multiline aria-multiselectable aria-orientation aria-owns aria-placeholder
    aria-posinset aria-pressed aria-readonly aria-relevant aria-required
    aria-roledescription aria-rowcount aria-rowindex aria-rowspan aria-selected
    aria-setsize aria-sort aria-valuemax aria-valuemin aria-valuenow aria-valuetext'''.split()) | frozenset((
    # …más los cinco que añade el borrador WAI-ARIA 1.3 (Working Draft, 4-jun-2026).
    # La regla fija 1.2, pero no son erratas: son atributos reales del W3C (sus
    # propias reglas ACT más recientes los usan) y acusarlos sería un falso positivo.
    'aria-braillelabel', 'aria-brailleroledescription', 'aria-colindextext',
    'aria-description', 'aria-rowindextext'))
# Estados y propiedades globales (WAI-ARIA 1.2 §6.5; la lista es la misma en
# 1.1 §6.4): sobre un elemento marcado como decorativo obligan al agente a
# exponerlo con su rol implícito (resolución de conflictos de roles
# presentacionales, ACT 46ca7f).
_ARIA_GLOBAL = frozenset('''aria-atomic aria-busy aria-controls aria-current aria-describedby aria-details
    aria-disabled aria-dropeffect aria-errormessage aria-flowto aria-grabbed aria-haspopup
    aria-hidden aria-invalid aria-keyshortcuts aria-label aria-labelledby aria-live
    aria-owns aria-relevant aria-roledescription'''.split())
# Estados y propiedades REQUERIDOS por rol: WAI-ARIA 1.2, tabla de
# características de cada rol (fila «Required States and Properties» más los
# heredados marcados «(required)»: menuitemradio hereda aria-checked y treeitem
# aria-selected). Queda fuera option → aria-selected porque tiene valor
# implícito (false): la regla 4e8ab6 lo exime.
_ROLE_REQUIRED = {
    'checkbox': ('aria-checked',), 'combobox': ('aria-controls', 'aria-expanded'),
    'heading': ('aria-level',), 'menuitemcheckbox': ('aria-checked',),
    'menuitemradio': ('aria-checked',), 'meter': ('aria-valuenow',),
    'radio': ('aria-checked',), 'scrollbar': ('aria-controls', 'aria-valuenow'),
    'separator': ('aria-valuenow',), 'slider': ('aria-valuenow',),
    'switch': ('aria-checked',), 'treeitem': ('aria-selected',),
}
# El atributo nativo que provee el estado ARIA cumple el requisito (WAI-ARIA 1.2
# §5.2.2; mapeos de HTML-AAM 3.6): checked → aria-checked en input checkbox y
# radio; value → aria-valuenow en los input de texto, fecha, número y rango y
# en meter/progress; list → aria-controls; selected → aria-selected en option;
# open → aria-expanded en details.
_HOST_PROVIDES = {
    'aria-checked': lambda tag, a: tag == 'input' and (a.get('type') or 'text').lower() in ('checkbox', 'radio'),
    'aria-valuenow': lambda tag, a: bool((a.get('value') or '').strip()) and (
        (tag == 'input' and (a.get('type') or 'text').lower() not in (
            'button', 'checkbox', 'hidden', 'image', 'radio', 'reset', 'submit'))
        or tag in ('meter', 'progress')),
    'aria-selected': lambda tag, a: tag == 'option',
    'aria-controls': lambda tag, a: tag == 'input' and bool((a.get('list') or '').strip()),
    'aria-expanded': lambda tag, a: tag == 'details',
}


def _no_host_attr(tag, attrs):
    """Estado ARIA sin atributo nativo que lo provea."""
    return False


# Roles cuyos hijos se presentan como decorativos: WAI-ARIA 1.2 «Children
# Presentational: True», la misma lista del fondo de la regla ACT 307n5z.
_PRESENTATIONAL_CHILDREN = frozenset('''button checkbox img menuitemcheckbox menuitemradio meter
    option progressbar radio scrollbar separator slider switch tab'''.split())
# Roles del módulo Graphics ARIA 1.0: válidos según el glosario ACT.
_GRAPHICS_ROLES = frozenset(('graphics-document', 'graphics-object', 'graphics-symbol'))
# Rol implícito de los elementos que importan a las reglas de roles ACT (HTML-AAM
# 3.5): los que tienen estados requeridos o hijos presentacionales.
_IMPLICIT_ROLE = {'button': 'button', 'hr': 'separator', 'meter': 'meter', 'img': 'img',
                  'option': 'option', 'progress': 'progressbar', 'h1': 'heading',
                  'h2': 'heading', 'h3': 'heading', 'h4': 'heading', 'h5': 'heading',
                  'h6': 'heading'}
_INPUT_ROLE = {'button': 'button', 'submit': 'button', 'reset': 'button', 'image': 'button',
               'checkbox': 'checkbox', 'radio': 'radio', 'range': 'slider',
               'number': 'spinbutton'}
_INPUT_TEXTUAL = frozenset(('text', 'search', 'tel', 'url', 'email'))
_HTML_TABINDEX_RX = re.compile(r'[\t\n\f\r ]*([+-]?[0-9]+)')


def _role_known(role):
    return role in _ROLES_ARIA or role.startswith('doc-') or role in _GRAPHICS_ROLES


def _explicit_role(attrs):
    """Rol semántico explícito: el primer token VÁLIDO del atributo role (glosario
    ACT); None si no hay atributo o ningún token es válido."""
    for token in (attrs.get('role') or '').strip().lower().split():
        if _role_known(token):
            return token
    return None


def _implicit_role(tag, attrs):
    """Rol implícito (HTML-AAM 3.5) de los elementos de la tabla de arriba; None si
    el elemento no tiene ninguno de esos roles."""
    if tag == 'input':
        kind = (attrs.get('type') or 'text').strip().lower()
        if kind in _INPUT_TEXTUAL and attrs.get('list'):
            return 'combobox'        # con origen de sugerencias es un combobox
        return _INPUT_ROLE.get(kind)
    if tag == 'select':
        return _implicit_context(tag, attrs) or 'combobox'
    return _IMPLICIT_ROLE.get(tag)


# ── ACT 5c01ea: estado o propiedad ARIA permitido en el rol del elemento ──────
# Regla PROPUESTA. Solo se miran los atributos de esta tabla: el resto de estados
# y propiedades no globales queda sin comprobar (no se acusa). Los globales
# (_ARIA_GLOBAL) los admite cualquier rol. aria-sort: WAI-ARIA 1.2 lo limita a
# columnheader y rowheader. aria-orientation: los roles que lo listan 1.2
# (scrollbar, select, separator, slider, tablist, tree) más los que añade 1.3 y
# la tabla del motor de referencia (combobox, listbox, menu, menubar, radiogroup,
# toolbar, treegrid) — se cita la UNIÓN para no acusar un uso que alguna de las
# dos versiones permite. El valor del atributo no se mira: la regla no lo valora.
_ARIA_ATTR_ROLES = {
    'aria-sort': frozenset(('columnheader', 'rowheader')),
    'aria-orientation': frozenset(('combobox', 'listbox', 'menu', 'menubar', 'radiogroup',
                                   'scrollbar', 'select', 'separator', 'slider', 'tablist',
                                   'toolbar', 'tree', 'treegrid')),
}
# Elementos SIN rol implícito (HTML-AAM 3.5): solo admiten estados y propiedades
# globales. Quedan fuera, y nunca se acusan, los que dependen del contexto
# (section, aside, header, footer, form, td, th, menu), los SVG, los custom
# elements y cualquier etiqueta que no esté en una de las dos tablas.
_HTML_NO_ROLE = frozenset('''div span p audio video canvas embed iframe object label figcaption
    blockquote pre dl address small b i em strong u s mark abbr cite q code kbd samp var sub
    sup br wbr time data hgroup center font big tt ins del bdi bdo nobr caption'''.split())
# Rol implícito FIJO, fuera de _IMPLICIT_ROLE (la tabla de las reglas de roles)
_IMPLICIT_ROLE_FIXED = {'article': 'article', 'nav': 'navigation', 'main': 'main',
                        'ul': 'list', 'ol': 'list', 'li': 'listitem', 'table': 'table',
                        'dialog': 'dialog', 'fieldset': 'group', 'details': 'group',
                        'textarea': 'textbox', 'optgroup': 'group', 'output': 'status',
                        'search': 'search', 'figure': 'figure'}

# ── 4.1.2: elementos a los que su rol PROHÍBE dar nombre ─────────────────────
# WAI-ARIA 1.2, «Name from author: prohibited»: el agente de usuario descarta el
# aria-label o aria-labelledby, y el nombre que quiso dar quien desarrolló no
# llega a ningún lector de pantalla.
_NAME_PROHIBITED_ROLES = frozenset('''caption code deletion emphasis generic insertion mark
    paragraph strong subscript superscript suggestion'''.split())
# Etiquetas sin rol implícito, o con uno que prohíbe nombre (HTML-AAM 3.5:
# caption; dd es definition; del y s, deletion; em, emphasis; ins y u, insertion;
# code, mark, strong, sub, sup). a y area solo sin href: con él son un enlace.
# No están, y nunca se acusan, las que tienen un rol que admite nombre ni los
# custom elements (pueden definir el suyo con ElementInternals).
_NAME_PROHIBITED_TAGS = frozenset('''a area abbr b bdi bdo caption cite code data dd del div em
    figcaption i ins kbd label legend mark p pre q rt s samp small span strong sub sup
    time u var'''.split())


# Roles con nombre accesible OBLIGATORIO (WAI-ARIA 1.2, «Accessible Name
# Required») que no son campos ni controles de la pila: entran en la pila de
# controles para exigirles nombre. En los dos primeros el nombre solo puede
# venir del autor: el contenido de un progressbar o de un meter no lo nombra.
_NAME_REQUIRED_CONTROLS = frozenset(('progressbar', 'meter', 'tab', 'tooltip', 'slider',
                                     'menuitemcheckbox', 'menuitemradio', 'option'))
_AUTHOR_ONLY_NAME = frozenset(('progressbar', 'meter'))


def _name_prohibited(tag, attrs, stack):
    """True si el rol del elemento prohíbe nombrarlo con aria-label o
    aria-labelledby (4.1.2). Con rol explícito manda su primer token válido:
    role="foo dialog" es un diálogo y role="foo bar" no tiene rol. Sin rol, un
    ancestro con rol de control (botón, enlace…) absorbe el nombre del hijo y
    no se acusa; cualquier otro ancestro con rol, o ninguno, deja el elemento
    como generic."""
    explicit = _explicit_role(attrs)
    if explicit:
        return explicit in _NAME_PROHIBITED_ROLES
    if tag not in _NAME_PROHIBITED_TAGS or '-' in tag:
        return False
    if tag in ('a', 'area') and attrs.get('href') is not None:
        return False
    for _atag, _a, _, _ in reversed(stack):
        if (_a.get('role') or '').strip():
            _first = _explicit_role(_a)
            if _first in (None, 'none', 'presentation'):
                continue
            return _first not in _PRESENTATIONAL_CHILDREN
        if _atag in ('button', 'summary') or (_atag == 'a' and _a.get('href')) \
                or (_atag == 'input' and (_a.get('type') or '').strip().lower() in (
                    'button', 'submit', 'reset', 'image')):
            return False
    return True


def _naming_example(tag, attrs):
    """div[role=paragraph][aria-label], p[aria-labelledby]: el elemento y los
    dos atributos que lo nombran."""
    _role = _explicit_role(attrs)
    _names = ''.join('[%s]' % _k for _k in ('aria-label', 'aria-labelledby')
                     if (attrs.get(_k) or '').strip())
    return '%s[role=%s]%s' % (tag, _role, _names) if _role else tag + _names


def _attr_not_permitted(tag, attrs):
    """Atributo de _ARIA_ATTR_ROLES que el rol semántico del elemento no admite
    (ACT 5c01ea): (atributo, rol explícito o None). None si lo admite o si el rol no
    se sabe con certeza: rol explícito none/presentation (resolución de conflictos
    de roles) o de otro módulo, un role sin ningún token válido, o un rol implícito
    que depende del contexto."""
    hits = [attr for attr in _ARIA_ATTR_ROLES if attr in attrs]
    if not hits:
        return None
    explicit = _explicit_role(attrs)
    if explicit is not None:
        if explicit not in _ROLES_ARIA or explicit in ('none', 'presentation'):
            return None
        role = explicit
    elif (attrs.get('role') or '').strip():
        return None        # role="foo": ningún token válido, no se sabe qué aplica el agente
    elif tag == 'img' and 'alt' in attrs and not (attrs.get('alt') or '').strip():
        return None        # decorativo: fuera del árbol de accesibilidad
    elif tag in ('a', 'area'):
        role = 'link' if (attrs.get('href') or '').strip() else None
    elif tag in _IMPLICIT_ROLE_FIXED:
        role = _IMPLICIT_ROLE_FIXED[tag]
    elif tag in _HTML_NO_ROLE:
        role = None
    elif tag in _IMPLICIT_ROLE or tag in ('input', 'select'):
        role = _implicit_role(tag, attrs)
        if role is None:
            return None    # input de un tipo sin rol en la tabla: no se sabe
    else:
        return None
    for attr in hits:
        if role not in _ARIA_ATTR_ROLES[attr]:
            return attr, explicit
    return None


def _tabindex_value(attrs):
    """Valor de tabindex según las reglas de parseo de enteros del HTML; None si
    falta el atributo o no parsea."""
    match = _HTML_TABINDEX_RX.match(attrs.get('tabindex') or '')
    return int(match.group(1)) if match else None


def _is_native_focusable(tag, attrs):
    """Control nativo que recibe foco (no deshabilitado, sin type=hidden)."""
    kind = (attrs.get('type') or 'text').lower()
    return (tag in ('button', 'select', 'textarea', 'summary', 'iframe')
            or (tag in ('a', 'area') and bool((attrs.get('href') or '').strip()))
            or (tag == 'input' and kind != 'hidden')
            or (tag in ('video', 'audio') and 'controls' in attrs))


def _is_focusable(tag, attrs):
    """¿Puede recibir el foco (glosario ACT)? Está en la navegación secuencial o
    tiene un tabindex de valor no nulo —el negativo también cuenta: se le puede
    dar foco por script o con el puntero—."""
    return 'disabled' not in attrs and (
        _tabindex_value(attrs) is not None or _is_native_focusable(tag, attrs))


def _in_tab_order(tag, attrs):
    """¿Está en la navegación secuencial por tab? Control nativo no deshabilitado
    o tabindex ≥ 0. El tabindex negativo NO cuenta: es el foco programático de
    los componentes (role="presentation" tabindex="-1" de React Aria) y no
    cambia nada para quien usa el lector."""
    return 'disabled' not in attrs and (
        _is_native_focusable(tag, attrs)
        or (_tabindex_value(attrs) is not None and _tabindex_value(attrs) >= 0))


# ── 1.3.4: bloqueo de orientación por CSS (ACT b33eff) ───────────────────────
# La página no debe quedar girada 90° en una orientación respecto a la otra:
# html o body con la propiedad `rotate`, o `transform` con una función de giro
# (rotate, rotateZ, rotate3d, matrix, matrix3d), DENTRO de un @media que prueba
# la característica orientation. La rotación relativa es la diferencia entre lo
# que gira en portrait y en landscape (lo incondicional y el estilo en línea
# cuentan en las dos). Lo que solo se decide renderizando NO se acusa: hojas
# externas, tamaños, var()/calc(), y cualquier elemento que no sea html o body
# (un icono que gira al cambiar la orientación no es un bloqueo).
_ORIENTATION_MEDIA_RX = re.compile(r'\(\s*orientation\s*:\s*[\'"]?(portrait|landscape)\b', re.I)
_CSS_STRING_RX = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', re.S)
_CSS_COMPOUND_RX = re.compile(r'\*|[a-zA-Z][\w-]*|[.#][\w-]+|:root\b')
_CSS_ANGLE_RX = re.compile(r'([+-]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?)(deg|grad|rad|turn)?', re.I)
_CSS_ANGLE_UNITS = {'deg': 1.0, 'grad': 0.9, 'rad': 180.0 / math.pi, 'turn': 360.0}
_CSS_FUNC_RX = re.compile(r'([-\w]+)\s*\(\s*([^()]*)\s*\)', re.S)
_CSS_UNKNOWN_FN = ('var(', 'calc(', 'env(', 'attr(', 'min(', 'max(', 'clamp(')
_ORIENTATION_TOLERANCE_DEG = 0.5     # 1.5708rad son 89,9998°
_ORIENTATION_TRACKED = ('transform', 'rotate', 'display', 'visibility')


def _css_angle_deg(text):
    """Ángulo CSS → grados; None si no se puede saber sin renderizar."""
    match = _CSS_ANGLE_RX.fullmatch((text or '').strip().lower())
    if not match:
        return None
    number, unit = float(match.group(1)), match.group(2)
    if not math.isfinite(number):       # 1e999: desborda; no es un ángulo utilizable
        return None
    if unit:
        return number * _CSS_ANGLE_UNITS[unit]
    return 0.0 if number == 0 else number     # sin unidad solo vale 0; se toma como grados


def _css_matrix_deg(a, b, c, d):
    """Giro alrededor de Z de una matriz 2D de CSS matrix(a, b, c, d, …): None si
    no es rotación × escala uniforme (reflexión, giro fuera del plano, matriz
    degenerada)."""
    if not all(math.isfinite(v) for v in (a, b, c, d)):
        return None
    first, second = math.hypot(a, b), math.hypot(c, d)
    if not first or not second or abs(first - second) > 1e-6 * max(first, second) \
            or abs(a * c + b * d) > 1e-6 * first * second or a * d - b * c <= 0:
        return None
    return math.degrees(math.atan2(b, a))


def _css_axis_deg(x, y, z, angle_deg):
    """Giro rotate3d(x, y, z, ángulo) proyectado al plano de la pantalla."""
    norm = math.sqrt(x * x + y * y + z * z)
    if not norm:
        return 0.0
    ux, uy, uz = x / norm, y / norm, z / norm
    rad = math.radians(angle_deg)
    # coseno y seno (sen x = cos(x − π/2): el identificador `sin` es español y
    # test_naming lo rechaza)
    cosine, sine, rest = math.cos(rad), math.cos(rad - math.pi / 2), 1.0 - math.cos(rad)
    return _css_matrix_deg(rest * ux * ux + cosine, rest * ux * uy + sine * uz,
                           rest * ux * uy - sine * uz, rest * uy * uy + cosine)


def _css_transform_deg(value):
    """Giro alrededor de Z de un valor de `transform` (suma de sus funciones de
    giro); None si no se puede saber."""
    value = (value or '').strip().lower()
    if value in ('none', 'initial', ''):
        return 0.0
    if any(token in value for token in _CSS_UNKNOWN_FN):
        return None
    total, rest = 0.0, value
    for match in _CSS_FUNC_RX.finditer(value):
        name = match.group(1)
        args = [x for x in re.split(r'[,\s]+', match.group(2).strip()) if x]
        rest = rest.replace(match.group(0), '', 1)
        if name in ('rotate', 'rotatez', 'rotatex', 'rotatey'):
            turn = _css_angle_deg(args[0]) if len(args) == 1 else None
            if turn is not None and name != 'rotate' and name != 'rotatez' \
                    and abs(turn) % 360.0 > _ORIENTATION_TOLERANCE_DEG:
                turn = None          # gira fuera del plano de la pantalla
        elif name == 'rotate3d':
            turn = None
            if len(args) == 4 and _css_angle_deg(args[3]) is not None:
                try:
                    turn = _css_axis_deg(float(args[0]), float(args[1]), float(args[2]),
                                         _css_angle_deg(args[3]))
                except ValueError:
                    turn = None
        elif name in ('matrix', 'matrix3d'):
            size = 6 if name == 'matrix' else 16
            turn = None
            if len(args) == size:
                try:
                    numbers = [float(v) for v in args]
                    turn = _css_matrix_deg(*numbers[:4]) if size == 6 else \
                        _css_matrix_deg(numbers[0], numbers[1], numbers[4], numbers[5])
                except ValueError:
                    turn = None
        elif name.startswith(('translate', 'scale', 'skew', 'perspective')):
            turn = 0.0              # no gira en el plano
        else:
            return None             # función desconocida: no se sabe lo que hace
        if turn is None:
            return None
        total += turn
    return total if not rest.strip() else None


def _css_rotate_prop_deg(value):
    """Giro alrededor de Z de la propiedad `rotate` (none | <ángulo> | eje y
    <ángulo>); None si no se puede saber."""
    tokens = (value or '').lower().replace(',', ' ').split()
    if not tokens or tokens[0] in ('none', 'initial'):
        return 0.0
    if len(tokens) == 1:
        return _css_angle_deg(tokens[0])
    angle = _css_angle_deg(tokens[-1])
    if angle is None:
        return None
    if len(tokens) == 2 and tokens[0] in ('x', 'y', 'z'):
        axis = {'x': (1.0, 0.0, 0.0), 'y': (0.0, 1.0, 0.0), 'z': (0.0, 0.0, 1.0)}[tokens[0]]
    elif len(tokens) == 4:
        try:
            axis = tuple(float(v) for v in tokens[:3])
        except ValueError:
            return None
    else:
        return None
    return _css_axis_deg(axis[0], axis[1], axis[2], angle)


def _css_compound(text):
    """Selector compuesto → (etiqueta, clases, ids, pseudos); None si usa sintaxis
    que el motor estático no sabe atribuir (pseudo-clases salvo :root,
    atributos, pseudo-elementos…)."""
    text = (text or '').strip()
    tag, classes, ids, pseudos, pos = '', set(), set(), set(), 0
    for match in _CSS_COMPOUND_RX.finditer(text):
        if match.start() != pos:
            return None
        token = match.group(0)
        if token.startswith('.'):
            classes.add(token[1:].lower())
        elif token.startswith('#'):
            ids.add(token[1:].lower())
        elif token == ':root':
            pseudos.add('root')
        elif token != '*':
            tag = token.lower()
        pos = match.end()
    return (tag, frozenset(classes), frozenset(ids), frozenset(pseudos)) \
        if pos == len(text) and pos else None


def _css_selector(text):
    """Selector → (especificidad, [(combinador, compuesto)]) con combinadores
    descendiente (' ') e hijo ('>'); None si no se puede evaluar estáticamente."""
    text = (text or '').strip()
    out, combinator, pos = [], '', 0
    while pos < len(text):
        char = text[pos]
        if char in ' \t\n\r\f':
            combinator = combinator or ' '
        elif char == '>':
            if not out:
                return None
            combinator = '>'
        elif char in '+~,[]()':
            return None
        else:
            match = re.match(r'[^ \t\n\r\f>+~]+', text[pos:])
            compound = _css_compound(match.group(0))
            if compound is None or (out and not combinator):
                return None
            out.append((combinator if out else '', compound))
            combinator = ''
            pos += len(match.group(0))
            continue
        pos += 1
    if combinator == '>' or not out:
        return None
    return (sum(len(c[2]) for _, c in out), sum(len(c[1]) + len(c[3]) for _, c in out),
            sum(1 for _, c in out if c[0])), out


def _css_matches(chain, selector):
    """¿El selector casa con el ÚLTIMO elemento de la cadena (raíz → elemento)?
    `:root` solo casa con html."""
    def hit(compound, element):
        tag, classes, ids, pseudos = compound
        if pseudos and element[0] != 'html':
            return False
        return (not tag or tag == element[0]) and classes <= element[1] and ids <= element[2]

    def walk(index, depth):
        combinator, compound = selector[1][index]
        if not hit(compound, chain[depth]):
            return False
        if not index:
            return True
        if combinator == '>':
            return depth > 0 and walk(index - 1, depth - 1)
        return any(walk(index - 1, k) for k in range(depth - 1, -1, -1))

    return len(selector[1]) <= len(chain) and walk(len(selector[1]) - 1, len(chain) - 1)


def _css_rules(css):
    """(selector, declaración, orientación, posición) de una hoja: la orientación
    es None (incondicional) o 'portrait'/'landscape' cuando la declaración vive
    dentro de un @media que prueba la característica orientation; la posición es
    el desplazamiento en la hoja (el orden de fuente decide los empates de la
    cascada). Acepta reglas anidadas y bloques @media/@supports a cualquier
    profundidad —sin recursión: una hoja hostil con miles de llaves no rompe
    nada—; los @keyframes y las sentencias sin bloque se saltan."""
    css = _CSS_STRING_RX.sub('""', _CSS_COMMENT_RX.sub(' ', css or ''))
    css = css.replace('<!--', ' ').replace('-->', ' ')     # hojas dentro de comentarios HTML
    out = []

    def nest(parent, prelude):
        """Selector de una regla anidada respecto a la de su padre ('&')."""
        if not parent:
            return prelude
        if ',' in parent:
            return None
        return prelude.replace('&', parent) if '&' in prelude else parent + ' ' + prelude

    pending = [(css, 0, None, '')]        # (texto, desplazamiento en la hoja, orientación, ámbito)
    while pending:
        text, base, orientation, scope = pending.pop()
        pos, size = 0, len(text)
        while pos < size:
            brace = text.find('{', pos)
            semi = text.find(';', pos)
            if brace < 0 or 0 <= semi < brace:
                # declaración suelta: solo cuenta dentro de una regla (ámbito)
                end = semi + 1 if semi >= 0 else size
                if scope and ':' in text[pos:end]:
                    out.append((scope, text[pos:end], orientation, base + pos))
                pos = end
                continue
            prelude = text[pos:brace].strip()
            end, level = brace + 1, 1
            while end < size and level:
                level += (text[end] == '{') - (text[end] == '}')
                end += 1
            if level:
                # hoja truncada: el bloque llega al final sin cerrarse
                end = size + 1
            body, pos = text[brace + 1:end - 1], min(end, size)
            inner = base + brace + 1
            if not prelude:
                continue        # bloque sin selector: CSS lo descarta ({{ … }})
            elif prelude.startswith('@'):
                prelude = prelude.lower()
                if 'keyframes' in prelude:
                    continue
                found = _ORIENTATION_MEDIA_RX.search(prelude) \
                    if prelude.startswith('@media') else None
                pending.append((body, inner, found.group(1).lower() if found else orientation, scope))
            else:
                scoped = nest(scope, prelude)
                if scoped is not None:
                    pending.append((body, inner, orientation, scoped))
    return out


def _orientation_css_locks(css, root_attrs):
    """Bloqueos de orientación por CSS (ACT b33eff) en html y body →
    [(etiqueta, ejemplo)]. `root_attrs`: html y body → sus atributos."""
    if any('hidden' in a for a in root_attrs.values()):
        return []            # html o body con hidden: no hay nada visible que girar
    roots = {tag: (frozenset((a.get('class') or '').lower().split()),
                   frozenset(x for x in [(a.get('id') or '').strip().lower()] if x))
             for tag, a in root_attrs.items()}
    inline = {tag: a.get('style') or '' for tag, a in root_attrs.items()}
    order = ('html', 'body')
    chains = {tag: [(t, *roots[t]) for t in order[:order.index(tag) + 1] if t in roots]
              for tag in roots}
    candidates = {tag: [] for tag in roots}
    for tag, style in inline.items():
        if tag in candidates:
            # el estilo en línea gana a cualquier selector del autor
            candidates[tag].extend(
                (bool(important), (1 << 20, 0, 0), -1, None, prop, value)
                for prop, (value, important) in _css_declarations(style).items()
                if prop in _ORIENTATION_TRACKED)
    parsed_cache = {}
    for selector, chunk, orientation, position in _css_rules(css):
        low = chunk.lower()
        if not any(prop in low for prop in _ORIENTATION_TRACKED):
            continue
        declarations = [(prop, value, important) for prop, (value, important)
                        in _css_declarations(chunk).items() if prop in _ORIENTATION_TRACKED]
        for part in selector.split(','):
            if part not in parsed_cache:
                parsed_cache[part] = _css_selector(part)
            parsed = parsed_cache[part]
            if parsed is None:
                continue
            for tag, chain in chains.items():
                if _css_matches(chain, parsed):
                    candidates[tag].extend(
                        (bool(important), parsed[0], position, orientation, prop, value)
                        for prop, value, important in declarations)

    def winning(tag, prop, orientation):
        """Declaración que manda en esa orientación: !important, luego
        especificidad, luego posición en la fuente."""
        best = None
        for item in candidates[tag]:
            if item[4] == prop and item[3] in (None, orientation) \
                    and (best is None or item[:3] > best[:3]):
                best = item
        return best

    locks = []
    for tag in roots:
        if not any(item[3] and item[4] in ('transform', 'rotate')
                   for item in candidates[tag]):
            continue        # ningún giro condicionado a la orientación: no aplica
        angles, shown, visible = {}, [], True
        for orientation in ('portrait', 'landscape'):
            display, visibility = winning(tag, 'display', orientation), winning(tag, 'visibility', orientation)
            if (display and display[5].strip().lower() == 'none') \
                    or (visibility and visibility[5].strip().lower() in ('hidden', 'collapse')):
                visible = False
            total = 0.0
            for prop in ('rotate', 'transform'):
                item = winning(tag, prop, orientation)
                if item is None:
                    continue
                turn = _css_rotate_prop_deg(item[5]) if prop == 'rotate' \
                    else _css_transform_deg(item[5])
                if turn is None:
                    total = None
                    break
                total += turn
                if item[3] == orientation:
                    shown.append('%s {%s: %s} @media (orientation: %s)'
                                 % (tag, prop, item[5].strip()[:60], orientation))
            angles[orientation] = total
        if not visible or angles['portrait'] is None or angles['landscape'] is None:
            continue        # oculto o giro indescifrable: no se acusa
        delta = abs(angles['portrait'] - angles['landscape']) % 360.0
        if min(abs(delta - 90.0), abs(delta - 270.0)) <= _ORIENTATION_TOLERANCE_DEG:
            locks.append((tag, shown[0] if shown else tag))
    return locks


CRIT = {
    'es': {
        '1.1.1': '1.1.1 Contenido no textual',
        '1.2.1': '1.2.1 Solo audio y solo vídeo (pregrabado)',
        '1.2.2': '1.2.2 Subtítulos (pregrabado)',
        '1.3.1': '1.3.1 Información y relaciones',
        '1.4.4': '1.4.4 Cambio de tamaño del texto',
        '2.1.1': '2.1.1 Teclado',
        '2.2.1': '2.2.1 Tiempo ajustable',
        '2.4.1': '2.4.1 Evitación de bloques',
        '2.4.2': '2.4.2 Página con título',
        '2.4.3': '2.4.3 Orden del foco',
        '3.1.1': '3.1.1 Idioma de la página',
        '3.2.5': '3.2.5 Cambio a petición',
        '3.3.2': '3.3.2 Etiquetas o instrucciones',
        '1.3.5': '1.3.5 Identificar el propósito de la entrada',
        '2.5.2': '2.5.2 Cancelación del puntero',
        '2.5.3': '2.5.3 Etiqueta en el nombre',
        '3.1.2': '3.1.2 Idioma de las partes',
        '3.3.8': '3.3.8 Autenticación accesible',
        '3.3.1': '3.3.1 Identificación de errores',
        '3.3.4': '3.3.4 Prevención de errores (legal, financiero)',
        '2.4.6': '2.4.6 Encabezados y etiquetas (calidad)',
        '2.1.4': '2.1.4 Atajos de carácter único',
        '2.5.7': '2.5.7 Movimientos de arrastre',
        '3.2.1': '3.2.1 Al recibir foco',
        '3.2.2': '3.2.2 Al recibir entrada',
        '4.1.3': '4.1.3 Mensajes de estado',
        '3.2.6': '3.2.6 Ayuda coherente',
        '1.4.5': '1.4.5 Imágenes de texto',
        '1.4.11': '1.4.11 Contraste no textual',
        '1.4.12': '1.4.12 Espaciado de texto',
        '1.4.13': '1.4.13 Contenido al pasar el foco o el puntero',
        '3.3.3': '3.3.3 Sugerencia ante errores',
        '1.4.2': '1.4.2 Control del audio',
        '1.4.3': '1.4.3 Contraste (mínimo)',
        '2.4.4': '2.4.4 Propósito de los enlaces (en contexto)',
        '4.1.2': '4.1.2 Nombre, función, valor',

        # criterios evaluados por el modo renderizado (a11ydom) — explícitos
        # aquí para que el catálogo sea completo sin depender de import colateral
        '2.4.7': '2.4.7 Foco visible',
        '2.2.2': '2.2.2 Poner en pausa, detener, ocultar',
        '2.5.1': '2.5.1 Gestos de puntero',
        '2.5.4': '2.5.4 Activación por movimiento',
        '1.4.1': '1.4.1 Uso del color',
        '1.3.2': '1.3.2 Secuencia significativa',
        '1.3.3': '1.3.3 Características sensoriales',
        '1.3.4': '1.3.4 Orientación',
        '1.2.3': '1.2.3 Audiodescripción o alternativa media',
        '1.2.5': '1.2.5 Audiodescripción (pregrabado)',
        '3.2.3': '3.2.3 Navegación coherente',
        '3.2.4': '3.2.4 Identificación coherente',
        '2.4.5': '2.4.5 Múltiples vías',
        '2.5.8': '2.5.8 Tamaño del objetivo (mínimo)',
        '1.4.10': '1.4.10 Reflujo',
        '2.1.2': '2.1.2 Sin trampa de teclado',
        '2.4.11': '2.4.11 Foco no ocultado (mínimo)',
        '2.3.3': '2.3.3 Animación de interacciones',
    },
    'en': {
        '1.1.1': '1.1.1 Non-text Content',
        '1.2.1': '1.2.1 Audio-only and Video-only (Prerecorded)',
        '1.2.2': '1.2.2 Captions (Prerecorded)',
        '1.3.1': '1.3.1 Info and Relationships',
        '1.4.4': '1.4.4 Resize Text',
        '2.1.1': '2.1.1 Keyboard',
        '2.2.1': '2.2.1 Timing Adjustable',
        '2.4.1': '2.4.1 Bypass Blocks',
        '2.4.2': '2.4.2 Page Titled',
        '2.4.3': '2.4.3 Focus Order',
        '3.1.1': '3.1.1 Language of Page',
        '3.2.5': '3.2.5 Change on Request',
        '3.3.2': '3.3.2 Labels or Instructions',
        '1.3.5': '1.3.5 Identify Input Purpose',
        '2.5.2': '2.5.2 Pointer Cancellation',
        '2.5.3': '2.5.3 Label in Name',
        '3.1.2': '3.1.2 Language of Parts',
        '3.3.8': '3.3.8 Accessible Authentication',
        '3.3.1': '3.3.1 Error Identification',
        '3.3.4': '3.3.4 Error Prevention (Legal, Financial)',
        '2.4.6': '2.4.6 Headings and Labels (quality)',
        '2.1.4': '2.1.4 Character Key Shortcuts',
        '2.5.7': '2.5.7 Dragging Movements',
        '3.2.1': '3.2.1 On Focus',
        '3.2.2': '3.2.2 On Input',
        '4.1.3': '4.1.3 Status Messages',
        '3.2.6': '3.2.6 Consistent Help',
        '1.4.5': '1.4.5 Images of Text',
        '1.4.11': '1.4.11 Non-text Contrast',
        '1.4.12': '1.4.12 Text Spacing',
        '1.4.13': '1.4.13 Content on Hover or Focus',
        '3.3.3': '3.3.3 Error Suggestion',
        '1.4.2': '1.4.2 Audio Control',
        '1.4.3': '1.4.3 Contrast (Minimum)',
        '2.4.4': '2.4.4 Link Purpose (In Context)',
        '4.1.2': '4.1.2 Name, Role, Value',

        '2.4.7': '2.4.7 Focus Visible',
        '2.2.2': '2.2.2 Pause, Stop, Hide',
        '2.5.1': '2.5.1 Pointer Gestures',
        '2.5.4': '2.5.4 Motion Actuation',
        '1.4.1': '1.4.1 Use of Color',
        '1.3.2': '1.3.2 Meaningful Sequence',
        '1.3.3': '1.3.3 Sensory Characteristics',
        '1.3.4': '1.3.4 Orientation',
        '1.2.3': '1.2.3 Audio Description or Media Alternative',
        '1.2.5': '1.2.5 Audio Description (Prerecorded)',
        '3.2.3': '3.2.3 Consistent Navigation',
        '3.2.4': '3.2.4 Consistent Identification',
        '2.4.5': '2.4.5 Multiple Ways',
        '2.5.8': '2.5.8 Target Size (Minimum)',
        '1.4.10': '1.4.10 Reflow',
        '2.1.2': '2.1.2 No Keyboard Trap',
        '2.4.11': '2.4.11 Focus Not Obscured (Minimum)',
        '2.3.3': '2.3.3 Animation from Interactions',
    },
}

T = a11yi18n.pair('audit')  # locales/<lang>.json — community-editable

# Aviso de ventana nueva: texto que lo indica o icono con nombre
_BLANK_HINT = re.compile(r'nueva|nuevo|ventana|pesta|tab\b|window|external|externo|exterior', re.I)

# Widgets de accesibilidad de terceros ("overlays"): detección por dominio del
# script cargado. NO es un fallo WCAG (ningún criterio dice "no uses overlays";
# la posición pública es comunitaria: overlayfactsheet.com) — se reporta como
# dato del informe para la diligencia de compra. Detección ≠ juicio: la página
# puede seguir teniendo fallos reales, y esto no toca score ni findings.
_OVERLAY_WIDGETS = (
    ('accessiBe', ('accessibe.com', 'acsbapp.com')),
    ('UserWay', ('userway.org',)),
    ('AudioEye', ('audioeye.com',)),
    ('EqualWeb', ('equalweb.com',)),
    ("FACIL'ITI", ('facil-iti.com', 'facil-iti.org')),
    # los históricos del sector público (la investigación 17-nov: Birmingham
    # 2010 recomendaba Browsealoud; el linaje overlay va de Browsealoud a las
    # barras modernas) y el resto del overlayfactsheet común
    ('Texthelp (Browsealoud/ReachDeck)', ('texthelp.com', 'browsealoud.com', 'reachdeck.com')),
    ('Recite Me', ('recite.me',)),
    ('User1st', ('user1st.com',)),
    ('UsableNet', ('usablenet.com',)),
    # ronda 18-nov contra overlayfactsheet.com (46 productos nombrados allí;
    # solo entran dominios verificados contra la web oficial de cada vendedor)
    ('Eye-Able', ('eye-able.com',)),
    ('AccessiWay', ('accessiway.com',)),
    ('Equally AI', ('equally.ai',)),
)

# texto de un skip link (es/en/pt/fr — el vocabulario del patrón 3e12e1)
_SKIP_TEXT = re.compile(
    r'skip|jump to|saltar|ir al contenido|ir para o conte[uú]do|passer au contenu', re.I)

# Un select[autofocus] solo cambia el contexto si lleva un script que lo haga
# (el atributo solo no cambia nada). Dos precisiones:
# - El EVENTO que ejecuta el script decide el criterio, como WCAG los separa:
#   al recibir el foco es 3.2.1 (el foco llega solo al cargar); al cambiar la
#   opción, al recibir entrada o al pulsar una tecla es 3.2.2.
# - Solo cuenta un script que CAMBIA el contexto: asignar la URL, navegar,
#   abrir una ventana, enviar o mover el foco. LEER location.href no cambia
#   nada y no es hallazgo.
_FOCUS_EVENT = ('onfocus',)
_INPUT_EVENTS = ('onchange', 'oninput', 'onkeydown', 'onkeyup', 'onkeypress')
_CTX_CHANGE = re.compile(
    r'\blocation(?:\.href)?\s*=(?!=)|\blocation\.(?:replace|assign|reload)\s*\('
    r'|\bwindow\.open\s*\(|\.submit\s*\(|\.focus\s*\(', re.I)

# contexto requerido por rol (ARIA 1.2; la misma tabla que la regla
# aria-required-parent del motor de referencia). El ancestro vale por rol
# explícito o por la etiqueta implícita de ese rol. `group` nunca es destino:
# vale como paso intermedio y entonces hace falta el contexto DEL grupo (un
# treeitem en un group solo está bien si el group vive en un tree o en otro
# treeitem del mismo tipo).
_ROLE_PARENTS = {
    'listitem': ('list',),
    'menuitem': ('group', 'menu', 'menubar'),
    'menuitemcheckbox': ('group', 'menu', 'menubar'),
    'menuitemradio': ('group', 'menu', 'menubar'),
    'option': ('group', 'listbox'),
    'tab': ('tablist',),
    'treeitem': ('group', 'tree'),
}
_IMPLICIT_PARENT = {'list': ('ul', 'ol'), 'menu': ('menu',)}
# roles para los que, dentro de un group, un ancestro del MISMO rol cierra el
# contexto (un treeitem carpeta agrupa sus hijos en un group)
_OWN_GROUP_ROLE = {'treeitem'}
_IMPLICIT_CONTEXT = {tag: role for role, tags in _IMPLICIT_PARENT.items() for tag in tags}
_HTML_UNSIGNED_INTEGER = re.compile(r'[\t\n\f\r ]*\+?([0-9]+)')
# Roles con contexto requerido que un <script> mete en una RAÍZ SOMBRA: lo que
# recibe `raiz.innerHTML = '…'` es hijo del anfitrión en el flat tree, y el
# anfitrión solo se sabe si el script lo busca por su id. Con cualquier otra
# forma de inyectar no se sabe a qué árbol llega: no se acusa (ACT ff89c9).
_RE_SHADOW_ROOT = re.compile(r'\b(\w+)\s*=\s*(\w+)\.attachShadow\s*\(')
_RE_RUNTIME_ROLE = re.compile(r'''\.setAttribute\s*\(\s*["']role["']|\.role\s*=[^=]''')
_RE_ROLE_MARKUP = re.compile(r'''\brole\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))''', re.I)


def _implicit_context(tag, attrs):
    if tag == 'select':
        if 'multiple' in attrs:
            return 'listbox'
        size = _HTML_UNSIGNED_INTEGER.match(attrs.get('size') or '')
        if size and size.group(1).lstrip('0') not in ('', '1'):
            return 'listbox'
    return _IMPLICIT_CONTEXT.get(tag)


def _shadow_injected_roles(script):
    """[(id del anfitrión, roles con contexto requerido)] que un <script> inyecta
    en una raíz sombra, cuando el anfitrión se resuelve por su id estático."""
    if 'attachShadow' not in script or 'innerHTML' not in script:
        return []
    if _RE_RUNTIME_ROLE.search(script):
        return []     # un rol puesto en ejecución cambia el árbol: no se sabe
    out = []
    for root, host in _RE_SHADOW_ROOT.findall(script):
        m = re.search(r'\b%s\s*=\s*document\s*\.\s*(?:querySelector|getElementById)'
                      r'\s*\(\s*["\']#?([\w-]+)["\']' % re.escape(host), script)
        if not m:
            continue
        roles = []
        for literal in re.finditer(re.escape(root) + r'\s*\.\s*innerHTML\s*=\s*'
                                   r'(["\'`])(.*?)\1', script, re.S):
            for _q1, _q2, _q3 in _RE_ROLE_MARKUP.findall(literal.group(2)):
                role = _explicit_role({'role': _q1 or _q2 or _q3 or ''})
                if role in _ROLE_PARENTS and role not in roles:
                    roles.append(role)
        if roles:
            out.append((m.group(1), roles))
    return out


class _RoleContext:
    __slots__ = ('role', 'element_id', 'parent', 'opaque')

    def __init__(self, role, element_id, parent):
        self.role = role
        self.element_id = element_id
        self.parent = parent
        # nodo con rol PROPIO en el árbol de accesibilidad (los hijos son hijos
        # suyos, no del ancestro); False en los transparentes (ACT ff89c9)
        self.opaque = bool(role) and role not in ('none', 'presentation')


def _ctx_opaque(tag, a, role):
    """¿El elemento es un nodo con rol propio en el árbol de accesibilidad? Lo es
    quien tiene un rol explícito que no es none/presentation; quien se marca como
    decorativo pero lleva un aria-* global o tabindex (la resolución de conflictos
    de roles le devuelve el implícito); y el genérico que el agente expone porque
    carga atributos (un div aria-live entre una lista y su listitem rompe la
    relación). Un div desnudo no se expone: es transparente y no se acusa."""
    if role:
        if role not in ('none', 'presentation'):
            return True
    return any(k in _ARIA_GLOBAL for k in a) or _tabindex_value(a) is not None

# encabezados cortos legítimos (acrónimos y términos técnicos): «FAQ», «API»…
_SHORT_HEADINGS = {'FAQ', 'API', 'CSS', 'SVG', 'APP', 'MAP', 'EN', 'DE', 'ES', 'PT', 'FR',
                   'IT', 'UI', 'UX', 'ID', 'TV', 'HR', 'PR', 'AI', 'PC', 'OK', '3D',
                   'IOS', 'OS', 'GB', 'MB', 'KB', 'PDF', 'RSS', 'URL', 'WWW', 'XML',
                   'HTTP', 'FAQS', 'BLOG', 'HOME', 'INICIO', 'NOTAS', 'AGENDA'}


def _t(lang, key, n=None):
    """Message by key; `{"one","other"}` entries resolve via the locale's
    CLDR plural rule when the caller passes the count."""
    value = T.get(lang, T['en']).get(key, key)
    return a11yi18n.plural_entry(value, lang, n) if n is not None else value


def _crit(lang, code):
    return CRIT.get(lang, CRIT['es'])[code]


# ── 1.4.12 text spacing (ACT 24afc2/78fd32/9e45ec) ──────────────────────────
# Un !important EN LÍNEA impide al usuario re-espaciar el texto con su hoja de
# estilos — pero solo incumple 1.4.12 si el valor ya es más estrecho que el
# mínimo del criterio: letter-spacing ≥ 0,12em, word-spacing ≥ 0,16em y
# line-height ≥ 1,5 veces el tamaño de la letra. Lo que el HTML estático no
# puede saber (ex, ch, vw…; un tamaño de letra que depende de una hoja externa
# o de un selector que no se sabe si casa) NO se acusa.
_SPACING_MIN = {'letter-spacing': 0.12, 'word-spacing': 0.16, 'line-height': 1.5}
_CSS_NUMBER = r'[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:e[-+]?\d+)?'
_CSS_LENGTH_RX = re.compile('(' + _CSS_NUMBER + r')(px|pt|pc|in|cm|mm|q|em|rem|'
                            r'ex|ch|vw|vh|vmin|vmax|%)?')
_CSS_UNIT_PX = {'px': 1.0, 'pt': 4 / 3, 'pc': 16.0, 'in': 96.0,
                'cm': 96 / 2.54, 'mm': 96 / 25.4, 'q': 96 / 101.6}
_DEFAULT_FONT_PX = 16.0        # tamaño inicial del navegador si nada lo declara
# la hoja del agente fija el tamaño de estas etiquetas: factor exacto (em) o
# desconocido (smaller/larger, monoespaciada: depende del navegador)
_UA_FONT_FACTOR = {'h1': 2.0, 'h2': 1.5, 'h3': 1.17, 'h5': 0.83, 'h6': 0.67}
_UA_FONT_UNKNOWN = frozenset(('small', 'sub', 'sup', 'big', 'code', 'kbd', 'samp',
                              'pre', 'tt', 'button', 'xmp'))
_CSS_COMMENT_RX = re.compile(r'/\*.*?\*/', re.S)
_CSS_DECL_RX = re.compile(r'([-a-zA-Z]+)\s*:\s*([^;]*)')
_CSS_IMPORTANT_RX = re.compile(r'!\s*important\s*$', re.I)
_CSS_SIMPLE_RX = re.compile(r'(?:[a-zA-Z][\w-]*)?(?:[.#][\w-]+)*$')
# sin salto de línea posible, el line-height no recorta nada (ACT 78fd32 pide
# un soft wrap break dentro del texto)
_CSS_NOWRAP_RX = re.compile(r'white-space\s*:\s*(?:nowrap|pre)\s*(?:;|$)', re.I)
# texto fuera de la vista (ACT: no es «visible»): posición absoluta o fija con
# top/left lejanos, u opacidad nula — en el propio estilo o en el de un ancestro
_CSS_OFFSCREEN_RX = re.compile(r'position\s*:\s*(?:absolute|fixed)', re.I)
_CSS_FAR_RX = re.compile(r'(?:^|;)\s*(?:top|left)\s*:\s*-\d{3,}', re.I)
_CSS_INVISIBLE_RX = re.compile(r'(?:^|;)\s*opacity\s*:\s*0(?:\.0+)?\s*(?:;|$)', re.I)
# prechequeo barato por nodo de texto: el estilo en línea nombra un spacing
_SPACING_QUICK_RX = re.compile(r'letter-spacing|word-spacing|line-height', re.I)
# ACT 78fd32 solo aplica si el texto tiene un soft wrap break. Dentro de un
# ancho FIJO (longitud absoluta en línea, el propio o el de un ancestro de
# bloque) un texto que cabe no salta de línea aunque cambie el viewport. Cota
# inferior del ancho medio de un carácter en fuentes proporcionales (por debajo
# de las habituales: Times ≈ 0,46em, Arial ≈ 0,55em): si NI ASÍ cabe, hay
# salto seguro; si cabe, no se acusa. Etiquetas en línea por defecto: su
# width no aplica salvo display explícito.
_TEXT_MIN_EM = 0.4
_CSS_INLINE_TAGS = frozenset((
    'a', 'abbr', 'b', 'bdi', 'bdo', 'big', 'br', 'cite', 'code', 'data', 'del',
    'dfn', 'em', 'font', 'i', 'img', 'ins', 'kbd', 'label', 'mark', 'nobr',
    'output', 'q', 's', 'samp', 'small', 'span', 'strong', 'sub', 'sup',
    'time', 'tt', 'u', 'var', 'wbr'))
_CSS_ABS_UNIT_RX = re.compile(r'(px|pt|pc|in|cm|mm|q)$')


def _fixed_width_px(frames):
    """Ancho máximo (px) que el texto no supera sea cual sea el viewport: el
    MENOR width/max-width de longitud absoluta declarado en línea por el propio
    elemento o un ancestro de bloque (ACT 78fd32: sin soft wrap break). None si
    no se puede saber: nada fijo, unidades relativas (%, em, vw…), hoja de
    estilos, o un posicionado absolute/fixed cuyo contenedor es otro."""
    limit = None
    for _fr in frames:
        declarations = _css_declarations(_fr[1].get('style') or '')
        display = (declarations.get('display') or ('', False))[0].strip().lower()
        if _CSS_OFFSCREEN_RX.search('position:' + (declarations.get('position') or ('',))[0]):
            return None
        if display in ('inline', 'contents') \
                or (not display and _fr[0] in _CSS_INLINE_TAGS):
            continue
        for prop in ('width', 'max-width'):
            value = (declarations.get(prop) or ('', False))[0].strip().lower()
            match = _CSS_LENGTH_RX.fullmatch(value) if _CSS_ABS_UNIT_RX.search(value) else None
            if not match:
                continue
            px = float(match.group(1)) * _CSS_UNIT_PX[match.group(2).lower()]
            if limit is None or px < limit:
                limit = px
    return limit


# ACT 7d6734: los roles explícitos que convierten un elemento SVG en contenido
# no textual con nombre exigido. Un <title> hijo nombra al ancestro más cercano
# con uno de estos roles (o al <svg>); lo que cuelga de un contenedor que no se
# renderiza (defs, symbol, pattern…) no entra en el árbol de accesibilidad.
_SVG_NAMED_ROLES = frozenset(('img', 'graphics-document', 'graphics-symbol'))
_SVG_UNRENDERED = frozenset((
    'defs', 'symbol', 'pattern', 'mask', 'marker', 'clipPath', 'filter',
    'linearGradient', 'radialGradient', 'view', 'cursor', 'font', 'metadata',
    'style', 'script', 'title', 'desc', 'animate', 'set', 'animateMotion',
    'animateTransform'))


def _own_important_spacing(frames):
    """{prop: valor} que el ÚLTIMO frame de la pila declara EN LÍNEA con
    !important (aplicabilidad de las tres reglas ACT). `inherit !important`
    (o unset) toma la declaración del ancestro más cercano: si esa no es
    important, no hay nada del autor que evaluar."""
    state = {}
    declarations = _css_declarations(frames[-1][1].get('style') or '')
    for prop in _SPACING_MIN:
        declaration = declarations.get(prop)
        depth = len(frames) - 1
        while declaration and declaration[1] \
                and declaration[0].strip().lower() in ('inherit', 'unset'):
            depth -= 1
            declaration = _css_declarations(
                frames[depth][1].get('style') or '').get(prop) if depth >= 0 else None
        if declaration and declaration[1] \
                and not declaration[0].strip().lower().startswith('revert'):
            state[prop] = declaration[0].strip()
    return state


def _css_declarations(style):
    """Declaraciones de un atributo style o del cuerpo de una regla →
    {propiedad: (valor, important)} con la cascada del mismo origen: gana la
    última, salvo que haya alguna !important (entonces la última importante)."""
    out = {}
    for prop, value in _CSS_DECL_RX.findall(style or ''):
        prop = prop.lower()
        value = value.strip()
        important = _CSS_IMPORTANT_RX.search(value)
        if important:
            value = value[:important.start()].rstrip()
        if not value:
            continue
        previous = out.get(prop)
        if previous is None or important or not previous[1]:
            out[prop] = (value, bool(important))
    return out


def _css_blocks(css, conditional=False):
    """(selector, cuerpo, condicional) de cada regla de una hoja. Lo que está
    dentro de un at-rule con bloque (@media, @supports…) es condicional: no se
    sabe si aplica."""
    out, pos, size = [], 0, len(css)
    while pos < size:
        brace = css.find('{', pos)
        if brace < 0:
            break
        end, depth = brace + 1, 1
        while end < size and depth:
            depth += (css[end] == '{') - (css[end] == '}')
            end += 1
        selector, body = css[pos:brace].strip(), css[brace + 1:end - 1]
        # @import/@charset… son sentencias sin bloque: lo que sigue ya es una regla
        while selector.startswith('@') and ';' in selector:
            selector = selector.split(';', 1)[1].strip()
        if selector.startswith('@'):
            out.extend(_css_blocks(body, True))
        else:
            out.append((selector, body, conditional))
        pos = end
    return out


def _simple_selector(selector):
    """Selector compuesto sin combinadores — 'p.intro#x' → ('p', {'intro'}, 'x');
    None si no es simple (descendiente, pseudo-clase, atributo, *…)."""
    if not selector or not _CSS_SIMPLE_RX.fullmatch(selector):
        return None
    tag = re.match(r'[a-zA-Z][\w-]*', selector)
    id_match = re.search(r'#([\w-]+)', selector)
    return (tag.group(0).lower() if tag else '',
            frozenset(c.lower() for c in re.findall(r'\.([\w-]+)', selector)),
            id_match.group(1).lower() if id_match else '')


def _css_px(value, font_px, root_px):
    """Longitud CSS → px; None si no se puede saber sin renderizar (ex, ch,
    unidades de viewport, calc, palabras clave…). font_px / root_px: tamaño de
    letra del elemento y de la raíz, para em, % y rem."""
    match = _CSS_LENGTH_RX.fullmatch((value or '').strip().lower())
    if not match or font_px is None:
        return None
    number, unit = float(match.group(1)), match.group(2)
    if unit == 'px':
        return number
    if unit in _CSS_UNIT_PX:
        return number * _CSS_UNIT_PX[unit]
    if unit == 'em':
        return number * font_px
    if unit == '%':
        return number * font_px / 100
    if unit == 'rem':
        return number * (root_px if root_px is not None else _DEFAULT_FONT_PX)
    return None


def _font_size_px(chain, rules, unknown):
    """(tamaño de letra del elemento en px, el de la raíz) — o (None, None) si
    no se puede saber. `chain`: de la raíz al elemento, (tag, id, clases,
    (valor, important) de font-size en línea, o None). `rules`: font-size de
    los selectores simples de la hoja. `unknown`: hay algún font-size que no
    se puede atribuir con certeza (selector complejo, @media, hoja externa…):
    solo vale lo que el propio elemento fija en línea con !important."""
    last = chain[-1] if chain else None
    inline = last[3] if last else None
    if unknown:
        match = _CSS_LENGTH_RX.fullmatch(inline[0].lower()) \
            if inline and inline[1] and inline[0] else None
        unit = match.group(2) if match else None
        if match and unit in _CSS_UNIT_PX:
            return float(match.group(1)) * _CSS_UNIT_PX[unit], None
        return None, None
    size, root = _DEFAULT_FONT_PX, _DEFAULT_FONT_PX
    for index, (tag, id_, classes, inline) in enumerate(chain):
        if inline is not None and inline[0] is None:
            return None, None       # shorthand font sin font-size: tamaño desconocido
        best = None
        for r_tag, r_classes, r_id, spec, order, value, important in rules:
            if (not r_tag or r_tag == tag) and (not r_id or r_id == id_) \
                    and r_classes <= classes:
                if best is None or (important, spec, order) > best[0]:
                    best = ((important, spec, order), value)
        if best is not None and best[0][0]:
            value = best[1]
        elif inline is not None and inline[1]:
            value = inline[0]
        elif best is not None:
            value = best[1]
        elif inline is not None:
            value = inline[0]
        else:
            value = None
        if value is None:
            # nada lo declara: manda la hoja del agente (o hereda)
            if tag in _UA_FONT_FACTOR:
                size *= _UA_FONT_FACTOR[tag]
            elif tag in _UA_FONT_UNKNOWN:
                return None, None
        else:
            size_px = _css_px(value, size, root)
            if size_px is None or size_px <= 0:
                return None, None
            size = size_px
        if index == 0 and tag == 'html':
            root = size
    return size, root


def _stylesheet_font_rules(css):
    """font-size de una hoja <style> → (reglas, unknown). reglas: (tag,
    clases, id, especificidad, orden, valor, important) de los selectores
    simples. unknown: hay algún font-size que no se puede atribuir con
    certeza (selector complejo, at-rule, anidación, shorthand font, llaves
    desiguales) — el tamaño de letra puede depender de él."""
    css = _CSS_COMMENT_RX.sub(' ', css or '')
    rules, unknown, order = [], False, 0
    if css.count('{') != css.count('}'):
        unknown = True
    for selector, body, conditional in _css_blocks(css):
        declarations = _css_declarations(body)
        size = declarations.get('font-size')
        if size is None and 'font' not in declarations:
            continue
        order += 1
        if conditional or '{' in body or size is None:
            unknown = True
            continue
        for part in selector.split(','):
            simple = _simple_selector(part.strip())
            if simple is None:
                unknown = True
                continue
            rules.append((simple[0], simple[1], simple[2],
                          (bool(simple[2]), len(simple[1]), bool(simple[0])),
                          order, size[0], size[1]))
    return rules, unknown


def _spacing_ratio(prop, value, font):
    """Valor de spacing declarado → proporción sobre el tamaño de la letra, o
    None si no se puede saber sin renderizar. `font`: (px del elemento, px de
    la raíz), de _font_size_px."""
    font_px, root_px = font if font else (None, None)
    value = (value or '').strip().lower()
    if value in ('normal', 'initial'):
        return 1.2 if prop == 'line-height' else 0.0      # normal ≈ 1,2 (ACT 78fd32)
    match = _CSS_LENGTH_RX.fullmatch(value)
    if not match:
        return None
    number, unit = float(match.group(1)), match.group(2)
    if unit is None:
        # sin unidad: el line-height es un multiplicador del tamaño de letra;
        # en letter/word-spacing solo es válido el cero (CSS: «0» = 0px, la
        # separación más estrecha posible — 24afc2/9e45ec), lo demás no se sabe
        return number if prop == 'line-height' else (0.0 if number == 0 else None)
    if unit in ('em', '%'):
        return number / 100 if unit == '%' else number
    px = _css_px(value, font_px, root_px)
    return px / font_px if px is not None and font_px else None


class _Auditor(HTMLParser):
    # rasgos contados para el scope (evidencia positiva de aplicabilidad)
    FEATURE_TAGS = ('video', 'audio', 'track', 'embed', 'object', 'iframe',
                    'form', 'input', 'select', 'textarea', 'table')

    def __init__(self):
        # ── anotación por elemento (kernel a11yannotate) ──────────────────
        # identidad determinista: cada elemento del parseo recibe su ruta
        # CSS (tag:nth-of-type(n) desde la raíz). id(attrs) es estable dentro
        # del parseo (cada attrs es un dict nuevo) → los recolectores pueden
        # resolver la ruta de LO QUE COGIERON sin cambiar sus tuplas.
        self._paths = _ElementPaths()
        self._elem_paths = {}      # id(attrs) → índice de ruta
        self._path_anchors = {}    # ruta posicional → selector estable (si lo tiene)
        super().__init__(convert_charrefs=True)
        self.imgs_no_alt = []
        self.alt_quality_bad = []   # (razón, alt, attrs) — emitida en findings
        # elementos (attrs) detrás de cada ejemplo, para el kernel de anotación
        self.imgs_no_alt_elems = []
        self.canvas_no_layer = []        # canvas sin capa accesible (1.1.1)
        self.canvas_no_layer_elems = []
        self.objects_no_name = []        # <object> de imagen/audio/vídeo sin nombre (1.1.1)
        self.objects_no_name_elems = []
        self.iframes_no_title_elems = []
        self.placeholder_only_elems = []
        self.autocomplete_elems = []
        self.controls_by_kind = {}          # tag → lista de atributos de controles sin nombre
        self.fields_no_label = []
        self.fields_no_label_elems = []
        self.iframes_no_title = []
        self.lang = None
        self.lang_region_invalid = None
        self.lang_error = None       # (subtag, es_idioma_base) del <html lang> mal
        self.title = ''
        self._in_title = False
        self._in_script = False
        self._script_srcs = []   # src de cada <script>: huella de overlays de terceros
        self._in_style = False
        self.headings = []        # (nivel, texto)
        self._heading_level = None
        self._heading_text = []
        self._visible_text = []
        self.positive_tabindices = []
        self.positive_tabindex_elems = []
        self.blank_no_warning_elems = []   # anchors _blank sin aviso (paths)
        self.viewport = None
        self._viewport_elem = None          # attrs del meta viewport (path)
        self._meta_refresh_elems = []       # attrs de cada meta refresh (path)
        self.elements = 0
        # Pila de controles interactivos (a/button/summary) para recoger su
        # texto interno, que es la fuente más habitual de nombre accesible.
        self._ctrl = []
        self._label_depth = 0
        self._labels_stack = []   # un booleano por <label> abierto: ¿contiene campo?
        self._label_visible_stack = []   # ¿es visible el <label> abierto?
        self._label_for_pend = []        # (label, id del for): ¿existe? post-parse
        self._labels_for = {}     # id → nº de <label for> que lo apuntan
        self.orphan_labels = 0
        # Nuevas señales
        self.aria_hidden_focusable = []   # tag de interactivos con aria-hidden
        self.aria_hidden_focusable_elems = []
        self.stray_clicks = []           # tags no interactivos con onclick
        self.stray_click_elems = []      # attrs de cada uno (paths del kernel)
        self._stray_pend = []            # (tag, attrs, frame) hasta cerrar: se
        # confirma salvo que el subárbol contenga un control nativo (delegación)
        self.role_no_tabindex = []       # [role=button/link] sin tabindex (2.1.1)
        self.role_no_tabindex_elems = []
        self.meta_refresh = None
        self.meta_refreshes = []   # todos los meta refresh: gana el 1º parseable (spec HTML)
        self.saw_html = False
        self.saw_body = False
        self.root_tag = None
        self._in_template = 0
        self._title_buf = []
        self._titles_in_order = []
        # svg: <title> DENTRO de <svg> es el nombre del svg (accname), no el
        # título del documento — se rastrea por profundidad de svg abiertos
        self._svg_depth = 0
        self._in_svg_title = False
        self._svg_title_buf = []
        self._svg_titles = {}          # id(attrs del svg) → texto de su <title>
        # accname (ola de precisión ACT): visibilidad HEREDADA (aria-hidden con
        # re-activación por false, attr hidden, display:none/visibility:hidden)
        # y registro id→texto para resolver aria-labelledby a un salto — los ids
        # referenciados pueden declararse DESPUÉS del elemento, así que la
        # decisión de nombre se toma post-parse, no en streaming
        self._hidden_stack = [(False, False)]   # (hidden_cualquiera, hidden_aria)
        self._css_hidden_stack = [False]        # hidden por hidden/display:none/visibility:hidden
        self._visual_hidden_stack = [False]     # oculto SOLO a la vista por estilo en línea (clip, 1px, opacity 0)
        self._ah_true_stack = []    # un bool por elemento abierto: ¿él mismo aria-hidden=true?
        self._ah_true_depth = 0     # ancestros abiertos con aria-hidden=true (6cfa84)
        self._inert_depth = 0       # elementos abiertos con [inert]: nada dentro es enfocable
        self._id_texts = {}
        self._id_text_parts = {}
        self._open_ids = []
        self._depth = 0
        self._scripts_text = ''    # contenido de <script>: ids de centinelos de foco
        self._styles_text = ''     # contenido de <style>: clases ocultas y fuentes-icono
        self._styles_cached_src = None
        self._style_rules = []
        self._hidden_cls_set = set()     # clases que el <style> oculta (caché)
        self._nohiding_cls_set = set()   # subconjunto display:none/visibility (foco)
        self._icon_links = []
        self._ahf_deferred = []    # (tag, id) off-screen: decidir post-parse con los scripts completos
        self._el_stack = []        # (tag, attrs, [texto directo], contexto ARIA)
        self._role_field_ids = set()   # ids de campos por rol: su texto directo es su nombre
        self._field_buffers = {}       # id → texto directo (rescatado al cerrar)
        self._role_field_text = []     # (attrs, texto directo) de campos por rol, con o sin id
        self._nav_ids = set()      # ids de <nav>: bloque repetido abatible por botón (3e12e1)
        self._toggle_onclicks = []
        # candidatos en cruto para las decisiones de nombre post-parse
        self.imgs_all = []       # (attrs, hidden)
        self.inputs_image = []   # (attrs, hidden)
        self.iframes_all = []    # (attrs, hidden)
        self.controls_raw = []   # (kind, attrs, texto, [nombres imgs internas], hidden)
        self.oracle_images = []  # oráculo: (tag, attrs, hidden, rendered, ancestro con nombre)
        self._details_with_summary = {}  # id(attrs del details) → attrs: ya tiene SU summary (ACT 2t702h)
        self.headings_raw = []   # (nivel, attrs, texto, hidden)
        self.fields_raw = []     # (tag, kind, attrs, dentro_de_label, hidden)
        self._fields_in_label = []   # campos que el <label> ABIERTO envuelve
        self._wrap_label_text = {}   # id(attrs del campo) → texto de su label envolvente
        self._heading_attrs = {}
        self.videos = 0
        self.videos_with_captions = 0
        self._in_video = False
        self._video_caps_stack = []     # [attrs, captions, descriptions] por <video>
        self.videos_no_caps_elems = []
        self.videos_no_desc_elems = []
        self.media_autoplay_elems = []
        self.tables = 0
        self.tables_with_th = 0
        self._table_stack = []
        self.tables_no_th_elems = []
        self.tables_complex_unassoc_elems = []
        self.blank_no_warning = 0
        self.blank_total = 0
        self.hay_main = False
        self.hay_skip = False
        self.h1s = 0
        self.empty_h = 0
        self.ids = {}
        self.input_img_no_alt = 0
        self.canvases = []        # [(attrs, texto_interno, hidden)] — capa accesible del canvas
        self.canvas_hidden = {}   # id(attrs) → hidden, del starttag al endtag
        self.objects = []         # [(attrs, texto_de_reserva, hidden)] — <object> con recurso (1.1.1)
        self.object_hidden = {}   # id(attrs) → hidden, del starttag al endtag
        self._object_depth = 0    # <object> abiertos (solo entonces se hereda el texto)
        # v3.1: validez ARIA, autocomplete, enlaces, landmarks, accesskey, autoplay
        self.aria_lists = []      # (attr, (ids…), attrs) referenciados por el elemento
        self.aria_links = []      # (attr, id, attrs) de controls/activedescendant/owns/flowto
        self.aria_values = []    # valores aria-* inválidos
        self.unknown_roles = []
        # elemento de cada hallazgo de arriba: para localizarlo (paths)
        self.aria_value_elems = []
        self.aria_ref_elems = []
        self.unknown_role_elems = []
        self._hidden_ids = set()  # ids de elementos ocultos: sus referencias no nombran
        # 4.1.2: elementos cuyo rol prohíbe nombrarlos y llevan un nombre
        # (decisión POST-parse) y el texto de cada uno, por id(attrs)
        self._name_proh_pend = []
        self._name_proh_open = set()
        self._name_proh_text = {}
        self._hidden_frames = set()   # id(attrs) de los elementos ocultos abiertos
        self.roles_without_state = []   # elementos con role que exige atributos ARIA (ACT 4e8ab6)
        self.roles_without_state_elems = []
        self.unknown_aria_attrs = []    # aria-* que WAI-ARIA 1.2 no define (ACT 5f99a7)
        self.unknown_aria_elems = []
        self.attr_not_permitted = []    # aria-* que el rol del elemento no admite (ACT 5c01ea)
        self.attr_not_permitted_elems = []
        self.decorative_exposed = []    # decorativo que el árbol sigue exponiendo (ACT 46ca7f)
        self.decorative_exposed_elems = []
        self.presentational_focusable = []  # rol de hijos presentacionales con foco dentro (ACT 307n5z)
        self.presentational_focusable_elems = []
        self._pc_open = []           # (profundidad, etiqueta, attrs) de roles con hijos presentacionales abiertos
        self._root_attrs = {}        # html y body → attrs (1.3.4: giro condicionado a la orientación)
        self.landmarks = {}       # tipo → [con_etiqueta, total]
        self.accesskeys = {}         # accesskey → tag
        self.missing_autocomplete = []
        self.autocomplete_invalid = []
        self.autocomplete_mismatch = []
        self.heading_role_removed = []   # h1-h6 con rol que sustituye al de heading
        self.text_spacing_important = []  # 1.4.12: spacing !important inline (ACT 24afc2/78fd32/9e45ec)
        self._spacing_pending = []     # (tag, prop, valor, cadena) con texto visible: decide post-parse
        self._spacing_fixed_open = []  # [caracteres, ancho px, attrs]: candidatos con ancho fijo aún abiertos (78fd32)
        self.a_no_href = []              # 2.1.1: <a> sin href usado como control
        self.nested_main = []            # 1.3.1: main anidado en seccionante
        self.fake_lists = []             # 1.3.1: lista falsa con viñetas y <br>
        self.alert_polite = []           # 4.1.2: role=alert gritando en aria-live=polite
        self.headers_bad = []            # 1.3.1: headers= apuntando fuera de tabla o a no-th (ACT d0f69e/a25f45)
        self.lang_xml_mismatch = []      # 3.1.2: lang y xml:lang discrepando (ACT 5b7ae0)
        self.nested_interactive = []    # 4.1.2: interactivo DENTRO de interactivo
        self.select_auto_focus = []      # 3.2.1: select[autofocus] + script de contexto en onfocus
        self.select_auto_focus_elems = []
        self.select_auto_focus_input = []   # 3.2.2: igual, en cambio de opción / entrada / tecla
        self.select_auto_focus_input_elems = []
        self.skip_broken = []           # 2.4.1: skip/fragmento a id inexistente (F89)
        self.skip_broken_elems = []
        self.role_orphans = []          # 1.3.1: rol sin su padre requerido (ACT ff89c9)
        self.role_orphan_elems = []
        self._skip_hrefs = []           # (fragmento, attrs) de enlaces de salto (vocabulario ya filtrado)
        self._name_anchors = set()      # <a name="…">: destino de fragmento legítimo
        self._role_ctx_pending = []     # (attrs, rol, ancestros DOM) a resolver post-parse
        self._owned_by = {}             # id → contexto del dueño por aria-owns
        self._ctx_of_id = {}            # id → contexto de sus hijos (raíz sombra en script)
        self.invoker_bad = []           # 4.1.2: commandfor sin destino o tipo erróneo
        self.aria_level_gt6 = []        # 1.3.1: aria-level>6 (los lectores lo degradan)
        self._invokers = []             # (idref, command, type, dueño_de_form)
        self._id_tag = {}               # id → (tag, popover?) para validar invokers
        self._form_depth = 0            # form abierto (invokers submit/reset)
        self.icon_fonts = []            # 4.1.2: nombre solo glifos de uso privado
        self.popover_targets_bad = []   # 4.1.2: popovertarget fuera de button/input
        self.popovers_no_role = []      # 4.1.2: popover sin rol explícito
        self.paste_blocks = []          # 3.3.8: onpaste que bloquea credenciales
        self.paste_block_elems = []
        self.dialogs_no_name = []       # 4.1.2: diálogo sin nombre accesible
        self.dialogs_no_name_elems = []
        self._dialogs_pend = []         # decisión POST-parse (labelledby)
        self.live_hidden = []           # 4.1.3: región viva oculta
        self.live_hidden_elems = []
        self.audio_no_tr = []         # 1.2.1: <audio controls> sin pista/desc
        self.audio_no_tr_elems = []
        self.aria_hidden_doc = ''       # 1.3.1: aria-hidden=true en html/body
        self._audio_stack = []          # [attrs, track?] por <audio controls>
        self._p_bullets = None           # contador de viñetas del <p> abierto
        self._p_brs = 0
        self.links = {}         # nombre normalizado → set de hrefs
        self.links_elems = {}   # entry_key → primeros elems (marcas 2.4.4)
        self.generics = 0
        self.generic_link_elems = []   # marcas 2.4.4
        self._label_elem_stack = []    # elem por <label> abierto (marcas 3.3.2)
        self.labels_for_dups = {}  # id → n labels (los >1, varios)
        self._label_for_stack = []   # valor `for` de cada <label> abierto (None = envolvente)
        self._label_text_for = {}    # id del for → texto del label (decisión post-parse)
        self.media_autoplay = 0
        self._list_depth = 0
        self._li_depth = 0
        self._bad_list = 0
        self._dl_stack = []          # 1.3.1: contexto por <dl> abierto
        self._dl_bad = 0
        self._dl_bad_elems = []      # attrs de los nodos implicados
        self.label_in_name_raw = []     # (visible, aria-label, ids labelledby, attrs) — crudo, POST-parse decide
        self.label_in_name_seen = 0     # instancias TOTALES (el almacenamiento lleva tope, el conteo no)
        self.orphan_label_elems = []    # marcas 3.3.2
        self.lang_parts_invalid = []      # lang inválidos en elementos no-html
        self.lang_parts_elems = []        # el elemento de cada uno (para paths)
        self.down_events = []       # onmousedown/ontouchstart/onpointerdown
        self.captchas = []          # detección 3.3.8 — SOLO en contexto de autenticación
        self._form_captchas = []    # candidatos del <form> abierto (3.3.8 aplica a auth)
        self._form_auth = False     # form actual: acción de login o input password
        self._required_pend = []    # (tag, attrs) required: decide post-parse con el label
        self.mobiles = []           # marquee/blink/inline infinite animation (2.2.2)
        self._landmark_ids = set()  # ids de landmarks: objetivos válidos de skip link
        self.nav_hrefs = []         # hrefs inside <nav> EN ORDEN (3.2.3 juzga el ORDEN relativo)
        self.help_hrefs = []        # enlaces de ayuda/contacto EN ORDEN y sin repetidos (3.2.6)
        self.images_of_text = []
        self.vague_headings = []
        self.char_shortcuts = []
        self.drag_handlers = []
        self.status_regions = 0
        self.placeholder_only = []     # 3.3.2: placeholder sin label (decisión post-parse)
        self._placeholder_candidates = []
        self.required_no_indication = [] # 3.3.2: required sin * ni "obligatorio"
        self.missing_fieldsets = 0      # 1.3.1: radio/check groups sin fieldset
        self._radio_group = {}
        self._radio_in_fieldset = set()      # names con ≥1 radio en <fieldset>
        self._radio_in_group = set()         # names con ≥1 radio en grupo ARIA nombrado
        self.vague_labels = []         # 2.4.6: label quality
        self.financial_no_confirm = 0  # 3.3.4: financial form no confirm
        self._financial_form = False
        self._confirm_form = False    # 3.3.4: pista de confirmación en form financiero
        self._in_nav = 0
        self._fieldset_depth = 0    # <fieldset> abiertos (anidar no cierra al padre)
        self._group_role_depth = 0    # <div role=group/radiogroup> abierto (con nombre)
        self.has_search = False
        self.has_sitemap = False
        self.has_index = False    # índice/TOC/relacionados: vía 2.4.5 (4ª pasada)
        self.gestures = []            # touchmove/drag handlers (2.5.1)
        self.focus_blur = []          # onfocus="blur()": foco robado (2.1.1)
        self.focus_blur_elems = []
        self.features = {}            # tag → n (rasgos de aplicabilidad)
        self.motions = []           # deviceorientation/devicemotion (2.5.4)
        self.orientation_locks = [] # screen.orientation.lock / orientation MQ / CSS (1.3.4)
        self.orientation_lock_elems = [] # html o body girado por @media orientation (ACT b33eff)
        self.videos_descriptions = 0   # videos WITH descriptions track
        self.sensory = []           # sensory-only instruction patterns (1.3.3)

    def _summary_is_details_summary(self, a):
        """¿Es este <summary> un control al que exigir nombre (ACT 2t702h)?
        Sin rol explícito eficaz lo es SOLO el primer summary hijo directo de
        un details: el navegador usa ese como botón; los demás, o uno suelto
        fuera de un details, no son interactivos. none/presentation cuentan
        como «sin rol» (summary es enfocable: el navegador los ignora). Con
        otro rol válido distinto manda el rol y se exige nombre donde esté."""
        role = ''
        for token in (a.get('role') or '').lower().split():
            if token in _ROLES_ARIA:
                role = token
                break
        parent = self._el_stack[-2] if len(self._el_stack) > 1 else None
        first = False
        if parent is not None and parent[0] == 'details':
            first = id(parent[1]) not in self._details_with_summary
            self._details_with_summary.setdefault(id(parent[1]), parent[1])
        return first if role in ('', 'none', 'presentation') else True

    def _close_control(self, tag):
        if not self._ctrl:
            return
        c = self._ctrl[-1]
        if c['tag'] != tag:
            return
        # oculto por CLASE, él mismo o por un ancestro abierto — se pregunta
        # con el control todavía en la pila: su propia clase también cuenta
        _hidden_by_class = self._hidden_class_style()
        self._ctrl.pop()
        a = c['attrs']
        # nombre accesible (accname 2F): el texto que sigue en el árbol de
        # accesibilidad — text_name excluye lo oculto por aria-hidden, [hidden],
        # display:none y visibility:hidden; el texto oculto SOLO por recorte
        # (.sr-only: clip, 1px, opacity 0) SÍ nombra, el lector lo anuncia. Y
        # el <title> de un svg interno entra por su canal (alternativo, no
        # renderizado, PERO sí nombre)
        text = ' '.join(x for x in (
            ''.join(c.get('text_name', [])).strip(),
            ' '.join(c.get('text_alt', [])).strip()) if x)
        # control dentro de un contenedor oculto por CLASE (desplegable
        # .sub{display:none}, menú móvil): su texto es el nombre que tiene
        # cuando se muestra — sin esto, todo menú con desplegables salía como
        # «N controles sin nombre accesible». Lo que NO cambia: un texto oculto
        # DENTRO de un control visible no es su nombre (accname) y ese control
        # sigue sin nombre
        if not text and not c.get('hidden') and (
                self._css_hidden_stack[-1] or _hidden_by_class):
            text = ''.join(c.get('text', [])).strip()
        # decisión de nombre POST-parse: los ids de un aria-labelledby pueden
        # declararse después del control; se registra todo en crudo
        if not c.get('unnamed_ok'):
            self.controls_raw.append((c.get('kind') or tag, a,
                                      '' if c.get('author_only') else text,
                                      [] if c.get('author_only') else c.get('img_attrs', []),
                                      c.get('hidden', False)))
        # 4.1.2: icon fonts — el nombre son glifos de uso privado Unicode:
        # no vacío pero sin significado en ningún lector. aria-label manda
        # (precedencia accname): PUA ahí también es veneno; con
        # aria-labelledby el nombre se resuelve POST-parse y no se juzga aquí
        if not c.get('hidden') and len(self.icon_fonts) < 6:
            _al_if = (a.get('aria-label') or '').strip()
            _lb_if = (a.get('aria-labelledby') or '').strip()
            _cand_if = _al_if if _al_if else ('' if _lb_if else (text or '').strip())
            if _cand_if and _PUA_RX.fullmatch(_cand_if):
                self.icon_fonts.append(a)
        # 2.5.3 label in name — el VEREDICTO se decide POST-parse (los ids de
        # aria-labelledby pueden declararse después del control). Aquí solo se
        # registra lo crudo; el algoritmo vive abajo, sobre el nombre EFECTIVO
        # por precedencia accname (revisión externa, 4ª pasada: comparar
        # contra aria-label penalizaba controles nombrados por labelledby y
        # aprobaba el caso inverso)
        _vis = ''.join(c.get('text_visible', [])).strip()
        _al = (a.get('aria-label') or '').strip()
        _lb_ids = (a.get('aria-labelledby') or '').split()
        # 2.5.3 aplica a enlaces y controles de FORMULARIO con etiqueta
        # visible (regla ACT 2ee8b8; el pase renderizado mira lo mismo): los
        # roles que solo EXIGEN nombre (tooltip, tab, progressbar…) quedan
        # fuera de label-in-name aunque compartan la pila de controles
        _lin_kind = (c.get('kind') or tag).split(':', 1)[-1]
        _lin_ok = not (c.get('kind') or '').startswith('role:') \
            or _lin_kind not in _NAME_REQUIRED_CONTROLS
        if not c.get('hidden') and _vis and (_al or _lb_ids) and _lin_ok:
            self.label_in_name_seen += 1
            if len(self.label_in_name_raw) < 200:
                self.label_in_name_raw.append((_vis, _al, _lb_ids, a))
        # enlaces de salto: el vocabulario se decide AQUÍ, con el texto ya
        # completo: el límite solo corta entre saltos, nunca delante de ellos
        # (antes se recogían los 12 primeros enlaces internos y un salto que
        # venía detrás de 12 notas al pie quedaba fuera sin ser examinado)
        if tag == 'a' and text:
            _skip_href = (a.get('href') or '').strip()
            if _skip_href.startswith('#') and len(_skip_href) > 1 \
                    and _SKIP_TEXT.search(text) and len(self._skip_hrefs) < 12:
                self._skip_hrefs.append((_skip_href[1:], a))
        if tag == 'a' and not c.get('hidden'):
            if (a.get('target') or '').lower() == '_blank':
                self.blank_total += 1
                _img_alts = ' '.join((ia.get('alt') or '')
                                     for ia in c.get('img_attrs', []))
                # title NO cuenta como aviso: quien navega solo con teclado
                # jamás lo ve (hover-only). Salvan: texto visible, aria-label
                # (el lector lo anuncia) y el alt de una imagen interna
                if not _BLANK_HINT.search(text) and not _BLANK_HINT.search(a.get('aria-label') or '') \
                        and not _BLANK_HINT.search(_img_alts):
                    self.blank_no_warning += 1
                    self.blank_no_warning_elems.append(a)
            elif (a.get('href') or '').strip().startswith('#') \
                    and len((a.get('href') or '').strip()) > 1 and text:
                # skip link REAL: ancla interna cuyo objetivo es un landmark o
                # cuyo texto lo dice — un TOC/footnote no abate bloques (3e12e1)
                if (a.get('href') or '').strip()[1:] in self._landmark_ids \
                        or _SKIP_TEXT.search(text):
                    self.hay_skip = True
            name = (text or a.get('aria-label') or a.get('title') or '').strip()
            href = (a.get('href') or '').strip()
            if name and href:
                entry_key = ' '.join(name.lower().split())[:60]
                self.links.setdefault(entry_key, set()).add(href)
                _le_list = self.links_elems.setdefault(entry_key, [])
                if len(_le_list) < 5:
                    _le_list.append(a)
                if entry_key in _GENERIC_TEXT:
                    self.generics += 1
                    if len(self.generic_link_elems) < 5:
                        self.generic_link_elems.append(a)

    def _field_note(self):
        """El elemento que acaba de abrirse es un campo: marca su <label> ancestro."""
        if self._labels_stack:
            self._labels_stack[-1] = True

    def _note_spacing_text(self):
        """El elemento abierto acaba de recibir su primer nodo de texto no
        vacío y su estilo en línea nombra un spacing (1.4.12, ACT
        24afc2/78fd32/9e45ec): candidato si lo declara con !important (ACT:
        aplicabilidad) y el texto es VISIBLE — fuera display:none /
        visibility:hidden, lo que está fuera de la vista y lo transparente.
        El line-height, solo si el texto puede saltar de línea (white-space:
        nowrap/pre → no hay soft wrap break). El VALOR se decide post-parse:
        el tamaño de letra puede venir de un <style> posterior."""
        frames = self._el_stack
        if self._svg_depth or sum(1 for chunk in frames[-1][2] if chunk.strip()) != 1:
            return                   # no es HTML, o ya entró con un trozo anterior
        state = _own_important_spacing(frames)
        if not state:
            return
        if self._css_hidden_stack[-1] or self._class_hides('focus'):
            return
        styles = [(_fr[1].get('style') or '') for _fr in frames]
        if any(_CSS_OFFSCREEN_RX.search(s) and _CSS_FAR_RX.search(s) for s in styles) \
                or any(_CSS_INVISIBLE_RX.search(s) for s in styles):
            return
        # cadena raíz → elemento (tag, id, clases, font-size en línea), para
        # resolver el tamaño de letra post-parse
        chain = []
        for _fr in frames:
            _style_text = _fr[1].get('style') or ''
            _size = None
            if 'font' in _style_text.lower():
                _declarations = _css_declarations(_style_text)
                _size = _declarations.get('font-size')
                if _size is None and 'font' in _declarations:
                    _size = (None, False)   # shorthand font: tamaño desconocido
            chain.append((_fr[0], (_fr[1].get('id') or '').strip(),
                          frozenset((_fr[1].get('class') or '').split()), _size))
        nowrap = any(_CSS_NOWRAP_RX.search(s) for s in styles)
        # ACT 78fd32 exige un soft wrap break: dentro de un ancho fijo, el
        # texto que cabe no salta de línea. Se cuenta el texto VISIBLE del
        # subárbol (handle_data) y se decide post-parse, con el tamaño de
        # letra ya resuelto: [caracteres, ancho px, attrs]
        fixed = _fixed_width_px(frames) if 'line-height' in state and not nowrap else None
        for prop, value in state.items():
            if prop != 'line-height' or not nowrap:
                record = None
                if prop == 'line-height' and fixed is not None:
                    record = [0, fixed, frames[-1][1]]
                    self._spacing_fixed_open.append(record)
                self._spacing_pending.append(
                    (frames[-1][0], prop, value, tuple(chain), record))

    def _count_spacing_text(self, data):
        """Texto VISIBLE que entra en un candidato de line-height con ancho
        fijo aún abierto (ACT 78fd32): caracteres no blancos, para saber si el
        texto cabe sin saltar de línea. Lo oculto por clase o estilo no se
        renderiza y no cuenta."""
        if self._css_hidden_stack[-1] or self._hidden_class_style():
            return
        count = len(''.join(data.split()))
        for record in self._spacing_fixed_open:
            record[0] += count

    def _prune_spacing_fixed(self):
        """Al cerrar elementos: salen los candidatos de ancho fijo cuyo elemento
        ya no está abierto (identidad del dict, no id(): la dirección se reusa)."""
        self._spacing_fixed_open = [record for record in self._spacing_fixed_open if any(
            _fr[1] is record[2] for _fr in self._el_stack)]

    def _wrap_labels(self, a):
        """¿Un <label> ABIERTO etiqueta ESTE campo? El label envolvente solo
        asocia cuando NO tiene `for` (o su `for` apunta al propio campo):
        <label for=email>…<input id=pw>> NO etiqueta a pw (el for manda)."""
        if not self._label_for_stack:
            return False
        _fid = a.get('id')
        return any(_f is None or (_fid and _f == _fid)
                   for _f in self._label_for_stack)

    def _dl_bad_add(self, attrs):
        self._dl_bad += 1
        self._dl_bad_elems.append(attrs)

    def _dl_effective_parent(self, skip_items=False):
        """Primer ancestro real; skip_items ignora dt/dd abiertos sin cerrar."""
        for etag, _ea, _eb, _ec in reversed(self._el_stack):
            if skip_items and etag in ('dt', 'dd'):
                continue
            return etag
        return None

    def _dl_parent_ok(self):
        """dt/dd dentro de un <dl>, permitiendo <div> envolventes."""
        for etag, _ea, _eb, _ec in reversed(self._el_stack):
            if etag in ('dt', 'dd'):
                continue
            if etag == 'dl':
                return True
            if etag != 'div':
                return False
        return False

    def _dl_start(self, tag, a):
        """Estructura de listas de descripción (1.3.1).

        Un <dl> solo admite como hijos directos <dt>, <dd>, <div>, <script> y
        <template>. Cada grupo necesita al menos un <dt> y un <dd>; varios
        <dt>/<dd> seguidos son válidos. Un <dl> con rol explícito distinto de
        list/presentation/none no se juzga (mismo alcance que la referencia).
        """
        if not self._dl_stack:
            if tag == 'dl':
                role = (a.get('role') or '').strip().lower()
                hidden = self._hidden_stack[-1][0] or 'hidden' in a
                style = (a.get('style') or '').replace(' ', '').lower()
                skip = (role not in ('', 'list', 'presentation', 'none')
                        or hidden or 'display:none' in style
                        or 'visibility:hidden' in style)
                ctx = {'skip': skip, 'group_dt': False, 'group_dd': False,
                       'dt_attrs': a}
                self._dl_stack.append(ctx)
                if not skip and self._dl_effective_parent() == 'dl':
                    # <dl> no puede ser hijo directo de otro <dl>
                    self._dl_bad_add(a)
            elif tag in ('dt', 'dd'):
                self._dl_bad_add(a)
            return

        ctx = self._dl_stack[-1]
        if ctx['skip']:
            if tag == 'dl':
                self._dl_stack.append({'skip': True, 'group_dt': False,
                                       'group_dd': False, 'dt_attrs': a})
            return
        if tag == 'div' and self._dl_effective_parent() == 'dl':
            self._dl_stack.append({'skip': False, 'group_dt': False,
                                   'group_dd': False, 'dt_attrs': a, 'wrapper_attrs': a})
            return
        # div ENCAJADO dentro del wrapper: el content model de <dl> solo
        # admite UN nivel de div envolvente (hijos directos: dt, dd, div,
        # script, template). El pase renderizado ya lo acusa: alineado
        if tag == 'div' and self._dl_stack and not self._dl_stack[-1].get('skip')                 and self._dl_effective_parent() == 'div':
            self._dl_bad_add(a)
            self._dl_stack.append({'skip': False, 'group_dt': False,
                                   'group_dd': False, 'dt_attrs': a})
            return
        # hijo directo de <dl>: solo los permitidos
        if self._dl_effective_parent() == 'dl' \
                and tag not in ('dt', 'dd', 'div', 'script', 'template'):
            self._dl_bad_add(a)
        if tag == 'dl':
            role = (a.get('role') or '').strip().lower()
            skip = role not in ('', 'list', 'presentation', 'none')
            self._dl_stack.append({'skip': skip, 'group_dt': False,
                                   'group_dd': False, 'dt_attrs': a})
            return
        if tag not in ('dt', 'dd'):
            return
        if not self._dl_parent_ok():
            self._dl_bad_add(a)
            return
        if tag == 'dt':
            # Varios términos consecutivos comparten las descripciones del grupo.
            if not ctx['group_dt'] or ctx['group_dd']:
                ctx['dt_attrs'] = a
            ctx['group_dt'] = True
            ctx['group_dd'] = False
        else:
            if not ctx['group_dt']:
                self._dl_bad_add(a)
            ctx['group_dd'] = True

    def _dl_end(self):
        if not self._dl_stack:
            return
        ctx = self._dl_stack.pop()
        if not ctx['skip'] and ctx['group_dt'] and not ctx['group_dd']:
            self._dl_bad_add(ctx['dt_attrs'])

    def handle_starttag(self, tag, attrs):
        # atributos DUPLICADOS: gana el PRIMERO (spec HTML: los repetidos se
        # descartan) — dict(attrs) dejaría ganar al último y <img alt="x" alt="">
        # pasaría por decorativa
        a = {}
        for _k, _v in attrs:
            if _k not in a:
                a[_k] = _v
        if not self._in_template and (tag in ('dl', 'dt', 'dd') or self._dl_stack):
            self._dl_start(tag, a)
        self.elements += 1
        # delegación de eventos: un control interactivo REAL dentro de un
        # candidato a «click no enfocable» lo exime (wrapper de analytics
        # sobre un <button> real). «Interactivo» exige OPERABILIDAD: un <a>
        # SIN href no recibe foco, un input hidden/disabled tampoco, y el
        # contenido de <template> es inerte — ninguno salva al wrapper
        if self._stray_pend and not self._in_template:
            _ti_mark = (a.get('tabindex') or '').strip()
            _rolemark = (a.get('role') or '').strip().lower() in ('button', 'link')
            _nav = (tag == 'a' and bool((a.get('href') or '').strip()))
            _native = (tag in ('button', 'summary', 'select', 'textarea')
                       or _nav
                       or (tag == 'input' and (a.get('type') or 'text').lower() != 'hidden'
                           and 'disabled' not in a))
            if _native or _rolemark \
                    or (_ti_mark.isdecimal() and int(_ti_mark) >= 0):
                for _sp in self._stray_pend:
                    _sp[3] = True
        self._elem_paths[id(a)] = self._paths.start(tag)
        anchor = _stable_anchor(a)
        if anchor:
            self._path_anchors[self._paths.format(self._elem_paths[id(a)])] = anchor
        # rasgos estructurales para el scope de aplicabilidad (a11yscope):
        # evidencia POSITIVA — cero <video> habilita proponer 1.2.x como no
        # aplicable; la ausencia de señal jamás cuenta como ausencia de
        # contenido. input type=hidden no es un campo visible.
        if tag in self.FEATURE_TAGS:
            if tag == 'input' and (a.get('type') or '').strip().lower() == 'hidden':
                pass
            else:
                self.features[tag] = self.features.get(tag, 0) + 1
        if a.get('id') and not self._in_template:
            # ids dentro de <template> no existen: ni dup_ids ni refs rotas
            self.ids[a['id']] = self.ids.get(a['id'], 0) + 1
            self._id_tag[a['id']] = (tag, 'popover' in a)
        if self.root_tag is None:
            self.root_tag = tag
        # visibilidad heredada para accname y enfocabilidad: aria-hidden se
        # hereda y aria-hidden="false" RE-ACTIVA el subárbol; hidden y
        # display:none/visibility:hidden ocultan sin re-activación
        _style = (a.get('style') or '').replace(' ', '').lower()
        _inh, _inh_aria = self._hidden_stack[-1]
        _ah_val = (a.get('aria-hidden') or '').strip().lower()
        _hidden_aria = _inh_aria
        if _ah_val == 'true':
            _hidden_aria = True
        elif _ah_val == 'false':
            _hidden_aria = False
        # inert (4ª pasada): el subtroke queda no interactivo Y fuera del
        # árbol de accesibilidad — un botón dentro de inert JAMÁS es enfocable
        _hidden = _inh or 'hidden' in a or 'display:none' in _style \
            or 'visibility:hidden' in _style or _hidden_aria or 'inert' in a
        # <template> es contenido INERTE (spec HTML): no renderiza, no recibe
        # foco, sus ids no existen — se audita como oculto y los colectores
        # que no consultan _hidden llevan guardia explícita
        if self._in_template:
            _hidden = True
        if a.get('id') and _hidden:
            self._hidden_ids.add(a['id'])
        parent_context = self._el_stack[-1][3] if self._el_stack else None
        role = _explicit_role(a) or ''
        context = parent_context
        if not _hidden and tag != 'template':
            if role in _ROLE_PARENTS:
                self._role_ctx_pending.append((a, role, parent_context))
            effective_role = role or _implicit_context(tag, a)
            # nodo del árbol de accesibilidad: lo tiene el elemento con rol, id u
            # aria-owns, y también el genérico EXPUESTO (aria-* global, tabindex):
            # sus hijos ya no son hijos del ancestro (ACT ff89c9)
            if effective_role or a.get('id') or a.get('aria-owns') \
                    or _ctx_opaque(tag, a, effective_role):
                context = _RoleContext(effective_role, a.get('id'), parent_context)
                context.opaque = _ctx_opaque(tag, a, effective_role)
                if a.get('id'):
                    # contexto de los HIJOS del elemento con ese id: decide a qué
                    # árbol llega lo que un script inyecta en su raíz sombra
                    self._ctx_of_id.setdefault(a['id'], (context, a))
                for owned_id in (a.get('aria-owns') or '').split():
                    if owned_id != context.element_id:
                        self._owned_by.setdefault(owned_id, context)
        if tag not in _VOID:
            self._depth += 1
            self._hidden_stack.append((_hidden, _hidden_aria))
            self._css_hidden_stack.append('hidden' in a or 'display:none' in _style
                                          or 'visibility:hidden' in _style
                                          or self._css_hidden_stack[-1])
            self._visual_hidden_stack.append(
                self._visual_hidden_stack[-1]
                or bool(self._RE_HIDDEN_STYLE.search(a.get('style') or '')))
            self._ah_true_stack.append(_ah_val == 'true')
            if _ah_val == 'true':
                self._ah_true_depth += 1
            if 'inert' in a:
                self._inert_depth += 1
            if a.get('id'):
                self._open_ids.append((a['id'], self._depth))
            self._el_stack.append((tag, a, [], context))
            if _hidden:
                # marcos ocultos: su texto no sube a ningún candidato de
                # nombre prohibido (un lector no lo ve; un .sr-only sí,
                # porque el recorte NO entra en _hidden)
                self._hidden_frames.add(id(a))
            if tag == 'nav' and a.get('id'):
                self._nav_ids.add(a['id'])
            if a.get('onclick'):
                self._toggle_onclicks.append(a['onclick'])
        image_input = tag == 'input' and (a.get('type') or '').strip().lower() == 'image'
        style = a.get('style') or ''
        if (tag in ('img', 'canvas', 'svg', 'object') or image_input
                or (tag == 'image' and self._svg_depth) or 'background' in style.lower()):
            # oráculo semiautomático (ACT qt1vmo / 0va7u6): candidatos en crudo,
            # la decisión de nombre es POST-parse (_oracle_questions). rendered =
            # dibujado en pantalla (hidden, display:none, template fuera;
            # aria-hidden NO cuenta: la imagen se ve aunque el árbol la ignore)
            self.oracle_images.append(
                (tag, a, _hidden,
                 not (self._css_hidden_stack[-1] or self._in_template
                      or 'hidden' in a or 'display:none' in _style
                      or 'visibility:hidden' in _style or self._class_hides('hidden')
                      or self._hidden_cls_set.intersection((a.get('class') or '').split())),
                 any((_fr[1].get('aria-label') or '').strip()
                     or (_fr[1].get('aria-labelledby') or '').strip()
                     for _fr in (self._el_stack if tag in _VOID else self._el_stack[:-1]))))
        if tag in ('meter', 'output', 'progress'):
            # elementos etiquetables (HTML, igual que input, select, textarea y
            # button): un <label> que los envuelve sí lo está etiquetando
            self._field_note()
        if tag == 'template':
            self._in_template += 1
        elif tag == 'svg':
            self._svg_depth += 1
            # svg hijo de un control: su aria-label/aria-labelledby/<title>
            # aporta al nombre del control (accname 2F.ii: name-from-content
            # incluye el nombre accesible de cada descendiente — Chrome y
            # Firefox nombran «Submit Search» al botón-buscador del W3C WAI
            # así). aria-hidden en el svg lo excluye (icono decorativo).
            if self._ctrl and not _hidden \
                    and (a.get('aria-label') or a.get('aria-labelledby')) \
                    and (a.get('aria-hidden') or '').strip().lower() != 'true':
                self._ctrl[-1]['img_attrs'].append(a)
            # y los ROLES sobre el propio svg: svg[role=img] sin nombre ES un
            # 1.1.1 (ACT 23a2a8); svg[role=button] exige nombre+tabindex.
            # svg[role=img] entra en imgs_all UNA vez, por la rama genérica
            # `_role_v == 'img'` (la segunda cadena de elifs sí llega al svg):
            # NO añadirlo también aquí — se contaba dos veces en img_no_alt
            _svg_role = (a.get('role') or '').strip().lower()
            if not self._in_template:
                if _svg_role in ('button', 'link'):
                    self._ctrl.append({'tag': tag, 'attrs': a, 'text': [],
                                       'text_visible': [], 'inner_img': False,
                                       'img_attrs': [], 'hidden': _hidden,
                                       'depth': self._depth, 'kind': 'role:' + _svg_role})
                    if 'tabindex' not in a and not _hidden:
                        self.role_no_tabindex.append(f'{tag}[role={_svg_role}]')
                        self.role_no_tabindex_elems.append(a)
        elif tag == 'html':
            self.saw_html = True
            self.lang = (a.get('lang') or '').strip()
            # (subtag, es_idioma_base) del primer subtag inválido, o None.
            # Vacío o solo espacios no declara idioma: es lang_missing, que es
            # lo que espera b5c3f8
            self.lang_error = None if not self.lang else _lang_bad_subtag(self.lang)
            if self.lang_error and not self.lang_error[1]:
                self.lang_region_invalid = self.lang
        elif tag == 'body':
            self.saw_body = True
        elif tag == 'title' and not self._in_template and self._svg_depth == 0:
            # TODOS los <title> se acumulan en orden de documento: decide el
            # PRIMERO (modelo de ACT 2779a5: head vacío + body con texto falla;
            # title solo en body pasa; los de <template> son inertes). El
            # <title> de un <svg> es el NOMBRE del svg (accname): otra vía.
            self._in_title = True
        elif tag == 'title' and self._svg_depth > 0 and not self._in_template:
            self._in_svg_title = True
            self._svg_title_buf = []
        elif tag == 'script':
            self._in_script = True
            if a.get('src'):
                self._script_srcs.append(a['src'])
        elif tag == 'style':
            self._in_style = True
        elif tag == 'link':
            if (a.get('rel') or '').lower() == 'stylesheet' and a.get('href'):
                self._icon_links.append(a['href'])
        elif tag == 'canvas':
            # attrs ahora; el texto de reserva se recoge en el endtag (pop)
            self.canvas_hidden[id(a)] = _hidden
        elif tag == 'meta':
            if (a.get('name') or '').lower() == 'viewport':
                # el ÚLTIMO content decide (así se consume): su elem también
                self.viewport = (a.get('content') or '')
                self._viewport_elem = a
            elif (a.get('http-equiv') or '').lower() == 'refresh':
                self.meta_refresh = (a.get('content') or '')
                self.meta_refreshes.append((a.get('content') or ''))
                self._meta_refresh_elems.append(a)
        elif tag == 'img':
            # la decisión de nombre es POST-parse (nombre accesible = alt u
            # otras fuentes; presentación/none y hiddens quedan fuera)
            self.imgs_all.append((a, _hidden))
            alt = (a.get('alt') or '').strip()
            # una imagen oculta (aria-hidden, display:none…) NO aporta nombre
            # al control: accname la excluye del contenido
            if self._ctrl and not _hidden:
                # la imagen interna aporta SU nombre completo al control
                # (alt, aria-label, title, labelledby — resuelto post-parse)
                self._ctrl[-1]['img_attrs'].append(a)
            if a.get('id') and alt and not self._in_template:
                # el alt de una img ES su nombre accesible: un aria-labelledby
                # que apunte a esta img resuelve al alt (accname), no a ''
                self._id_text_parts.setdefault(a['id'], []).append(alt)
            if alt and not _hidden:
                # el alt SE LEE: cuenta como texto bajo el lang de su
                # contexto (de46e4 — una img con alt es contenido textual)
                self._effective_lang_check()
            if self._heading_level is not None and not _hidden \
                    and (a.get('role') or '').strip().lower() not in ('presentation', 'none'):
                # nombre de la imagen (alt u otras fuentes) alimenta al
                # encabezado — salvo presentación/none u oculta (ffd0e9).
                # NOTA: una img DENTRO de un heading no es evidencia de
                # «imagen de texto» (1.4.5 exime logotipos; un gráfico de
                # datos no es texto) — solo el alt kilométrico sigue siendo
                # señal de revisión
                _nom_img = alt or (a.get('aria-label') or '').strip() \
                    or (a.get('title') or '').strip()
                if _nom_img:
                    self._heading_text.append(_nom_img)
            if len(alt) > 120:
                # solo el DATO (longitud del alt): el texto lo redacta la
                # emisión con el catálogo, en el idioma del informe
                self.images_of_text.append(len(alt))
        elif tag == 'object':
            # attrs ahora; el texto de reserva y la decisión de nombre (ACT
            # 8fc3b6) en el endtag y post-parse, como el canvas
            self.object_hidden[id(a)] = _hidden
            self._object_depth += 1
        elif tag == 'iframe':
            self.iframes_all.append((a, _hidden))
        elif tag == 'nav':
            self._in_nav += 1
        elif tag in _CONTROLS:
            # un <label> que ENVUELVE un botón lo está etiquetando: los botones
            # son elementos etiquetables (HTML, categoría «labelable»)
            if tag == 'button':
                self._field_note()
            # Enlace no interactivo (ancla pura sin href): no se audita.
            if tag == 'a' and not (a.get('href') or '').strip():
                if (a.get('role') or '').strip().lower() == 'menuitem':
                    # …salvo que declare role=menuitem: es un control por rol y
                    # exige nombre accesible (ACT m6b1q3), como cualquier elemento
                    self._ctrl.append({'tag': tag, 'attrs': a, 'text': [], 'text_visible': [],
                                       'inner_img': False, 'img_attrs': [], 'hidden': _hidden,
                                       'depth': self._depth, 'kind': 'role:menuitem'})
            else:
                self._ctrl.append({'tag': tag, 'attrs': a, 'text': [], 'text_visible': [],
                                   'inner_img': False,
                                   'img_attrs': [], 'hidden': _hidden,
                                   # <summary> que no es el botón de un details:
                                   # no es control, no se le exige nombre (ACT 2t702h)
                                   'unnamed_ok': tag == 'summary'
                                   and not self._summary_is_details_summary(a)})
                href = (a.get('href') or '').strip()
                if self._in_nav and href and not href.startswith('#'):
                    _nv = href.split('#')[0].rstrip('/')
                    if _nv not in self.nav_hrefs:
                        self.nav_hrefs.append(_nv)
                if href and re.search(r'help|contact|support|ayuda|contacto|soporte|asistencia',
                                      href, re.I):
                    # 3.2.6 juzga el ORDEN relativo de la ayuda repetida: lista
                    # ordenada y sin repetidos (un set perdía el orden)
                    _hp = href.split('#')[0].rstrip('/')
                    if _hp not in self.help_hrefs:
                        self.help_hrefs.append(_hp)
                if href and re.search(r'sitemap|site-map|mapa-del-sitio|mapa_web|mapaweb', href, re.I):
                    self.has_sitemap = True
                # 2.4.5 (G161): un ENLACE a la página de búsqueda también es una
                # vía — antes solo contaban <input type=search> y el landmark
                # search, y el buscador enlazado desde el menú no existía.
                # Solo una ruta RELATIVA A LA RAÍZ del propio sitio: un enlace
                # a un buscador externo (https://…/buscar/, //host/buscar) no
                # es una vía del sitio que se audita.
                if href and href.startswith('/') and not href.startswith('//') and re.search(
                        r'/(?:search|buscar|busqueda|b[uú]squeda|recherche)(?:[/?#]|$)',
                        href, re.I):
                    self.has_search = True
                # 2.4.5 vía adicional (4ª pasada, afinada 7ª): un índice/TOC
                # o bloque de relacionados SON formas de encontrar páginas —
                # por SUBCADENA en el último segmento: los límites de palabra
                # con puntuación dejaban fuera /blog/index.php, /articulos-relacionados
                if href:
                    _seg = href.split('#')[0].rstrip('/').split('/')[-1].lower()
                    if re.search(r'index|ind[ií]ce|contents|\btoc\b|related|relacionad|ver-tambien|see-also|sobre-este|more-like|similares|etiquetas|tags\b|categorias|categories|archivo|archive',
                                 _seg):
                        self.has_index = True
        elif tag == 'input':
            self._field_note()
            kind = (a.get('type') or 'text').lower()
            if kind == 'password':
                self._form_auth = True   # 3.3.8: form con password = autenticación
            if kind == 'image':
                self.inputs_image.append((a, _hidden))
            elif kind in ('submit', 'button', 'reset'):
                # decisión de nombre post-parse: el value es el nombre de un
                # input de botón (submit y reset tienen etiqueta por defecto
                # salvo que el value venga vacío)
                self.controls_raw.append((f'input:{kind}', a, '', [], _hidden))
            if kind == 'search' or re.search(r'search|busqueda|b[uú]squeda', (a.get('name') or '') + (a.get('id') or ''), re.I):
                self.has_search = True
            if kind in _FIELDS:
                if self._wrap_labels(a):
                    self._fields_in_label.append(id(a))
                self.fields_raw.append((tag, kind, a, self._wrap_labels(a), _hidden))
                # 1.3.5 aplicabilidad y cobertura por SEPARADO (4ª pasada):
                # type=email asumía «dato de la persona usuaria» aunque fuera
                # el correo del DESTINATARIO, y autocomplete=off daba la
                # condición por cubierta — off/on no identifican propósito
                _recipient = re.search(
                    r'(?<![a-z0-9])(to|recipient|destinatari[oa]s?|destino|friend|amigo)(?![a-z0-9])',
                    ((a.get('name') or '') + ' ' + (a.get('id') or '')), re.I)
                _tok_ac = (a.get('autocomplete') or '').strip().lower()
                _covered = bool(_tok_ac) and _tok_ac not in ('off', 'on')
                if (not _covered) and kind != 'search' and not _recipient and (
                        kind in ('email', 'tel', 'password')
                        or _PERSONAL_DATA.search((a.get('name') or '') + ' ' + (a.get('id') or ''))):
                    self.missing_autocomplete.append(f'input type={kind} name={a.get("name") or "?"}'[:44])
                    self.autocomplete_elems.append(a)
        if tag == 'input' and 'autocomplete' in a and 'disabled' not in a \
                and (a.get('aria-disabled') or '').strip().lower() != 'true' and not _hidden:
            # ABNF exacta de la regla ACT 73f2c2 (HTML autofill): [section-*]?
            # [shipping|billing]? [home|work|mobile|fax|pager — solo si el
            # siguiente es email/impp/tel/tel-*]? campo [webauthn]? — los
            # campos disabled u hiddens quedan fuera (aplicabilidad)
            _toks = [t.lower() for t in (a['autocomplete'] or '').split()]
            _mal = None
            if not (_toks == ['on'] or _toks == ['off']):
                _i = 0
                if _toks and _SECTION.match(_toks[0]):
                    _i = 1
                if len(_toks) > _i and _toks[_i] in _MOD_ADDRESS:
                    _i += 1
                if len(_toks) > _i and _toks[_i] in _MOD_CONTACT:
                    if len(_toks) > _i + 1 and _toks[_i + 1].split(':')[-1] in _FIELDS_AFTER_CONTACT:
                        _i += 1
                    else:
                        _mal = _toks[_i]      # «work photo»: contacto exige su campo pegado
                if _mal is None:
                    _remainder = _toks[_i:]
                    if not _remainder or _remainder[0].split(':')[-1] not in _AUTOFILL_FIELDS:
                        _mal = _remainder[0] if _remainder else (_toks or [None])[0]
                    elif len(_remainder) == 2 and _remainder[1] != 'webauthn':
                        _mal = _remainder[1]
                    elif len(_remainder) > 2:
                        _mal = _remainder[1]
                    if _mal is None and _remainder:
                        # 1.3.5 propósito contradicho: el type y el token de
                        # autocomplete de familias de dato distintas (determinista:
                        # type=email + postal-code SIEMPRE es error; type=email +
                        # username es el login por correo y queda exento)
                        _contra = _AUTOCOMPLETE_CONTRA.get(kind or 'text')
                        if _contra and _remainder[0].split(':')[-1] in _contra:
                            self.autocomplete_mismatch.append(
                                f'type={kind} autocomplete="{(a.get("autocomplete") or "")[:20]}"'[:56])
            if _mal:
                self.autocomplete_invalid.append(
                    f'{_mal} (input name={a.get("name") or "?"})'[:60])
        elif tag in ('select', 'textarea'):
            self._field_note()
            if self._wrap_labels(a):
                self._fields_in_label.append(id(a))
            self.fields_raw.append((tag, tag, a, self._wrap_labels(a), _hidden))
        elif tag == 'label':
            self._label_depth += 1
            self._label_text_current = []
            self._fields_in_label = []   # campos que ESTE label envuelve
            self._labels_stack.append(False)
            self._label_elem_stack.append(a)
            self._label_for_stack.append(a.get('for') or None)
            self._label_visible_stack.append(not _hidden)
            if a.get('for'):
                self._labels_for[a['for']] = self._labels_for.get(a['for'], 0) + 1
                if self._labels_for[a['for']] > 1:
                    self.labels_for_dups[a['for']] = self._labels_for[a['for']]
                self._labels_stack[-1] = True
                self._label_for_pend.append((a, a['for']))
        elif tag == 'marquee':
            self.mobiles.append('<marquee>')
        elif tag == 'blink':
            self.mobiles.append('<blink>')
        elif tag == 'track':
            # sin kind (o kind vacío/None), el valor por defecto del spec HTML
            # es «subtitles» — cuenta como captions (no exigir el atributo).
            # SOLO dentro de un <video>: un track huérfano (o en <template>)
            # jamás acredita captions de un vídeo que no es suyo
            kind = (a.get('kind') or 'subtitles').lower()
            if self._video_caps_stack and not self._in_template:
                if kind == 'descriptions':
                    self._video_caps_stack[-1][2] = True
                elif kind in ('captions', 'subtitles'):
                    self._video_caps_stack[-1][1] = True
            if self._audio_stack:
                self._audio_stack[-1][1] = True
        elif tag in ('video', 'audio'):
            if tag == 'video' and 'muted' not in a:
                # muted = el hero de fondo sin pista audible: 1.2.2/1.2.3
                # aplican a vídeo CON audio — no se exige track a lo inaudible
                self.videos += 1
                self._in_video = True
                self._video_caps_stack.append([a, False, False])
            # 1.2.1: audio con reproductor visible — necesita pista asociada
            # o descripción (transcripción). La decisión es del endtag.
            if tag == 'audio' and 'controls' in a:
                self._audio_stack.append([a, False])
            # 1.4.2 aplica a audio QUE SUENA sin control: muted = nada audible;
            # controls = el usuario puede pararlo — ambos pasan (el hero-video
            # muted de toda landing no es un fallo de Audio Control)
            if 'autoplay' in a and 'muted' not in a and 'controls' not in a \
                    and not self._in_template:
                self.media_autoplay += 1
                self.media_autoplay_elems.append(a)
        elif tag in ('ul', 'ol'):
            self._list_depth += 1
        elif tag == 'li':
            self._li_depth += 1
        if tag == 'br' and self._p_bullets is not None and not self._in_template:
            self._p_brs += 1
        if tag == 'p' and not self._in_template:
            self._p_bullets = 0
            self._p_brs = 0
        if tag == 'table':
            counted = not self._in_template and (
                (a.get('role') or '').strip().lower() not in ('presentation', 'none'))
            self._table_stack.append(_Table(a, counted, _hidden))
            self.tables += int(counted)
        elif tag in ('tr', 'thead', 'tbody', 'tfoot') and self._table_stack and not self._in_template:
            table = self._table_stack[-1]
            table.finish_row()
            if tag == 'tr':
                table.row_number += 1
            else:
                table.active_row_span_end = 0
        elif tag in ('th', 'td', 'caption') and self._table_stack and not self._in_template:
            table = self._table_stack[-1]
            if table.counted:
                if tag == 'caption':
                    table.data = True
                else:
                    table.has_th |= tag == 'th'
                    if table.headers_apply and not _hidden:
                        table.add_visible_cell(tag == 'th', a)
                    if tag == 'td' and ('scope' in a or 'headers' in a):
                        table.data = True
                    cell_id = a.get('id')
                    role = (a.get('role') or '').strip().lower()
                    if cell_id and (tag == 'th' or role in ('columnheader', 'rowheader')):
                        table.header_ids.add(cell_id)
                        if not _hidden:
                            table.visible_header_ids.add(cell_id)
                    if (a.get('headers') or '').strip(' \t\n\f\r'):
                        table.references.append((a, _hidden))
        elif tag == 'main' or (a.get('role') or '').lower() == 'main':
            self.hay_main = True
            if a.get('id'):
                self._landmark_ids.add(a['id'])
        elif tag not in _CONTROLS + ('input', 'select', 'textarea', 'label', 'option',
                                      'video', 'audio', 'details', 'summary'):
            _role_v = (a.get('role') or '').strip().lower()
            if _role_v in ('group', 'radiogroup') and not self._in_template:
                # grupo con nombre accesible = alternativa legítima al fieldset
                # (técnica ARIA de H71): se computa al abrir, se cierra en endtag
                if a.get('aria-label') or a.get('aria-labelledby'):
                    self._group_role_depth += 1
            if _role_v in _ROLE_FIELDS and _role_v not in ('none', 'presentation'):
                if a.get('id'):
                    self._role_field_ids.add(a['id'])
                # campos por rol (textbox, searchbox…): mismos requisitos de
                # nombre — pero un <label> envolvente NO los etiqueta: el
                # label solo asocia con elementos LABELABLE (input, select,
                # textarea…), un div con role no lo es (e086e5)
                self._field_note()
                self.fields_raw.append((tag, 'role:' + _role_v, a, False, _hidden))
            elif _role_v in ('button', 'link', 'menuitem') or _role_v in _NAME_REQUIRED_CONTROLS:
                # controles por rol: también necesitan nombre (97a4e1, m6b1q3) —
                # entran en la pila de controles para recoger su texto interno
                self._ctrl.append({'tag': tag, 'attrs': a, 'text': [], 'text_visible': [],
                                   'inner_img': False,
                                   'img_attrs': [], 'hidden': _hidden, 'depth': self._depth,
                                   'kind': 'role:' + _role_v,
                                   'author_only': _role_v in _AUTHOR_ONLY_NAME})
                # 2.1.1: un rol interactivo en tag NO enfocable de nacimiento
                # exige tabindex — sin él el control es inalcanzable por
                # teclado (el JS podría añadirlo en runtime: señal de revisión,
                # el pase rendered confirma). Los <template> son inertes.
                if _role_v in ('button', 'link') and 'tabindex' not in a and not _hidden:
                    self.role_no_tabindex.append(f'{tag}[role={_role_v}]')
                    self.role_no_tabindex_elems.append(a)
            elif _role_v == 'img' and tag != 'img':
                # div[role=img] con imagen de fondo: también necesita nombre (23a2a8)
                self.imgs_all.append((a, _hidden))
            elif _role_v in _SVG_NAMED_ROLES - {'img'} and self._svg_depth and tag != 'use' \
                    and not any(_fr[0] in _SVG_UNRENDERED for _fr in self._el_stack):
                # elemento SVG con rol explícito graphics-document/graphics-symbol:
                # mismo nombre exigido que svg[role=img] (ACT 7d6734). Lo que
                # cuelga de defs/symbol/pattern… no se renderiza y queda fuera;
                # <use> puede heredar el <title> del símbolo referenciado: no se
                # sabe sin resolver el href, no se acusa
                self.imgs_all.append((a, _hidden))
            if a.get('onclick') and _role_v not in ('button', 'link') \
                    and 'tabindex' not in a and not self._in_template:
                # candidato a «click no enfocable»: se CONFIRMA al cerrar salvo
                # que el subárbol contenga un control nativo (delegación de
                # eventos / wrappers de analytics sobre un <button> real)
                if tag in _VOID:
                    self.stray_clicks.append(tag)
                    self.stray_click_elems.append(a)
                else:
                    self._stray_pend.append([tag, a, self._depth, False])
        # v3.9: 2.5.2 sospecha de activación en down-event — PERO solo si el
        # elemento no completa en up (onclick/onpointerup/onmouseup presentes):
        # un mousedown de arrastre/selección con click normal NO es down-event
        if not self._in_template:
            for _de in ('onmousedown', 'ontouchstart', 'onpointerdown'):
                if a.get(_de):
                    if not (a.get('onclick') or a.get('onpointerup') or a.get('onmouseup')):
                        self.down_events.append(f'{tag}[{_de}]')
                    break
        # v3.12: 2.2.2 inline looping animation
        style = a.get('style') or ''
        if 'animation' in style and 'infinite' in style:
            self.mobiles.append(f'{tag}[style animation…infinite]')
        # v3.12: 2.5.1 gesture without click alternative (attribute-level hint)
        if a.get('ontouchmove') or a.get('ondrag'):
            if not (a.get('onclick') or tag in ('input', 'button', 'a')):
                self.gestures.append(f'{tag}[{list(a)[0] if a else ""}]')
        # 2.1.1: onfocus="blur()" — el control se quita a sí mismo el foco
        # en cuanto el teclado lo deja ahí: inalcanzable por teclado. El
        # caso exacto que el scanner de GitHub no caza (issue 288 suyo).
        _of = (a.get('onfocus') or '')
        if 'blur' in _of.lower():
            self.focus_blur.append(f'<{tag} onfocus="{_of[:30]}">')
            self.focus_blur_elems.append(a)
        # forms: placeholder-only, required sin indicio, financial
        if tag == 'form':
            self._form_depth += 1
            self._financial_form = False
            self._confirm_form = False
            self._form_captchas = []
            action = (a.get('action') or '').lower() + (a.get('id') or '').lower()
            if re.search(r'pay|purchase|checkout|buy|order|contract|legal|billing',
                         action, re.I):
                self._financial_form = True
            if re.search(r'login|log-in|signin|sign-in|auth|session|sso|register|'
                         r'registro|acces|password', action, re.I):
                self._form_auth = True
        if tag in ('input', 'textarea') and a.get('placeholder') \
                and not (a.get('aria-label') or a.get('aria-labelledby')):
            # candidato a placeholder-only: se confirma POST-parse (un
            # <label for> con su id le da nombre real y lo retira)
            self._placeholder_candidates.append((tag, a, self._wrap_labels(a), _hidden))
        if not self._in_template:
            _kind_f = ((a.get('type') or 'text').strip().lower()
                       if tag == 'input' else tag)
            # 3.3.2 required sin indicación — en TODO campo, con o sin
            # placeholder: la decisión es POST-parse, porque el «*» puede vivir
            # en el texto del <label for> (declarado después del campo)
            _is_required = 'required' in a \
                or (a.get('aria-required') or '').strip().lower() == 'true'
            if tag in ('input', 'select', 'textarea') and _is_required \
                    and _kind_f not in ('submit', 'button', 'reset', 'hidden',
                                        'image'):
                self._required_pend.append((tag, a))
            # 1.3.1: grupo de radios (mismo name, ≥2). El cierre es POST-parse:
            # hace falta fieldset O un grupo ARIA con nombre (H71 / ARIA17)
            if _kind_f == 'radio' and (a.get('name') or '').strip():
                nm = a['name']
                self._radio_group[nm] = self._radio_group.get(nm, 0) + 1
                # vale con UNO del grupo dentro: un fieldset que deja radios
                # fuera es raro, y acusarlo era un falso positivo
                if self._fieldset_depth > 0:
                    self._radio_in_fieldset.add(nm)
                if self._group_role_depth > 0:
                    self._radio_in_group.add(nm)
        if tag == 'fieldset':
            self._fieldset_depth += 1
        if tag in ('button', 'input'):
            val = (a.get('value') or a.get('data-action') or '').lower()
            if re.search(r'confirm|verificar|review|revisar|accept|aceptar', val):
                self._confirm_form = True
            # checkbox de términos
        if tag == 'input' and a.get('type') == 'checkbox':
            nm = (a.get('name') or '').lower()
            # el patrón español más común («confirmo», «revisado») era
            # invisible para un regex anglocéntrico: una casilla de
            # confirmación/revisión ES un paso de revisión (3.3.4)
            if re.search(r'terms|accept|agree|terminos|aceptar|legal|privacy'
                         r'|confirm|revisado|revisar', nm):
                self._confirm_form = True
        if a.get('draggable') and (a.get('draggable') or '').lower() != 'false':
            if not a.get('onclick') and tag not in ('input', 'button'):
                self.drag_handlers.append(f'{tag}[draggable]')
        if a.get('aria-live') or (a.get('role') or '').lower() in ('status', 'alert', 'log'):
            # 4.1.3: región viva OCULTA. Oculta no anuncia en ninguna
            # combinación AT medida por las matrices públicas de soporte; si
            # recibe contenido antes de mostrarse, el cambio es silencio.
            # aria-live="off" es el autor diciendo «no anuncies esto».
            if not self._in_template and _hidden \
                    and (a.get('aria-live') or '').strip().lower() != 'off' \
                    and len(self.live_hidden) < 6:
                _lr = (a.get('role') or 'aria-live=' + (a.get('aria-live') or '').strip())
                self.live_hidden.append(tag + '[' + _lr + ']')
                self.live_hidden_elems.append(a)
            if not self._in_template:
                self.status_regions += 1
        # 1.3.1: aria-hidden="true" en el documento entero — la página
        # desaparece del árbol de accesibilidad (resto de depuración casi
        # siempre). "until-found" es legal: contenido revelable.
        if tag in ('html', 'body') and (a.get('aria-hidden') or '').strip() == 'true':
            self.aria_hidden_doc = tag
        # 4.1.2: popovertarget solo actúa en button/input; en cualquier otro
        # elemento la invocación declarativa jamás dispara. Con onclick el
        # autor puede abrir el popover por JS: fuera.
        if 'popovertarget' in a and tag not in ('button', 'input') \
                and not a.get('onclick') and not self._in_template \
                and len(self.popover_targets_bad) < 6:
            self.popover_targets_bad.append(a)
        # 4.1.2: diálogo sin nombre. Al CONTRARIO que las regiones vivas, los
        # diálogos EXIGEN nombre accesible (aria-label/aria-labelledby/title;
        # NO se nombran por su contenido). Solo visibles: un dialog nativo
        # cerrado aún no está en el árbol. La decisión labelledby es POST-parse
        if not self._in_template and not _hidden \
                and ((a.get('role') or '').strip().lower() in ('dialog', 'alertdialog')
                     or (tag == 'dialog' and 'open' in a)) \
                and len(self._dialogs_pend) < 8:
            self._dialogs_pend.append(a)
        # 4.1.2: popover sin rol explícito se expone como generic al abrirse
        # (HTML-AAM): el usuario no sabe qué es. dialog popover es nativo.
        if 'popover' in a and tag not in ('dialog', 'select') \
                and not (a.get('role') or '').strip() \
                and not self._in_template and len(self.popovers_no_role) < 6:
            self.popovers_no_role.append(a)
        # 3.3.8: bloquear PEGAR en un campo de credencial obliga a escribir
        # la contraseña de memoria (test de función cognitiva); los gestores
        # pegan. Solo credenciales: el bloqueo en editores rich-text suele
        # ser sanitización, no un test.
        if tag in ('input', 'textarea') and a.get('onpaste') \
                and not self._in_template:
            _op = a['onpaste'].lower()
            _cred = 'password' in (
                (a.get('type') or '') + ' ' + (a.get('autocomplete') or '')
                + ' ' + (a.get('name') or '') + ' ' + (a.get('id') or '')
                + ' ' + (a.get('autocomplete') or '')).lower()
            if _cred and ('return false' in _op or 'preventdefault' in _op) \
                    and len(self.paste_blocks) < 6:
                self.paste_blocks.append(f'{tag}[{a.get("type", "")} onpaste]')
                self.paste_block_elems.append(a)
        # v3.12: 2.5.4 motion actuation handlers
        for _ma in ('ondeviceorientation', 'ondevicemotion'):
            if a.get(_ma):
                self.motions.append(f'{tag}[{_ma}]')
        # v3.12: 1.3.4 orientation lock hints (attribute/inline level)
        if tag == 'meta' and 'orientation' in (a.get('content') or '').lower() \
                and 'lock' in (a.get('content') or '').lower():
            self.orientation_locks.append('meta orientation lock')
        # v3.9: 3.3.8 captcha — SOLO dentro de un form de autenticación (la
        # decisión es del endtag del form: ahí se sabe si hubo password/login)
        if not self._in_template:
            for _v in (a.get('src') or '', a.get('href') or '', a.get('id') or ''):
                if re.search(r'recaptcha|hcaptcha|turnstile|captcha', _v, re.I):
                    self._form_captchas.append(f'{tag} {_v[:50]}')
                    break
            if (a.get('name') or '').lower().find('captcha') >= 0:
                self._form_captchas.append(f'input name={a["name"][:30]}')
        # v3.1/v3.3: validez ARIA (atributos, referencias y VALORES) — el
        # contenido de <template> es inerte: sus aria-* no existen en el DOM
        for _ar in _ARIA_IDREFS if not self._in_template else ():
            # aria-errormessage solo se consulta cuando el campo es inválido:
            # con aria-invalid="false" (o sin él) una referencia muerta no
            # estorba a nadie
            if _ar == 'aria-errormessage' and (a.get('aria-invalid') or '').strip().lower() != 'true':
                continue
            if a.get(_ar):
                self.aria_lists.append((_ar, tuple(a[_ar].split()), a))
        # referencias a OTROS elementos: un combobox apunta a su lista, un
        # propietario a lo que reubica. Se deciden al cierre del documento (la
        # referencia puede ir por delante del elemento) y con matices:
        # aria-owns y aria-flowto bastan con que resuelva una sola; aria-controls
        # no exige nada con aria-expanded="false" ni con aria-haspopup (el panel
        # se crea al abrir)
        for _ar in _ARIA_LINK_REFS if not self._in_template else ():
            if a.get(_ar) and not (
                    _ar == 'aria-controls' and (
                        (a.get('aria-expanded') or '').strip().lower() == 'false'
                        or (a.get('aria-haspopup') or '').strip())):
                self.aria_links.extend((_ar, _ref, a) for _ref in a[_ar].split())
        for _ar, _val in a.items() if not self._in_template else ():
            if not _ar.startswith('aria-'):
                continue
            if _ar not in _ARIA_ATTRS and len(self.unknown_aria_attrs) < 12:
                # ACT 5f99a7: WAI-ARIA 1.2 no define el atributo (errata,
                # atributo de otro framework…): el navegador lo ignora
                self.unknown_aria_attrs.append(f'{_ar}="{(_val or "")[:24]}"')
                self.unknown_aria_elems.append(a)
            _val = (_val or '').strip().lower()
            if not _val:
                continue    # atributo sin valor: nada que validar (6a7281)
            _before = len(self.aria_values)
            if _ar in _ARIA_BOOL and _val not in ('true', 'false') \
                    and not (_val == 'mixed' and _ar in ('aria-pressed', 'aria-checked')) \
                    and not (_val == 'undefined' and _ar in _ARIA_BOOL_UNDEFINED):
                self.aria_values.append({'attr': _ar, 'val': _val, 'type': 'bool'})
            elif _ar in _ARIA_INT and not _INT_VALUE.fullmatch(_val):
                self.aria_values.append({'attr': _ar, 'val': _val, 'type': 'int'})
            elif _ar in _ARIA_INT and int(_val) < _ARIA_INT_MIN[_ar]:
                # nivel, posición, índice y extensión empiezan en 1; de los
                # totales solo -1 es «desconocido» (WAI-ARIA 1.2)
                self.aria_values.append({'attr': _ar, 'val': _val, 'type': 'min',
                                         'min': _ARIA_INT_MIN[_ar]})
            elif _ar in _ARIA_NUM:
                try:
                    float(_val)
                except ValueError:
                    self.aria_values.append({'attr': _ar, 'val': _val, 'type': 'num'})
            elif _ar in _ARIA_TOKEN_LISTS:
                # es una LISTA: cada token debe ser válido; una lista entera
                # válida nunca llega al caso genérico
                if any(_tk not in _ARIA_TOKENS[_ar] for _tk in _val.split()):
                    self.aria_values.append({'attr': _ar, 'val': _val, 'type': 'tokens',
                                             'valid_tokens': '/'.join(sorted(_ARIA_TOKENS[_ar]))})
            elif _ar in _ARIA_TOKENS and _val not in _ARIA_TOKENS[_ar]:
                self.aria_values.append({'attr': _ar, 'val': _val,
                                          'type': 'tokens',
                                          'valid_tokens': '/'.join(sorted(v for v in _ARIA_TOKENS[_ar] if v))})
            if len(self.aria_values) > _before:
                # un elemento por valor inválido: el informe lo localiza
                self.aria_value_elems.extend([a] * (len(self.aria_values) - _before))
        if a.get('role') and not self._in_template:
            # role admite LISTA de tokens con reserva: manda el PRIMER token
            # válido (role="foo button" es un botón). Sin ninguno el navegador
            # ignora el atributo y se acusa el primero; son roles desconocidos
            # también los abstractos, que la especificación prohíbe usar
            _role_raw = (a.get('role') or '').strip()
            if _role_raw:
                # role=" " llega como atributo presente pero sin tokens: nada
                # que acusar y nada que rompa (crash: _tokens[0] sin tokens)
                _tokens = _role_raw.lower().split()
                if not any(_role_known(_tk) for _tk in _tokens):
                    self.unknown_roles.append(_tokens[0])
                    if len(self.unknown_role_elems) < 400:
                        self.unknown_role_elems.append(a)
        # 4.1.2: aria-label o aria-labelledby en un elemento cuyo rol prohíbe
        # nombrarlo. Candidato aquí; la decisión es POST-parse (hace falta el
        # texto del elemento y el de sus referencias, que pueden ir después)
        if ((a.get('aria-label') or '').strip() or (a.get('aria-labelledby') or '').strip()) \
                and not self._in_template and not _hidden and not self._focus_hidden_class() \
                and len(self._name_proh_pend) < 400 \
                and _name_prohibited(tag, a, self._el_stack):
            self._name_proh_pend.append((tag, a))
            if tag not in _VOID:
                self._name_proh_open.add(id(a))
        # ── reglas ACT de roles (glosario: el rol explícito es el 1er token válido) ──
        # Lo oculto (hidden, display:none, aria-hidden, <template>) no está en el
        # árbol de accesibilidad: las reglas de roles no lo miran.
        _explicit = _explicit_role(a)
        _decorative = _explicit in ('none', 'presentation') or (
            tag == 'img' and _explicit is None and 'alt' in a and not (a.get('alt') or ''))
        if (_explicit or _decorative) and not self._in_template and not _hidden \
                and not self._focus_hidden_class():
            if _explicit in _ROLE_REQUIRED:
                # ACT 4e8ab6: el rol explícito exige sus estados y propiedades
                # (WAI-ARIA 1.2), salvo que el elemento ya tenga ese mismo rol
                # implícito: entonces mandan sus atributos nativos (un
                # input[type=range][role=slider] no necesita aria-valuenow) y la
                # regla no aplica. El separador solo exige valor si es enfocable.
                _applies = _implicit_role(tag, a) != _explicit \
                    and (_explicit != 'separator' or _is_focusable(tag, a))
                # aria-valuetext da el valor en palabras («3 minutos»): el
                # lector lo anuncia y aria-valuenow deja de faltar
                _missing = [prop for prop in _ROLE_REQUIRED[_explicit] if _applies
                            and not (a.get(prop) or '').strip()
                            and not (prop == 'aria-valuenow' and (a.get('aria-valuetext') or '').strip())
                            and not _HOST_PROVIDES.get(prop, _no_host_attr)(tag, a)]
                if _missing and len(self.roles_without_state) < 12:
                    self.roles_without_state.append(f'{tag}[role={_explicit}] ({", ".join(_missing)})')
                    self.roles_without_state_elems.append(a)
            if _decorative:
                # ACT 46ca7f: marcado como decorativo pero ENFOCABLE o con un aria-*
                # global → el navegador lo expone con su rol implícito (resolución
                # de conflictos de roles presentacionales).
                _globals = sorted(k for k in a if k in _ARIA_GLOBAL and (a[k] or '').strip())
                if (_globals or _in_tab_order(tag, a)) and len(self.decorative_exposed) < 12:
                    _tab = _tabindex_value(a)
                    _marks = _globals + (['tabindex'] if _tab is not None and _tab >= 0 else [])
                    self.decorative_exposed.append(
                        (f'{tag}[role={_explicit}]' if _explicit else f'{tag}[alt=""]')
                        + ('[' + ', '.join(_marks) + ']' if _marks else ''))
                    self.decorative_exposed_elems.append(a)
        # ACT 5c01ea: estado o propiedad ARIA que el rol del elemento no admite. Lo
        # oculto no está en el árbol de accesibilidad: la regla no aplica.
        _np = _attr_not_permitted(tag, a) if not self._in_template and not _hidden else None
        if _np and not self._focus_hidden_class() and len(self.attr_not_permitted) < 12:
            _attr, _exp = _np
            self.attr_not_permitted.append(
                f'{tag}[{_attr}]' if _exp is None else f'{tag}[role={_exp}][{_attr}]')
            self.attr_not_permitted_elems.append(a)
        if tag in ('html', 'body') and tag not in self._root_attrs:
            self._root_attrs[tag] = a     # 1.3.4: giro por @media orientation (ACT b33eff)
        landmark_role = a.get('role', '').lower() if a.get('role') in (
            'banner', 'contentinfo', 'navigation', 'complementary', 'main', 'form', 'search', 'region') else None
        lm = tag if tag in ('header', 'footer', 'nav', 'aside', 'main', 'search') else landmark_role
        if lm and not self._in_template:
            if a.get('id'):
                self._landmark_ids.add(a['id'])
            if lm == 'search':
                # un landmark search ES un mecanismo de búsqueda (2.4.5)
                self.has_search = True
            if not (a.get('aria-label') or a.get('aria-labelledby')):
                t = self.landmarks.setdefault(lm, [0, 0])
                t[0] += 1
                t[1] += 1
            else:
                self.landmarks.setdefault(lm, [0, 0])[1] += 1
        if a.get('accesskey') and not self._in_template:
            k = (a.get('accesskey') or '').strip().lower()
            if k:
                self.accesskeys[k] = self.accesskeys.get(k, 0) + 1
        if self._list_depth > 0 and self._li_depth == 0 \
                and tag not in ('li', 'script', 'template', 'ul', 'ol'):
            self._bad_list += 1
        # 4.1.2/2.1.2: enfocable dentro de un subárbol aria-hidden=true — el
        # aria-hidden=false anidado NO exime (ACT 6cfa84). No es enfocable:
        # hidden por CSS/hidden (fuera de la navegación por tab — INCLUIDO el
        # display:none POR CLASE, el patrón hamburguesa .menu{display:none}),
        # tabindex negativo (cualquiera, no solo -1), o disabled.
        _ti_raw = (a.get('tabindex') or '').strip()
        _ti_num = None
        # isdecimal (NO isdigit): '²' pasa isdigit y revienta int() — un
        # atributo exótico jamás destruye el informe de 3 MB
        _ti_dec = _ti_raw if _ti_raw.isdecimal() else (
            _ti_raw[1:] if _ti_raw[:1] == '-' and _ti_raw[1:].isdecimal() else '')
        if _ti_dec != '':
            _ti_num = int(_ti_raw)
        _css_hidden = 'hidden' in a or 'display:none' in _style or 'visibility:hidden' in _style \
            or self._css_hidden_stack[-1] or self._focus_hidden_class()
        _native = (tag in ('button', 'summary', 'select', 'textarea', 'iframe')
                   or (tag in ('a', 'area') and (a.get('href') or '').strip())
                   or (tag == 'input' and (a.get('type') or 'text').lower() != 'hidden')
                   or (tag in ('video', 'audio') and 'controls' in a))
        _enfocable = ((_native and 'disabled' not in a)
                      or (_ti_num is not None and _ti_num >= 0))
        if (_ti_num is not None and _ti_num < 0) or _css_hidden:
            _enfocable = False
        # [inert] — en el propio elemento o en un ancestro abierto — saca el
        # subárbol entero de la navegación por tab: nada dentro es enfocable
        # (el pase renderizado ya lo eximía; el estático lo acusaba en high)
        if 'inert' in a or self._inert_depth > 0:
            _enfocable = False
        # centinela de foco off-screen (patrón modal): un link fuera de vista
        # cuyo id aparece en los scripts (el wiring de focus) NO cuenta — la
        # regla lo define así (mueve el foco al recibirlo). El <script> suele
        # llegar DESPUÉS del link: la decisión se difiere a post-parse
        if (_hidden_aria or self._ah_true_depth > 0) and _enfocable:
            if re.search(r'(top|left)\s*:\s*-\d{3,}', a.get('style') or '', re.I):
                self._ahf_deferred.append((tag, a, a.get('id')))
            else:
                self.aria_hidden_focusable.append(tag)
                self.aria_hidden_focusable_elems.append(a)
        # 4.1.2/ACT 307n5z: un rol con hijos presentacionales (button, checkbox,
        # img…) que CONTIENE algo de la navegación secuencial: el foco cae en un
        # nodo que no está en el árbol de accesibilidad, sin nombre ni rol. Los
        # ancestros abiertos se guardan por profundidad; lo que ya cerró se
        # descarta aquí (un </div> suelto cierra varios a la vez).
        self._pc_open = [_open for _open in self._pc_open
                         if _open[0] <= self._depth - (0 if tag in _VOID else 1)]
        if self._pc_open and _enfocable and not self._in_template \
                and not (tag == 'button' and any(_fr[0] == 'button' for _fr in self._el_stack[:-1])):
            # el botón anidado en otro botón el navegador lo cierra: son hermanos
            if len(self.presentational_focusable) < 8:
                self.presentational_focusable.append(f'{self._pc_open[-1][1]} > {tag}')
                self.presentational_focusable_elems.append(self._pc_open[-1][2])
        # solo importan los contenedores reales: el <button> nativo y cualquier
        # elemento con rol explícito de la lista (img, input y hr son vacíos; el
        # contenido de reserva de meter/progress no se renderiza)
        if tag not in _VOID and not self._in_template and (
                _explicit in _PRESENTATIONAL_CHILDREN or (tag == 'button' and not _explicit)):
            self._pc_open.append(
                (self._depth, f'{tag}[role={_explicit}]' if _explicit else tag, a))
        if tag == 'area' and (a.get('href') or '').strip():
            # <area> es void: sin pila de control — se registra directo (el
            # nombre le llega del alt)
            self.controls_raw.append(('area', a, '', [], _hidden))
        if tag == 'main' and not self._in_template:
            # main es top-level por definición: anidado
            # en section/aside/nav/article/main/header/footer no es ni landmark
            # válido ni estructura honesta (1.3.1)
            # [-1] es el PROPIO main (ya apilado cuando corre este chequeo):
            # el ancestro a mirar empieza uno antes
            for index in range(len(self._paths.stack) - 2, -1, -1):
                _utag = self._paths.stack[index][0]
                if _utag in ('section', 'aside', 'nav', 'article', 'main',
                             'header', 'footer'):
                    if len(self.nested_main) < 8:
                        self.nested_main.append(f'<{_utag}> … <main>')
                    break
                if _utag == 'body':
                    break
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            # role=none/presentation APAGA la semántica del encabezado; un
            # aria-level válido la SOBRESCRIBE (accname: h3[aria-level=4] ES 4)
            _hrole = (a.get('role') or '').strip().lower()
            # …salvo que lleve un atributo aria-* encima: entonces el
            # navegador NO lo apaga (Presentational Roles Conflict Resolution,
            # ARIA 1.2) y lo sigue exponiendo como encabezado — sin nombre, es
            # un encabezado vacío (ffd0e9)
            _presentational = _hrole in ('none', 'presentation') and not any(
                _name.startswith('aria-') for _name in a)
            if _presentational or self._in_template:
                pass
            elif _hrole and _hrole not in ('heading', 'none', 'presentation') \
                    and _hrole in _ROLES_ARIA:
                # un rol VALIDO distinto de heading SUSTITUYE al de heading
                # (la primera regla de ARIA): h2 role=button desaparece de la
                # navegación por encabezados del AT — se registra (1.3.1).
                # (7a pasada) un rol DESCONOCIDO (role="bogus heading") el
                # navegador lo IGNORA y el h2 SIGUE siendo heading: sin aviso
                if not _hidden and len(self.heading_role_removed) < 12:
                    _nm = (a.get('aria-label') or '').strip()[:24]
                    self.heading_role_removed.append(
                        f'{tag} role="{_hrole}"' + (f' "{_nm}"' if _nm else ''))
            else:
                self._heading_level = int(tag[1])
                _alv = re.match(r'\d+', str(a.get('aria-level') or ''))
                if _alv:
                    self._heading_level = int(_alv.group())
                    if int(_alv.group()) > 6 and len(self.aria_level_gt6) < 6:
                        self.aria_level_gt6.append(
                            f'{tag} aria-level="{_alv.group()}"')
                self._heading_text = []
                self._heading_attrs = a
                self._heading_hidden = _hidden
                self._heading_tag = tag
        elif (a.get('role') or '').lower() == 'heading' and not self._in_template:
            # role=heading cuenta como encabezado para el nombre (ffd0e9); sin
            # aria-level el nivel por defecto de ARIA es 2 — y un aria-level
            # basura JAMÁS tira el parse (int guardado)
            _alv = re.match(r'\d+', str(a.get('aria-level') or ''))
            self._heading_level = int(_alv.group()) if _alv else 2
            if _alv and int(_alv.group()) > 6 and len(self.aria_level_gt6) < 6:
                self.aria_level_gt6.append(
                    f'[role=heading] aria-level="{_alv.group()}"')
            self._heading_text = []
            self._heading_attrs = a
            self._heading_hidden = _hidden
            self._heading_tag = tag
        # select[autofocus]: el control recibe el foco al cargar, pero el
        # atributo SOLO no cambia nada (medido en Chromium 147 sin interfaz:
        # foco en el control, opción inicial intacta). Es hallazgo cuando
        # además lleva un script de cambio de contexto; el evento decide el
        # criterio (ver _FOCUS_EVENT / _INPUT_EVENTS). Un ejemplo por select y
        # criterio: con onfocus y onchange que navegan hay DOS hallazgos
        if tag == 'select' and 'autofocus' in a and not self._in_template \
                and not _hidden:
            for _events, _dest, _elems in (
                    (_FOCUS_EVENT, self.select_auto_focus, self.select_auto_focus_elems),
                    (_INPUT_EVENTS, self.select_auto_focus_input,
                     self.select_auto_focus_input_elems)):
                for _ev in _events:
                    _code = a.get(_ev) or ''
                    if _code and _CTX_CHANGE.search(_code) and len(_dest) < 5:
                        _dest.append(f'select[autofocus][{_ev}="{_code[:40]}"]')
                        _elems.append(a)
                        break
        # destino clásico de fragmento: <a name="…"> también resuelve #…
        if tag == 'a' and a.get('name') and not self._in_template:
            self._name_anchors.add(a['name'])
        # interactivo dentro de interactivo (4.1.2): el modelo de contenido lo
        # prohíbe; el AT anuncia mal el interno y el externo pierde su límite.
        # Ancestros por el ÁRBOL REAL (_el_stack), no por _ctrl (malformados).
        # Exento a>a puro: todos los navegadores lo reparan a hermanos.
        _INTER_HOST = ('a', 'button', 'summary', 'select', 'textarea')
        if tag in _INTER_HOST or (tag == 'input' and (a.get('type') or 'text')
                                  not in ('hidden', 'submit', 'button', 'reset', 'image')) \
                or (a.get('role') or '').strip().lower() in ('button', 'link'):
            if len(self.nested_interactive) < 6:
                for _anc_tag, _anc_a, _, _ in reversed(self._el_stack):
                    if _anc_a is a:
                        continue        # el propio elemento ya viaja en la pila
                    _anc_inter = _anc_tag in _INTER_HOST
                    if _anc_tag == 'a':
                        if not (_anc_a.get('href') or '').strip():
                            _anc_inter = False        # ancla sin href: no interactiva
                        elif tag == 'a' and not (_anc_a.get('role') or a.get('role')):
                            _anc_inter = False        # a>a puro: reparado a hermanos
                    if _anc_inter:
                        # solo la PAREJA (interno, externo): el texto nace en la
                        # emisión, del catálogo
                        self.nested_interactive.append((tag, _anc_tag))
                        break
        # invoker commands (4.1.2): commandfor ha de resolver Y el comando casar
        # con el tipo de destino (show-modal/close → dialog; show/hide/toggle →
        # popover). Se valida POST-parse (el destino puede venir después)
        if tag == 'button' and a.get('commandfor'):
            if len(self._invokers) < 8:
                # WHATWG 2025: un botón submit/reset con dueño de form NO
                # puede invocar comandos (el submit manda). Sin type dentro
                # de un form es submit implícito (HTML).
                _bt = (a.get('type') or '').strip().lower()
                _owner = self._form_depth > 0 or bool(a.get('form'))
                if not _bt and _owner:
                    _bt = 'submit'
                self._invokers.append(((a.get('commandfor') or '').strip(),
                                        (a.get('command') or '').strip().lower(),
                                        _bt, _owner))
        # ── patrones de estructura y de estado ──
        if not self._in_template:
            # <a> SIN href con vida de control (2.1.1): tabindex>=0,
            # onclick o rol interactivo. Sin href NO es enlace: el AT no lo
            # anuncia como tal aunque sea enfocable y le echen un click.
            # Exento: tabindex=-1 (ancla objetivo legítima) y <a> puro con id
            # (ancla con nombre de toda la vida).
            if tag == 'a' and not (a.get('href') or '').strip():
                _anchor_role = (a.get('role') or '').strip().lower()
                _tab = (a.get('tabindex') or '').strip()
                _viva = ((a.get('onclick') or '')
                         or _anchor_role in ('button', 'link', 'tab', 'menuitem')
                         or _tab not in ('', '-1'))
                # Con un rol de control explícito (distinto de link) y en el
                # orden de tabulación, el elemento SÍ se anuncia como ese
                # control: es el botón con <a> del ejemplo oficial de ARIA
                # (batería del 29-nov). La activación por teclado la pone el
                # script; desde el HTML no se puede saber.
                if _anchor_role not in ('', 'link') and _tab not in ('', '-1'):
                    _viva = False
                if _viva and len(self.a_no_href) < 12:
                    _tx = ' '.join(self._ctrl[-1]['text']).strip()[:20] if self._ctrl else ''
                    self.a_no_href.append('<a>' + (f' "{_tx}"' if _tx else ''))
            # role=alert ES assertive en sí mismo (ARIA): un aria-live
            # polite encima lo contradice (4.1.2, estado que no es el que dice)
            _role_low = (a.get('role') or '').strip().lower()
            _live = (a.get('aria-live') or '').strip().lower()
            if _role_low == 'alert' and _live == 'polite' and len(self.alert_polite) < 8:
                self.alert_polite.append('role="alert" + aria-live="polite"')
            if _lang_v := (a.get('lang') or '').strip():
                _xml = (a.get('{http://www.w3.org/XML/1998/namespace}lang')
                        or a.get('xml:lang') or '').strip()
                if _xml and _lang_v.lower() != _xml.lower() and len(self.lang_xml_mismatch) < 8:
                    self.lang_xml_mismatch.append(f'{tag} lang="{_lang_v}" xml:lang="{_xml}"')

        ti = a.get('tabindex')
        if ti and ti.isdecimal() and int(ti) > 0 and not self._in_template:
            self.positive_tabindices.append((tag, int(ti)))
            self.positive_tabindex_elems.append(a)

    def handle_endtag(self, tag):
        self._paths.end(tag)
        if tag not in _VOID:
            # LAS PILAS SE SINCRONIZAN con las rutas: buscar el frame que
            # casa y descartar hasta él (un </span> suelto ya no arrastra el
            # elemento abierto de verdad — el texto no se malatribuye)
            _idx = None
            for _i in range(len(self._el_stack) - 1, -1, -1):
                if self._el_stack[_i][0] == tag:
                    _idx = _i
                    break
            if _idx is None:
                # endtag suelto… salvo controles: el navegador MANTIENE el
                # <a> abierto a través del </div> que lo arrastró (adoption
                # agency) — el enlace es real y hay que contarlo
                if tag in _CONTROLS:
                    self._close_control(tag)
                return
            _nframes = len(self._el_stack) - _idx
            for _ in range(_nframes):
                if not self._el_stack:
                    break
                _etag, _eattrs, _ebuf, _ = self._el_stack.pop()
                self._name_proh_close(_eattrs, _ebuf)
                if _etag == 'dl':
                    self._dl_end()
                elif (_etag == 'div' and self._dl_stack
                      and self._dl_stack[-1].get('wrapper_attrs') is _eattrs):
                    self._dl_end()
                if _etag == 'table':
                    self._finish_table(self._table_stack.pop())
                if _etag == 'canvas':
                    self.canvases.append((_eattrs, ' '.join(_ebuf).strip(),
                                          self.canvas_hidden.pop(id(_eattrs), False)))
                if _etag == 'object':
                    self._object_depth = max(0, self._object_depth - 1)
                    self.objects.append((_eattrs, ' '.join(_ebuf).strip(),
                                         self.object_hidden.pop(id(_eattrs), False)))
                elif _ebuf and self._object_depth and not self._hidden_stack[-1][0]:
                    # el texto de los descendientes VISIBLES es también texto de
                    # reserva del <object> abierto más cercano; el alt de una
                    # <img> interna no (es atributo, no texto: ACT 8fc3b6)
                    for _ofr in reversed(self._el_stack):
                        if _ofr[0] == 'object':
                            _ofr[2].append(' '.join(_ebuf))
                            break
                if _eattrs.get('id') and _eattrs['id'] in self._role_field_ids:
                    self._field_buffers[_eattrs['id']] = _ebuf
                elif (_eattrs.get('role') or '').strip().lower() in _ROLE_FIELDS:
                    self._role_field_text.append((_eattrs, ' '.join(_ebuf).strip()))
                if (_eattrs.get('role') or '').strip().lower() in ('group', 'radiogroup') \
                        and self._group_role_depth > 0:
                    self._group_role_depth -= 1
                # candidato stray-click que cierra: confirmar salvo delegación
                for _sp in self._stray_pend[:]:
                    if _sp[1] is _eattrs:
                        self._stray_pend.remove(_sp)
                        if not _sp[3]:
                            self.stray_clicks.append(_sp[0])
                            self.stray_click_elems.append(_sp[1])
                if len(self._hidden_stack) > 1:
                    self._hidden_stack.pop()
                    self._css_hidden_stack.pop()
                    self._visual_hidden_stack.pop()
                if self._ah_true_stack and self._ah_true_stack.pop():
                    self._ah_true_depth = max(0, self._ah_true_depth - 1)
                if 'inert' in _eattrs:
                    self._inert_depth = max(0, self._inert_depth - 1)
            self._depth = max(0, self._depth - _nframes)
            self._open_ids = [(i, d) for (i, d) in self._open_ids if d <= self._depth]
            if self._spacing_fixed_open:
                self._prune_spacing_fixed()
        # controles cierran con SU etiqueta Y a SU profundidad — un <div>
        # anidado dentro de un div[role=button] no cierra el control (React)
        if self._ctrl and self._ctrl[-1]['tag'] == tag \
                and self._depth == self._ctrl[-1].get('depth', 0) - 1:
            self._close_control(tag)
        if tag == 'template':
            self._in_template = max(0, self._in_template - 1)
        if tag == 'svg':
            self._svg_depth = max(0, self._svg_depth - 1)
        if tag == 'title':
            if self._in_svg_title:
                # <title> de svg: nombre del svg — alimenta al control abierto
                # (name-from-content: el botón-icono del W3C) y al registro
                # id→texto (labelledby al svg resuelve a su título)
                _svgtxt = ' '.join(self._svg_title_buf).strip()
                # el svg oculto (aria-hidden, display:none…) no aporta nombre
                if _svgtxt and not self._hidden_stack[-1][0]:
                    if self._ctrl:
                        # nombre SÍ (accname from content); VISIBLE no — el
                        # <title> de svg es texto alternativo, no renderizado.
                        # Canal aparte (4ª pasada): el nombre del control parte
                        # del texto VISIBLE y el título-vía-svg entra aquí
                        self._ctrl[-1]['text'].append(_svgtxt)
                        self._ctrl[-1].setdefault('text_alt', []).append(_svgtxt)
                    for _fr in reversed(self._el_stack):
                        # nombra al ancestro con rol explícito de gráfico más
                        # cercano (ACT 7d6734: <circle role=graphics-symbol><title>)
                        # y, si no lo hay, al <svg>
                        if _fr[0] == 'svg' or (_fr[1].get('role') or '').strip().lower() \
                                in _SVG_NAMED_ROLES:
                            self._svg_titles[id(_fr[1])] = _svgtxt
                            if _fr[1].get('id'):
                                self._id_text_parts.setdefault(_fr[1]['id'], []).append(_svgtxt)
                            break
                self._in_svg_title = False
                self._svg_title_buf = []
            else:
                self._in_title = False
                self._titles_in_order.append(' '.join(self._title_buf))
                self._title_buf = []
        elif tag == 'script':
            self._in_script = False
        elif tag == 'style':
            self._in_style = False
        elif tag == 'label':
            self._label_depth = max(0, self._label_depth - 1)
            if hasattr(self, '_label_text_current'):
                txt = ' '.join(self._label_text_current).strip()
                lowered = txt.lower()
                if txt and (len(txt) < 2 or re.fullmatch(
                    r'(campo|field|input|texto|text|dato|value|entrada|box|caja)[\s\d]*', lowered)):
                    self.vague_labels.append(f'"{txt[:30]}"')
                # texto del label POR SU for: el «*» del required puede vivir aquí
                _lvisible = self._label_visible_stack.pop() if self._label_visible_stack else True
                if not _lvisible:
                    # 3.3.2 (axe label): una etiqueta OCULTA (display:none…) no
                    # etiqueta a la vista — su texto no cuenta
                    txt = ''
                if self._label_for_stack:
                    _lfor = self._label_for_stack.pop()
                    if _lfor and txt:
                        self._label_text_for[_lfor] = txt
                # texto del label ENVOLVENTE por campo (a11ylocate indexa el
                # campo por su nombre visible — la misma resolución del auditor)
                if txt:
                    for _fa in getattr(self, '_fields_in_label', []):
                        self._wrap_label_text[_fa] = txt
            if self._labels_stack:
                # pila paralela de elems: pop SIEMPRE (un pop por cierre)
                _le = self._label_elem_stack.pop() if self._label_elem_stack else None
                if not self._labels_stack.pop():
                    self.orphan_labels += 1
                    if _le is not None and len(self.orphan_label_elems) < 5:
                        self.orphan_label_elems.append(_le)
        elif tag == 'fieldset':
            self._fieldset_depth = max(0, self._fieldset_depth - 1)
        elif tag == 'form':
            self._form_depth = max(0, self._form_depth - 1)
            if self._financial_form and not self._confirm_form:
                self.financial_no_confirm += 1
            # 3.3.8 Accessible Authentication: SOLO en proceso de autenticación
            # (form con password o acción de login) — un captcha en un form de
            # contacto no es un fallo de 3.3.8
            if self._form_auth:
                self.captchas.extend(self._form_captchas)
            self._form_captchas = []
            self._form_auth = False
        elif tag == 'nav':
            self._in_nav = max(0, self._in_nav - 1)
        elif tag == 'p':
            # lista falsa = ≥2 viñetas tipográficas + separadores <br>
            # en un párrafo fuera de listas reales
            if self._p_bullets is not None and self._p_bullets >= 2 \
                    and self._p_brs >= 1 and self._list_depth == 0 \
                    and len(self.fake_lists) < 8:
                self.fake_lists.append(f'<p> • × {self._p_bullets}, '
                                       f'<br> × {self._p_brs}')
            self._p_bullets = None
            self._p_brs = 0
        elif tag == 'li':
            self._li_depth = max(0, self._li_depth - 1)
        elif tag in ('ul', 'ol'):
            self._list_depth = max(0, self._list_depth - 1)
        elif tag in _CONTROLS:
            self._close_control(tag)
        elif tag == 'video':
            self._in_video = False
            if self._video_caps_stack:
                _vattrs, _vcaps, _vdesc = self._video_caps_stack.pop()
                if not _vcaps:
                    self.videos_no_caps_elems.append(_vattrs)
                if not _vdesc:
                    self.videos_no_desc_elems.append(_vattrs)
        elif tag == 'audio':
            # 1.2.1: sin pista y sin descripción asociada, el audio con
            # reproductor visible queda como candidato a «sin transcripción»
            # (severity low: la transcripción puede existir en otra página)
            if self._audio_stack:
                _aattrs, _atr = self._audio_stack.pop()
                if not _atr and not (_aattrs.get('aria-describedby') or '').strip() \
                        and len(self.audio_no_tr) < 6:
                    self.audio_no_tr.append('audio[src=%s]' % (
                        _aattrs.get('src') or '')[:40])
                    self.audio_no_tr_elems.append(_aattrs)
        elif self._heading_level and tag == getattr(self, '_heading_tag', None):
            # el veredicto de nombre vacío es POST-parse (labelledby resuelto,
            # aria-label tras strip, nombres de imgs internas)
            self.headings_raw.append((self._heading_level, self._heading_attrs,
                                      ' '.join(self._heading_text).strip(),
                                      getattr(self, '_heading_hidden', False)))
            self._heading_level = None

    def _finish_table(self, table):
        if not table.counted:
            return
        if table.has_th:
            self.tables_with_th += 1
        elif table.data or not table.suspect_layout:
            self.tables_no_th_elems.append(table.attrs)
        else:
            self.tables -= 1
        valid_association = table.has_scope
        for cell, hidden in table.references if table.headers_apply else ():
            tokens = re.split(r'[ \t\n\f\r]+', cell['headers'].strip(' \t\n\f\r'))
            for token in tokens:
                if token not in table.header_ids or token == cell.get('id'):
                    self.headers_bad.append((token, cell))
                    break
            else:
                valid_association |= not hidden and table.visible_header_ids.issuperset(tokens)
        table.finish_row()
        if table.headers_apply and table.multilevel and not valid_association:
            self.tables_complex_unassoc_elems.append(table.attrs)

    def _effective_lang_check(self):
        """El texto recién encontrado hereda el lang del ancestro (o propio) más
        cercano CON lang; si ese valor es inválido (BCP 47), el texto se lee
        mal. Sin pasaje de texto no hay 3.1.2 (un elemento vacío no declara el
        idioma de nada: la suite axe valid-lang lo deja en pass). Un valor
        VACÍO no declara idioma; el <html> es 3.1.1. xml:lang se valida igual."""
        for _k in range(len(self._el_stack) - 1, -1, -1):
            _tag_eff, _ea, _, _ = self._el_stack[_k]
            if _tag_eff == 'html':
                return
            _marks = [(_attr, _ea.get(_attr)) for _attr in ('lang', 'xml:lang')
                      if (_ea.get(_attr) or '') != '']
            if not _marks:
                continue
            for _attr, _val in _marks:
                if _lang_bad_subtag(_val):
                    _mark = f'{_tag_eff} {_attr}="{_val}"'
                    if _mark not in self.lang_parts_invalid:
                        self.lang_parts_invalid.append(_mark)
                        self.lang_parts_elems.append(_ea)
            return

    def close(self):
        super().close()
        while self._table_stack:
            self._finish_table(self._table_stack.pop())
        while self._dl_stack:
            self._dl_end()
        # lo que quedó sin cerrar (HTML truncado) tiene su texto igual: se
        # drena la pila de dentro hacia fuera, igual que los cierres reales
        while self._el_stack:
            _frame = self._el_stack.pop()
            self._name_proh_close(_frame[1], _frame[2])

    def _name_proh_close(self, attrs, buffer):
        """Al cerrar un elemento: su texto sube al candidato abierto más
        cercano, A CUALQUIER profundidad (un <span><b>texto</b></span> dentro
        del candidato también es su texto), y si el elemento es candidato
        queda registrado el suyo. Lo que se cerró oculto (display:none,
        hidden, aria-hidden, inert) no sube ni cuenta: un lector no lo ve."""
        if buffer and id(attrs) not in self._hidden_frames:
            for _frame in reversed(self._el_stack):
                if id(_frame[1]) in self._name_proh_open:
                    _frame[2].append(' '.join(buffer))
                    break
        if id(attrs) in self._name_proh_open:
            self._name_proh_open.discard(id(attrs))
            self._name_proh_text[id(attrs)] = ' '.join(buffer).strip()

    def _finding_paths(self, elements):
        paths = []
        for attrs in elements:
            path = self.element_path(attrs)
            if path:
                paths.append(path)
                if len(paths) >= MAX_PATHS:
                    break
        return paths

    def element_path(self, attrs):
        index = self._elem_paths.get(id(attrs))
        return self._paths.format(index) if index is not None else None

    def _context_satisfied(self, role, context, known):
        """Search DOM and aria-owns ancestors, sharing outcomes across widgets."""
        if context is None:
            return False
        initial = (context, _ROLE_PARENTS[role])
        todo = [initial]
        previous = {initial: None}
        while todo:
            state = todo.pop()
            node, need = state
            if known.get(state) is False:
                continue
            if known.get(state) or (node.role in need and node.role != 'group'):
                while state is not None:
                    known[state] = True
                    state = previous[state]
                return True
            in_group = node.role == 'group' and 'group' in need
            # Nested groups may be transparent to the container requirement.
            # Keep the state finite even when aria-owns introduces a cycle.
            if in_group and role in _OWN_GROUP_ROLE and role not in need:
                need = need + (role,)
            owner = (self._owned_by.get(node.element_id)
                     if node.role not in ('none', 'presentation') else None)
            if in_group:
                # se pregunta ahora por el contexto DEL group: su padre en el árbol
                # es el ancestro EXPUESTO más cercano (el transparente no es padre)
                ancestor = node.parent
                while ancestor is not None and not ancestor.opaque:
                    ancestor = ancestor.parent
                nxts = (ancestor, owner)
            elif node.opaque:
                # nodo con rol propio: ES el padre en el árbol de accesibilidad y
                # su rol no sirve — la relación se corta aquí (ACT ff89c9); solo
                # un dueño por aria-owns lo cambia de árbol
                nxts = (owner,)
            else:
                nxts = (node.parent, owner)
            for nxt in nxts:
                successor = (nxt, need)
                if nxt is not None and successor not in previous:
                    previous[successor] = state
                    todo.append(successor)
        known.update(dict.fromkeys(previous, False))
        return False

    _RE_CHAR_KEY = re.compile(r'key(?:Code)?\s*===?\s*["\']([a-zA-Z0-9])["\']', re.S)

    def handle_script_wait(self, data):
        self._scripts_text += ' ' + data
        for m in self._RE_CHAR_KEY.finditer(data):
            if len(self.char_shortcuts) < 5:
                self.char_shortcuts.append(f"key === '{m.group(1)}'")
        if re.search(r'addEventListener\s*\(\s*["\'](?:dragstart|dragover|drop)["\']', data, re.I):
            self.drag_handlers.append('drag listener in script')
        # v3.12: signals that only appear in script bodies
        if 'screen.orientation.lock' in data:
            self.orientation_locks.append('screen.orientation.lock()')
        for _ma in ("addEventListener('deviceorientation'",
                    'addEventListener("deviceorientation"',
                    "addEventListener('devicemotion'", 'addEventListener("devicemotion"'):
            if _ma in data:
                self.motions.append(_ma.split('(')[1].strip('\'"'))

    def handle_style_wait(self, data):
        self._styles_text += ' ' + data

    _RE_RULE = re.compile(r'([^{}]+)\{([^}]*)\}')
    # oculto SOLO a la vista (sigue en el árbol de accesibilidad): recorte,
    # 1px, transparencia total. opacity:0 sin anclar casa también con 0.5
    _RE_HIDDEN_STYLE = re.compile(r'clip-path|display\s*:\s*none|visibility\s*:\s*hidden'
                                  r'|height\s*:\s*1px|width\s*:\s*1px'
                                  r'|opacity\s*:\s*0(?:\.0+)?(?![.\d])')
    # subconjunto ESTRICTO para focuseabilidad: solo lo que saca del tab
    _RE_RULE_DISPLAY = re.compile(r'display\s*:\s*none|visibility\s*:\s*hidden')

    def _hidden_class_style(self):
        """¿Algún ancestro abierto del control tiene una clase que el
        <style> de la página declara como oculta (clip-path, position
        absolute + 1px, display none, visibility hidden)? Las reglas se
        cachean: reparsear TODO el css por nodo de texto era cuadrático."""
        return self._class_hides('hidden')

    def _focus_hidden_class(self):
        """Clase que saca el elemento del TAB (display:none/visibility:hidden
        por <style>) — MÁS ESTRICTA que _hidden_class_style: un
        .visually-hidden (clip/1px) SIGUE enfocable (el skip link vive ahí)."""
        return self._class_hides('focus')

    def _class_hides(self, mode):
        """¿Una clase abierta (del control o de un ancestro) la declara el
        <style> como oculta? Los SETS de clases-ocultas se computan UNA VEZ
        por <style> (no por elemento: reglas×profundidad×elementos era
        cuadrático — 2.15 s en deep-800×413-reglas, ahora lineal)."""
        if self._styles_text is not self._styles_cached_src:
            self._styles_cached_src = self._styles_text
            # selectores agrupados (.a, .b {…}): cada clase del grupo cuenta.
            # Se recorta TODO el espacio en blanco alrededor: una hoja con
            # saltos de línea y sangría deja «\n\t.clase » y sin recortar la
            # clase nunca casaba (el .visually-hidden de toda hoja normal)
            self._style_rules = [
                (cls.strip().lstrip('.'), body)
                for sel, body in self._RE_RULE.findall(self._styles_text)
                for cls in sel.split(',')]
            self._hidden_cls_set = {_s for _s, _b in self._style_rules
                                    if self._RE_HIDDEN_STYLE.search(_b)}
            self._nohiding_cls_set = {_s for _s, _b in self._style_rules
                                      if self._RE_RULE_DISPLAY.search(_b)}
        _set = self._hidden_cls_set if mode == 'hidden' else self._nohiding_cls_set
        if not _set:
            return False
        _open_classes = [c.get('attrs', {}).get('class') for c in self._ctrl]
        _open_classes += (_fr[1].get('class') for _fr in self._el_stack)
        for _cls in filter(None, _open_classes):
            if _set.intersection(_cls.split()):
                return True
        return False

    def handle_data(self, data):
        in_code = getattr(self, '_in_script', False) or getattr(self, '_in_style', False)
        if not in_code and not self._in_template:
            # registro para resolver aria-labelledby a un salto: todo texto
            # dentro de un elemento con id alimenta su entrada (los ids dentro
            # de <template> no existen en el DOM)
            for _id, _d in self._open_ids:
                # lista por id + join único post-parse: la concatenación por
                # nodo era cuadrática en páginas con wrappers id grandes
                self._id_text_parts.setdefault(_id, []).append(data)
        if self._in_template:
            return   # contenido INERTE: ni prosa visible, ni lang, ni nombres
        if data.strip() and not in_code and not self._in_title:
            self._visible_text.append(data)  # prosa visible: ni JS, ni CSS, ni título
        if self._in_title:
            self._title_buf.append(data)
        elif self._in_svg_title:
            self._svg_title_buf.append(data)
        elif getattr(self, '_in_script', False):
            self.handle_script_wait(data)
        elif getattr(self, '_in_style', False):
            self.handle_style_wait(data)
        else:
            # Un texto puede pertenecer a la vez a un enlace dentro de un
            # encabezado (<h2><a>Guías</a></h2>): alimenta a ambos. El texto
            # dentro de un subárbol aria-hidden NO es nombre de nada (accname).
            _hidden_ah = self._hidden_stack[-1][1]
            if self._el_stack:
                self._el_stack[-1][2].append(data)
                if data.strip() and not self._css_hidden_stack[-1] \
                        and not self._hidden_class_style():
                    self._effective_lang_check()
            if self._label_depth > 0 and hasattr(self, '_label_text_current'):
                if not self._el_stack or self._el_stack[-1][0] not in \
                        ('select', 'option', 'optgroup', 'textarea', 'datalist'):
                    self._label_text_current.append(data)
            if self._ctrl and not _hidden_ah:
                self._ctrl[-1]['text'].append(data)
            if self._ctrl and not self._css_hidden_stack[-1] \
                    and not self._visual_hidden_stack[-1] \
                    and not self._hidden_class_style():
                # el texto VISIBLE es el que se presenta en pantalla (2.5.3
                # habla del texto que se ve): aria-hidden se ve, pero NO el
                # oculto por display:none, visibility:hidden ni el recortado
                # (.sr-only por <style> o clip/1px/opacity en línea) — ese
                # sigue dando nombre, pero no es etiqueta visible
                self._ctrl[-1]['text_visible'].append(data)
            if self._ctrl and not _hidden_ah and not self._css_hidden_stack[-1] \
                    and not self._class_hides('focus'):
                # texto que DA NOMBRE al control (accname 2F): lo que sigue en
                # el árbol de accesibilidad. Fuera: aria-hidden, [hidden],
                # display:none y visibility:hidden (en línea o por clase). El
                # oculto SOLO por recorte (.sr-only: clip, 1px, opacity 0)
                # queda: el lector lo anuncia igual
                self._ctrl[-1].setdefault('text_name', []).append(data)
            if data.strip() and self._el_stack:
                _top_style = self._el_stack[-1][1].get('style') or ''
                if '!' in _top_style and _SPACING_QUICK_RX.search(_top_style):
                    self._note_spacing_text()
                if self._spacing_fixed_open:
                    self._count_spacing_text(data)
            if self._heading_level is not None and not self._hidden_stack[-1][0]:
                self._heading_text.append(data)
            # las CITAS son menciones legítimas (un checklist que cita el
            # anti-patrón «el botón de la derecha» para enseñarlo no incumple:
            # espejo de _sin_citas del corrector de plantillas)
            m = _SENSORIAL.search(re.sub(r'«[^»]*»|“[^”]*”|"[^"]*"', ' ', data))
            if m and len(self.sensory) < 6:
                self.sensory.append(m.group(0).strip()[:60])
            # viñetas tipográficas en prosa = lista falsa (umbral ≥2;
            # un solo guion de cita o de lista de definición NO es lista)
            if self._p_bullets is not None:
                self._p_bullets += len(re.findall(
                    r'(?:^|\s)[•‣▪●◦∙]\s*\S', data))



# Señales renombradas en 5.11.0 (superficie pública 100% inglesa).
# Los informes y ledgers guardados antes del rename siguen siendo válidos:
# toda ingesta pasa por normalize_signal().
SIGNAL_ALIASES = {
    'imgs_alt': 'img_no_alt',
    'descarga_error': 'fetch_error',
    'lang_partes': 'element_lang_invalid',
    'lang_region_invalida': 'lang_region_invalid',
    'docx_falsos_encabezados': 'docx_fake_headings',
    'docx_sin_idioma': 'docx_no_lang',
    'docx_sin_tabla_header': 'docx_table_no_header',
}


def normalize_signal(signal):
    """Nombre canónico de una señal (acepta las formas españolas previas a 5.11.0)."""
    return SIGNAL_ALIASES.get(signal, signal)


def normalize_report(report):
    """Informe con señales normalizadas (no muta el original)."""
    if not isinstance(report, dict):
        return report
    findings = report.get('findings')
    if not isinstance(findings, list):
        if findings:
            return dict(report, findings=[])   # dict/str/… hostil: sin hallazgos
        return report
    out = dict(report)
    out['findings'] = [dict(h, signal=normalize_signal(h.get('signal', '')))
                       for h in findings if isinstance(h, dict)]
    return out


def page_identity(url):
    """Keep distinct HTTP paths. Only an observed redirect establishes an alias."""
    if not isinstance(url, str) or not url:
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme not in ('http', 'https') or not parts.hostname:
            return url
        port = parts.port
    except ValueError:
        return url
    if port is None:
        port = 443 if parts.scheme == 'https' else 80
    return (parts.scheme, parts.hostname, port, parts.path or '/', parts.query)


def audit_conditions(report):
    """Identify recorded capture conditions that affect comparability."""
    if report.get('mode') == 'rendered':
        return {'color_scheme': report.get('color_scheme') or report.get('scheme'),
                'authenticated': report.get('authenticated'), 'browser': report.get('browser')}
    return {}


def rendered_conditions_recorded(conditions):
    return (conditions.get('color_scheme') in ('light', 'dark')
            and isinstance(conditions.get('authenticated'), bool)
            and isinstance(conditions.get('browser'), str) and bool(conditions['browser']))


def audit_conditions_match(mode, previous, current):
    return previous == current and (mode != 'rendered' or rendered_conditions_recorded(current))


def incomplete_measurement(report):
    """Coverage gaps invalidate negative evidence, even in a child report.

    Example limits alone are harmless when the full population was checked.
    Accept older producers that only record the individual coverage rows.
    """
    frames = report.get('frame_coverage')
    coverage = report.get('coverage')
    errors = report.get('page_errors', [])
    return bool(report.get('truncated') or report.get('coverage_truncated')
                or report.get('budget_exhausted') or not isinstance(errors, list) or errors
                or (isinstance(frames, dict) and (frames.get('skipped') or frames.get('unavailable')))
                or (isinstance(coverage, list) and any(
                    isinstance(row, dict) and row.get('truncated') for row in coverage)))


def completed_report_pages(report):
    """Return measured pages or the reason they cannot support a comparison."""
    if not isinstance(report, dict):
        return [], {'error': 'the audit failed or was not a report'}
    if report.get('error'):
        return [], {'error': report['error']}
    pages = report.get('reports', [report])
    if not isinstance(pages, list) or not pages:
        return [], {'error': 'the audit contains no page reports'}
    failures = report.get('page_errors', [])
    if not isinstance(failures, list) or any(not isinstance(page, dict) for page in failures):
        return [], {'error': 'the audit contains invalid page errors'}
    failures = failures[:]
    for page in pages:
        if not isinstance(page, dict):
            return [], {'error': 'the audit contains an invalid page report'}
        status = page.get('http_status')
        if (page.get('error') or incomplete_measurement(page) or not isinstance(page.get('findings'), list)
                or status is not None and (type(status) is not int or not 200 <= status < 400)):
            if not (page is report and failures):
                failures.append(page)
    if failures or incomplete_measurement(report):
        return [], {'error': 'the audit did not complete; compare after all pages are measured',
                    'pages_failed': [page.get('url') or page.get('file') for page in failures]}
    return pages, None


_SCORE_WEIGHTS = {'high': 12, 'medium': 6, 'low': 2}

# Niveles del cribado, como identificadores: la palabra con que se muestra
# cada uno vive en la capa de producto, nunca aquí.
VERDICT_LEVELS = ('serious_findings', 'clean', 'high_score', 'needs_improvement')


def compute_score(findings):
    """Puntuación 0-100: penalización ponderada por hallazgo (alta 12, media 6, baja 2)."""
    weights = _SCORE_WEIGHTS
    penal = sum(weights[h['severity']] for h in findings)
    return max(0, 100 - penal)


def penalty_counts(findings):
    """Conteo de hallazgos por severidad y penalización ponderada, con la misma
    tabla que compute_score: la aritmética de la nota, como dato. Una severidad
    desconocida no cuenta (no pesa en la nota)."""
    counts = {'high': 0, 'medium': 0, 'low': 0}
    for h in findings or []:
        sev = (h.get('severity') or '').lower()
        if sev in counts:
            counts[sev] += 1
    penalty = sum(_SCORE_WEIGHTS[s] * n for s, n in counts.items())
    return {'high': counts['high'], 'medium': counts['medium'], 'low': counts['low'],
            'total': sum(counts.values()), 'penalty': penalty}


def compute_verdict(findings, score=None):
    """Nivel del CRIBADO AUTOMÁTICO, derivado de la aritmética de la nota.

    El umbral 90 no es arbitrario: con la tabla de compute_score un único hallazgo
    alto resta 12 (la nota queda en 88), así que nota ≥ 90 equivale exactamente a
    «ninguno alto y penalización del resto ≤ 10»:

      serious_findings   · al menos uno alto: una persona debe mirarlo
      clean              · sin hallazgos: la parte que la máquina ve no reporta
                           nada (nota 100 por construcción)
      high_score         · ninguno alto y penalización ≤ 10
      needs_improvement  · penalización > 10

    Si llega `score` explícito manda él: la muestra de hallazgos puede venir
    recortada (por ejemplo, los cinco primeros) y, cuando la nota contradice la
    penalización de la muestra, la verdad es la nota.

    Ningún nivel es una afirmación de conformidad: `clean` significa «sin
    hallazgos automáticos», nunca «accesible»."""
    c = penalty_counts(findings)
    if c['high'] >= 1:
        return 'serious_findings'
    if c['total'] == 0:
        return 'clean'
    effective = score if score is not None else 100 - c['penalty']
    return 'high_score' if effective >= 90 else 'needs_improvement'


_VOCAL = re.compile(r'[aeiouyáéíóúàèìòùäëïöü]+', re.I)


def _syllables(word):
    """Heurística de sílabas por grupos vocálicos (suficiente para índices)."""
    return max(1, len(_VOCAL.findall(word)))


def _reading_level(text, lang='en'):
    """Flesch Reading Ease (en) / Fernández-Huerta (es) — 3.1.5 cognitivo.

    Informativo (AAA): se reporta, no penaliza el score. 100 = muy fácil;
    <50 = difícil (nivel universitario)."""
    clean = re.sub(r'<[^>]+>', ' ', text)
    words = re.findall(r"[\wáéíóúñü'-]{2,}", clean, re.UNICODE)
    phrases = [f for f in re.split(r'[.!?;:]+', clean) if f.strip()]
    if len(words) < 40 or not phrases:
        return None  # muestra insuficiente: no inventar un índice
    sil = sum(_syllables(w) for w in words)
    ppf = len(words) / len(phrases)   # palabras por frase
    spf = sil / len(words) * 100     # sílabas por 100 palabras
    if lang == 'es':
        # Fernández-Huerta: L = 206.84 − 0.60·P − 1.02·F
        # (P = sílabas por 100 palabras, F = palabras por frase)
        index = 206.84 - 0.60 * spf - 1.02 * ppf
        scale = ('muy fácil', 'fácil', 'estándar', 'difícil', 'muy difícil')
    else:
        index = 206.835 - 1.015 * ppf - 84.6 * (sil / len(words))
        scale = ('very easy', 'easy', 'standard', 'difficult', 'very difficult')
    index = round(max(0, min(100, index)), 1)
    level = scale[0] if index >= 90 else scale[1] if index >= 70 else \
        scale[2] if index >= 50 else scale[3] if index >= 30 else scale[4]
    return {'index': index, 'level': level, 'scale': 'fernandez-huerta' if lang == 'es' else 'flesch-reading-ease',
            'words': len(words), 'sentences': len(phrases),
            'note': 'informational (3.1.5 is level AAA): reported, never scored'}


def _not_measured(lang='en'):
    """Criterios que el pase estático NO mide: renderizado obligatorio.

    Honradez del informe: un 100 estático nunca debe leerse como
    "contraste bien" (la limitación que la crítica externa destapó:
    .btn-primary{background:var(--x)} es invisible para el HTML puro)."""
    from .a11ycrit import RENDERED_ONLY, _C
    reason_txt = (T.get(lang, T['es'])).get('rendered_reason') or T['es']['rendered_reason']
    return [{
        'criterion': f"{c} {_C[c][1]['en'][0]}",
        'reason': reason_txt,
    } for c in sorted(RENDERED_ONLY)]


# ── oráculo semiautomático: lo que el motor no puede juzgar ─────────────────
# Tres reglas ACT aprobadas exigen mirar el contenido (qué muestra la imagen,
# de qué va la página) y por eso ningún motor automático las decide. El motor
# PREGUNTA (informe['questions'], clave separada de findings) y una persona o
# un agente responde con evidencia (a11yoracle.oracle). Nunca son hallazgos:
# no pasan por add(), no entran en la nota ni en summary. El id de la regla
# viaja en cada pregunta; a11yact.ACT_MAP las mapea por su señal.
QUESTION_RULES = {
    'heading_descriptive': ('2.4.6', 'b49b2e'),
    'alt_descriptive': ('1.1.1', 'qt1vmo'),    # Image accessible name is descriptive
    'title_descriptive': ('2.4.2', 'c4a8a4'),  # HTML page title is descriptive
    'image_no_text': ('1.4.5', '0va7u6'),      # HTML images contain no text
}
MAX_HEADING_QUESTIONS = 50
MAX_IMAGE_QUESTIONS = 50   # 0va7u6: una pregunta por imagen, con tope


_IMAGE_CSS_URL = re.compile(r'''url\(\s*(?:"([^"]*)"|'([^']*)'|([^)]*))\s*\)''', re.I)
_BACKGROUND_SHORTHAND = re.compile(r'(^|;)\s*background\s*:', re.I)


def _background_images(style):
    # Protect semicolons inside URLs before reading the inline declarations.
    sources = {}

    def placeholder(match):
        src = next(part.strip() for part in match.groups() if part is not None)
        key = str(len(sources))
        sources[key] = src
        return f'url({key})'

    style = _IMAGE_CSS_URL.sub(placeholder, style or '')
    # The shorthand also resets background-image.
    style = _BACKGROUND_SHORTHAND.sub(r'\1background-image:', style)
    value, _important = _css_declarations(style).get('background-image', ('', False))
    return [sources[key] for key in re.findall(r'url\((\d+)\)', value) if sources.get(key)]


def _oracle_questions(p, lang, name_sources):
    """Preguntas del oráculo del parseo `p`: (lista, imágenes omitidas, encabezados omitidos).

    Aplicabilidad, la de cada regla en lo que el HTML estático puede ver:
      b49b2e  encabezado semántico con nombre accesible no vacío
      qt1vmo  img/canvas/svg visible con nombre accesible no vacío y sin un
              ancestro con aria-label/aria-labelledby (named from author)
      c4a8a4  el primer <title> del documento, si no está vacío
      0va7u6  img, botón de imagen, SVG image, object de imagen o fondo CSS inline
    La excepción de qt1vmo para imágenes que no llegan a cargarse no se puede
    saber sin descargarlas: por ellas también se pregunta. question_id es un
    hash corto y estable de regla + selector + contenido, independiente del
    idioma del informe (la respuesta vale igual en es y en)."""
    import hashlib
    omitted = 0

    def _clean(value):
        return ' '.join(str(value or '').split())

    def _name(a, tag):
        """(nombre accesible, de dónde sale) o ('', ''), con las fuentes que
        nombra cada elemento según su naturaleza: aria-label y aria-labelledby
        resuelto en los tres; el <title> hijo en el svg; alt y luego title en
        el img (HTML-AAM). Un canvas NO se nombra por su texto de reserva ni
        por title: eso es descripción, y sin nombre la regla no le aplica."""
        labelled = _clean(' '.join((p._id_texts.get(_i, '') or '')
                                   for _i in (a.get('aria-labelledby') or '').split()))
        sources = [('aria-labelledby', labelled),
                   ('aria-label', _clean(a.get('aria-label')))]
        if tag == 'svg':
            sources.append(('svg-title', _clean(p._svg_titles.get(id(a), ''))))
        elif tag == 'object':
            sources.append(('title', _clean(a.get('title'))))
        elif tag in ('img', 'input'):
            sources += [('alt', _clean(a.get('alt'))), ('title', _clean(a.get('title')))]
        for source, value in sources:
            if value:
                return value, source
        return '', ''

    def _ask(out, signal, selector, content, data, text=None):
        criterion, rule = QUESTION_RULES[signal]
        question = {
            'question_id': hashlib.sha256(
                f'{rule}\n{selector}\n{content}'.encode('utf-8', 'replace')).hexdigest()[:12],
            'rule': rule,
            'criterion': criterion,
            'signal': signal,
            'selector': selector,
        }
        question.update(data)
        # `text` solo da forma a la frase; los datos medibles son `data`
        question['question'] = _t(lang, signal + '_nota').format(**(text or data))
        out.append(question)

    out = []
    for tag, a, hidden, _rendered, named_ancestor in p.oracle_images:
        # qt1vmo: visible, con nombre y sin ancestro nombrado por el autor;
        # presentation/none es decorativo declarado (sin nombre accesible)
        if tag not in ('img', 'canvas', 'svg') or hidden or named_ancestor \
                or (a.get('role') or '').strip().lower() in ('presentation', 'none'):
            continue
        src = _clean(a.get('src'))
        if tag == 'img' and not src:
            continue    # sin src no hay imagen que cargar (qt1vmo no aplica)
        name, source = _name(a, tag)
        if not name:
            continue
        data = {'tag': tag, 'src': src, 'accessible_name': name, 'name_source': source}
        _ask(out, 'alt_descriptive', p.element_path(a) or tag, f'{tag}|{name}|{src}', data,
             dict(data, src_label=f' ({src})' if src else ''))
    title = _clean(p.title)
    if title:
        # primer h1 con texto como pista de tema (uno vacío no dice nada)
        h1 = next((_clean(_text) for _lvl, _a, _text, _hidden in p.headings_raw
                   if _lvl == 1 and _clean(_text)), '')
        _ask(out, 'title_descriptive', path_segment('html', 1), f'{title}|{h1}',
             {'title': title, 'h1': h1})
    image_questions = 0
    for tag, a, _hidden, rendered, _named in p.oracle_images:
        # aria-hidden y role=presentation no cambian los píxeles visibles.
        if not rendered:
            continue
        resources = []
        if tag == 'img' or (tag == 'input' and (a.get('type') or '').strip().lower() == 'image'):
            src = (a.get('src') or '').strip()
            if src:
                resources.append(('src', src))
        elif tag == 'object' and _object_renders_nontext(a, images_only=True):
            resources.append(('data', a['data'].strip()))
        elif tag == 'image':
            attr = 'href' if 'href' in a else 'xlink:href'
            src = (a.get(attr) or '').strip()
            if src:
                resources.append((attr, src))
        resources.extend(('background', src) for src in _background_images(a.get('style')))
        name, _source = _name(a, tag)
        for origin, src in dict.fromkeys(resources):
            if image_questions >= MAX_IMAGE_QUESTIONS:
                omitted += 1
                continue
            content = src if origin == 'src' else origin + '|' + src
            _ask(out, 'image_no_text', p.element_path(a) or tag, content,
                 {'src': src, 'accessible_name': name, 'resource_origin': origin})
            image_questions += 1
    # Keep the existing question order and image budget independent.
    heading_count = 0
    for level, attrs, text, hidden in p.headings_raw:
        if hidden:
            continue
        labelled, label, title = name_sources(attrs)
        name = _clean(labelled or label or text.strip() or title)
        if not name:
            continue
        heading_count += 1
        if heading_count <= MAX_HEADING_QUESTIONS:
            _ask(out, 'heading_descriptive', p.element_path(attrs) or 'heading', name,
                 {'accessible_name': name, 'level': level})
    return out, omitted, max(0, heading_count - MAX_HEADING_QUESTIONS)


def _refresh_delay(content):
    """Return bounded (seconds, display) or None for an invalid refresh.

    Only the zero and 20-hour boundaries matter. Keep oversized values out of
    integer conversion and out of the report, regardless of Python version.
    """
    match = re.match(r'\s*([0-9]+)\s*(?:[;,]|$)', content or '')
    if not match:
        return None
    digits = match.group(1).lstrip('0') or '0'
    if len(digits) > 16:
        return 72001, '>72000'
    return int(digits), digits


def audit_html(html_text, url='(html)', lang='en', standard=None, target=None):
    """Analiza una cadena HTML y devuelve el informe de hallazgos (es/en)."""
    if isinstance(html_text, str) and len(html_text) > MAX_HTML:
        return {'url': url, 'error': _t(lang, 'err_too_big').format(mb=MAX_HTML // 1000000)}
    p = _Auditor()
    try:
        p.feed(html_text)
        p.close()
    except Exception as e:  # noqa: BLE001
        # un atributo hostil NO puede tirar la auditoría de 3 MB de página
        # válida: el mensaje viaja por el catálogo (es/en), como todo lo visible
        return {'error': _t(lang, 'err_unparseable').format(e=str(e)[:120])}

    # 1.3.1: grupos de radio (name compartido, ≥2) sin fieldset NI grupo ARIA
    # con nombre (role=group/radiogroup + aria-label: la otra técnica de H71)
    for nm, count in p._radio_group.items():
        if count >= 2 and nm not in p._radio_in_fieldset \
                and nm not in p._radio_in_group:
            p.missing_fieldsets += 1
    # 3.3.2: required sin indicación — la marca («*», «obligatorio») puede
    # vivir en el TEXTO del <label for> o del <label> envolvente, que el
    # parser vio después del campo
    for tag, a in p._required_pend:
        ph = (a.get('placeholder') or '').lower()
        title_ = (a.get('title') or '').lower()
        _lbl = (p._label_text_for.get(a.get('id') or '', '')
                + p._wrap_label_text.get(id(a), '')).lower()
        if not re.search(r'\*|requerid|obligator|obrigat[oóò]ri|'
                         r'required|necesari|precisa',
                         ph + title_ + _lbl):
            p.required_no_indication.append(f'{tag}[name={a.get("name","?")}]')

    # 3.3.2: un <label for=…> cuyo id no existe en el documento etiqueta
    # nada (el target puede declararse después: decisión post-parse)
    for _la, _lfor in p._label_for_pend:
        if _lfor not in p.ids and len(p.orphan_label_elems) < 40:
            p.orphan_labels += 1
            p.orphan_label_elems.append(_la)

    # id→texto resuelto de una vez (partes acumuladas en streaming)
    for _id, _parts in p._id_text_parts.items():
        p._id_texts[_id] = ' '.join(_parts).strip()

    # 4.1.2: nombre puesto a un elemento cuyo rol lo prohíbe. Con texto (el
    # propio o el de una referencia visible) el lector tiene algo que leer y
    # queda a revisión; sin texto, el nombre se pierde y es fallo.
    p.name_prohibited, p.name_prohibited_review = [], []
    for _tag, _a in p._name_proh_pend:
        _review = bool(p._name_proh_text.get(id(_a)))
        _labelled = (_a.get('aria-labelledby') or '').strip()
        if _labelled:
            _found = [_r for _r in _labelled.split() if _r in p.ids]
            if not _found:
                # no resuelve ninguna: manda el aria-label, si lo hay
                _review = not (_a.get('aria-label') or '').strip()
            elif all(_r not in p._hidden_ids for _r in _found):
                # todas visibles: revisión, salvo que el nombre quede vacío y
                # mande entonces el aria-label prohibido
                _review = not ((_a.get('aria-label') or '').strip() and not ' '.join(
                    p._id_texts.get(_r, '') for _r in _found).strip())
            # con alguna referencia oculta manda el texto del propio elemento
        (p.name_prohibited_review if _review else p.name_prohibited).append((_tag, _a))

    # centinela off-screen: decidir con los scripts YA completos (el <script>
    # llega después del link en el documento) — sin id o sin wiring = fallo
    for _tag, _tattrs, _tid in p._ahf_deferred:
        if not _tid or _tid not in p._scripts_text:
            p.aria_hidden_focusable.append(_tag)
            p.aria_hidden_focusable_elems.append(_tattrs)
    # candidatos stray-click que nunca cerraron (HTML truncado): sin
    # interactivo dentro registrado, cuentan igual — el documento está roto
    for _sp in p._stray_pend:
        if not _sp[3]:
            p.stray_clicks.append(_sp[0])
            p.stray_click_elems.append(_sp[1])

    # ── decisiones de nombre POST-parse ─────────────────────────────────────
    # Los ids de un aria-labelledby pueden declararse DESPUÉS del elemento que
    # lo referencia: la resolución se hace con el registro completo id→texto.
    # Nombre accesible práctico (orden accname): aria-label (no vacío tras
    # strip) → aria-labelledby resuelto → texto/alt → title.
    def _name_sources(a):
        lb = ' '.join((p._id_texts.get(i, '') or '').strip()
                      for i in (a.get('aria-labelledby') or '').split()).strip()
        return lb, (a.get('aria-label') or '').strip(), (a.get('title') or '').strip()

    # 4.1.2: diálogos sin nombre (visibles). El nombre del diálogo viene del
    # autor: aria-label, aria-labelledby resuelto o title — nunca del contenido
    for a in p._dialogs_pend:
        lb, al, ti = _name_sources(a)
        if not (lb or al or ti):
            _dr = (a.get('role') or 'dialog').strip().lower()
            p.dialogs_no_name.append(a.get('id') or ('(%s)' % _dr))
            p.dialogs_no_name_elems.append(a)

    for a, hidden in p.imgs_all:
        # presentación/none = decorativo declarado; hidden (aria-hidden, hidden,
        # display:none) queda fuera de 23a2a8; alt="" exacto = decorativo.
        # PERO un img presentacional ENFOCABLE (tabindex ≥ 0) sigue necesitando
        # nombre: sigue en la navegación por tab (ACT 23a2a8)
        _ti = (a.get('tabindex') or '').strip()
        _enfocable_img = _ti.isdecimal() and int(_ti) >= 0
        if hidden or ((a.get('role') or '').strip().lower() in ('presentation', 'none')
                      and not _enfocable_img):
            continue
        if 'alt' in a and (a['alt'] or '').strip():
            continue
        if 'alt' in a and (a['alt'] or '') == '':
            continue
        lb, al, ti = _name_sources(a)
        # <svg role=img> con <title> hijo: el título ES su nombre (accname)
        # — la vía recomendada por el W3C para gráficos accesibles
        _svgt = p._svg_titles.get(id(a), '')
        if not (al or lb or ti or _svgt):
            p.imgs_no_alt.append((a.get('src') or a.get('aria-label')
                                  or '(role=%s)' % ((a.get('role') or 'img').strip().lower() or 'img'))[:100])
            p.imgs_no_alt_elems.append(a)

    # 1.1.1: alt PRESENTE pero basura — filenames, palabras genéricas o
    # marcadores que PASAN el chequeo de presencia (axe image-alt incluido)
    # y aun así no dicen nada. Filtro, no veredicto: media, con ejemplos y
    # rutas. alt="" no entra (decorativo legítimo); sin alt lo juzga arriba.
    _alt_bad = []
    _alt_seen = {}
    for a, hidden in p.imgs_all:
        if hidden or (a.get('role') or '').strip().lower() in ('presentation', 'none'):
            continue
        _altv = ' '.join((a.get('alt') or '').split())
        if not _altv:
            continue
        _low = _altv.casefold()
        _reason = ''
        if _ALT_EXT_RX.search(_low):
            _reason = 'filename'
        elif _ALT_DUMP_RX.match(_low):
            _reason = 'filename'
        elif _low in _ALT_GENERIC:
            _reason = 'generic'
        elif len(_low.replace('.', '').strip()) <= 2:
            _reason = 'placeholder'
        if _reason:
            _alt_bad.append((_reason, _altv, a))
        else:
            _alt_seen.setdefault(_low, []).append(a)
    # duplicación en masa: el MISMO alt no vacío en ≥4 imágenes casi siempre
    # es una icon-list que debía ser alt=""
    for _low, _elems in _alt_seen.items():
        if len(_elems) >= 4:
            _alt_bad.append(('repeated', _elems[0].get('alt', _low), _elems[0]))
    _alt_pair_seen = set()
    _alt_bad_d = []
    for _reason, _altv, _a in _alt_bad:
        _key = (_reason, _altv.casefold())
        if _key in _alt_pair_seen:
            continue
        _alt_pair_seen.add(_key)
        _alt_bad_d.append((_reason, _altv, _a))
    p.alt_quality_bad = _alt_bad_d
    for a, hidden in p.inputs_image:
        if hidden:
            continue
        lb, al, ti = _name_sources(a)
        if not ((a.get('alt') or '').strip() or al or lb or ti):
            p.input_img_no_alt += 1
    for a, fallback, hidden in p.canvases:
        # canvas: la capa accesible suele inyectarla JS al renderizar el
        # gráfico — la señal estática es FILTRO (media); el pase rendered
        # juzga el nombre computado. Conservador: oculto/decorativo no acusa;
        # con texto de reserva no acusa (fallback content)
        if hidden or (a.get('role') or '').strip().lower() in ('presentation', 'none'):
            continue
        lb, al, ti = _name_sources(a)
        if al or lb or ti or fallback:
            continue
        p.canvas_no_layer.append(a)
        p.canvas_no_layer_elems.append(a)
    for a, fallback, hidden in p.objects:
        # ACT 8fc3b6: el <object> que incrusta imagen/audio/vídeo necesita
        # nombre. Fuera: oculto, con rol explícito (role=img lo juzga
        # img_no_alt; presentation/none es decorativo; otros roles, otras
        # reglas) y sin recurso no textual. Nombre: aria-label,
        # aria-labelledby resuelto, title o texto de reserva — el alt del
        # object NO nombra (caso fallido oficial), ni el alt de una img interna
        if hidden or (a.get('role') or '').strip() or not _object_renders_nontext(a):
            continue
        lb, al, ti = _name_sources(a)
        if al or lb or ti or fallback:
            continue
        p.objects_no_name.append(f'object[data="{(a.get("data") or "")[:60]}"]')
        p.objects_no_name_elems.append(a)
    for a, hidden in p.iframes_all:
        # tabindex=-1 saca el iframe del orden de tab: la regla lo excluye;
        # role=none/presentation le quita la semántica de iframe (ACT cae760)
        # SALVO que siga expuesto: un aria-* global con valor o tabindex
        # re-activan el rol implícito (resolución de conflictos, 46ca7f) y el
        # frame vuelve a necesitar título (axe frame-title, violation7)
        if hidden or (a.get('tabindex') or '').strip() == '-1':
            continue
        _ti = _tabindex_value(a)
        if (a.get('role') or '').strip().lower() in ('none', 'presentation') \
                and not (_ti is not None and _ti >= 0) \
                and not any(k in _ARIA_GLOBAL and (a.get(k) or '').strip() for k in a):
            continue
        lb, al, ti = _name_sources(a)
        if not ((a.get('title') or '').strip() or al or lb):
            p.iframes_no_title.append((a.get('src') or '')[:100])
            p.iframes_no_title_elems.append(a)
    for kind, a, text, img_attrs, hidden in p.controls_raw:
        # disabled/hidden quedan fuera. El value de un <button> NO es su
        # nombre (solo lo es en inputs) ni role=none exime (ACT 97a4e1)
        if hidden or 'disabled' in a:
            continue
        lb, al, ti = _name_sources(a)
        if kind.startswith('input:'):
            # input de botón: su nombre es el value. submit y reset SIN el
            # atributo ponen la etiqueta por defecto del navegador; type=button
            # no pone ninguna, y value="" las deja a todas sin nombre
            if al or lb or ti or (a.get('value') or '').strip() \
                    or (kind != 'input:button' and 'value' not in a):
                continue
            # su rol implícito es button: cuentan con los <button> (un hallazgo,
            # no uno por type)
            p.controls_by_kind.setdefault('button', []).append(a)
            continue
        _img_names = []
        for ia in img_attrs:
            # el interior aria-hidden NO es nombre (accname: excluido del
            # name-from-content) — el icono decorativo junto al texto no miente
            if (ia.get('aria-hidden') or '').strip().lower() == 'true':
                _img_names.append('')
                continue
            ilb, ial, iti = _name_sources(ia)
            _img_names.append((ia.get('alt') or '').strip() or ial or ilb or iti)
        if not (text.strip() or al or lb or ti
                or ' '.join(x for x in _img_names if x).strip()
                or (a.get('alt') or '').strip()):
            p.controls_by_kind.setdefault(kind, []).append(a)
    for level, a, text, hidden in p.headings_raw:
        if hidden:
            continue
        lb, al, _ti = _name_sources(a)
        heading_name = text.strip() or al or lb
        if not heading_name:
            p.empty_h += 1
        else:
            p.headings.append((level, heading_name[:80]))
            if level == 1:
                p.h1s += 1
            lowered = heading_name.lower().strip()
            # encabezado corto: solo SOSPECHOSO si no es un acrónimo/término
            # técnico conocido («FAQ», «API», «CSS»…) — len<4 en solitario
            # no prueba vaguedad
            _short_ok = heading_name.upper().replace(' ', '') in _SHORT_HEADINGS
            if (len(heading_name) < 4 and not _short_ok) or len(heading_name) > 120:
                p.vague_headings.append(f'h{level} "{heading_name[:40]}"')
            elif re.fullmatch(r'(secci[oó]n|section|chapter|cap[ií]tulo|m[aá]s|more|info|informaci[oó]n|information|details|detalle|click|ver|see|leer|read|continue|seguir)[\s\d.]*', lowered):
                p.vague_headings.append(f'h{level} "{heading_name[:40]}"')
            elif re.fullmatch(r'[\d.\s]+', lowered):
                p.vague_headings.append(f'h{level} "{heading_name[:40]}"')
    # texto directo de campos por rol (name-from-content): buffer salvado al
    # cerrar el elemento, recuperado por id
    _direct_text = {}
    for _tid, _buf in p._field_buffers.items():
        _direct_text[_tid] = ' '.join(_buf).strip()
    for tag, kind, a, en_label, hidden in p.fields_raw:
        if hidden or (a.get('role') or '').strip().lower() in ('none', 'presentation'):
            continue
        lb, al, ti = _name_sources(a)
        _is_labelable = tag in ('input', 'select', 'textarea', 'meter', 'progress', 'output')
        # name-from-content SOLO aplica a los roles que toman nombre del
        # contenido (checkbox, radio, switch, option…): un textbox NO — su
        # contenido no es su etiqueta (e086e5)
        _NAME_FROM_CONTENT = {'checkbox', 'radio', 'switch', 'option', 'menuitem',
                              'menuitemcheckbox', 'menuitemradio', 'tab', 'treeitem'}
        _content_name = ''
        if kind.startswith('role:') and kind.split(':', 1)[1] in _NAME_FROM_CONTENT:
            _content_name = _direct_text.get(a.get('id'), '') or next(
                (_txt for _fa, _txt in p._role_field_text
                 if _fa.get('role') == a.get('role') and not a.get('id') and not _fa.get('id')),
                '')
        _placeholder = (a.get('placeholder') or '').strip() if tag != 'select' else ''
        # el <label> SOLO cuenta con TEXTO (4ª pasada: un label VACÍO daba
        # nombre y Chromium exponía el campo sin nombre)
        _label_txt = (getattr(p, '_label_text_for', {}).get(a.get('id'), '')
                      or getattr(p, '_wrap_label_text', {}).get(id(a), '')).strip()
        _has_real_name = bool(al or lb or ti
                or (en_label and _is_labelable and _label_txt)
                or (_is_labelable and a.get('id') and a['id'] in p._labels_for
                    and getattr(p, '_label_text_for', {}).get(a.get('id'), '').strip())
                or _content_name)
        if not (_has_real_name or _placeholder):
            p.fields_no_label.append((kind or tag, (a.get('name') or '')[:60], a.get('id')))
            p.fields_no_label_elems.append(a)
    for tag, a, en_label, hidden in p._placeholder_candidates:
        # placeholder como ÚNICO nombre: revisión 3.3.2 (el accname del
        # navegador lo cuenta, pero como etiqueta es débil — se declara)
        if hidden:
            continue
        lb, al, ti = _name_sources(a)
        if not (lb or al or ti or en_label
                or (a.get('id') and a['id'] in p._labels_for)):
            p.placeholder_only.append(f'{tag}[placeholder="{(a.get("placeholder") or "")[:30]}"]')
            p.placeholder_only_elems.append(a)

    findings = []

    def add(severity, code, key_msg, **fmt):
        h = {'severity': severity, 'criterion': _crit(lang, code), 'signal': key_msg,
             'issue': _t(lang, key_msg, n=fmt.get('n')).format(**fmt)}
        h['remediation'] = _t(lang, key_msg + '_rem').format(**fmt)
        if type(fmt.get('n')) is int and fmt['n'] > 0:
            h['count'] = fmt['n']
        paths = fmt.pop('paths', None)
        if paths:
            h['paths'] = paths[:MAX_PATHS]
            anchors = [p._path_anchors.get(path) for path in h['paths']]
            if any(anchors):
                # alineada con `paths` (null = el elemento no tiene atributo
                # estable): identidad que sobrevive a insertar un hermano delante
                h['stable_paths'] = anchors
        findings.append(h)

    def add_ej(severity, code, key_msg, examples, **fmt):
        add(severity, code, key_msg, **fmt)
        findings[-1]['examples'] = examples[:MAX_EXAMPLES]

    if p.alt_quality_bad:
        _p_q = p._finding_paths(a for _, _, a in p.alt_quality_bad)
        add_ej('medium', '1.1.1', 'alt_quality',
               [_alt[:40] for _r, _alt, _a in p.alt_quality_bad],
               n=len(p.alt_quality_bad), paths=_p_q)
    if p.imgs_no_alt:
        _p_img = p._finding_paths(p.imgs_no_alt_elems)
        add_ej('high', '1.1.1', 'img_no_alt', p.imgs_no_alt,
               n=len(p.imgs_no_alt), paths=_p_img)
    if p.input_img_no_alt:
        add('high', '1.1.1', 'input_img_alt', n=p.input_img_no_alt)
    if p.canvas_no_layer:
        _p_canvas = p._finding_paths(p.canvas_no_layer_elems)
        add_ej('medium', '1.1.1', 'canvas_no_accessible_layer', p.canvas_no_layer,
               n=len(p.canvas_no_layer), paths=_p_canvas)
    if p.objects_no_name:
        add_ej('medium', '1.1.1', 'object_no_name', p.objects_no_name,
               n=len(p.objects_no_name),
               paths=p._finding_paths(p.objects_no_name_elems))
    # contenido CSS generado (::before/::after con texto) que nombra: los
    # cuatro motores lo exponen en el nombre (interop #250). El estático no
    # calcula CSS: suprime el FP solo cuando una regla con content entre-
    # comillado menciona el tag, clase o id del control (conservador; el
    # pase renderizado manda y lo ve siempre).
    _sel_con = [sel for sel, body in getattr(p, '_RE_RULE').findall(p._styles_text)
                if re.search(r'content\s*:\s*([\"\'])', body)]
    for tag, controls in p.controls_by_kind.items():
        if _sel_con:
            controls = [a for a in controls
                        if not any(re.search(r'(?:[.\[#\s>~+*]|^)' + re.escape(tok) + r'(?![\w-])', sel)
                                   for sel in _sel_con
                                   for tok in [tag] + (a.get('class') or '').split() + [a.get('id')]
                                   if tok)]
        if controls:
            add('high', '4.1.2', 'ctrl_name', n=len(controls), tag=tag,
                paths=p._finding_paths(controls))
    if p.aria_hidden_focusable:
        add('high', '4.1.2', 'aria_hidden_focusable',
            n=len(p.aria_hidden_focusable), tag=p.aria_hidden_focusable[0],
            paths=p._finding_paths(p.aria_hidden_focusable_elems))
    if p.aria_hidden_doc:
        # 1.3.1: el documento entero fuera del árbol de accesibilidad
        add('high', '1.3.1', 'aria_hidden_document', tag=p.aria_hidden_doc)
    if p.icon_fonts:
        _p_ifont = p._finding_paths(p.icon_fonts)
        add_ej('medium', '4.1.2', 'icon_font_name', _p_ifont,
               n=len(p.icon_fonts), paths=_p_ifont)
    if p.popover_targets_bad:
        _p_pop = p._finding_paths(p.popover_targets_bad)
        add_ej('low', '4.1.2', 'popover_target_bad', _p_pop,
               n=len(p.popover_targets_bad), paths=_p_pop)
    if p.popovers_no_role:
        _p_pnor = p._finding_paths(p.popovers_no_role)
        add_ej('low', '4.1.2', 'popover_no_role', _p_pnor,
               n=len(p.popovers_no_role), paths=_p_pnor)
    if p.dialogs_no_name:
        add('high', '4.1.2', 'dialog_unnamed',
            n=len(p.dialogs_no_name), det=', '.join(p.dialogs_no_name[:3]),
            paths=p._finding_paths(p.dialogs_no_name_elems))
    if p.fields_no_label:
        add_ej('high', '3.3.2', 'field_label',
               [f'{t} name={n or "(no name)"}' for t, n, _i in p.fields_no_label],
               n=len(p.fields_no_label),
               paths=p._finding_paths(p.fields_no_label_elems))
    if p.stray_clicks:
        add('high', '2.1.1', 'click_nonfocusable',
            n=len(p.stray_clicks), tag=p.stray_clicks[0],
            paths=p._finding_paths(p.stray_click_elems))
    if p.role_no_tabindex:
        add_ej('low', '2.1.1', 'role_no_tabindex', p.role_no_tabindex,
               n=len(p.role_no_tabindex), example=', '.join(p.role_no_tabindex[:3]),
               paths=p._finding_paths(p.role_no_tabindex_elems))
    if p.orphan_labels:
        add('low', '3.3.2', 'label_orphan', n=p.orphan_labels,
            paths=p._finding_paths(p.orphan_label_elems))
    if p._bad_list:
        add('medium', '1.3.1', 'list_structure', n=p._bad_list)
    if p._dl_bad:
        add('medium', '1.3.1', 'dl_structure', n=p._dl_bad,
            paths=p._finding_paths(p._dl_bad_elems))
    if p.root_tag in ('svg', 'math'):
        # documento no-HTML (svg/math como raíz): las señales de página
        # (idioma, título, bypass, encabezados) no aplican (ACT b5c3f8/3e12e1)
        pass
    elif not p.lang:
        add('medium', '3.1.1', 'lang_missing',
            paths=[path_segment('html', 1)])
    elif p.lang_error and p.lang_error[1]:
        add('medium', '3.1.1', 'lang_invalid', lang=p.lang)
    elif p.lang_error:
        # el idioma base existe; falla un subtag secundario (región, escritura)
        add('low', '3.1.1', 'lang_region_invalid', l=p.lang,
            sub=p.lang_error[0])
    # el PRIMER <title> del documento decide (modelo ACT 2779a5)
    p.title = p._titles_in_order[0] if p._titles_in_order else ''
    t_clean = (p.title or '').strip().lower()
    if not t_clean and p.root_tag not in ('svg', 'math'):
        add('medium', '2.4.2', 'title_missing')
    elif t_clean in ('untitled', 'documento', 'documento sin título', 'sin título',
                      'home', 'inicio', 'page 1', 'new page', 'página 1',
                      'untitled document', 'sin nombre', 'document'):
        add('low', '2.4.2', 'title_generic', t=t_clean)
    if p.iframes_no_title:
        add_ej('medium', '4.1.2', 'iframe_title', p.iframes_no_title,
               n=len(p.iframes_no_title),
               paths=p._finding_paths(p.iframes_no_title_elems))
    if p.videos and p.videos_no_caps_elems:
        add('medium', '1.2.2', 'video_captions', n=len(p.videos_no_caps_elems),
            paths=p._finding_paths(p.videos_no_caps_elems))
    if p.viewport:
        # valores inválidos también blocksn (ACT b4f0c3): user-scalable ha de
        # ser yes/true o numérico ≥ 1; maximum-scale numérico — si no parsea,
        # el zoom queda sin garantía y se acusa
        m_us = re.search(r'user-scalable\s*=\s*([\w.-]+)', p.viewport, re.I)
        if m_us:
            v = m_us.group(1).lower()
            try:
                allows = float(v) >= 1
            except ValueError:
                allows = v in ('yes', 'true')
            if not allows:
                add('high', '1.4.4', 'zoom_no',
                    paths=p._finding_paths([p._viewport_elem]))
        m_ms = re.search(r'maximum-scale\s*=\s*([\w.-]+)', p.viewport, re.I)
        if m_ms:
            _v_ms = m_ms.group(1)
            try:
                blocks = 0 <= float(_v_ms) < 2   # negativo: ignorado por el parser
            except ValueError:
                # basura blocks (ACT), salvo las palabras clave del viewport
                blocks = _v_ms.lower() not in ('device-width', 'device-height',
                                                'initial-scale', 'width', 'height')
            if blocks:
                # mismo daño que user-scalable=no (bloquea el zoom del usuario):
                # misma severidad — ACT b4f0c3 no las distingue
                add('high', '1.4.4', 'zoom_max', v=_v_ms,
                    paths=p._finding_paths([p._viewport_elem]))
    # meta refresh (2.2.1/ACT bc659a): gana el PRIMER meta que parsea según
    # los pasos del HTML (dígitos + ; o , o fin — un «0: url» con dos puntos
    # NO parsea y se salta); 0 segundos = redirección inmediata y > 72000
    # (20 h) quedan EXENTOS
    _mr = None
    _mr_elem = None
    for _idx_mr, _content in enumerate(p.meta_refreshes
                                       or ([p.meta_refresh] if p.meta_refresh else [])):
        delay = _refresh_delay(_content)
        if delay is not None:
            _mr, display = delay
            _mr_elem = p._meta_refresh_elems[_idx_mr] if _idx_mr < len(p._meta_refresh_elems) else None
            break
    if _mr is not None and 0 < _mr <= 72000:
        add('medium', '2.2.1', 'meta_refresh', v=_mr,
            paths=p._finding_paths([_mr_elem]))
    elif _mr is not None and _mr > 72000:
        # más de 20 horas: exento de 2.2.1 (bc659a) pero la página sigue
        # recargándose sola — ACT bisz58 no tiene esa excepción (2.2.4/3.2.5 AAA)
        add('low', '2.2.1', 'meta_refresh_long', v=display,
            paths=p._finding_paths([_mr_elem]))
    if p.positive_tabindices:
        add_ej('medium', '2.4.3', 'tabindex_pos',
               [f'{t}[tabindex={i}]' for t, i in p.positive_tabindices],
               n=len(p.positive_tabindices),
               paths=p._finding_paths(p.positive_tabindex_elems))
    # un toggle cuenta como mecanismo de abatido SOLO si la función que
    # invoca colapsa de verdad (su cuerpo, en el script de la página, toca
    # `display`): mover off-screen o aria-hidden no colapsa el bloque (3e12e1)
    _nav_collapsible = False
    for _oc in p._toggle_onclicks:
        for _nid in p._nav_ids:
            if _nid not in _oc:
                continue
            _m = re.match(r'\s*(\w+)\s*\(', _oc)
            if not _m:
                continue
            if _nav_collapsible:
                break
            _fn = re.search(r'function\s+' + _m.group(1) + r'\s*\([^)]*\)\s*\{(.{0,180})',
                            p._scripts_text, re.S)
            if _fn:
                _nav_collapsible = 'display' in _fn.group(1)
            else:
                # función en JS externo (no descargable): el NOMBRE decide —
                # hide/collapse/display colapsan; visibility/aria no (3e12e1)
                _nom = _m.group(1).lower()
                _nav_collapsible = not re.search(r'visib|aria', _nom) \
                    and bool(re.search(r'hide|hidden|collapse|display', _nom))
    if p.root_tag not in ('svg', 'math') and not (p.hay_main or p.hay_skip or _nav_collapsible):
        # revisión (best-practice al nivel de axe «bypass»): 2.4.1 aplica a
        # bloques REPETIDOS — en estático no se puede saber si se repiten
        add('low', '2.4.1', 'no_bypass')

    levels = [n for n, _ in p.headings]
    if levels:
        if p.h1s == 0:
            # best-practice (axe page-has-heading-one), no fallo 1.3.1: WCAG
            # no exige h1 — y en SPAs el h1 suele llegar del render del cliente
            add('low', '1.3.1', 'no_h1')
        elif p.h1s > 1:
            add('low', '1.3.1', 'multi_h1', n=p.h1s)
        prev = 0
        jumps = []
        for n in levels:
            if prev and n > prev + 1:
                jumps.append(f'h{prev}→h{n}')
            prev = n
        if jumps:
            add('low', '1.3.1', 'heading_skips', skips=', '.join(jumps[:5]))
    elif p.root_tag not in ('svg', 'math'):
        add('low', '1.3.1', 'no_headings')
    if p.empty_h:
        add('low', '1.3.1', 'empty_heading', n=p.empty_h)
    if p.heading_role_removed:
        add_ej('medium', '1.3.1', 'heading_role_removed', p.heading_role_removed,
               n=len(p.heading_role_removed), example=', '.join(p.heading_role_removed[:4]))
    if p.nested_main:
        add_ej('medium', '1.3.1', 'nested_main', p.nested_main,
               n=len(p.nested_main), example=', '.join(p.nested_main[:4]))
    if p.fake_lists:
        add_ej('low', '1.3.1', 'fake_list', p.fake_lists,
               n=len(p.fake_lists), example=', '.join(p.fake_lists[:3]))
    if p.a_no_href:
        add_ej('medium', '2.1.1', 'a_no_href', p.a_no_href,
               n=len(p.a_no_href), example=', '.join(p.a_no_href[:4]))
    if p.alert_polite:
        add_ej('low', '4.1.2', 'alert_polite', p.alert_polite,
               n=len(p.alert_polite), example=', '.join(p.alert_polite[:3]))
    if p.lang_xml_mismatch:
        add_ej('low', '3.1.2', 'lang_xml_mismatch', p.lang_xml_mismatch,
               n=len(p.lang_xml_mismatch), example=', '.join(p.lang_xml_mismatch[:4]))
    if p.nested_interactive:
        _ej_ni = [_t(lang, 'nested_interactive_ej_nota').format(tag=_in, anc=_out)
                  for _in, _out in p.nested_interactive]
        add_ej('medium', '4.1.2', 'nested_interactive', _ej_ni,
               n=len(_ej_ni), example=', '.join(_ej_ni[:4]))
    if p.aria_level_gt6:
        add_ej('low', '1.3.1', 'aria_level_gt6', p.aria_level_gt6,
               n=len(p.aria_level_gt6), example=', '.join(p.aria_level_gt6[:4]))
    # invokers: validación POST-parse contra el registro de ids (el destino
    # puede declararse después del botón)
    for _ref, _cmd, _bt, _owner in p._invokers:
        _dst = p._id_tag.get(_ref)
        if _owner and _bt in ('submit', 'reset'):
            # WHATWG (feb-2025): un submit/reset con dueño de form JAMÁS
            # invoca: manda el submit. Aunque el destino exista y case, el
            # command es un no-op silencioso para el usuario
            if _dst is not None and len(p.invoker_bad) < 8:
                p.invoker_bad.append(
                    _t(lang, 'invoker_dead_submit_nota').format(t=_bt))
        elif _dst is None:
            if len(p.invoker_bad) < 8:
                p.invoker_bad.append(_t(lang, 'invoker_no_target_nota').format(ref=_ref[:20]))
        elif _cmd in ('show-modal', 'close') and _dst[0] != 'dialog':
            if len(p.invoker_bad) < 8:
                p.invoker_bad.append(
                    _t(lang, 'invoker_bad_dialog_nota').format(cmd=_cmd, tag=_dst[0]))
        elif _cmd in ('show-popover', 'hide-popover', 'toggle-popover') \
                and not _dst[1]:
            if len(p.invoker_bad) < 8:
                p.invoker_bad.append(
                    _t(lang, 'invoker_bad_popover_nota').format(cmd=_cmd, tag=_dst[0]))
    if p.invoker_bad:
        add_ej('medium', '4.1.2', 'invoker_command_bad', p.invoker_bad,
               n=len(p.invoker_bad), example=', '.join(p.invoker_bad[:4]))
    # select[autofocus] (3.2.1): solo los que llevan script de cambio de
    # contexto; el atributo solo no cambia nada y no es hallazgo
    if p.select_auto_focus:
        add_ej('medium', '3.2.1', 'select_auto_focus', p.select_auto_focus,
               n=len(p.select_auto_focus), example=', '.join(p.select_auto_focus[:4]),
               paths=p._finding_paths(p.select_auto_focus_elems))
    if p.select_auto_focus_input:
        add_ej('low', '3.2.2', 'select_auto_focus_input', p.select_auto_focus_input,
               n=len(p.select_auto_focus_input),
               example=', '.join(p.select_auto_focus_input[:4]),
               paths=p._finding_paths(p.select_auto_focus_input_elems))
    # contexto requerido por rol: se resuelve aquí porque el dueño por
    # aria-owns puede declararse después que el elemento que salva
    role_contexts = {}
    orphans = 0
    for _a, _rv, context in p._role_ctx_pending:
        known = role_contexts.setdefault(_rv, {})
        if (p._context_satisfied(_rv, p._owned_by.get(_a.get('id')), known)
                or p._context_satisfied(_rv, context, known)):
            continue
        orphans += 1
        if len(p.role_orphans) < 5:
            p.role_orphans.append(f'role="{_rv}": {"/".join(_ROLE_PARENTS[_rv])}')
            p.role_orphan_elems.append(_a)
    # roles que un <script> inyecta en una raíz sombra: en el flat tree son hijos
    # del anfitrión, así que su contexto es el del elemento con ese id
    for _host, _roles in _shadow_injected_roles(p._scripts_text):
        _ctx, _host_attrs = p._ctx_of_id.get(_host, (None, None))
        if _ctx is None:
            continue     # anfitrión no estático (lo crea el script): no se sabe
        for _rv in _roles:
            known = role_contexts.setdefault(_rv, {})
            if p._context_satisfied(_rv, _ctx, known):
                continue
            orphans += 1
            if len(p.role_orphans) < 5:
                p.role_orphans.append(f'role="{_rv}" in shadow DOM of #{_host}')
                p.role_orphan_elems.append(_host_attrs)
    if orphans:
        add_ej('medium', '1.3.1', 'role_orphan', p.role_orphans,
               n=orphans, example=', '.join(p.role_orphans[:4]),
               paths=p._finding_paths(p.role_orphan_elems))
    # skips (F89): SOLO enlaces con vocabulario de salto (patrón 3e12e1) cuyo
    # destino no existe. Una nota al pie rota es otro aviso (y menor): el
    # mecanismo de bypass ROTO es lo que deja a quien navega atrapado en la
    # repetitive nav (2.4.1 medium). El navegador decodifica el fragmento
    # antes de buscar el id (#secci%C3%B3n llega a id="sección") y también
    # resuelve el destino clásico <a name="…"> (medido en Chromium 147).
    for _ref, _a in p._skip_hrefs:
        _target = unquote(_ref)
        if _target and _target not in p.ids and _target not in p._name_anchors \
                and len(p.skip_broken) < 8:
            p.skip_broken.append(f'#{_ref[:24]}')
            p.skip_broken_elems.append(_a)
    if p.skip_broken:
        add_ej('medium', '2.4.1', 'skip_broken', p.skip_broken,
               n=len(p.skip_broken), example=', '.join(p.skip_broken[:4]),
               paths=p._finding_paths(p.skip_broken_elems))
    if p.headers_bad:
        examples = [f'headers="{token[:20]}"' for token, _ in p.headers_bad[:5]]
        add_ej('medium', '1.3.1', 'headers_attr_bad', examples,
               n=len(p.headers_bad), example=', '.join(examples[:4]),
               paths=p._finding_paths(cell for _, cell in p.headers_bad))

    # 1.4.12: decidir los candidatos con la hoja de estilos ya completa (el
    # <style> puede venir después del texto). Solo es fallo si el valor es más
    # estrecho que el mínimo de WCAG; lo que no se puede saber no se acusa
    if p._spacing_pending:
        _font_css = p._styles_text
        if re.search(r'font-size\s*:|(?<![\w-])font\s*:', _font_css, re.I):
            _font_rules, _font_unknown = _stylesheet_font_rules(_font_css)
        else:
            _font_rules, _font_unknown = [], False
        if p._icon_links:      # hoja externa: su font-size es inaccesible
            _font_unknown = True
        for _tag, _prop, _value, _chain, _fixed in p._spacing_pending:
            _font = _font_size_px(_chain, _font_rules, _font_unknown)
            if _fixed is not None and _font[0] \
                    and _fixed[0] * _TEXT_MIN_EM * _font[0] <= _fixed[1]:
                continue    # cabe en el ancho fijo: sin soft wrap break (ACT 78fd32)
            _ratio = _spacing_ratio(_prop, _value, _font)
            if _ratio is not None and _ratio + 1e-9 < _SPACING_MIN[_prop] \
                    and len(p.text_spacing_important) < 12:
                p.text_spacing_important.append(
                    f'{_tag}[{_prop}:{_value} !important]')

    if p.text_spacing_important:
        add_ej('medium', '1.4.12', 'text_spacing_important', p.text_spacing_important,
               n=len(p.text_spacing_important), example=', '.join(p.text_spacing_important[:4]))
    if p.tables and p.tables_with_th < p.tables:
        add('medium', '1.3.1', 'table_no_th', n=p.tables - p.tables_with_th,
            paths=p._finding_paths(p.tables_no_th_elems))
    if p.tables_complex_unassoc_elems:
        _p_tcx = p._finding_paths(p.tables_complex_unassoc_elems)
        add_ej('low', '1.3.1', 'table_complex_no_assoc', _p_tcx,
               n=len(p.tables_complex_unassoc_elems), paths=_p_tcx,
               det=', '.join(_p_tcx[:3]))
    if p.blank_no_warning:
        add('low', '3.2.5', 'blank_no_warning', n=p.blank_no_warning,
            paths=p._finding_paths(p.blank_no_warning_elems))
    dups = sum(1 for _c, k in p.ids.items() if k > 1)
    if dups:
        add_ej('low', '4.1.2', 'dup_ids',
               [f'"{_c}" ×{_k}' for _c, _k in list(p.ids.items()) if _k > 1],
               n=dups)

    # --- v3.1: validez ARIA, autocomplete, enlaces, landmarks, accesskey ---
    broken_refs, broken_src = [], []
    for attr, refs, src in p.aria_lists:
        # una referencia viva basta (accname 2B salta las muertas; axe la da
        # por buena): la lista entera muerta es la que deja al elemento sin
        # la descripción o el nombre que prometía
        if all(ref not in p.ids for ref in refs):
            broken_refs.append(f'{attr}="#{" ".join(refs)}"')
            broken_src.append(src)
    if broken_refs:
        add_ej('high', '4.1.2', 'aria_ref_missing', broken_refs, n=len(broken_refs),
               example=', '.join(broken_refs[:4]), paths=p._finding_paths(broken_src))
    # relaciones: una lista de activedescendant debe resolver entera; de las
    # demás basta con que resuelva una referencia
    _link_refs = {}
    for attr, ref, src in p.aria_links:
        _link_refs.setdefault((id(src), attr), (src, attr, []))[2].append(ref)
    broken_links = []
    for src, attr, refs in _link_refs.values():
        _missing = sum(ref not in p.ids for ref in refs)
        if _missing == len(refs) or (attr == 'aria-activedescendant' and _missing):
            broken_links.append((f'{attr}="#{" ".join(refs)}"', src))
    if broken_links:
        add_ej('medium', '4.1.2', 'aria_relation_missing',
               [label for label, _ in broken_links], n=len(broken_links),
               example=', '.join(label for label, _ in broken_links[:4]),
               paths=p._finding_paths(src for _, src in broken_links))
    if p.aria_values:
        _labels = {'es': {'bool': 'true/false', 'int': 'entero', 'num': 'número', 'tokens': 'valores'},
                'en': {'bool': 'true/false', 'int': 'integer', 'num': 'number', 'tokens': 'one of'}}
        axes = [f"{v['attr']}=\"{v['val']}\" ({v['valid_tokens'] if v['type'] == 'tokens' else ('≥ %d' % v['min'] if v['type'] == 'min' else _labels[lang][v['type']])})"
                for v in p.aria_values]
        add_ej('medium', '4.1.2', 'aria_value_invalid', axes,
               n=len(p.aria_values), example=', '.join(axes[:4]),
               paths=p._finding_paths(p.aria_value_elems))
    if p.unknown_roles:
        # en orden de aparición: cada ejemplo es el elemento de su misma posición en paths
        _roles = list(dict.fromkeys(p.unknown_roles))
        add_ej('medium', '4.1.2', 'role_unknown', _roles, n=len(p.unknown_roles),
               example=', '.join(f'"{r}"' for r in _roles[:4]),
               paths=p._finding_paths(p.unknown_role_elems))
    # 4.1.2: nombre puesto a un elemento cuyo rol lo prohíbe
    for _key, _items in (('aria_name_prohibited', p.name_prohibited),
                         ('aria_name_prohibited_review', p.name_prohibited_review)):
        if _items:
            _examples = [_naming_example(_tag, _a) for _tag, _a in _items]
            add_ej('low' if _key.endswith('_review') else 'medium', '4.1.2', _key, _examples,
                   n=len(_items), example=', '.join(_examples[:4]),
                   paths=p._finding_paths(_a for _, _a in _items))
    if p.roles_without_state:
        add_ej('medium', '4.1.2', 'role_required_attr', p.roles_without_state,
               n=len(p.roles_without_state), example=', '.join(p.roles_without_state[:4]),
               paths=p._finding_paths(p.roles_without_state_elems))
    if p.unknown_aria_attrs:
        _unknown = list(dict.fromkeys(x.split('=')[0] for x in p.unknown_aria_attrs))
        add_ej('medium', '4.1.2', 'aria_attr_unknown', _unknown,
               n=len(p.unknown_aria_attrs), example=', '.join(_unknown[:4]),
               paths=p._finding_paths(p.unknown_aria_elems))
    if p.attr_not_permitted:
        add_ej('medium', '4.1.2', 'aria_attr_not_permitted', p.attr_not_permitted,
               n=len(p.attr_not_permitted), example=', '.join(p.attr_not_permitted[:4]),
               paths=p._finding_paths(p.attr_not_permitted_elems))
    if p.decorative_exposed:
        add_ej('medium', '1.1.1', 'decorative_exposed', p.decorative_exposed,
               n=len(p.decorative_exposed), example=', '.join(p.decorative_exposed[:4]),
               paths=p._finding_paths(p.decorative_exposed_elems))
    if p.presentational_focusable:
        add_ej('medium', '4.1.2', 'presentational_children_focusable', p.presentational_focusable,
               n=len(p.presentational_focusable), example=', '.join(p.presentational_focusable[:4]),
               paths=p._finding_paths(p.presentational_focusable_elems))
    if p.missing_autocomplete:
        add_ej('medium', '1.3.5', 'autocomplete', p.missing_autocomplete,
               n=len(p.missing_autocomplete), example=', '.join(p.missing_autocomplete[:4]),
               paths=p._finding_paths(p.autocomplete_elems))
    if p.autocomplete_invalid:
        add_ej('medium', '1.3.5', 'autocomplete_invalid', p.autocomplete_invalid,
               n=len(p.autocomplete_invalid), example=', '.join(p.autocomplete_invalid[:4]))
    if p.autocomplete_mismatch:
        add_ej('medium', '1.3.5', 'autocomplete_mismatch', p.autocomplete_mismatch,
               n=len(p.autocomplete_mismatch), example=', '.join(p.autocomplete_mismatch[:4]))
    if p.media_autoplay:
        add('medium', '1.4.2', 'video_autoplay', n=p.media_autoplay,
            paths=p._finding_paths(p.media_autoplay_elems))
    # 2.5.3, veredicto POST-parse (4ª pasada): el nombre EFECTIVO por
    # precedencia accname — labelledby (ids resueltos, unidos en orden) GANA
    # a aria-label. El nombre del propio contenido cumple trivialmente.
    def _lin_words(txt):
        txt = re.sub(r'\([^)]*\)', ' ', txt)
        return [w for w in re.sub(r'[^\w\s]|_', '', txt.lower()).split() if w]
    _icon_font = bool(re.search(
        r"font-family\s*:[^;}]*?(Material[+ ]Icons|Font Awesome|glyphicon|icomoon|feather)"
        r"|@font-face[^}]*?(Material[+ ]Icons|Font Awesome|glyphicon|icomoon|feather)",
        getattr(p, '_styles_text', ''), re.I)) or bool(re.search(
        r'fonts\.googleapis\.com/icon|/material-icons|font-?awesome|/icomoon',
        ' '.join(getattr(p, '_icon_links', [])), re.I))
    label_mismatch_count = 0
    label_mismatches = []
    label_mismatch_elements = []
    for _vis, _al, _lb_ids, _a in p.label_in_name_raw:
        _lb_txt = ' '.join((p._id_texts.get(i, '') or '').strip()
                           for i in _lb_ids if (p._id_texts.get(i, '') or '').strip())
        _name_eff = _lb_txt or _al
        _vp, _np2 = _lin_words(_vis), _lin_words(_name_eff)
        if not (_vp and _np2):
            continue
        if len(_vp) == 1 and len(_vp[0]) <= 2 and _vp[0].isalpha():
            continue    # letra-símbolo única (X, emoji): texto no verbal
        # fuente-icono: SOLO controles de token único (ligadura); un botón de
        # texto con dos palabras JAMÁS es un glifo (4ª pasada)
        if _icon_font and len(_vp) == 1:
            continue
        # RODAJA CONTIGUA EXACTA: «discover it» no cabe en «discover italy»
        if ' ' + ' '.join(_vp) + ' ' not in ' ' + ' '.join(_np2) + ' ':
            label_mismatch_count += 1
            if len(label_mismatches) < 5:
                label_mismatches.append((_vis[:40], _name_eff[:60]))
                label_mismatch_elements.append(_a)
    if label_mismatches:
        _ln = label_mismatches[0]
        add_ej('medium', '2.5.3', 'label_in_name',
               [f'«{t}» vs name «{al}»' for t, al in label_mismatches],
               n=label_mismatch_count, example=f'{_ln[0]} ≠ {_ln[1]}',
               paths=p._finding_paths(label_mismatch_elements))
    if p.lang_parts_invalid:
        # count = elementos con lang inválido; examples = formas distintas (tag + atributo)
        add_ej('medium', '3.1.2', 'element_lang_invalid', p.lang_parts_invalid,
               n=max(len(p.lang_parts_elems), len(p.lang_parts_invalid)),
               example=', '.join(p.lang_parts_invalid[:4]),
               paths=p._finding_paths(p.lang_parts_elems))
    if p.down_events:
        add_ej('medium', '2.5.2', 'down_event', p.down_events,
               n=len(p.down_events), example=', '.join(p.down_events[:4]))
    # forms deep-dive
    if p.placeholder_only:
        add_ej('high', '3.3.2', 'placeholder_only', p.placeholder_only,
               n=len(p.placeholder_only), example=', '.join(p.placeholder_only[:3]),
               paths=p._finding_paths(p.placeholder_only_elems))
    if p.required_no_indication:
        add_ej('low', '3.3.2', 'required_no_indication', p.required_no_indication,
               n=len(p.required_no_indication), example=', '.join(p.required_no_indication[:3]))
    if p.missing_fieldsets:
        add('medium', '1.3.1', 'fieldset_missing', n=p.missing_fieldsets)
    if p.vague_labels:
        add_ej('low', '2.4.6', 'label_vague', p.vague_labels,
               n=len(p.vague_labels), example=', '.join(p.vague_labels[:3]))
    if p.financial_no_confirm:
        add('medium', '3.3.4', 'financial_no_confirm', n=p.financial_no_confirm)
    if p.vague_headings:
        add_ej('low', '2.4.6', 'heading_quality', p.vague_headings,
               n=len(p.vague_headings), example=', '.join(p.vague_headings[:3]))
    if p.char_shortcuts:
        add_ej('low', '2.1.4', 'char_shortcut', p.char_shortcuts,
               n=len(p.char_shortcuts), example=', '.join(p.char_shortcuts[:3]))
    if p.drag_handlers:
        add_ej('low', '2.5.7', 'drag_no_alt', p.drag_handlers,
               n=len(p.drag_handlers), example=', '.join(p.drag_handlers[:3]))
    # 4.1.3: señal de REVISIÓN y solo con evidencia fuerte de interactividad
    # propia (handlers de arrastre/clicks huérfanos/atajos) — un <script>
    # cualquiera (analytics, JSON-LD) o un campo sin label NO crean mensajes
    # de estado: 4.1.3 solo aplica cuando EXISTEN mensajes que anunciar
    dynamic = bool(p.stray_clicks or p.char_shortcuts or p.drag_handlers)
    if dynamic and p.status_regions == 0:
        add('low', '4.1.3', 'no_status_regions')
    if p.live_hidden:
        _p_lh = p._finding_paths(p.live_hidden_elems)
        add_ej('low', '4.1.3', 'live_region_hidden', p.live_hidden,
               n=len(p.live_hidden), paths=_p_lh)
    if p.paste_blocks:
        add_ej('medium', '3.3.8', 'paste_block', p.paste_blocks,
               n=len(p.paste_blocks), paths=p._finding_paths(p.paste_block_elems))
    if p.audio_no_tr:
        add_ej('low', '1.2.1', 'audio_no_transcript', p.audio_no_tr,
               n=len(p.audio_no_tr), paths=p._finding_paths(p.audio_no_tr_elems))
    # 2.3.3 (AAA): View Transitions sin anulación de movimiento. La API no
    # respeta prefers-reduced-motion por diseño: el override lo pone el CSS
    # (o el JS) de la página; sin él, cada navegación anima al que pidió calma
    _vt_css = 'view-transition-name' in p._styles_text or '::view-transition' in p._styles_text
    _vt_js = 'startViewTransition' in p._scripts_text
    _vt_guard = 'prefers-reduced-motion' in (p._styles_text + ' ' + p._scripts_text)
    if (_vt_css or _vt_js) and not _vt_guard:
        add('low', '2.3.3', 'view_transitions_motion',
            where=('CSS' if _vt_css else 'script'))
    if p.images_of_text:
        _ej_img = [_t(lang, 'images_of_text_ej_nota').format(n=k) for k in p.images_of_text]
        add_ej('low', '1.4.5', 'images_of_text', _ej_img,
               n=len(p.images_of_text), ej2='')
    if p.captchas:
        add_ej('medium', '3.3.8', 'captcha', p.captchas,
               n=len(p.captchas), example=', '.join(p.captchas[:2]))
    # v3.12: partial signals on previously manual-only criteria
    if p.mobiles:
        add_ej('low', '2.2.2', 'motion_moving', p.mobiles,
               n=len(p.mobiles), example=', '.join(p.mobiles[:3]))
    if p.gestures:
        add_ej('low', '2.5.1', 'gesture_no_click', p.gestures,
               n=len(p.gestures), example=', '.join(p.gestures[:3]))
    if p.focus_blur:
        add_ej('high', '2.1.1', 'onfocus_blur', p.focus_blur,
               n=len(p.focus_blur),
               paths=p._finding_paths(p.focus_blur_elems))
    if p.motions:
        add_ej('low', '2.5.4', 'motion_actuation', p.motions,
               n=len(p.motions), example=', '.join(p.motions[:3]))
    # 1.3.4 (ACT b33eff): html o body girado 90° en una orientación respecto a
    # la otra por un @media que prueba orientation — se decide con la hoja
    # completa (el <style> puede venir después del cuerpo)
    if p._root_attrs and re.search(r'orientation\s*:', p._styles_text, re.I):
        try:
            _locks = _orientation_css_locks(p._styles_text, p._root_attrs)
        except Exception:  # noqa: BLE001 — una hoja hostil jamás tira la auditoría
            _locks = []
        for _tag, _example in _locks:
            p.orientation_locks.append(_example)
            p.orientation_lock_elems.append(p._root_attrs[_tag])
    if p.orientation_locks:
        add_ej('low', '1.3.4', 'orientation_lock', p.orientation_locks,
               n=len(p.orientation_locks), example=', '.join(p.orientation_locks[:2]),
               paths=p._finding_paths(p.orientation_lock_elems))
    if p.videos and p.videos_no_desc_elems:
        add('low', '1.2.3', 'audio_desc_missing', n=len(p.videos_no_desc_elems),
            paths=p._finding_paths(p.videos_no_desc_elems))
    if p.sensory:
        add('low', '1.3.3', 'sensory_text', example='; '.join(p.sensory[:2])[:70])
    lm_dups = [f'{lm} ×{t[1]}' for lm, t in p.landmarks.items()
               if t[1] > 1 and t[0] == t[1]]
    if lm_dups:
        add('low', '1.3.1', 'landmark_dup', n=len(lm_dups), example=', '.join(lm_dups[:4]))
    if p.generics >= 2:   # un enlace genérico único suele desambiguarse por contexto
        gen = [f'«{k}»' for k in p.links if k in _GENERIC_TEXT][:4]
        add('low', '2.4.4', 'generic_link', n=p.generics, example=', '.join(gen),
            paths=p._finding_paths(p.generic_link_elems))
    same = sum(1 for _k, hrefs in p.links.items() if len(hrefs) > 1)
    if same:
        _same_elems = [p.links_elems.get(_k, [None])[0]
                       for _k, _hs in p.links.items() if len(_hs) > 1]
        add('low', '2.4.4', 'same_name_links', n=same,
            paths=p._finding_paths(_same_elems))
    ak_dups = [f'"{k}" ×{v}' for k, v in p.accesskeys.items() if v > 1]
    if ak_dups:
        add('low', '2.1.1', 'accesskey_dup', n=len(ak_dups), example=', '.join(ak_dups[:4]))
    if p.labels_for_dups:
        add('low', '3.3.2', 'multi_label', n=len(p.labels_for_dups))

    severity_order = {'high': 0, 'medium': 1, 'low': 2}
    findings.sort(key=lambda h: severity_order[h['severity']])
    summary = {s: sum(1 for h in findings if h['severity'] == s)
               for s in ('high', 'medium', 'low')}
    page_lang = (p.lang or '').split('-')[0].lower() if getattr(p, 'lang', None) else ''
    reading = _reading_level(' '.join(p._visible_text),
                             page_lang if page_lang in ('es', 'en') else lang)

    import hashlib as _hl
    # oráculo semiautomático: lo que exige juzgar el contenido sale como
    # pregunta, aparte de los hallazgos (no entra en la nota ni en summary)
    questions, questions_cut, headings_cut = _oracle_questions(p, lang, _name_sources)
    res = {
        'mode': 'static',
        'url': url,
        'source_sha256': _hl.sha256(html_text.encode('utf-8', 'replace')).hexdigest(),
        'reading_level': reading,
        'score': compute_score(findings),
        'score_note': _t(lang, 'score_note'),
        'not_measured': _not_measured(lang),
        'elements_scanned': p.elements,
        'summary': summary,
        'findings': findings,
        'questions': questions,
        'limits': _t(lang, 'limits'),
    }
    if headings_cut:
        res['heading_questions_truncated'] = headings_cut
    if questions_cut:
        # tope de preguntas por imagen alcanzado: se dice, nunca se calla
        res['questions_truncated'] = questions_cut
    # rasgos de aplicabilidad (evidencia positiva para a11yscope): cuentan
    # lo que el parser VIO, no lo que dejó de señalar. Va SIEMPRE (vacío es
    # evidencia: el parser corrió y no vio ninguno) — un informe sin bloque
    # es un informe viejo y a11yscope no propone nada sobre él.
    res['features'] = dict(sorted(p.features.items()))
    # --standard en301549: cláusula EN por hallazgo + bloque del estándar
    if standard == 'en301549':
        from . import a11yen301549 as _enstd
        _tgt = target or _enstd.target_for_mode('static')
        res['standard'] = _enstd.standard_block(_tgt, lang)
        for h in findings:
            _cl = _enstd.clause_for(h['criterion'].split(' ')[0], _tgt)
            if _cl:
                h['clause'] = _cl
    elif standard == 'rgaa':
        from . import a11yrgaa as _rg
        res['standard'] = _rg.standard_block(lang)
        for h in findings:
            _rgaa = _rg.rgaa_for_sc(h['criterion'].split(' ')[0])
            if _rgaa:
                h['rgaa'] = _rgaa
    # overlays detectados: dato del informe (diligencia de compra), nunca un
    # hallazgo — no hay criterio WCAG que anclar y el score no se toca
    overlays, _seen = [], set()
    for _src in p._script_srcs:
        _low = _src.lower()
        for _vendor, _pats in _OVERLAY_WIDGETS:
            if _vendor not in _seen and any(_p in _low for _p in _pats):
                _seen.add(_vendor)
                overlays.append({'vendor': _vendor, 'evidence': _src[:180]})
    if overlays:
        res['overlay_widgets'] = overlays
        res['overlay_widgets_note'] = _t(lang, 'overlay_widgets_note')

    # enlace a la declaración de accesibilidad: requisito LEGAL europeo
    # (Directiva 2016/2102 art. 7 y RD 1112/2018) que nuestras auditorías de
    # conformidad deben poder verificar, pero NINGÚN criterio WCAG lo dicta —
    # sale como dato de informe (presente con su href / ausente), jamás
    # hallazgo. Vocabulario es/en/pt/fr/de/nl/sv/fi/da en ambos órdenes.
    _stmt = re.compile(
        r'toegankelijkheidsverklaring|tillg[aä]nglighetsredog[oö]relse|'
        r'saavutettavuusseloste|'
        r'(declaraci[oó]n|statement|erkl[aä]rung|declara[cç][aã]o|verklaring|'
        r'redog[oö]relse|seloste|erkl[eæ]ring)[^a-z0-9]{0,4}'
        r'(?:(?:de|da|do|di|della|du|of|zur|zum)\s+)?[^a-z0-9]{0,4}'
        r'(accesibilidad|accessibility|barrierefreiheit|acessibilidade|'
        r'accesibilidade|toegankelijkheid|tillg[aä]nglighet|saavutettavuus|'
        r'dostupnost)|'
        r'(accesibilidad|accessibility|barrierefreiheit|acessibilidade|'
        r'accesibilidade|toegankelijkheid|tillg[aä]nglighet|saavutettavuus)'
        r'[^a-z0-9]{0,4}(?:(?:de|da|do|di|della|du|of|zur|zum)\s+)?[^a-z0-9]{0,4}'
        r'(declaraci[oó]n|statement|erkl[aä]rung|declara[cç][aã]o|verklaring|'
        r'redog[oö]relse|seloste|erkl[eæ]ring)', re.I)
    _stmt_links = []
    for _tag, _a, _txt, _imgs, _hidden in p.controls_raw:
        if len(_stmt_links) >= 3:
            break
        _href = (_a.get('href') or '').strip()
        _img_alts = ' '.join((ia.get('alt') or '') for ia in (_imgs or []))
        _full = ' '.join(x for x in (_txt, _img_alts) if x).strip()
        if _href and not _hidden and _stmt.search(_full or ''):
            _stmt_links.append({'text': _full[:60], 'href': _href[:120]})
    res['accessibility_statement'] = {'found': bool(_stmt_links),
                                      'links': _stmt_links}
    if not _stmt_links:
        res['accessibility_statement_note'] = _t(lang, 'statement_note')
    return res


class _FetchError(ValueError):
    """Error de descarga CON CLAVE de catálogo (es/en): el mensaje visible
    viaja por locales, no hardcodeado — invariante bilingüe del repo."""
    def __init__(self, key, **fmt):
        super().__init__(key)
        self.key, self.fmt = key, fmt

    def message(self, lang):
        return _t(lang, self.key).format(**self.fmt)


# ── redirect policy hook ───────────────────────────────────────────────────
# urlopen follows 3xx (up to 10 hops) to ANY host without asking: every hop
# is a NEW destination nobody validated. DEFAULT: every redirect hop is
# resolved and rejected if it lands on a private network (loopback, RFC1918,
# link-local incl. cloud metadata 169.254.169.254…) — the classic SSRF pivot
# (public URL → internal hop). The URL the USER typed is explicit intent and
# is never blocked; only implicit hops are. Callers can inject their own
# validator (callable(url) -> bool) or pass True to allow everything.
validate_redirect = None   # inyectable: callable(url) -> bool


def _redirect_to_private(url):
    """True si la URL resuelve a una IP no pública (fail-closed)."""
    import ipaddress
    import socket
    from urllib.parse import urlsplit
    try:
        host = urlsplit(url).hostname or ''
        infos = socket.getaddrinfo(host, None)
    except (OSError, ValueError):
        return True   # no resuelve: cerrar, no seguir
    for _fam, _ty, _pr, _ad, sa in infos:
        try:
            ip = ipaddress.ip_address(sa[0])
        except ValueError:
            return True
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved \
                or ip.is_multicast or ip.is_unspecified:
            return True
    return False


class _CheckedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _guard = validate_redirect
        if _guard is None:
            # saltos que MANTIENEN el host que el usuario escribió conservan
            # su intent explícito (dev en localhost: /app→/app/, http→https):
            # solo los saltos a OTRO destino pasan el filtro de red privada
            from urllib.parse import urlsplit as _us
            try:
                _same = (_us(newurl).netloc.lower() == (req.host or '').lower())
            except Exception:  # noqa: BLE001
                _same = False
            _guard = (lambda _u: _same or not _redirect_to_private(_u))
        if _guard is not True and not _guard(newurl):
            raise _FetchError('err_redirect_blocked', url=newurl[:96])
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_CheckedRedirect)


def _fetch(url, timeout=30, truncate_at=None, accept_ct=(), _meta=None, *, require_complete=False):
    scheme = url.split(':', 1)[0].lower() if ':' in url else ''
    if scheme not in ('http', 'https'):
        # política única para TODAS las rutas de descarga (audit_url la
        # comprobaba; audit_site y el crawl pasaban por aquí sin frontera)
        return {'error': f'scheme not allowed: {scheme or url[:24]!r} (http/https only)'}
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (compatible; a11y-toolkit/3.2; WCAG audit)',
        'Accept': 'text/html,application/xhtml+xml',
        'Accept-Encoding': 'gzip',
    })
    try:
        response = _OPENER.open(req, timeout=timeout)
    except urllib.error.URLError as error:
        if isinstance(error.reason, ssl.SSLCertVerificationError):
            raise _FetchError('err_tls_certificate', detail=str(error.reason)) from error
        raise
    with response as r:
        # verdad de navegación (4ª pasada): seguir una redirección en
        # silencio hacía puntuar 100 la pantalla de acceso BAJO la URL pedida
        if _meta is not None:
            _meta['final_url'] = r.geturl()
            _meta['status'] = getattr(r, 'status', None)
        ceiling = truncate_at or MAX_HTML
        complete = truncate_at is None or require_complete
        # TOTAL-CLOCK reading: the socket timeout is per-operation and a server
        # dribbling one byte per operation reset it forever. Read in chunks
        # with a global deadline. A full audit requires a complete response.
        import time
        read_deadline = time.monotonic() + max(timeout, 5)
        try:
            r.fp.raw._sock.settimeout(min(timeout, 5))
        except (AttributeError, OSError):
            pass
        data = b''
        while len(data) < ceiling + 1:
            if time.monotonic() >= read_deadline:
                if complete:
                    # Cuerpo COMPLETO que tardó ≠ cuerpo truncado: si los bytes
                    # recibidos cuadran con Content-Length (length llega a 0) o
                    # el flujo terminó bien, se acepta; solo lo incompleto es error
                    length = getattr(r, 'length', None)
                    try:
                        finished = length == 0 if length is not None else r.read(1) == b''
                    except Exception:  # noqa: BLE001 — estancado a medio cuerpo
                        finished = False
                    if not finished:
                        raise _FetchError('err_incomplete_html')
                break
            chunk = r.read(min(65536, ceiling + 1 - len(data)))
            if not chunk:
                break
            data += chunk
        if complete:
            if len(data) > ceiling:
                raise _FetchError('err_too_big', mb=ceiling // 1000000)
            if getattr(r, 'length', 0):
                raise _FetchError('err_incomplete_html')
        if (r.headers.get('Content-Encoding') or '').lower() == 'gzip' or data[:2] == b'\x1f\x8b':
            import gzip
            from io import BytesIO
            try:
                with gzip.GzipFile(fileobj=BytesIO(data)) as stream:
                    data = stream.read(ceiling + 1)
            except EOFError as err:
                raise _FetchError('err_incomplete_html') from err
            if complete and len(data) > ceiling:
                raise _FetchError('err_too_big', mb=ceiling // 1000000)
        if truncate_at is not None:
            data = data[:ceiling]
        ctype = (r.headers.get('Content-Type') or '').lower()
        base = ctype.split(';')[0].strip()
        extra_ok = any(base == p or base.startswith(p + '/') for p in accept_ct)
        if ctype and not extra_ok and 'html' not in ctype and 'xml' not in ctype and base:
            raise _FetchError('err_not_html', ct=base)
        # the HEADER charset wins over body sniffing (HTTP has priority over
        # <meta>): a server declaring iso-8859-1 without a meta tag otherwise
        # produces U+FFFD inside findings
        charset = None
        m_ct = re.search(r'charset=["\']?([\w-]+)', (r.headers.get('Content-Type') or '').lower(), re.I)
        if m_ct:
            charset = m_ct.group(1)
        if not charset:
            m = re.search(rb'charset=["\']?([\w-]+)', data[:2048])
            if m:
                charset = m.group(1).decode('ascii', 'ignore')
        try:
            return data.decode(charset or 'utf-8', 'replace')
        except LookupError:
            return data.decode('utf-8', 'replace')


_T_SCHEME = {
    'es': 'solo se auditan URLs http/https; para HTML local usa --file / el argumento html',
    'en': 'only http/https URLs can be audited; for local HTML use --file / the html argument',
}


def audit_url(url, timeout=30, lang='en', standard=None, target=None):
    if url.split(':')[0].lower() not in ('http', 'https'):
        return {'error': _T_SCHEME.get(lang, _T_SCHEME['es'])}
    _meta = {}
    try:
        html_text = _fetch(url, timeout=timeout, _meta=_meta)
    except _FetchError as e:
        return {'error': e.message(lang)}
    except ValueError as e:
        return {'error': str(e)}
    except Exception as e:  # noqa: BLE001
        return {'error': _t(lang, 'fetch_error').format(e=e)}
    # verdad de navegación (4ª pasada): el informe lleva la URL FINAL (la
    # página que de verdad se miró), la PEDIDA y el estado HTTP
    final_url = _meta.get('final_url') or url
    res = audit_html(html_text, final_url.split('#')[0], lang=lang,
                     standard=standard, target=target)
    if final_url.split('#')[0] != url.split('#')[0]:
        res['requested_url'] = url
        res['redirect_note'] = (
            'la URL pedida redirigió: el informe es de la página FINAL'
            if lang == 'es' else
            'the requested URL redirected: this report is for the FINAL page')
    if _meta.get('status'):
        res['http_status'] = _meta['status']
    return res


_LOC = re.compile(r'<loc>\s*([^<\s]+)\s*</loc>', re.I)
_SITEMAP_MAX = 200


def _discovered_url(value, source, invalid, *, relative):
    """Parse one candidate without dropping other links, or its trailing slash."""
    from urllib.parse import urljoin
    try:
        url = (urljoin(source, value) if relative else value).split('#', 1)[0]
        parts = urlsplit(url)
        if parts.scheme in ('http', 'https'):
            if not parts.hostname:
                raise ValueError('missing host')
            _ = parts.port  # force validation before queueing
        return url, parts
    except ValueError:
        if invalid is not None:
            invalid[source] = invalid.get(source, 0) + 1
        return None, None


def _urls_sitemap(url, timeout=30, invalid=None):
    """Same-domain page URLs from /sitemap.xml (and nested sitemap indexes,
    one level). Zero dependencies, bounded."""
    from urllib.parse import urlsplit, urljoin
    host = urlsplit(url).netloc
    seen, pages = set(), []
    queue = [urljoin(url, '/sitemap.xml')]
    while queue and len(pages) < _SITEMAP_MAX:
        sm = queue.pop(0)
        if sm in seen:
            continue
        seen.add(sm)
        try:
            data = _fetch(sm, timeout=timeout, truncate_at=2_000_000)
        except Exception:  # noqa: BLE001
            continue
        if not data.lstrip().startswith('<'):
            continue
        for loc in _LOC.findall(data)[:_SITEMAP_MAX]:
            clean, parts = _discovered_url(loc, sm, invalid, relative=False)
            if not parts or parts.scheme not in ('http', 'https') or parts.netloc != host:
                continue
            if clean.endswith('.xml'):                     # nested sitemap
                if len(queue) < 8:
                    queue.append(clean)
                continue
            if _DO_NOT_TRACK.search(parts.path):
                continue
            if clean not in pages:
                pages.append(clean)
    return pages


_HREF = re.compile(r'<a\s[^>]*?href=["\']([^"\']+)["\']', re.I)
_DO_NOT_TRACK = re.compile(r'\.(pdf|jpg|jpeg|png|gif|webp|svg|zip|mp3|mp4|docx?|xlsx?|pptx?|xml|json|rss)(\?|$)', re.I)


def _internal_links(html_text, base_url, origin, invalid=None):
    host = urlsplit(origin).netloc
    out = []
    for href in _HREF.findall(html_text):
        if href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
            continue
        absolute, parts = _discovered_url(href.strip(), base_url, invalid, relative=True)
        if not parts or parts.scheme not in ('http', 'https') or parts.netloc != host:
            continue
        if _DO_NOT_TRACK.search(parts.path):
            continue
        out.append(absolute)
    return out


def _nav_mechanisms(parsers):
    """Páginas agrupadas por mecanismo de navegación repetido (unión de
    conjuntos): dos páginas con <nav> son del MISMO mecanismo cuando sus
    nav_hrefs solapan al menos la mitad del menor de los dos conjuntos, y la
    relación es transitiva (A~B y B~C → un grupo). En un sitio multilingüe el
    menú en español y el menú en inglés son DOS mecanismos («/servicios» ≠
    «/en/services») aunque compartan el cambio de idioma. Devuelve los grupos
    de dos páginas o más; las páginas sin <nav> no entran."""
    pages = [p for p in parsers if getattr(p, 'nav_hrefs', None)]
    unique = [set(p.nav_hrefs) for p in pages]
    parent = list(range(len(pages)))

    def _root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]     # path halving
            i = parent[i]
        return i

    for i in range(len(pages)):
        for j in range(i + 1, len(pages)):
            # 2·|A∩B| ≥ min(|A|,|B|)  ⇔  solape ≥ 50 % del menor, en enteros
            if 2 * len(unique[i] & unique[j]) >= min(len(unique[i]), len(unique[j])):
                parent[_root(i)] = _root(j)
    groups = {}
    for i, page in enumerate(pages):
        groups.setdefault(_root(i), []).append(page)
    return [g for g in groups.values() if len(g) >= 2]


def evaluate_site(parsers, lang='en'):
    """Site-level criteria over the crawled parsers: 3.2.3/3.2.4 consistency,
    2.4.5 multiple ways. Pure function so tests need no network."""
    out = []

    def _reordered(pages, attr):
        """Pares de páginas cuyos enlaces COMPARTIDOS (attr, en orden) van en
        otro orden relativo; con menos de dos compartidos no hay orden que
        juzgar. Un enlace insertado sin mover a los demás no cuenta."""
        pairs = 0
        seqs = [list(getattr(p, attr)) for p in pages]
        for i in range(len(seqs)):
            for j in range(i + 1, len(seqs)):
                shared = set(seqs[i]) & set(seqs[j])
                if len(shared) < 2:
                    continue
                if [h for h in seqs[i] if h in shared] != [h for h in seqs[j] if h in shared]:
                    pairs += 1
        return pairs

    # 3.2.3 y 3.2.6 se juzgan DENTRO de cada mecanismo de navegación (con
    # menos de tres páginas en la muestra no se emiten)
    groups = _nav_mechanisms(parsers)
    if len(parsers) >= 3:
        # 3.2.3 evalúa el ORDEN RELATIVO de la navegación repetida (4ª
        # pasada): comparar conjuntos dejaba pasar dos enlaces intercambiados
        # y disparaba ante un enlace contextual INSERTADO sin mover a los
        # demás. Se juzga la secuencia de los enlaces COMPARTIDOS por par
        seqs = [list(p.nav_hrefs) for p in parsers if p.nav_hrefs]
        if len(seqs) >= 3:
            # ... y SOLO entre páginas del mismo mecanismo: cruzar el menú en
            # español con el menú en inglés acusaba el cambio de idioma, que
            # va en otra posición en cada uno
            reordered_pairs = 0
            compared = 0
            for group in groups:
                compared += len(group)
                reordered_pairs += _reordered(group, 'nav_hrefs')
            if reordered_pairs:
                out.append({'severity': 'medium', 'criterion': _crit(lang, '3.2.3'),
                            'signal': 'nav_inconsistent',
                            'issue': _t(lang, 'nav_inconsistent').format(
                                example=_t(lang, 'nav_inconsistent_example_nota').format(
                                    pairs=reordered_pairs, pages=compared)),
                            'remediation': _t(lang, 'nav_inconsistent_rem')})
    # 3.2.6 Consistent Help (A, new in 2.2): el ORDEN relativo de los enlaces
    # de ayuda repetidos, dentro de cada mecanismo. Comparar CONJUNTOS acusaba
    # un enlace de ayuda insertado sin mover los demás y dejaba pasar dos
    # intercambiados — al revés de la letra del criterio («the same order
    # relative to other page content»)
    help_pairs = 0
    help_pages = 0
    for group in groups:
        with_help = [p for p in group if p.help_hrefs]
        help_pages += len(with_help)
        help_pairs += _reordered(with_help, 'help_hrefs')
    if len(parsers) >= 3 and help_pairs:
        out.append({'severity': 'medium', 'criterion': _crit(lang, '3.2.6'),
                    'signal': 'help_inconsistent',
                    'issue': _t(lang, 'help_inconsistent').format(
                        example=_t(lang, 'help_inconsistent_example_nota').format(
                            pairs=help_pairs, pages=help_pages)),
                    'remediation': _t(lang, 'help_inconsistent_rem')})
    # 2.4.5 exige múltiples formas de encontrar PÁGINAS: con una muestra de
    # una sola página no hay proceso multi-página que reclamarlo (FP en
    # sitios de una página — la excepción del propio criterio)
    # 2.4.5 (4ª pasada): un índice/TOC o enlaces relacionados SON vías; sin
    # buscador NI sitemap en una muestra pequeña, la evidencia es PARCIAL —
    # la reseña baja a low y lo declara
    _has_way = any(p.has_search or p.has_sitemap for p in parsers)
    _has_index_way = any(getattr(p, 'has_index', False) for p in parsers)
    if len(parsers) >= 2 and not _has_way and not _has_index_way:
        entry = {'criterion': _crit(lang, '2.4.5'),
                 'signal': 'no_multiple_ways',
                 'issue': _t(lang, 'no_multiple_ways'),
                 'remediation': _t(lang, 'no_multiple_ways_rem')}
        entry['severity'] = 'medium' if len(parsers) >= 4 else 'low'
        entry['issue'] = entry['issue'] + ' ' + _t(lang, 'no_multiple_ways_partial_nota')
        out.append(entry)
    return out


def audit_site(url, max_pages=5, timeout=30, lang='en', from_sitemap=True,
               budget=None):
    """Audita la URL y hasta max_pages-1 páginas más del mismo dominio
    (descubrimiento por enlaces). Igual de cero-dependencias que el resto."""
    max_pages = max(1, min(20, int(max_pages)))
    import time
    deadline = (time.monotonic() + budget) if budget else None
    # (7ª pasada) la PRIMERA página también contra su URL FINAL: /deep2 que
    # redirige a /deep reportaba bajo /deep2 y sus enlaces relativos se
    # resolvían contra la ruta PEDIDA — el camino equivocado
    _m0 = {}
    try:
        html_text = _fetch(url, timeout=timeout, _meta=_m0)
    except _FetchError as e:
        return {'error': e.message(lang)}
    except ValueError as e:
        return {'error': str(e)}
    except Exception as e:  # noqa: BLE001
        return {'error': _t(lang, 'fetch_error').format(e=e)}
    # la barra final se CONSERVA: es la que dice que /docs/ es un directorio
    # y hace que href="intro" resuelva a /docs/intro (quitarla antes de
    # resolver visitaba rutas equivocadas — revisión externa 11-dic).
    entry_final = (_m0.get('final_url') or url).split('#')[0]
    # el parser jamás tira el crawl entero: una página hostil → informe de
    # error de ESA página y se sigue con la cola
    def _parse_page(html_txt, page_url):
        pg = _Auditor()
        try:
            pg.feed(html_txt)
            pg.close()
        except Exception as e:  # noqa: BLE001
            return pg, {'url': page_url, 'error': _t(lang, 'err_unparseable').format(e=str(e)[:120])}
        return pg, None
    p0, p0_err = _parse_page(html_text, entry_final)
    if p0_err:
        return p0_err
    initial = audit_html(html_text, entry_final, lang=lang)
    if initial.get('error'):
        return dict(initial, url=entry_final)
    reports = [initial]
    parsers = [p0]
    page_errors = []
    budget_exhausted = False
    attempted = {page_identity(url)}
    measured = {page_identity(entry_final)}
    invalid = {}
    # discovery: sitemap first (WCAG-EM's enumeration), links as fallback
    urls_sm = _urls_sitemap(url, timeout=timeout, invalid=invalid) if from_sitemap else []
    queue = urls_sm.copy() or _internal_links(html_text, entry_final, url, invalid)
    # Las URLs FALLIDAS no gastan el presupuesto de páginas (con cupo de 5
    # solo se medían tres y se despreciaba una buena): el cupo lo consumen las
    # medidas. Para que un sitemap de enlaces muertos no corretee sin fin, los
    # fallos tienen su propio techo — y el informe lo dice
    failed_cap = 2 * max_pages
    failed_pages_capped = False
    while queue and len(reports) < max_pages:
        if deadline is not None and time.monotonic() >= deadline:
            budget_exhausted = True
            break
        if len(page_errors) >= failed_cap:
            failed_pages_capped = True
            break
        next = queue.pop(0)
        key = page_identity(next)
        if key in attempted or key in measured:
            continue
        attempted.add(key)
        _m = {}
        try:
            html_pg = _fetch(next, timeout=timeout, _meta=_m)
        except _FetchError as err:
            page_errors.append({'url': next, 'error': err.message(lang)})
            continue
        except Exception as err:  # noqa: BLE001
            page_errors.append({'url': next, 'error': _t(lang, 'fetch_error').format(e=err)})
            continue
        # enlaces y reporte contra la URL FINAL (4ª pasada: tras una
        # redirección, resolver contra la PEDIDA visitaba rutas equivocadas)
        next_final = (_m.get('final_url') or next).split('#')[0]
        final_key = page_identity(next_final)
        if final_key in measured:
            continue        # la redirección aterrizó en una ya auditada
        pg, pg_err = _parse_page(html_pg, next_final)
        if pg_err is not None:
            page_errors.append(pg_err)
            continue
        report = audit_html(html_pg, next_final, lang=lang)
        if report.get('error'):
            page_errors.append(dict(report, url=next_final))
            continue
        reports.append(report)
        parsers.append(pg)
        measured.add(final_key)
        if len(reports) < max_pages and not urls_sm:
            for new in _internal_links(html_pg, next_final, url, invalid):
                key = page_identity(new)
                if key not in attempted and key not in measured:
                    queue.append(new)
    # Discovery errors do not consume the fetch failure allowance.
    page_errors.extend({'url': source, 'error': _t(lang, 'err_invalid_links', n=n).format(n=n)}
                       for source, n in invalid.items())
    site_findings = evaluate_site(parsers, lang=lang)
    for h in site_findings:
        for inf in reports[:1]:
            inf.setdefault('findings', []).append(h)
            inf['score'] = compute_score(inf['findings'])
            # el summary también: un score recalculado con summary viejo miente
            inf['summary'] = {s: sum(1 for f2 in inf['findings'] if f2['severity'] == s)
                              for s in ('high', 'medium', 'low')}
    scores = [pg['score'] for pg in reports if 'score' in pg]
    findings_by_signal = {}
    for pg in reports:
        for h in pg.get('findings', []):
            findings_by_signal[h['signal']] = findings_by_signal.get(h['signal'], 0) + 1
    return {
        'url': url,
        'mode': 'site',
        'budget_exhausted': budget_exhausted,
        'page_errors': page_errors,
        'failed_pages_capped': failed_pages_capped,
        'not_measured': _not_measured(lang),
        'discovery': 'sitemap' if urls_sm else 'links',
        'pages': len(reports),
        'mean_score': round(sum(scores) / len(scores)) if scores else None,
        'worst_score': min(scores) if scores else None,
        'recurring_signals': sorted(findings_by_signal, key=findings_by_signal.get, reverse=True)[:8],
        'reports': reports,
        'limits': _t(lang, 'limits'),
    }


# extensiones que no son HTML auditable pero sí "web tocado" — se listan, no se audita
_WEB_TOUCHED = {'.css', '.js', '.jsx', '.ts', '.tsx', '.vue', '.svelte', '.astro',
                '.php', '.erb', '.twig', '.liquid', '.hbs', '.ejs', '.md', '.svg'}
_AUDITABLE = {'.html', '.htm'}


def audit_changed(base='HEAD', lang='en', cwd='.'):
    """Audit ONLY what changed since `base` — the CI gate.

    HEAD (default) covers staged+unstaged work; a ref like origin/main covers
    a branch (three-dot diff). HTML files are audited; other web-touched files
    are listed as not auditable (the honest boundary: without the build there
    is no HTML to audit). Deleted files are skipped.
    """
    import subprocess
    spec = ['git', 'diff', '--name-only', '-z', '--diff-filter=d',
            base if base == 'HEAD' else f'{base}...HEAD']
    try:
        out = subprocess.run(spec, cwd=cwd, capture_output=True, timeout=30)
    except FileNotFoundError:
        return {'error': 'git not available'}
    if out.returncode != 0:
        detail = os.fsdecode(out.stderr).strip()[:200]
        return {'error': f'git diff failed: {detail}'}
    # los NUEVOS sin trackear no salen en git diff — entran también:
    # una página recién creada no puede escaparse del gate local
    untracked = subprocess.run(['git', 'ls-files', '-z', '--others', '--exclude-standard'],
                               cwd=cwd, capture_output=True, timeout=30)
    if untracked.returncode != 0:
        detail = os.fsdecode(untracked.stderr).strip()[:200]
        return {'error': f'git ls-files failed: {detail}'}
    changed = [os.fsdecode(path) for path in dict.fromkeys((out.stdout + untracked.stdout).split(b'\0'))
               if path]
    auditables, web_touched = [], []
    for f in changed:
        ext = os.path.splitext(f)[1].lower()
        if ext in _AUDITABLE:
            auditables.append(f)
        elif ext in _WEB_TOUCHED:
            web_touched.append(f)

    reports = []
    for f in auditables:
        filepath = os.path.join(cwd, f)
        if not os.path.exists(filepath):
            continue  # renombrado/eliminado entre el diff y ahora
        with open(filepath, encoding='utf-8', errors='replace') as fh:
            report = audit_html(fh.read(MAX_HTML + 1), f, lang=lang)
        if report.get('error'):
            return report
        reports.append(report)

    findings = [h for r in reports for h in r.get('findings', [])]
    scores = [r['score'] for r in reports if r.get('score') is not None]
    blocking = sum(1 for h in findings if h['severity'] in ('high', 'medium'))
    return {
        'mode': 'changed', 'base': base, 'lang': lang,
        'files': {'changed': len(changed), 'audited': len(reports),
                  'web_touched_not_auditable': sorted(web_touched)},
        'reports': reports,
        'score': round(sum(scores) / len(scores)) if scores else None,
        'worst_score': min(scores) if scores else None,
        'summary': {sev: sum(1 for h in findings if h['severity'] == sev)
                    for sev in ('high', 'medium', 'low')},
        'blocking': blocking,
        'note': ('exit code 2 = high/medium findings in changed files (CI gate; '
                 'untracked new files included); web-touched non-HTML files are '
                 'listed, not audited — audit the built/deployed output for those.'
                 if lang == 'en' else
                 'código de salida 2 = hallazgos high/medium en lo tocado (gate CI; '
                 'los nuevos sin trackear también entran); los ficheros web no-HTML '
                 'se listan sin auditar — audita la salida compilada/desplegada '
                 'para esos.'),
    }


def _apply_standard(res, standard, target, lang):
    """ Enriquecimiento post-hoc EN 301 549 / RGAA (site crawl, --changed):
    añade bloque standard y cláusula/issue RGAA por hallazgo. standard=None →
    res intacto. Antes solo EN: con --standard rgaa y --pages>1 (o --changed)
    el estándar se descartaba EN SILENCIO."""
    if not isinstance(res, dict) or 'error' in res:
        return res
    if standard == 'en301549':
        from . import a11yen301549 as _enstd
        _tgt = target or _enstd.target_for_mode(res.get('mode', 'static'))
        res['standard'] = _enstd.standard_block(_tgt, lang)
        for _pg in res.get('reports', [res]):
            for h in _pg.get('findings', []):
                _cl = _enstd.clause_for(h.get('criterion'), _tgt)
                if _cl:
                    h['clause'] = _cl
    elif standard == 'rgaa':
        from . import a11yrgaa as _rg
        res['standard'] = _rg.standard_block(lang)
        for _pg in res.get('reports', [res]):
            for h in _pg.get('findings', []):
                _rgaa = _rg.rgaa_for_sc((h.get('criterion') or '').split(' ')[0])
                if _rgaa:
                    h['rgaa'] = _rgaa
    return res


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--url')
    g.add_argument('--file')
    g.add_argument('--changed', action='store_true',
                   help='audit ONLY files changed since --base (default HEAD) — CI gate')
    ap.add_argument('--base', default='HEAD',
                    help='git ref for --changed (default HEAD; e.g. origin/main)')
    ap.add_argument('--lang', default='en', choices=['en', 'es'])
    ap.add_argument('--pages', type=int, default=1,
                    help='crawl ligero mismo dominio (1 = solo la página)')
    ap.add_argument('--no-sitemap', action='store_true',
                    help='descubre por enlaces, sin leer el sitemap')
    ap.add_argument('--standard', choices=['en301549', 'rgaa'], default=None,
                    help='añade a cada hallazgo su cláusula EN 301 549 V4.1.1 '
                         '(9.x web por defecto)')
    ap.add_argument('--target', choices=['web', 'documents', 'software'],
                    default=None, help='target EN: web=9.x, documents=10.x, '
                    'software=11.x (default: según el modo)')
    a = ap.parse_args(argv)
    if a.changed:
        res = audit_changed(base=a.base, lang=a.lang)
        if 'error' in res:
            print(json.dumps(res))
            return 1
        res = _apply_standard(res, a.standard, a.target, a.lang)
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 2 if res.get('blocking') else 0
    if a.url:
        try:
            res = (audit_site(a.url, max_pages=a.pages, lang=a.lang,
                              from_sitemap=not a.no_sitemap)
                   if a.pages > 1 else audit_url(a.url, lang=a.lang,
                                                 standard=a.standard,
                                                 target=a.target))
        except Exception as e:  # noqa: BLE001
            print(json.dumps({'error': _t(a.lang, 'fetch_error').format(e=e)}))
            return 1
    else:
        try:
            with open(a.file, encoding='utf-8', errors='replace') as f:
                res = audit_html(f.read(MAX_HTML + 1), a.file, lang=a.lang,
                                 standard=a.standard, target=a.target)
        except OSError as e:
            print(json.dumps({'error': f'could not read {a.file}: {e}'}))
            return 1
    # site/changed no pasan por audit_html: enriquecer post-hoc para que
    # --standard nunca se descarte en silencio en NINGUNA ruta del CLI
    res = _apply_standard(res, a.standard, a.target, a.lang)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    # fallo de ejecución (error en el informe) ≠ hallazgo de accesibilidad:
    # la revisión externa cazó audit --url devolviendo 1 pero --file (y los
    # mains de a11ydom) devolviendo 0 CON error — un verde falso para cualquier
    # script que encauce por el código de salida
    return 1 if isinstance(res, dict) and res.get('error') else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
