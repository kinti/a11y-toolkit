import { contrastCommand, repository, source } from './routes';
import { standards } from './standards';
import type { Copy } from './types';

export default {
  ui: {
    skip: 'Saltar ao contido', nav: 'Navegación principal', languages: 'Idiomas', start: 'Comezar',
    capabilities: 'Capacidades', docs: 'Documentación', standards: 'Estándares', coverage: 'Cobertura', line: 'Libre e de pago', project: 'Proxecto',
    accessibility: 'Accesibilidade da web', sitemap: 'Mapa do sitio', changes: 'Cambios', license: 'Licenza',
    report: 'Comunicar un problema', copy: 'Copiar', copied: 'Copiouse o comando.',
    copyError: 'Selecciona o comando para copialo.', codeLabel: 'Comando de terminal',
    contents: 'Nesta páxina',
  },
  home: {
    location: 'Creado en Galicia, España',
    title: ['Avaliación da', 'accesibilidade web.'],
    intro: 'Achander é un motor aberto que avalía webs e che explica onde hai unha barreira, como corrixila e como repetir a proba. O castelán é a nosa lingua de traballo.',
    start: 'Fai a túa primeira proba',
    proofs: ['Máis de 23 anos de experiencia', 'Licenza MIT', 'Sen telemetría'],
    projectTitle: 'Quen fai Achander',
    projectIntro: 'Somos un equipo galego especializado en accesibilidade dixital. Cansamos de depender de ferramentas alleas para comprobar o noso traballo. Escribimos Achander para poder ler a regra que detecta unha barreira, repetir a proba e corrixir o motor cando cumpra.',
    projectLanguages: 'O castelán é a nosa lingua de traballo. Queremos que quen audita en galego, portugués, catalán ou noutras linguas romances tamén poida revisar e explicar os resultados na súa lingua.',
    projectAction: 'Coñece o proxecto',
    demoTitle: 'Un achado que podes reproducir.',
    demoIntro: 'O gris #aaa sobre branco queda en 2,32:1. Achander propón #767676. Ao volver medir dá 4,54:1, suficiente para texto normal no nivel AA das WCAG.',
    before: 'Antes', after: 'Despois', beforeRatio: '2,32:1', afterRatio: '4,54:1',
    fail: 'Por debaixo de AA', pass: 'Acada AA',
    capabilitiesTitle: 'Da web a outras pantallas',
    capabilitiesIntro: 'Hoxe avaliamos webs, cribamos ficheiros PDF e DOCX e comprobamos subtítulos WebVTT. Estamos a preparar probas para apps nativas e outras interfaces que se poidan repetir despois de cada cambio.',
    capabilities: [
      { to: 'web', title: 'Auditoría web', status: 'Dispoñible', text: 'Audita HTML e páxinas no navegador. Percorre un formulario co teclado ou comproba se o foco desapareceu tras un cambio.' },
      { to: 'documents', title: 'Documentos', status: 'Cribado dispoñible', text: 'Comeza pola estrutura dun PDF ou DOCX. O seguinte paso é saber que fallos se repiten en toda unha colección.' },
      { to: 'apps', title: 'Apps', status: 'Traballo previsto', text: 'Queremos poder repetir unha tarefa en iOS e Android e gardar o que aconteceu en cada pantalla.' },
    ],
    audienceTitle: 'Que precisas facer?',
    audiences: [
      { title: 'Publicar cambios sen novas barreiras', body: 'Executa unha proba en CI e revisa que barreiras introduciu o último cambio.', link: { label: 'Comezar con CI', to: 'start', hash: 'ci' } },
      { title: 'Revisar unha auditoría', body: 'Consulta que se mediu, examina as evidencias e comproba que falta por revisar.', link: { label: 'Consultar a cobertura', to: 'coverage' } },
      { title: 'Xestionar unha colección de documentos', body: 'Comeza cunha mostra e busca fallos que se repitan en ficheiros da mesma orixe.', link: { label: 'Ver as probas de documentos', to: 'documents' } },
      { title: 'Integrar Achander no teu produto', body: 'Usa o motor cos teus propios activos e conserva os resultados no teu sistema.', link: { label: 'Ver a liña libre e de pago', to: 'line' } },
    ],
    enterpriseTitle: 'Do motor libre ao servizo que responde',
    enterpriseBody: 'Achander é libre e vao seguir sendo. A operación de carteiras documentais, o mantemento con SLA e a atestación asinada véndea Achander, a empresa que desenvolve o motor e o opera en produción.',
    enterpriseAction: 'Achander na túa organización',
  },
  articles: {
    standards: standards.gl,
    start: {
      title: 'Fai a túa primeira proba.',
      intro: 'Para comezar chega cunha terminal con uv. Se xa tes Achander instalado, podes executar o comando directamente.',
      sections: [
        { id: 'terminal', title: 'Mide un contraste', body: 'Proba gris claro sobre branco. Achander devolve a relación e propón unha cor que acada o mínimo AA para texto normal.', code: contrastCommand },
        { id: 'audit', title: 'Audita unha páxina', body: 'Instala o paquete e audita un enderezo web. Para auditar un ficheiro HTML local, usa --file. Os informes do motor están en inglés e español.', code: 'uv tool install a11y-toolkit\nachander audit --url https://example.com --lang es' },
        { id: 'standards', title: 'Escolle o marco de avaliación', body: 'Engade cláusulas de EN 301 549 ou referencias RGAA ao informe. A guía tamén recolle o traballo para a EAA, o Real decreto 1112/2018 e Section 508.', code: 'achander audit --url https://example.com --standard en301549 --lang es\nachander audit --url https://example.com --standard rgaa --lang es', links: [{ label: 'Guía de estándares e normativa', to: 'standards' }] },
        { id: 'mcp', title: 'Conecta o teu axente', body: 'Rexistra o servidor MCP por stdio. Cando estea conectado, pídelle ao axente que mida un par de cores ou que audite unha páxina de proba.', code: 'uvx --from a11y-toolkit a11y-toolkit-mcp', links: [{ label: 'Configuración por cliente (inglés)', to: `${source}/docs/clients.md` }] },
        { id: 'ci', title: 'Detecta regresións en CI', body: 'Garda un resultado de referencia e comproba que achados novos introduce cada cambio. No repositorio tes un exemplo con GitHub Actions.', links: [{ label: 'Exemplo de CI (inglés)', to: `${source}/examples/action-a11y-watch` }] },
      ],
      action: { label: 'Ir á documentación', to: 'docs' },
    },
    capabilities: {
      title: 'Que pode comprobar Achander.',
      intro: 'A web é a base do motor. O cribado de documentos xa está dispoñible. As probas nativas de apps están previstas.',
      sections: [
        { title: 'Auditoría web', body: 'Inspección de HTML e do navegador, probas de teclado e foco, e evidencias para repetir unha comprobación.', links: [{ label: 'Ver as probas web', to: 'web' }] },
        { title: 'Documentos', body: 'Cribado estrutural de PDF e DOCX. Comprobacións iniciais dos subtítulos WebVTT.', links: [{ label: 'Ver as probas de documentos', to: 'documents' }] },
        { title: 'Apps', body: 'Probas nativas previstas para iOS e Android, con evidencias de cada paso dunha tarefa.', links: [{ label: 'Ver o traballo previsto en apps', to: 'apps' }] },
      ],
    },
    web: {
      title: 'Proba o que pasa na web.',
      intro: 'Comeza polo HTML. Abre o navegador cando queiras medir a páxina renderizada ou saber que ocorre ao interactuar con ela.',
      sections: [
        { id: 'html', title: 'Auditoría HTML e renderizada', body: 'Audita un ficheiro, un enderezo ou unha mostra de páxinas. Usa Playwright para examinar o contraste, o tamaño dos elementos, os marcos e o foco que resulta do CSS e JavaScript.', code: 'achander audit --url https://example.com --pages 5 --lang es\nachander dom https://example.com > renderizado.json', links: [{ label: 'Instalación para probas co navegador (inglés)', to: `${source}/docs/cookbook.md` }] },
        { id: 'interaction', title: 'Teclado, foco e interaccións', body: 'Busca trampas de teclado, comproba a redistribución a 320 píxeles e proba patróns como diálogos, pestanas e listas combinadas. O catálogo inclúe formularios, desprazamento, movemento reducido e cores forzadas. Proba os formularios nun contorno preparado para recibir envíos.', code: 'achander kbd https://example.com\nachander reflow https://example.com\nachander patterns https://example.com', links: [{ label: 'Ferramentas de interacción', to: 'tools' }] },
        { id: 'contrast', title: 'Contraste en texto, fotos e degradados', body: 'Mide pares de cores ou toma mostras dos píxeles baixo o texto no navegador. O informe indica a zona afectada e os casos que cómpre inspeccionar.', code: 'achander contrast-dom https://example.com --selector "h1"' },
        { id: 'journeys', title: 'Percorridos e árbore de accesibilidade', body: 'Rexistra o foco e os anuncios das rexións vivas durante unha tarefa. Con blindfold-task, un axente tenta o percorrido coa árbore de accesibilidade e rexistra as dificultades. Completa a avaliación con persoas que usen tecnoloxías de apoio.', code: 'achander trace https://example.com --script percorrido.json --capture-dialog-state -o despois.json', links: [{ label: 'Exemplo completo dun percorrido (inglés)', to: `${source}/docs/journey-example.md` }] },
        { id: 'regressions', title: 'Regresións entre versións e navegadores', body: 'Repite o mesmo percorrido antes e despois dun cambio nas mesmas condicións. Comparar Chromium, Firefox e WebKit axuda a atopar diferenzas propias dun navegador.', code: 'achander engines https://example.com --engines chromium,firefox,webkit\nachander trace diff antes.json despois.json --gate-dialog-state', links: [{ label: 'Probas de regresión en CI', to: 'start', hash: 'ci' }, { label: 'Cobertura e validación', to: 'coverage' }] },
      ],
      action: { label: 'Fai a túa primeira proba', to: 'start' },
    },
    documents: {
      title: 'Comeza pola estrutura.',
      intro: 'Achander pode cribar PDF e DOCX. O informe axuda a decidir que cómpre corrixir na orixe e que hai que revisar á man.',
      sections: [
        { title: 'PDF', body: 'Comproba sinais como as etiquetas, o título, a lingua e a capa de texto. O cribado admite ficheiros de ata 30 MB. A validación PDF/UA require probas adicionais.', code: 'achander pdf informe.pdf' },
        { title: 'Documentos Word', body: 'O cribado DOCX revisa encabezados, lingua, táboas, ligazóns e alternativas das imaxes. Usa os achados para corrixir o documento orixinal antes de exportar.', code: 'python -m a11y_toolkit.a11ydocx informe.docx' },
        { title: 'Subtítulos WebVTT', body: 'Comproba fragmentos baleiros, velocidade de lectura, superposicións e cobertura cando se coñece a duración. Revisa a pista co vídeo para comprobar se o texto representa o que se oe.', code: 'achander vtt https://example.com/subtitulos.vtt --duration 90 --lang es' },
        { title: 'Alcance documental en EN 301 549', body: 'A cláusula 10 recolle os requisitos para documentos non web. Escolle o destino documents para preparar o alcance EN. As comprobacións estruturais de PDF ou DOCX achegan evidencias segundo o formato.', links: [{ label: 'EN 301 549 e destinos de avaliación', to: 'standards', hash: 'en-301-549' }] },
        { title: 'Coleccións de documentos', body: 'O piloto documental de Achander parte dunha mostra, agrupa os fallos que se repiten e busca o modelo ou xerador que os produce.', links: [{ label: 'Ver a liña libre e de pago', to: 'line' }] },
      ],
    },
    apps: {
      title: 'Unha tarefa, de principio a fin.',
      intro: 'As probas nativas de iOS e Android están previstas. Xa podes auditar a parte web dunha aplicación.',
      sections: [
        { title: 'Rexistrar o que acontece', body: 'Queremos rexistrar que control recibe o foco, que anuncia a tecnoloxía de apoio e que paso impide rematar unha tarefa.' },
        { title: 'Repetir tras un cambio', body: 'A proba debe indicar a versión da app, o dispositivo e os axustes para que outro equipo a poida repetir.' },
        { title: 'Comezar cunha tarefa real', body: 'Iniciar sesión ou completar un formulario dá un punto de partida concreto para a proba.', links: [{ label: 'Ver as probas web dispoñibles', to: 'web' }] },
      ],
    },
    docs: {
      title: 'Documentación de Achander.',
      intro: 'Guías para instalar o motor, auditar unha web e comprobar un arranxo. Os informes do motor están en castelán e inglés.',
      sections: [
        { title: 'Instalar e facer unha auditoría', body: 'Proba un comando con uv, configura o servidor MCP ou engade unha comprobación á integración continua.', links: [{ label: 'Guía de inicio', to: 'start' }, { label: 'Receitas e comandos (inglés)', to: `${source}/docs/cookbook.md` }] },
        { title: 'Como ler un informe', body: 'Cada achado indica o criterio WCAG, a súa gravidade e como corrixilo. O campo not_measured amosa os criterios que quedaron fóra desa execución.', links: [{ label: 'Consultar a cobertura', to: 'coverage' }] },
        { id: 'tools', title: 'Ferramentas e clientes', body: 'Consulta o catálogo MCP, os prompts de traballo e os seus parámetros, e conecta o servidor ao teu cliente.', links: [{ label: 'Catálogo MCP e prompts', to: 'tools' }, { label: 'Configuración por cliente (inglés)', to: `${source}/docs/clients.md` }] },
        { id: 'standards', title: 'Estándares e normativa', body: 'Atopa os comandos para WCAG 2.2, EN 301 549 e RGAA, o material de revisión para a EAA e Section 508 e os resultados das probas ACT do W3C.', links: [{ label: 'Abrir a guía de estándares', to: 'standards' }] },
        { id: 'evidence', title: 'Evidencias e integración', body: 'O paquete xunta os informes orixinais e o estado dos 55 criterios WCAG A e AA. Verifica o selo SHA-256 antes da revisión. Para levar resultados a outras ferramentas hai saídas SARIF e EARL.', code: 'achander evidence auditoria.json -o evidencias.json', links: [{ label: 'Esquema e verificación de evidencias (inglés)', to: `${source}/docs/evidence-pack-schema.md` }, { label: 'Formatos de intercambio (inglés)', to: `${source}/docs/interop.md` }] },
      ],
    },
    coverage: {
      title: 'Cobertura e validación.',
      intro: 'A cobertura depende das probas que se executen. O informe indica que se comprobou e que queda pendente.',
      sections: [
        { title: 'WCAG 2.2', body: 'Hai polo menos un sinal automatizado para 50 dos 55 criterios A e AA. Cada sinal comproba unha condición concreta dun criterio. Avaliar a conformidade tamén require revisar o alcance e as probas pendentes.', links: [{ label: 'Estándares e correspondencias (inglés)', to: `${source}/docs/standards-coverage.md` }] },
        { title: 'Probas ACT do W3C', body: 'No corpus publicado de 694 casos, a execución automática completou 34 das 37 regras aprobadas e detectou 213 dos 224 fallos esperados. Con 23 respostas verificadas para os casos que precisan xuízo humano, completou as 37 e detectou os 224 fallos desa mostra.', links: [{ label: 'Informe automático (castelán)', to: `${source}/docs/act-report-summary.md` }, { label: 'Informe asistido (inglés)', to: `${source}/docs/act-oracle-review.md` }] },
        { title: 'Roles en Web Platform Tests', body: 'No corpus fixado, o diagnóstico de roles coincide con 219 de 219 probas HTML-AAM en WebKit, 212 de 219 en Chromium e as 8 probas Core-AAM en ambos os navegadores.', links: [{ label: 'Corpus fixado e resultados por navegador (inglés)', to: `${source}/docs/PRECISION.md#11-computed-roles-from-html-aam-and-core-aam` }] },
        { title: 'Comparar resultados', body: 'Podes consultar como se fixo a comparativa con axe-core, os resultados e os casos que cómpre revisar.', links: [{ label: 'Comparativa reproducible (inglés)', to: `${source}/bench` }] },
      ],
    },
    project: {
      title: 'O proxecto Achander.',
      intro: 'Somos un equipo de especialistas en accesibilidade dixital de Galicia, España. Creamos o motor que queriamos ter á man cando nos tocaba explicar por que unha web daba problemas e comprobar que o arranxo funcionaba.',
      sections: [
        { title: 'Máis de 23 anos de oficio', body: 'A experiencia de Achander arrinca co traballo de Jesús Quintana Fernández, que audita webs desde 2003. Ese mesmo ano abriu quinti.net, onde escribía en castelán sobre accesibilidade web, estándares e arquitectura da información.', links: [{ label: 'Traxectoria e arquivo de Jesús Quintana (castelán)', to: 'https://jquin.net/' }] },
        { title: 'Por que escribimos o noso motor', body: 'Cansamos de depender de ferramentas alleas para comprobar o noso traballo. Queriamos poder ler a regra que dá lugar a un achado, reproducilo e cambiar o motor se a proba amosaba que nos equivocaramos. Publicamos o código de avaliación coa licenza MIT. O núcleo usa a biblioteca estándar de Python.', links: [{ label: 'Código fonte de Achander', to: repository }, { label: 'Ver a cobertura e as comparativas', to: 'coverage' }] },
        { title: 'Castelán e linguas romances', body: 'Escribimos os achados e as correccións en castelán para que o informe lle sirva a quen ten que arranxar o problema. Hoxe o motor entrega informes en castelán e inglés. Esta web tamén está en galego. Queremos ampliar o traballo do motor ao galego, portugués, catalán e outras linguas romances.', links: [{ label: 'Como achegar unha tradución ao motor (inglés)', to: `${source}/docs/i18n.md` }] },
        { title: 'Da web a outros formatos e pantallas', body: 'O motor xa avalía webs, criba PDF e DOCX e comproba subtítulos WebVTT. Para as apps nativas, o primeiro obxectivo é repetir unha tarefa en iOS e Android e gardar o que acontece en cada pantalla. Ese método guiará as probas doutros formatos e dispositivos.', links: [{ label: 'Consulta as capacidades e o traballo previsto', to: 'capabilities' }] },
      ],
    },
    line: {
      title: 'Que é libre e que é de pago.',
      intro: 'Achander é un motor aberto con licenza MIT. Esta páxina di exactamente que se pode usar sen pagar e que se vende, para que ninguén teña que adeivalo.',
      sections: [
        { id: 'libre', title: 'Libre para sempre, coa letra miña á vista', body: 'O motor completo publícase con licenza MIT: as 38 ferramentas, a liña de comandos, o servidor MCP, os informes en castelán e inglés, o cribado de PDF, DOCX e subtítulos WebVTT, a evidencia local e os borradores de VPAT e declaración de accesibilidade. Sen límite de ficheiros, sen telemetría e con uso comercial permitido. A licenza MIT non se pode revogar: o que hoxe é libre non vai deixar de selo.', links: [{ label: 'Ler a licenza (inglés)', to: `${source}/LICENSE` }, { label: 'Fai a túa primeira proba', to: 'start' }] },
        { id: 'pago', title: 'O que se vende non é permiso: é responsabilidade', body: 'Ninguén paga polo dereito a usar Achander. Págase polo que un repositorio aberto non pode dar: operar carteiras documentais (vixiar o repositorio de documentos, localizar o modelo ou o xerador que produce o fallo, revalidar cada emisión nova), manter o motor con soporte e SLA para quen o integra nun produto, e asinar atestacións que un terceiro pode verificar. Todo iso véndeo Achander, a empresa que desenvolve o motor e o opera en produción.', links: [{ label: 'Visitar achander.com', to: 'https://achander.com' }] },
        { id: 'escalones', title: 'Seis chanzos, unha fronteira', body: 'A fronteira entre o libre e o de pago nunca é canto podes computar: é quen responde do computado. O motor completo é Achander Open, gratuíto para sempre. Pro, Agencia e Estudio son os plans de monitorización web de Achander. Documentos engade o piloto a prezo pechado e a licenza anual por carteira ou canle de publicación. Enterprise engade a integración no teu produto, o mantemento anual do motor e a auditoría asinada. Os prezos viven en achander.com, non aquí.', links: [{ label: 'Plans e servizos de Achander', to: 'https://achander.com' }] },
        { id: 'fork', title: 'E se me levo o motor e fágoo eu?', body: 'Podes: é MIT e non perseguimos a ninguén. Ten en conta o que non vai na caixa: a operación de carteiras que seguen a publicar, a recalibración continua (o motor corríxese e vólvese medir cada semana; unha copia privada queda conxelada no día en que a fixeches), o soporte con SLA e a sinatura dunha entidade que responde. Se non precisas nada diso, o motor é teu. Se unha licitación ou un cliente che pide alguén que responda, esa parte cómprase.', links: [{ label: 'Consultar a cobertura e a validación', to: 'coverage' }] },
        { id: 'auditores', title: 'Auditas? Queremos traballar contigo', body: 'A rede de auditoría de Achander traballa sobre o motor libre: cada auditoría conserva a súa marca e asina os seus informes, e a evidencia compróbase en público. Non hai comisións por vender nin pedimos exclusividade.', links: [{ label: 'Rede de auditoría en achander.com', to: 'https://achander.com' }] },
      ],
      action: { label: 'Ver plans e servizos en achander.com', to: 'https://achander.com' },
    },
    enterprise: {
      title: 'Achander na túa organización.',
      intro: 'O motor é libre. O que contrata unha organización é a operación, o mantemento e a sinatura. Todo iso véndeo Achander, a empresa que desenvolve o motor e o opera en produción.',
      sections: [
        { title: 'Carteiras documentais', body: 'Piloto a prezo pechado sobre unha mostra representativa dos teus documentos e licenza anual por carteira ou canle de publicación: vixilancia de novidades, fallos recorrentes localizados no modelo ou xerador e revalidacións ordinarias incluídas.', links: [{ label: 'Ver o servizo de documentos', to: 'https://achander.com' }] },
        { title: 'Monitorización web', body: 'Auditorías programadas, historial e evidencia verificable sobre este mesmo motor. Xa en produción.', links: [{ label: 'Visitar achander.com', to: 'https://achander.com' }] },
        { title: 'Mantemento e integración', body: 'Para produtos que integran o motor: soporte, SLA e mantemento anual sobre a versión fixada. A parte que se executa nos teus sistemas é a mesma que se publica con MIT.', links: [{ label: 'Código fonte do motor', to: repository }] },
        { title: 'Revisión experta e sinatura', body: 'Atestacións asinadas e verificables por un terceiro, con revisión de auditoría que leva máis de dúas décadas no oficio.', links: [{ label: 'Traxectoria de Jesús Quintana', to: 'https://jquin.net/' }] },
      ],
      action: { label: 'Falar con Achander', to: 'https://achander.com' },
    },
    accessibility: {
      title: 'Accesibilidade desta web.',
      intro: 'Esta web usa HTML con estrutura, ligazóns que funcionan co teclado e unha indicación visible do foco. Podes cambiar a lingua da páxina na cabeceira.',
      sections: [
        { title: 'Moverse polo sitio', body: 'A primeira ligazón permite saltar ao contido. Os exemplos da terminal pódense seleccionar e copiar. Ao cambiar de lingua segues na mesma páxina.' },
        { title: 'Comunica unha barreira', body: 'Se algo che impide usar a web, indica a páxina e que querías facer. Se che resulta cómodo, indica tamén o navegador ou a tecnoloxía de apoio que usabas.', links: [{ label: 'Comunicar unha barreira en GitHub', to: `${repository}/issues/new/choose` }] },
      ],
    },
    sitemap: {
      title: 'Mapa do sitio.',
      intro: 'Todas as páxinas de Achander en galego.',
      sections: [
        { title: 'Inicio e guías', links: [{ label: 'Inicio', to: 'home' }, { label: 'Comezar', to: 'start' }, { label: 'Documentación', to: 'docs' }, { label: 'Ferramentas MCP e prompts', to: 'tools' }] },
        { title: 'Capacidades do motor', links: [{ label: 'Todas as capacidades', to: 'capabilities' }, { label: 'Auditoría web', to: 'web' }, { label: 'Documentos', to: 'documents' }, { label: 'Apps', to: 'apps' }, { label: 'Estándares e normativa', to: 'standards' }, { label: 'Cobertura', to: 'coverage' }] },
        { title: 'Proxecto e servizos', links: [{ label: 'O proxecto Achander', to: 'project' }, { label: 'Que é libre e que é de pago', to: 'line' }, { label: 'Achander na túa organización', to: 'enterprise' }, { label: 'Accesibilidade da web', to: 'accessibility' }] },
      ],
    },
  },
} satisfies Copy;
