# Equipos de Happier por proyecto

[Cambiar quién coordina por chat en Cruces](happier-coordinacion.md)

Al inicializar el proyecto, acepta la opción de equipo o vuelve luego con
`/dev-harness:equipo`. Hay dos modos de consulta en el chat que abre el asistente.

**Reparto** envía una tarea distinta a cada alias nombrado. Cada participante recibe
su encargo y su rol. El coordinador ve el mensaje completo y las respuestas. Los
participantes trabajan en paralelo, hasta cuatro a la vez. Ejemplo con el equipo
predeterminado:

> Reparto: sonnet=Propón una API para importar cuotas; luna=Revisa duplicados en la importación; sol=Diseña tres pruebas de importación; local=Describe una prueba con una cuota vacía

**Debate** pide propuestas independientes a todos. Con dos rondas, cada participante
recibe la propuesta inicial del coordinador y fragmentos de las propuestas de sus pares
para criticarlas. Con una ronda, el coordinador sintetiza las propuestas iniciales.

> Debate: ¿Cómo evitarías que un reintento repita una liquidación? Da tu hipótesis inicial sin herramientas y espera las críticas.

Escribe el prefijo al principio, una consulta por vez. El puente espera el primer
texto del coordinador y revisa los 30 mensajes recientes cada 30 segundos. Envía el
informe como un mensaje automático a la misma sesión. Recibirás allí la síntesis.
El direccionamiento se hace en el harness de la PC y requiere el agente de Happier
activo. El coordinador puede contestar antes de la síntesis. El usuario decide si
ejecutar las sugerencias en otra sesión. No hay edición simultánea, merge, despliegue
ni gestión de dependencias entre tareas en este modo.

## Trabajo con cambios reales

Actívalo solo en una PC y un repositorio de confianza con Git y Python instalados.
Desde la raíz usa el mismo asistente con --work --startup y el --config de tu equipo.
Conserva la conversación si quieres continuar con la misma dirección. Elige un archivo
Python por participante y fuentes de contexto sin datos privados. Dejar la ruta vacía
excluye al alias del trabajo con escritura. El mensaje solo reparte tareas, nunca
elige rutas, comandos, permisos ni credenciales. Usa una cuenta privada de Happier:
cualquier usuario con acceso de escritura a esa sesión puede activar este modo.

> Trabajo: sonnet=Comprueba la liquidación binaria; luna=Valida nueve resultados de tres vías; sol=Prueba los reembolsos; local=Verifica doble oportunidad en empate

Cada autor propone un archivo completo a partir del contenido del último commit local
y del contexto autorizado. El adaptador escribe, valida y crea un commit aislado en
un worktree por alias. Los cambios sin confirmar del proyecto quedan fuera. Las
propuestas pasan a una copia temporal de revisión mediante cherry-pick. El modelo de
dirección recibe el diff, el contexto y los resultados y puede rechazar el conjunto.
El harness ejecuta las pruebas y crea una rama local feat/happier-* solo si pasan la
revisión, las pruebas combinadas y los controles de Git. La sesión recibe el resumen.

- settlement es específico de Cruces. Requiere pytest y el paquete cruces del
  checkout de confianza. Solo permite módulos worker/tests/test_*.py con aserciones
  simples e imports de liquidación autorizados. No ejecuta conftest ni plugins externos.
- syntax analiza Python sin ejecutar el código. El resultado es review_only en una
  copia separada, sin rama aprobada. Otros proyectos necesitan su propia suite antes
  de automatizar la integración final.

Evita dos encargos para la misma ruta, da contexto mínimo y empieza otra tarea solo
después del resultado. Ante fallo, consulta integration.json en el directorio con el
ID del reporte. Se conservan las copias intermedias para investigar. Los informes
locales y los worktrees ocupan espacio hasta que el operador los retire. No hay push,
publicación, ejecución remota, despliegue ni fusión automática en la rama de origen.

