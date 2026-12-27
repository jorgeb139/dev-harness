# Coordinación por proyecto y por conversación

En Windows abre **Happier** desde Inicio o el escritorio, o entra directamente en
[Equipo](http://happier.localhost/#equipo). El conector local tiene una sola tarea
programada para todos los proyectos. En el selector **Proyecto** elige la carpeta
registrada antes de pulsar **+ Nuevo chat**. Al cambiar de proyecto, se carga su
propio tablero. No se comparten borradores, pausas ni el coordinador actual.

## Alta de un proyecto nuevo

Con dev-harness inicializado y el cliente local de Happier ya emparejado, ejecuta
desde la raíz del proyecto, mediante su instalación de confianza del harness:

    python -B D:/Proyectos/dev-harness/scripts/happier_setup.py --panel-only --startup

El asistente de inicio también ofrece esta opción, sin tener que editar JSON. La
identidad se toma de .harness/project-identity.json. No se abre una sesión de pago
durante el alta. El primer coordinador se decide al crear cada conversación y se
puede cambiar después. Para usar una instalación diferente indica --runtime o
HAPPIER_RUNTIME. Si el conector ya está activo, el registro se detecta al volver a
abrir Equipo. Con --panel-only se conserva el equipo previo si ya lo había.
--startup prepara el arranque al entrar en Windows y agrega el panel a la web local.
Sin --startup, basta que otro proyecto haya iniciado ya el conector compartido.

Cada perfil se guarda localmente en happier-eval, fuera de los repositorios. Los
proyectos activos se anuncian por referencias en panel-projects. No se aceptan rutas
desde el navegador. Se compara la identidad de cada perfil con el proyecto antes de
crear una sesión o enviar un mensaje. Si mueves el checkout revalida la identidad
antes de registrarlo de nuevo. Una misma identidad no puede asociarse al mismo tiempo
a carpetas distintas. No uses nombres de proyecto duplicados. Para retirar un proyecto
detén su puente por proyecto si lo hubiera y quita solo su entrada de panel-projects.
El historial por identidad se conserva para cuando vuelvas a darlo de alta.

## Claude Code

Claude Opus 5.6 y Claude Sonnet 5.6 solicitan los identificadores exactos
claude-opus-5-6 y claude-sonnet-5-6. Sonnet usa esfuerzo medio. Los perfiles
automáticos opus y sonnet los resuelve el proveedor de Claude Code. Seleccionarlos
no prueba que la sesión siga activa. Comprueba claude auth status y, si hace falta,
ejecuta claude auth login en una terminal de tu cuenta. Reintenta el turno pendiente
una vez autenticado. No pegues tokens, claves ni códigos en el chat. El panel muestra
el nombre devuelto por el proveedor cuando la CLI lo incluye en la respuesta.

La disponibilidad depende del proveedor y de la cuenta. Esta extensión no modifica
el catálogo nativo de Happier ni cambia permanentemente las preferencias de Claude.

## Qué se conserva

## Conversación y trabajo en código

En la web local de Happier para PC, abre una sesión de un proyecto local.
El cuadro principal muestra **Coordinación** y permite elegir el modelo.
Pulsa **Activar en este chat** una vez para conectar una sesión existente.
Los mensajes recientes se incorporan al contexto. Después escribe directamente
en el cuadro principal. El coordinador decide cuándo corresponde trabajar en código.
Las sesiones ya administradas se conectan al abrirlas. Las sesiones de otros
proyectos mantienen su comportamiento habitual. El conector verifica la carpeta
de la sesión contra el registro del harness antes de permitir la conexión.
La extensión se instala en la web local de PC. Otros clientes no interceptan
su cuadro nativo y conservan su comportamiento habitual.
Al activar una sesión de una carpeta aún no registrada se crea un perfil local
fuera de ella, sin modificar sus archivos. El trabajo de código requiere Git.

Abre Equipo y elige la conversación del proyecto. En el mismo campo de mensaje
describe los cambios que necesitas. El modo automático distingue consultas y
peticiones de implementación. El coordinador propone encargos
con archivos distintos y los participantes generan cambios en copias Git aisladas.
El conector comprueba sintaxis Python y JSON cuando aplica, revisa las diferencias
y reúne los cambios en una rama `feat/happier-…` si el coordinador aprueba.
El informe y la ruta de la copia de revisión quedan en el historial. La rama
actual permanece intacta y no se publica ni se despliega nada.

Los agentes generan archivos completos a partir del contexto asignado. El flujo
admite hasta cuatro encargos y cuatro archivos por encargo. Los archivos grandes
o indirectos se rechazan. Las copias Git separan cambios y no constituyen un
aislamiento de seguridad del sistema operativo.

Para ejecutar también pruebas Python del proyecto, autorízalas desde la raíz
del proyecto con el asistente local del harness, por ejemplo
`python -B D:/Proyectos/dev-harness/scripts/happier_setup.py --panel-only --checks pytest`.
También se admite `--checks unittest` o `--checks none`. Las pruebas se ejecutan
con los permisos de la cuenta local. Activa únicamente pruebas de confianza.
Sin esa configuración solo se validan sintaxis y diferencias.

Las sesiones administradas abren automáticamente el panel de coordinación al
visitar su enlace de Happier. Escribe en el campo de Equipo para dirigir al
coordinador. El chat nativo de sesiones ajenas sigue funcionando por separado.

- El conector enlaza cada chat de equipo a una sesión real de Happier. La sesión
  base usa OpenCode local y el panel decide a qué CLI o modelo enviar cada turno.
  Las entradas del panel se reflejan como avisos con ID estable en el chat nativo.
  Los mensajes introducidos fuera del panel no se importan. Las sesiones nativas
  previas siguen funcionando por separado.
- El tablero, el historial completo del panel, el último mensaje sin resolver, la
  selección y las pausas se guardan en la PC dentro de team-chats por identidad
  del proyecto. El contexto enviado incluye el tablero, turnos recientes y extractos
  anteriores relevantes dentro del presupuesto de entrada del modelo. No transfiere
  estado privado del proveedor ni garantiza que el modelo recuerde todo un chat largo.
- Las tareas del tablero son análisis. Al pulsar Resolver se genera una respuesta.
  La tarea queda terminada cuando se obtiene esa respuesta. No equivale a aprobar
  un cambio de código. Solo Reabrir permite volver a resolver una tarea terminada.
  Si la PC se interrumpe durante un turno, verifica el estado y elige reintentar o
  descartar. No se relanza automáticamente un trabajo ambiguo.
- Para consultas usa Reparto: sonnet=revisa la API; sol=propón pruebas; local=busca casos límite.
  El reparto de análisis es secuencial y conserva aportes recibidos. Para cambios
  de código describe el cambio en el mismo chat. Un trabajo interrumpido requiere revisar
  las copias antes de repetirlo, para evitar duplicaciones.
- Pausar Claude afecta a Opus y Sonnet en ese chat. Pausar Codex afecta a Luna y Sol.
  El cambio automático a Ollama ocurre al detectar señales de límite de uso de la CLI
  o al pausar al coordinador externo si el respaldo está activo. No estima un saldo.
  Puedes reactivar el servicio manualmente. Un fallo de autenticación, red, timeout o
  formato deja el turno para revisión. Si la PC está apagada no hay respuesta local.
- Trata la cuenta de Windows y el dominio local de Happier como privados. El conector
  escucha solo en loopback y restringe las peticiones a http://happier.localhost.
  Está pensado para una sola PC de confianza. El historial del panel es local en
  texto claro, compartido por los perfiles que pueden abrir esa interfaz en esta PC.
  Evita enviar secretos. Cambiar a un proveedor externo le transmite contexto.

## Operación

El servicio usa Python 3.12, el registro de equipos y la carpeta del
proyecto como directorio de trabajo. El conector se inicia con la sesión de Windows.
Arranque manual, solo si la tarea del Programador de tareas está detenida:
python -B /ruta/dev-harness/scripts/happier_hub_server.py --runtime /ruta/runtime

Para reinstalar el selector tras una actualización del cliente usa
python -B /ruta/dev-harness/scripts/install_happier_panel.py /ruta/perfil.json
con la versión web local correspondiente, y recarga la pestaña. La instalación
usa un nombre de archivo basado en el contenido para evitar copias viejas en caché.

Dentro de Equipo abre Ollama en esta PC y pulsa Ver modelo cargado. Se consultan
/api/version y /api/ps de la instancia local configurada. Un servidor activo sin
modelo cargado puede estar en reposo. El modelo de dirección local se indica en
el selector y en el historial de las respuestas.
