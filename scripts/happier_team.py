"""Roles and independent CLI workers. No shell or checkout access required."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import uuid


class Quota(RuntimeError):
    """Known provider quota exhaustion. Do not forward provider output."""


class LoginExpired(RuntimeError):
    """The local Claude Code login must be renewed by the operator."""


def check_limit(result, provider):
    if not result.returncode and provider != "claude":
        return
    raw = getattr(result, "stdout", "") or ""
    if provider == "claude":
        try:
            data = json.loads(raw)
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            return
        if not result.returncode and not data.get("is_error"):
            return
        raw = str(data.get("result", "")) + " " + str(data.get("error", ""))
    if provider == "claude" and re.search(
        r"login reached its time limit|claude auth login|not logged in|please run /login",
        raw + "\n" + (getattr(result, "stderr", "") or "")[-2400:], re.I
    ):
        raise LoginExpired("Abre una terminal y ejecuta claude auth login. Después reintenta el turno")
    pattern = (r"usage_limit_reached|usage limit (?:reached|exceeded)|rate_limit_error|"
               r"you.ve (?:hit|reached) (?:your |the )?(?:claude |weekly |session |plan |codex )*(?:usage )?limit|"
               r"insufficient_quota|out of credits|quota exceeded|rate limit reached for")
    if re.search(pattern, raw + "\n" + (getattr(result, "stderr", "") or "")[-2400:], re.I):
        raise Quota(provider + ": límite de uso informado. Reactiva cuando se restablezca.")


def validate(team):
    if not team or len(team) > 8:
        raise ValueError("Elige entre 1 y 8 participantes")
    for name, profile in team.items():
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,30}", name):
            raise ValueError("Alias no válido: " + name)
        if profile["provider"] not in ("claude", "codex", "ollama") or not re.fullmatch(r"[a-zA-Z0-9][\w./:-]{0,110}", profile["model"]):
            raise ValueError("Proveedor o modelo no válido")
        if profile.get("effort") not in (None, "low", "medium", "high") or not profile["role"].strip():
            raise ValueError("Esfuerzo o rol no válido")


def assignments(topic, team):
    tasks = {}
    for part in topic.split(";"):
        alias, sep, task = part.strip().partition("=")
        alias = alias.strip().lower()
        if not sep or alias not in team or alias in tasks or not task.strip():
            raise ValueError("Usa alias=tarea separados por ; sin repetir alias")
        tasks[alias] = task.strip()
    return tasks


def executable(name):
    binary = shutil.which(name)
    if not binary and os.name == "nt":
        if name == "claude":
            native = Path(os.environ["APPDATA"]) / "npm/node_modules/@anthropic-ai/claude-code/bin/claude.exe"
            if native.is_file():
                return str(native)
        if name == "codex":
            alias = Path(os.environ["LOCALAPPDATA"]) / "Microsoft/WindowsApps/codex.exe"
            if alias.exists():
                return str(alias)
    if not binary:
        raise FileNotFoundError(name)
    if binary.lower().endswith((".cmd", ".bat", ".ps1")):
        if name == "claude":
            native = Path(binary).parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
            if native.is_file():
                return str(native)
        raise ValueError("Se requiere un ejecutable nativo para " + name)
    return binary


def consult(cfg, profile, prompt):
    from happier_debate import local

    provider = profile["provider"]
    model = profile["model"]
    effort = profile.get("effort")
    if provider == "ollama":
        return local(dict(cfg, ollama=dict(cfg["ollama"], model=model)), prompt)
    binary = cfg.get("executables", {}).get(provider) or executable(provider)
    images = cfg.get("attachment_images", [])
    input_data = prompt
    with tempfile.TemporaryDirectory(dir=Path(cfg["runtime"]) / "tmp") as folder:
        if provider == "claude":
            command = [binary, "-p", "--model", model, "--tools", "",
                       "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                       "--output-format", "json"]
            if effort:
                command.extend(["--effort", effort])
            if images:
                from happier_attachments import IMAGE
                content = [{"type": "text", "text": prompt}]
                for image in images:
                    path = Path(image)
                    content.append({"type": "image", "source": {"type": "base64",
                        "media_type": IMAGE[path.suffix.lower()],
                        "data": base64.b64encode(path.read_bytes()).decode("ascii")}})
                command.extend(["--input-format", "stream-json", "--verbose"])
                input_data = json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n"
        elif provider == "codex":
            command = [binary, "exec", "--ephemeral", "--ignore-user-config",
                       "--skip-git-repo-check", "--sandbox", "read-only", "--model", model]
            if effort:
                command.extend(["-c", f'model_reasoning_effort="{effort}"'])
            for image in images:
                command.extend(["--image", image])
            command.extend(["--output-last-message", "answer.txt", "-"])
        else:
            raise ValueError("Proveedor desconocido")
        result = subprocess.run(command, input=input_data, cwd=folder, env=dict(os.environ, TEMP=folder, TMP=folder),
                                capture_output=True, encoding="utf-8", timeout=cfg["timeout"],
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        check_limit(result, provider)
        if result.returncode:
            raise RuntimeError(provider + ": fallo de ejecución")
        if provider == "claude":
            data = json.loads(result.stdout)
            if data.get("is_error"):
                raise RuntimeError("Claude no completó la tarea")
            answer = data["result"]
            models = list(data.get("modelUsage", {}))
        else:
            answer = (Path(folder) / "answer.txt").read_text(encoding="utf-8")
            models = re.findall(r"(?m)^model:\s*(\S+)", result.stderr)
        if not answer.strip() or answer.strip().casefold() in ("ok", "ok.", "sí", "no"):
            raise RuntimeError("Respuesta insuficiente de " + provider)
        return {"run": provider + "-" + uuid.uuid4().hex, "model": model,
                "effort": effort, "reported_models": models, "answer": answer.strip()}
