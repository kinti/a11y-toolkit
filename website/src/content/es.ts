import { contrastCommand, repository, source } from './routes';
import { standards } from './standards';
import type { Copy } from './types';

export default {
  ui: {
    skip: 'Saltar al contenido', nav: 'Navegación principal', languages: 'Idiomas', start: 'Empezar',
    capabilities: 'Capacidades', docs: 'Documentación', standards: 'Estándares', coverage: 'Cobertura', line: 'Libre y de pago', project: 'Proyecto',
    accessibility: 'Accesibilidad de la web', sitemap: 'Mapa del sitio', changes: 'Cambios', license: 'Licencia',
    report: 'Comunicar un problema', copy: 'Copiar', copied: 'Comando copiado.',
    copyError: 'Selecciona el comando para copiarlo.', codeLabel: 'Comando de terminal',
    contents: 'En esta página',
  },
  home: {
    location: 'Creado en Galicia, España',
    title: ['Evaluación de', 'accesibilidad web.'],
    intro: 'Achander es un motor abierto que evalúa webs y te explica en castellano dónde está una barrera, cómo corregirla y cómo repetir la prueba.',
    start: 'Haz tu primera prueba',
    proofs: ['Más de 23 años de experiencia', 'Licencia MIT', 'Cero telemetría'],
    projectTitle: 'Quién hace Achander',
    projectIntro: 'Somos un equipo gallego especializado en accesibilidad digital. Nos cansamos de depender de herramientas ajenas para comprobar nuestro propio trabajo. Escribimos Achander para poder leer la regla que detecta una barrera, repetir la prueba y corregir el motor cuando haga falta.',
    projectLanguages: 'El castellano es nuestra lengua de trabajo. Queremos que quienes auditan en gallego, portugués, catalán y otras lenguas romances también puedan revisar y explicar los resultados en su idioma.',
    projectAction: 'Conoce el proyecto',
    demoTitle: 'Un hallazgo que puedes repetir.',
    demoIntro: 'El gris #aaa sobre blanco se queda en 2,32:1. Achander propone #767676. Vuelve a medir: 4,54:1, suficiente para texto normal en WCAG AA.',
    before: 'Antes', after: 'Después', beforeRatio: '2,32:1', afterRatio: '4,54:1',
    fail: 'Por debajo de AA', pass: 'Alcanza AA',
    capabilitiesTitle: 'De la web a otras pantallas',
    capabilitiesIntro: 'Hoy evaluamos webs, hacemos cribados de PDF y DOCX y comprobamos subtítulos WebVTT. Estamos preparando pruebas para aplicaciones nativas y otras interfaces que se puedan repetir después de cada cambio.',
    capabilities: [
      { to: 'web', title: 'Auditoría web', status: 'Disponible', text: 'Audita HTML y páginas en el navegador. Recorre un formulario con el teclado o comprueba si el foco desapareció tras un cambio.' },
      { to: 'documents', title: 'Documentos', status: 'Cribado disponible', text: 'Empieza por la estructura de un PDF o un DOCX. El siguiente paso es averiguar qué fallos se repiten en toda una cartera.' },
      { to: 'apps', title: 'Apps', status: 'Hoja de ruta', text: 'Queremos poder repetir una tarea en iOS y Android y conservar lo que ocurrió en cada pantalla.' },
    ],
    audienceTitle: '¿Qué necesitas hacer?',
    audiences: [
      { title: 'Entregar cambios sin regresiones', body: 'Pasa una prueba en CI y revisa qué barreras introdujo el último cambio.', link: { label: 'Empezar con CI', to: 'start', hash: 'ci' } },
      { title: 'Revisar una auditoría', body: 'Consulta qué se midió, descarga la evidencia y comprueba qué falta por revisar.', link: { label: 'Consultar la cobertura', to: 'coverage' } },
      { title: 'Gestionar una cartera documental', body: 'Empieza por una muestra y busca qué fallos se repiten en documentos del mismo origen.', link: { label: 'Ver las pruebas de documentos', to: 'documents' } },
      { title: 'Integrar Achander en tu producto', body: 'Usa el motor con tus propios activos y conserva los resultados en tu sistema.', link: { label: 'Ver la línea libre y de pago', to: 'line' } },
    ],
    enterpriseTitle: 'Del motor libre al servicio que responde',
    enterpriseBody: 'Achander es libre y lo seguirá siendo. La operación de carteras documentales, el mantenimiento con SLA y la atestación firmada las vende Achander, la empresa que desarrolla el motor y lo opera en producción.',
    enterpriseAction: 'Achander en tu organización',
  },
  articles: {
    standards: standards.es,
    start: {
      title: 'Haz tu primera prueba.',
      intro: 'Solo necesitas una terminal con uv para empezar. Si ya tienes Achander instalado, usa el comando directamente.',
      sections: [
        { id: 'terminal', title: 'Mide un contraste', body: 'Prueba gris claro sobre blanco. Achander devuelve la relación y un color que alcanza el mínimo AA para texto normal.', code: contrastCommand },
        { id: 'audit', title: 'Audita una página', body: 'Instala el paquete y audita una URL. Puedes usar un archivo local con --file y recibir los hallazgos en español con --lang es.', code: 'uv tool install a11y-toolkit\nachander audit --url https://example.com --lang es' },
        { id: 'standards', title: 'Elige el marco de evaluación', body: 'Añade cláusulas de EN 301 549 o referencias RGAA al informe. La guía recoge también el trabajo para EAA, RD 1112/2018 y Section 508.', code: 'achander audit --url https://example.com --standard en301549 --lang es\nachander audit --url https://example.com --standard rgaa --lang es', links: [{ label: 'Guía de estándares y normativa', to: 'standards' }] },
        { id: 'mcp', title: 'Conecta tu agente', body: 'Registra el servidor MCP por stdio. Una vez conectado, pide al agente que mida un par de colores o audite una página de prueba.', code: 'uvx --from a11y-toolkit a11y-toolkit-mcp', links: [{ label: 'Configuración por cliente (inglés)', to: `${source}/docs/clients.md` }] },
        { id: 'ci', title: 'Detecta regresiones en CI', body: 'Guarda el resultado de referencia y comprueba qué hallazgos nuevos introduce cada cambio. El repositorio incluye un ejemplo de GitHub Actions.', links: [{ label: 'Ejemplo de CI (inglés)', to: `${source}/examples/action-a11y-watch` }] },
      ],
      action: { label: 'Ir a la documentación', to: 'docs' },
    },
    capabilities: {
      title: 'Qué puede comprobar Achander.',
      intro: 'La web es la base del motor. El cribado documental ya se puede ejecutar. Las apps nativas están en la hoja de ruta.',
      sections: [
        { title: 'Auditoría web', body: 'Inspección de HTML y del navegador, pruebas de teclado y foco, y evidencia para repetir una comprobación.', links: [{ label: 'Ver pruebas web', to: 'web' }] },
        { title: 'Documentos', body: 'Cribado estructural de PDF y DOCX. Pruebas iniciales de subtítulos WebVTT.', links: [{ label: 'Ver pruebas de documentos', to: 'documents' }] },
        { title: 'Apps', body: 'Propuesta de pruebas nativas para iOS y Android, con evidencia de cada paso del recorrido.', links: [{ label: 'Ver la hoja de ruta de apps', to: 'apps' }] },
      ],
    },
    web: {
      title: 'Prueba lo que pasa en la web.',
      intro: 'Empieza con HTML. Abre el navegador cuando necesites medir el aspecto real de la página o lo que ocurre al interactuar.',
      sections: [
        { id: 'html', title: 'Auditoría HTML y renderizada', body: 'Audita un archivo, una URL o una muestra de páginas. Con Playwright puedes examinar el contraste, el tamaño de los elementos, los marcos y el foco que resulta del CSS y JavaScript.', code: 'achander audit --url https://example.com --pages 5 --lang es\nachander dom https://example.com > renderizado.json', links: [{ label: 'Instalación para pruebas con navegador (inglés)', to: `${source}/docs/cookbook.md` }] },
        { id: 'interaction', title: 'Teclado, foco e interacciones', body: 'Busca trampas de teclado, revisa la redistribución a 320 píxeles y prueba patrones como diálogos, pestañas y comboboxes. El catálogo incluye formularios, desplazamiento, movimiento reducido y colores forzados. Prueba los formularios en un entorno preparado para recibir envíos.', code: 'achander kbd https://example.com\nachander reflow https://example.com\nachander patterns https://example.com', links: [{ label: 'Ver herramientas de interacción', to: 'tools' }] },
        { id: 'contrast', title: 'Contraste en texto, fotos y degradados', body: 'Mide pares de colores o toma muestras de los píxeles bajo el texto en el navegador. El informe indica la zona problemática y los casos que requieren inspección.', code: 'achander contrast-dom https://example.com --selector "h1"' },
        { id: 'journeys', title: 'Recorridos y árbol de accesibilidad', body: 'Registra el foco y los anuncios de regiones vivas durante una tarea. Con blindfold-task, un agente recorre la página a partir del árbol de accesibilidad y deja las dificultades para revisión. Completa la evaluación con personas que usen tecnologías de apoyo.', code: 'achander trace https://example.com --script recorrido.json --capture-dialog-state -o despues.json', links: [{ label: 'Ejemplo completo de recorrido (inglés)', to: `${source}/docs/journey-example.md` }] },
        { id: 'regressions', title: 'Regresiones entre versiones y navegadores', body: 'Ejecuta el mismo recorrido antes y después de un cambio y conserva las condiciones de captura. Comparar Chromium, Firefox y WebKit ayuda a encontrar diferencias que solo aparecen en un navegador.', code: 'achander engines https://example.com --engines chromium,firefox,webkit\nachander trace diff antes.json despues.json --gate-dialog-state', links: [{ label: 'Prueba de regresiones en CI', to: 'start', hash: 'ci' }, { label: 'Cobertura y validación', to: 'coverage' }] },
      ],
      action: { label: 'Haz tu primera prueba', to: 'start' },
    },
    documents: {
      title: 'Empieza por la estructura.',
      intro: 'Achander puede cribar PDF y DOCX. El informe te ayuda a decidir qué corregir en el origen y qué revisar a mano.',
      sections: [
        { title: 'PDF', body: 'Comprueba señales como la presencia de etiquetas, el título, el idioma y la capa de texto. El cribado acepta archivos de hasta 30 MB. La validación PDF/UA requiere pruebas adicionales.', code: 'achander pdf informe.pdf' },
        { title: 'Documentos Word', body: 'El cribado DOCX revisa encabezados, idioma, tablas, enlaces y alternativas de imagen. Usa los hallazgos para corregir el documento original antes de exportar.', code: 'python -m a11y_toolkit.a11ydocx informe.docx' },
        { title: 'Subtítulos WebVTT', body: 'Comprueba segmentos vacíos, velocidad de lectura, solapamientos y cobertura cuando se conoce la duración. Revisa la pista con el vídeo para comprobar si el texto representa lo que se oye.', code: 'achander vtt https://example.com/subtitulos.vtt --duration 90 --lang es' },
        { title: 'Alcance documental en EN 301 549', body: 'La cláusula 10 reúne requisitos para documentos no web. Usa el destino documents al preparar el alcance EN. Las comprobaciones estructurales de PDF o DOCX aportan evidencia según el formato.', links: [{ label: 'EN 301 549 y destinos de evaluación', to: 'standards', hash: 'en-301-549' }] },
        { title: 'Carteras documentales', body: 'El piloto documental de Achander empieza con una muestra, agrupa fallos que se repiten e intenta localizar la plantilla o el generador que los produce.', links: [{ label: 'Ver la línea libre y de pago', to: 'line' }] },
      ],
    },
    apps: {
      title: 'Una tarea, de principio a fin.',
      intro: 'Las pruebas nativas de iOS y Android son una línea de trabajo prevista. Hoy puedes auditar la parte web de una aplicación.',
      sections: [
        { title: 'Capturar lo que ocurre', body: 'Queremos registrar qué control recibe el foco, qué anuncia la tecnología de apoyo y qué paso impide terminar una tarea.' },
        { title: 'Repetir tras un cambio', body: 'Una prueba debe indicar qué versión de la app, dispositivo y ajustes se usaron para que otro equipo pueda repetirla.' },
        { title: 'Empezar por un recorrido', body: 'Un inicio de sesión o un formulario real da un punto de partida más concreto que una lista de pantallas.', links: [{ label: 'Ver las pruebas web disponibles', to: 'web' }] },
      ],
    },
    docs: {
      title: 'Documentación de Achander.',
      intro: 'Guías para instalar el motor, auditar una web y comprobar una corrección. Puedes pedir los hallazgos y las instrucciones de corrección en castellano con --lang es.',
      sections: [
        { title: 'Instalación y primera auditoría', body: 'Prueba un comando con uv, configura el servidor MCP o lleva una comprobación a CI.', links: [{ label: 'Guía de inicio', to: 'start' }, { label: 'Recetas y comandos (inglés)', to: `${source}/docs/cookbook.md` }] },
        { title: 'Cómo leer un informe', body: 'Cada hallazgo indica el criterio WCAG, su gravedad y cómo corregirlo. El campo not_measured muestra los criterios que quedaron fuera de esa ejecución.', links: [{ label: 'Consultar la cobertura', to: 'coverage' }] },
        { id: 'tools', title: 'Herramientas y clientes', body: 'Consulta el catálogo MCP, los prompts de trabajo, los parámetros de cada herramienta y cómo conectar el servidor a tu cliente.', links: [{ label: 'Catálogo MCP y prompts', to: 'tools' }, { label: 'Configuración por cliente (inglés)', to: `${source}/docs/clients.md` }] },
        { id: 'standards', title: 'Estándares y normativa', body: 'Encuentra los comandos de WCAG 2.2, EN 301 549 y RGAA, el material de revisión para la EAA y Section 508 y los resultados de las pruebas ACT del W3C.', links: [{ label: 'Abrir la guía de estándares', to: 'standards' }] },
        { id: 'evidence', title: 'Evidencias e integración', body: 'El paquete reúne los informes originales y la matriz de 55 criterios WCAG A y AA con sus estados. Verifica el sello SHA-256 antes de la revisión. Para integrar resultados hay salidas SARIF y EARL.', code: 'achander evidence auditoria.json -o evidencias.json', links: [{ label: 'Esquema y verificación de evidencias (inglés)', to: `${source}/docs/evidence-pack-schema.md` }, { label: 'Formatos de intercambio (inglés)', to: `${source}/docs/interop.md` }] },
      ],
    },
    coverage: {
      title: 'Cobertura y validación.',
      intro: 'La cobertura depende de qué se ejecute. El informe indica qué comprobaciones se hicieron y qué queda pendiente.',
      sections: [
        { title: 'WCAG 2.2', body: 'Hay al menos una señal automatizada para 50 de los 55 criterios A y AA. Una señal comprueba una condición concreta del criterio. La conformidad requiere evaluar además el alcance y las comprobaciones pendientes.', links: [{ label: 'Estándares y correspondencias (inglés)', to: `${source}/docs/standards-coverage.md` }] },
        { title: 'Pruebas ACT del W3C', body: 'En el corpus publicado de 694 casos, la ejecución automática completó 34 de las 37 reglas aprobadas del conjunto y detectó 213 de los 224 fallos esperados. Con 23 respuestas verificadas para los casos que requieren juicio, completó las 37 y detectó los 224 fallos de esa muestra.', links: [{ label: 'Informe automático', to: `${source}/docs/act-report-summary.md` }, { label: 'Informe asistido (inglés)', to: `${source}/docs/act-oracle-review.md` }] },
        { title: 'Roles en Web Platform Tests', body: 'En el corpus fijado, el diagnóstico de roles coincide con 219 de 219 pruebas HTML-AAM en WebKit y 212 de 219 en Chromium, y con las 8 pruebas Core-AAM en ambos navegadores.', links: [{ label: 'Corpus fijado y resultados por navegador (inglés)', to: `${source}/docs/PRECISION.md#11-computed-roles-from-html-aam-and-core-aam` }] },
        { title: 'Compara resultados', body: 'Puedes consultar el método de comparación con axe-core, sus resultados y los casos que requieren inspección.', links: [{ label: 'Comparativa reproducible (inglés)', to: `${source}/bench` }] },
      ],
    },
    project: {
      title: 'El proyecto Achander.',
      intro: 'Somos un equipo de especialistas en accesibilidad digital de Galicia, España. Creamos el motor que queríamos tener a mano cuando nos tocaba explicar por qué una web daba problemas y comprobar que el arreglo funcionaba.',
      sections: [
        { title: 'Más de 23 años de oficio', body: 'La experiencia de Achander arranca con el trabajo de Jesús Quintana Fernández, que audita webs desde 2003. Ese mismo año abrió quinti.net, donde escribía en castellano sobre accesibilidad web, estándares y arquitectura de la información.', links: [{ label: 'Trayectoria y archivo de Jesús Quintana', to: 'https://jquin.net/' }] },
        { title: 'Por qué escribimos un motor propio', body: 'Nos cansamos de depender de herramientas ajenas para comprobar nuestro trabajo. Queríamos poder leer la regla que da lugar a un hallazgo, reproducirlo y cambiar el motor si la prueba mostraba que nos habíamos equivocado. El código de evaluación se publica con licencia MIT y el núcleo usa la biblioteca estándar de Python.', links: [{ label: 'Código fuente de Achander', to: repository }, { label: 'Ver cobertura y comparativas', to: 'coverage' }] },
        { title: 'Castellano y lenguas romances', body: 'Escribimos los hallazgos y las correcciones en castellano para que el informe le sirva a quien tiene que arreglar el problema. Hoy el motor entrega informes en castellano e inglés. La web ya se puede leer también en gallego. Queremos ampliar el trabajo del motor al gallego, portugués, catalán y otras lenguas romances.', links: [{ label: 'Cómo aportar una traducción al motor (inglés)', to: `${source}/docs/i18n.md` }] },
        { title: 'De la web a otros formatos y pantallas', body: 'El motor ya evalúa webs, criba PDF y DOCX y comprueba subtítulos WebVTT. En aplicaciones nativas, el primer trabajo es poder repetir una tarea en iOS y Android y guardar lo que ocurre en cada pantalla. Ese método guiará las pruebas en otros formatos y dispositivos.', links: [{ label: 'Consulta las capacidades y la hoja de ruta', to: 'capabilities' }] },
      ],
    },
    line: {
      title: 'Qué es libre y qué es de pago.',
      intro: 'Achander es un motor abierto con licencia MIT. Esta página dice exactamente qué se puede usar sin pagar y qué se vende, para que nadie tenga que adivinarlo.',
      sections: [
        { id: 'libre', title: 'Libre para siempre, con la letra pequeña a la vista', body: 'El motor completo se publica con licencia MIT: las 38 herramientas, la línea de comandos, el servidor MCP, los informes en castellano e inglés, el cribado de PDF, DOCX y subtítulos WebVTT, la evidencia local y los borradores de VPAT y declaración de accesibilidad. Sin límite de archivos, sin telemetría y con uso comercial permitido. La licencia MIT no se puede revocar: lo que hoy es libre no va a dejar de serlo.', links: [{ label: 'Leer la licencia (inglés)', to: `${source}/LICENSE` }, { label: 'Haz tu primera prueba', to: 'start' }] },
        { id: 'pago', title: 'Lo que se vende no es permiso: es responsabilidad', body: 'Nadie paga por el derecho a usar Achander. Se paga por lo que un repositorio abierto no puede dar: operar carteras documentales (vigilar el repositorio de documentos, localizar la plantilla o el generador que produce el fallo, revalidar cada emisión nueva), mantener el motor con soporte y SLA para quien lo integra en un producto, y firmar atestaciones que un tercero puede verificar. Todo eso lo vende Achander, la empresa que desarrolla el motor y lo opera en producción.', links: [{ label: 'Visitar achander.com', to: 'https://achander.com' }] },
        { id: 'escalones', title: 'Seis escalones, una frontera', body: 'La frontera entre lo libre y lo de pago nunca es cuánto puedes computar: es quién responde de lo computado. El motor completo es Achander Open, gratis para siempre. Pro, Agencia y Estudio son los planes de monitorización web de Achander. Documentos añade el piloto a precio cerrado y la licencia anual por cartera o canal de publicación. Enterprise suma la integración en tu producto, el mantenimiento anual del motor y la auditoría firmada. Los precios viven en achander.com, no aquí.', links: [{ label: 'Planes y servicios de Achander', to: 'https://achander.com' }] },
        { id: 'fork', title: '¿Y si me llevo el motor y lo hago yo?', body: 'Puedes: es MIT y no perseguimos a nadie. Ten en cuenta lo que no va en la caja: la operación de carteras que siguen publicando, la recalibración continua (el motor se corrige y se vuelve a medir cada semana; una copia privada se queda congelada en el día en que la hiciste), el soporte con SLA y la firma de una entidad que responde. Si no necesitas nada de eso, el motor es tuyo. Si una licitación o un cliente te pide alguien que responda, esa parte se compra.', links: [{ label: 'Consultar la cobertura y la validación', to: 'coverage' }] },
        { id: 'auditores', title: '¿Auditas? Queremos trabajar contigo', body: 'La red de auditores de Achander trabaja sobre el motor libre: cada auditoría conserva su marca y firma sus propios informes, y la evidencia se verifica en público. No hay comisiones por vender y no pedimos exclusividad.', links: [{ label: 'Red de auditores en achander.com', to: 'https://achander.com' }] },
      ],
      action: { label: 'Ver planes y servicios en achander.com', to: 'https://achander.com' },
    },
    enterprise: {
      title: 'Achander en tu organización.',
      intro: 'El motor es libre. Lo que contrata una organización es la operación, el mantenimiento y la firma. Todo eso lo vende Achander, la empresa que desarrolla el motor y lo opera en producción.',
      sections: [
        { title: 'Carteras documentales', body: 'Piloto a precio cerrado sobre una muestra representativa de tus documentos y licencia anual por cartera o canal de publicación: vigilancia de novedades, fallos recurrentes localizados en la plantilla o el generador y revalidaciones ordinarias incluidas.', links: [{ label: 'Ver el servicio de documentos', to: 'https://achander.com' }] },
        { title: 'Monitorización web', body: 'Auditorías programadas, historial y evidencia verificable sobre este mismo motor. Ya en producción.', links: [{ label: 'Visitar achander.com', to: 'https://achander.com' }] },
        { title: 'Mantenimiento e integración', body: 'Para productos que integran el motor: soporte, SLA y mantenimiento anual sobre la versión fijada. La parte que se ejecuta en tus sistemas es la misma que se publica con MIT.', links: [{ label: 'Código fuente del motor', to: repository }] },
        { title: 'Revisión experta y firma', body: 'Atestaciones firmadas y verificables por un tercero, con revisión de auditores que llevan más de dos décadas en el oficio.', links: [{ label: 'Trayectoria de Jesús Quintana', to: 'https://jquin.net/' }] },
      ],
      action: { label: 'Hablar con Achander', to: 'https://achander.com' },
    },
    accessibility: {
      title: 'Accesibilidad de esta web.',
      intro: 'Esta web usa HTML con estructura, enlaces que funcionan con teclado y una indicación visible del foco. Puedes cambiar el idioma de la página desde la cabecera.',
      sections: [
        { title: 'Moverse por el sitio', body: 'El primer enlace del teclado salta al contenido. Los ejemplos de terminal se pueden seleccionar y copiar. Al cambiar de idioma conservas la página que estabas leyendo.' },
        { title: 'Comunica una barrera', body: 'Si algo te impide usar la web, indica la página, qué querías hacer y, si te resulta cómodo, el navegador o la tecnología de apoyo que usabas.', links: [{ label: 'Comunicar una barrera en GitHub', to: `${repository}/issues/new/choose` }] },
      ],
    },
    sitemap: {
      title: 'Mapa del sitio.',
      intro: 'Todas las páginas de Achander en español.',
      sections: [
        { title: 'Inicio y guías', links: [{ label: 'Inicio', to: 'home' }, { label: 'Empezar', to: 'start' }, { label: 'Documentación', to: 'docs' }, { label: 'Herramientas MCP y prompts', to: 'tools' }] },
        { title: 'Capacidades del motor', links: [{ label: 'Todas las capacidades', to: 'capabilities' }, { label: 'Auditoría web', to: 'web' }, { label: 'Documentos', to: 'documents' }, { label: 'Apps', to: 'apps' }, { label: 'Estándares y normativa', to: 'standards' }, { label: 'Cobertura', to: 'coverage' }] },
        { title: 'Proyecto y servicios', links: [{ label: 'El proyecto Achander', to: 'project' }, { label: 'Qué es libre y qué es de pago', to: 'line' }, { label: 'Achander en tu organización', to: 'enterprise' }, { label: 'Accesibilidad de la web', to: 'accessibility' }] },
      ],
    },
  },
} satisfies Copy;