## Configuración

Desde la raíz de un proyecto con identidad de harness, con Python 3.10+ y Node en PATH:

```powershell
python -B D:/Proyectos/dev-harness/scripts/happier_setup.py --startup
```

El menú permite elegir quién dirige, uno a ocho participantes, sus alias, modelo,
esfuerzo cuando corresponda, rol, prefijos y rondas. Para repetir un agente pon un
alias nuevo al elegir participantes y selecciona su perfil base. Para cambiar el
equipo vuelve a ejecutar el asistente con la misma ruta. Conservar la sesión mantiene
al coordinador. Cambiarlo crea una conversación con su propio historial. El asistente
procesa mensajes nuevos tras guardar. Termina el debate en curso antes de reconfigurar.

| Perfil | Ejecutor | Modelo solicitado | Esfuerzo |
| --- | --- | --- | --- |
| opus56 | Claude | claude-opus-5-6 | high |
| sonnet56 | Claude | claude-sonnet-5-6 | medium |
| opus | Claude | opus | high |
| sonnet | Claude | sonnet | medium |
| luna | Codex | gpt-6-luna | high |
| sol | Codex | gpt-6.2-sol | medium |
| local | Ollama | modelo local de la instalación | predeterminado |

La dirección corresponde a una sesión de Claude o Codex creada por Happier en modo
lectura. Los colaboradores usan Claude Code y Codex CLI con la autenticación vigente
y Ollama por loopback. No necesitan sesiones separadas en el panel. La CLI de Claude
recibe la lista de herramientas vacía. Codex usa un directorio temporal y sandbox
de lectura. Los workers reciben texto, sin el checkout ni el historial completo.
Incluye en el mensaje el contexto que necesitan. Evita secretos: la consulta y las
respuestas pueden llegar a servicios externos y quedar en el historial y el informe.
Las suscripciones, límites y modelos disponibles dependen de cada cuenta. Los alias
de Claude pueden actualizarse. Un fallo se informa sin sustituir al modelo.

## Instalación local y operación

Este adaptador se probó con Happier 0.2.28 en Windows. Requiere la instalación
local emparejada, el runtime con happier-client, happier-home y tmp, la CLI nativa
de cada proveedor seleccionado y Ollama local para el perfil local (plantilla ChatML
de Qwen y /api/generate). Para otra ruta usa --runtime o HAPPIER_RUNTIME. Usa solo
configuraciones locales de confianza fuera de Git. El asistente valida la identidad
del proyecto y guarda el equipo en happier-eval dentro del runtime. Se puede indicar
--config para equipos adicionales. No compartas el archivo entre máquinas.

Alta rápida para un equipo nuevo con el runtime local ya configurado:

```powershell
python -B D:/Proyectos/dev-harness/scripts/happier_setup.py --director opus --participants sonnet,luna,sol,local --rounds 2 --startup --yes
```

El alta rápida exige una configuración nueva. En Windows --startup activa la tarea
al iniciar sesión con el usuario actual. Sin esa opción, ejecuta el comando de
happier_watch.py que muestra el asistente desde la raíz del proyecto. Evita lanzar
dos puentes con el mismo perfil. Puedes detener su tarea en el Programador de tareas.
Si cambia la ruta del ejecutable de Codex al actualizarlo, vuelve a guardar el equipo.

En debates/ junto al perfil se guarda un informe por ID de entrada. started reserva
la solicitud para no facturar dos veces. incomplete indica fallo. completed significa
que se reunieron los aportes. Comprueba la respuesta final en el chat. delivery con
valor unconfirmed indica que el envío no se pudo confirmar. Un debate interrumpido no
se reintenta automáticamente. Revisa el informe antes de pedir otro. La ejecución
manual de happier_debate.py con --config, --topic y --proposal solo recoge propuestas.

Pruebas: python -B tests/test_happier_debate.py y python -B tests/test_happier_team.py.
