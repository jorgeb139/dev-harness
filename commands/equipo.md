---
description: Configura quién dirige y qué agentes participan en los debates y repartos de Happier para este proyecto.
---

Desde la raíz del proyecto verifica que exista .harness/project-identity.json y
coincida con el checkout. Localiza scripts/happier_setup.py en la raíz de dev-harness.
Si falta el piloto de Happier, explica el requisito y permite continuar sin él.

1. Ofrece primero **Equipo por chat**: elegir quién coordina al crear o retomar
   cada conversación (Ollama, Codex, Claude Opus o Sonnet). Separa el chat de equipo
   del chat nativo y de la sesión fija de Debate. Si hay una petición de selector
   ya confirmada, usa python -B <ruta-de-dev-harness>/scripts/happier_setup.py --panel-only
   en la raíz del proyecto. Usa --startup solo si el usuario autoriza el inicio automático
   o ya tiene el conector compartido instalado en Windows. No inicies un segundo puente.
   Abre http://happier.localhost/#equipo y confirma el nombre en Proyecto. Describe
   los proveedores externos y el contexto que se les enviará al seleccionarlos.
2. Si también quiere un chat de debate fijo, configura quién coordina y los perfiles.
   Existen los alias opus, sonnet y las versiones explícitas opus56 y sonnet56.
   Mantén Sonnet en esfuerzo medio salvo elección expresa distinta.
3. Muestra los perfiles de [la guía](../docs/happier-debate.md) y pregunta qué
   participantes, roles y esfuerzos quiere. Explica qué datos se enviarán fuera de
   la PC y si desea inicio automático al entrar en Windows.
4. Para un alta nueva con perfiles estándar elegidos y confirmados usa Python con
   el script del plugin, --director, --participants separados por comas y --yes.
   Añade --startup solo si lo eligió. Para modificar o personalizar usa el menú
   interactivo del mismo script. Evita enviar respuestas predeterminadas a ciegas.
5. Devuelve el enlace de la sesión y un ejemplo de Reparto: con sus alias.
   Explica que Debate: y Reparto: son consultas. Si pide edición, ofrece --work
   con autorización explícita de las rutas y el control de pruebas. Usa el modo
   interactivo y una tarea a la vez. No añadas el perfil ni informes al Git del proyecto.
