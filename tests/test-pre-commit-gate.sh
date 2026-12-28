#!/bin/bash
set -u
ROOT="$(cd "$(dirname "$0")/.." && { pwd -W 2>/dev/null || pwd; })"
S="$ROOT/scripts/pre-commit-gate.sh"
fail() { echo "FAIL: $1"; exit 1; }
TMP="$(mktemp -d)"; TMP="$(cd "$TMP" && { pwd -W 2>/dev/null || pwd; })"; trap 'rm -rf "$TMP"' EXIT
export GIT_CEILING_DIRECTORIES="$(dirname "$TMP")"
payload() { printf '{"tool_name":"Bash","tool_input":{"command":"%s"}}' "$1"; }

# Caso 1: comando sin git commit -> permite
cd "$TMP"; payload "ls -la" | bash "$S"
[ $? -eq 0 ] || fail "bloqueó comando inocente"

# Caso 2: git commit sin .harness en rama de tarea -> permite (proyecto sin harness)
mkdir -p "$TMP/p2"; cd "$TMP/p2"; git init -q; git checkout -q -b codex/test
payload "git commit -m x" | bash "$S"
[ $? -eq 0 ] || fail "bloqueó commit en rama de tarea sin harness"

# Caso 2b: git commit en develop -> bloquea
mkdir -p "$TMP/p2b"; cd "$TMP/p2b"; git init -q; git checkout -q -b develop
err="$(payload "git commit -m x" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 en develop, fue $rc"
echo "$err" | grep -q "rama protegida 'develop'" || fail "stderr sin rama protegida: $err"

# Caso 2c: git merge directo en main -> bloquea
mkdir -p "$TMP/p2c"; cd "$TMP/p2c"; git init -q; git checkout -q -b main
err="$(payload "git merge codex/test" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 en merge directo a main, fue $rc"
echo "$err" | grep -q "merge directo" || fail "stderr sin bloqueo de merge: $err"

# Caso 3: git commit con health roto -> bloquea con exit 2
mkdir -p "$TMP/p3/.harness"; cd "$TMP/p3"
printf '#!/bin/bash\necho tests rotos\nexit 1\n' > .harness/health.sh
err="$(payload "git commit -m x" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 con health roto, fue $rc"
echo "$err" | grep -q "tests rotos" || fail "stderr sin salida del health: $err"

# Caso 3b: health roto que imprime caracteres fuera de cp1252 (vitest usa ❯) -> bloquea igual
printf '#!/bin/bash\necho "❯ prueba rota"\nexit 1\n' > .harness/health.sh
err="$(payload "git commit -m x" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 con health roto y salida UTF-8, fue $rc"
echo "$err" | grep -q "prueba rota" || fail "stderr sin la salida UTF-8 del health: $err"

# Caso 3c: el health no se puede ejecutar -> bloquea (un subprocess.py local hace fallar el lanzamiento)
mkdir -p "$TMP/p3c/.harness"; cd "$TMP/p3c"; git init -q; git checkout -q -b codex/test
printf '#!/bin/bash\nexit 0\n' > .harness/health.sh
printf 'class TimeoutExpired(Exception): pass\ndef run(*a, **k): raise OSError("sin bash")\n' > subprocess.py
err="$(payload "git commit -m x" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 cuando el health no se puede ejecutar, fue $rc"
echo "$err" | grep -q "no se pudo ejecutar" || fail "stderr no explica que el health no corrió: $err"
cd "$TMP/p3"

# Caso 4: git commit con health sano -> permite
printf '#!/bin/bash\nexit 0\n' > .harness/health.sh
payload "git commit -m x" | bash "$S"
[ $? -eq 0 ] || fail "bloqueó commit con proyecto sano"

# Caso 5: plan activo con estado inválido -> bloquea commit
mkdir -p "$TMP/p5/.harness" "$TMP/p5/docs/plans"; cd "$TMP/p5"; git init -q; git checkout -q -b codex/test
cp "$ROOT/scripts/harness-state.py" .harness/harness-state.py
printf '{"status":"broken"}\n' > docs/plans/ACTIVE-PLAN.state.json
err="$(payload "git commit -m x" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 con estado inválido, fue $rc"
echo "$err" | grep -q "execution state" || fail "stderr sin bloqueo de estado: $err"

# Caso 6: identidad cruzada -> bloquea antes de usar memoria ajena
mkdir -p "$TMP/p6/.harness" "$TMP/p6/docs/plans"; cd "$TMP/p6"; git init -q; git checkout -q -b codex/test
for f in harness-project.py harness_context.py harness_memory.py harness_store.py harness_freshness.py; do
  cp "$ROOT/scripts/$f" ".harness/$f"
done
PYTHONDONTWRITEBYTECODE=1 python3 -B .harness/harness-project.py identity init >/dev/null
python3 - <<'PY'
import json
from pathlib import Path
p = Path('.harness/project-identity.json')
d = json.loads(p.read_text())
d['root'] = '/tmp/foreign-project'
p.write_text(json.dumps(d))
PY
err="$(payload "git commit -m x" | bash "$S" 2>&1 >/dev/null)"; rc=$?
[ $rc -eq 2 ] || fail "esperaba exit 2 con identidad cruzada, fue $rc"
echo "$err" | grep -q "identidad" || fail "stderr sin bloqueo de identidad: $err"

echo "ALL OK"
