---
description: Configura quién dirige y qué agentes participan en los debates y repartos de Happier para este proyecto.
---

Desde la raíz del proyecto verifica que exista .harness/project-identity.json y
coincida con el checkout. Localiza scripts/happier_setup.py en la raíz de dev-harness.
Si falta el piloto de Happier, explica el requisito y permite continuar sin él.

1. Pregunta quién coordina (Claude Opus, Claude Sonnet, Codex Luna o Codex Sol).
2. Muestra los perfiles de [la guía](../docs/happier-debate.md) y pregunta qué
   participantes, roles y esfuerzos quiere. Explica qué datos se enviarán fuera de
   la PC y si desea inicio automático al entrar en Windows.
3. Para un alta nueva con perfiles estándar elegidos y confirmados usa Python con
   el script del plugin, --director, --participants separados por comas y --yes.
   Añade --startup solo si lo eligió. Para modificar o personalizar usa el menú
   interactivo del mismo script. Evita enviar respuestas predeterminadas a ciegas.
4. Devuelve el enlace de la sesión y un ejemplo de Reparto: con sus alias.
   Explica que Debate: y Reparto: son consultas. Si pide edición, ofrece --work
   con autorización explícita de las rutas y el control de pruebas. Usa el modo
   interactivo y una tarea a la vez. No añadas el perfil ni informes al Git del proyecto.
