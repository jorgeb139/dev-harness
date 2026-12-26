# Coordinación por chat en la instalación local

En la PC de Cruces abre http://happier.localhost/#equipo o pulsa Equipo · Cruces.
En + Nuevo chat elige nombre y modelo. En Quién coordina puedes cambiar entre
Claude, Codex y Ollama al terminar un turno. El modelo de una conversación no
cambia el de las demás. Este panel es una extensión de la web local de Happier.
El selector nativo de Happier mantiene su propio agente. Escribe en el panel
para usar el traspaso. No envíes un mismo encargo también en el cuadro nativo.

## Qué se conserva

- El conector enlaza cada chat de equipo a una sesión real de Happier. La sesión
  base usa OpenCode local y el panel decide a qué CLI o modelo enviar cada turno.
  Las entradas del panel se reflejan como avisos con ID estable en el chat nativo.
  Los mensajes introducidos fuera del panel no se importan. Los chats nativos previos
  y sus automatizaciones siguen funcionando por separado.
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
  El reparto del panel es secuencial y conserva aportes recibidos para reintentar
  los pendientes. En esta vista solo se hacen consultas sin herramientas. Trabajo:
  y la revisión de cambios con Git corresponden a la sesión original configurada
  con el puente de equipo. No copies un encargo ya integrado entre sesiones.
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

El servicio usa Python 3.12, la configuración de equipo de Cruces y la carpeta del
proyecto como directorio de trabajo. El conector se inicia con la sesión de Windows.
Arranque manual, solo si la tarea del Programador de tareas está detenida:
python -B /ruta/dev-harness/scripts/happier_hub_server.py --config /ruta/perfil.json

Para reinstalar el selector tras una actualización del cliente usa
python -B /ruta/dev-harness/scripts/install_happier_panel.py /ruta/perfil.json
con la versión web local correspondiente, y recarga la pestaña. La instalación
usa un nombre de archivo basado en el contenido para evitar copias viejas en caché.

Dentro de Equipo abre Ollama en esta PC y pulsa Ver modelo cargado. Se consultan
/api/version y /api/ps de la instancia local configurada. Un servidor activo sin
modelo cargado puede estar en reposo. El modelo de dirección local se indica en
el selector y en el historial de las respuestas.
