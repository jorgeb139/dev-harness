"""Interactive local configuration. Never copy credentials into a project."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

from happier_debate import invoke
from happier_team import validate, executable

def default_runtime():
    value = os.getenv("HAPPIER_RUNTIME")
    if not value and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
                value = winreg.QueryValueEx(env, "HAPPIER_RUNTIME")[0]
        except FileNotFoundError:
            pass
    return Path(value) if value else Path("D:/Happier/runtime")


def field(label, default=""):
    value = input(f"{label} [{default}]: ").strip() or default
    if not value:
        raise ValueError("Falta " + label)
    return value


def select(label, options, default):
    for n, opt in enumerate(options, 1):
        print(f"{n}. {opt}")
    choice = field(label, str(options.index(default) + 1))
    if not choice.isdigit() or not 1 <= int(choice) <= len(options):
        raise ValueError("Selección no válida")
    return options[int(choice) - 1]


def profile(provider, model, role, effort=None):
    return dict(provider=provider, model=model, role=role, effort=effort)


def presets(local_model, exact=False):
    return {
        **({
            "opus56": profile("claude", "claude-opus-5-6", "Arquitectura", "high"),
            "sonnet56": profile("claude", "claude-sonnet-5-6", "Revisión", "medium"),
        } if exact else {}),
        "opus": profile("claude", "opus", "Arquitectura", "high"),
        "sonnet": profile("claude", "sonnet", "Revisión de diseño", "medium"),
        "luna": profile("codex", "gpt-6-luna", "Concurrencia", "high"),
        "sol": profile("codex", "gpt-6.2-sol", "Pruebas", "medium"),
        "local": profile("ollama", local_model, "Casos límite de QA"),
    }


def edit_profile(item):
    model = field("Modelo", item["model"])
    effort = None
    if item["provider"] != "ollama":
        effort = select("Esfuerzo", ["low", "medium", "high"], item.get("effort") or "medium")
    return profile(item["provider"], model, field("Rol", item["role"]), effort)


def choose(cfg):
    menu = presets(cfg["ollama"]["model"], exact=True)
    menu.update(cfg.get("team", {}))
    print("Perfiles disponibles (puedes repetir un modelo con distintos alias)")
    for name, item in menu.items():
        print(name, item["provider"], item["model"], item.get("effort") or "-", item["role"])
    names = field("Participantes separados por coma", ",".join(cfg.get("team", {})) or "sonnet,luna,sol,local")
    team = {}
    for name in names.lower().split(","):
        name = name.strip()
        if name in team:
            raise ValueError("Alias repetido")
        base = name if name in menu else select("Perfil para " + name, list(menu), "sol")
        team[name] = dict(menu[base])
    if select("Personalizar modelos, esfuerzo y roles", ["sí", "no"], "no") == "sí":
        for name in team:
            print(name)
            team[name] = edit_profile(team[name])
    validate(team)
    cfg["team"] = team
    cfg["rounds"] = int(select("Rondas", ["1", "2"], str(cfg.get("rounds", 2))))
    cfg["prefix"] = field("Prefijo de debate", cfg.get("prefix", "Debate:"))
    cfg["dispatch"] = field("Prefijo de reparto", cfg.get("dispatch", "Reparto:"))
    prefixes = [cfg[k].casefold() for k in ("prefix", "dispatch")]
    if any(x.startswith(y) for x, y in (prefixes, prefixes[::-1])):
        raise ValueError("Prefijos ambiguos")


def create(cfg, coordinator):
    backend = coordinator["provider"]
    title = cfg["project"] + " · Dirección " + coordinator["model"]
    data = invoke(cfg, "create", "--path", cfg["path"], "--backend", backend,
                  "--title", title, "--model", coordinator["model"],
                  "--permission-mode", "read_only", "--reasoning-effort", coordinator["effort"])
    return data["session"]["id"]


def configure(cfg):
    current = cfg.get("coordinator", {"provider": "codex", "model": "sesión actual"})
    options = ["opus", "sonnet", "opus56", "sonnet56", "luna", "sol"]
    if cfg.get("session"):
        options.insert(0, "conservar sesión actual")
    choice = select("Quién coordina", options, options[0])
    if choice != "conservar sesión actual":
        current = edit_profile(presets(cfg["ollama"]["model"], exact=True)[choice])
        validate({"director": current})
    choose(cfg)
    cfg["executables"] = {item["provider"]: executable(item["provider"])
                          for item in cfg["team"].values() if item["provider"] != "ollama"}
    print("El tema y las respuestas se enviarán a los participantes seleccionados y al coordinador.")
    if select("Guardar el equipo y activar", ["sí", "no"], "no") != "sí":
        return False
    if choice != "conservar sesión actual":
        cfg["session"] = create(cfg, current)
    cfg["coordinator"] = current
    cfg["since"] = int(time.time() * 1000)
    return True


def save(path, cfg):
    temp = path.with_suffix("." + uuid.uuid4().hex + ".tmp")
    try:
        temp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def register(path, project, task):
    watcher = Path(__file__).resolve().with_name("happier_watch.py")
    register_task(project, task, [str(watcher), "--config", str(path)], restart=True)


def register_panel(runtime):
    bridge = Path(__file__).resolve().with_name("happier_hub_server.py")
    register_task(runtime, "Happier - Equipos locales", [str(bridge), "--runtime", str(runtime)], restart=False)


def register_task(project, task, args, restart):
    if os.name != "nt":
        raise OSError("En este sistema usa happier_watch.py --config")
    python = Path(sys.executable).with_name("pythonw.exe")
    if not python.is_file():
        raise FileNotFoundError("pythonw.exe")
    env = dict(os.environ, DEBATE_RESTART=str(int(restart)), DEBATE_TASK=task, DEBATE_ROOT=str(project), DEBATE_PY=str(python),
               DEBATE_ARGS=subprocess.list2cmdline(["-B", *args]))
    subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", """
$ErrorActionPreference='Stop'
$name=$env:DEBATE_TASK
$existing=Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
if($existing){
    if($existing.Actions.WorkingDirectory -ne $env:DEBATE_ROOT -or
       $existing.Actions.Arguments -ne $env:DEBATE_ARGS){throw 'Conflicto de tarea'}
    if($existing.State -eq "Running" -and $env:DEBATE_RESTART -eq "0"){return}
    Stop-ScheduledTask -TaskName $name
} else {
    $action=New-ScheduledTaskAction -Execute $env:DEBATE_PY -Argument $env:DEBATE_ARGS -WorkingDirectory $env:DEBATE_ROOT
    $user=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $trigger=New-ScheduledTaskTrigger -AtLogOn -User $user
    $settings=New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([timespan]::zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings | Out-Null
}
Start-ScheduledTask -TaskName $name
"""], env=env, check=True)


def quick(cfg, director, participants, rounds):
    menu = presets(cfg["ollama"]["model"], exact=True)
    if director not in ("opus56", "sonnet56", "opus", "sonnet", "luna", "sol"):
        raise ValueError("Elige un coordinador de Claude o Codex")
    names = [n.strip().lower() for n in participants.split(",")]
    if len(names) != len(set(names)) or not set(names).issubset(menu):
        raise ValueError("Participantes repetidos o desconocidos")
    team = {alias: menu[alias] for alias in names}
    validate(team)
    cfg["executables"] = {item["provider"]: executable(item["provider"])
                          for item in team.values() if item["provider"] != "ollama"}
    cfg.update(team=team, coordinator=menu[director], rounds=rounds, prefix="Debate:", dispatch="Reparto:")
    cfg["session"] = create(cfg, cfg["coordinator"])
    cfg["since"] = int(time.time() * 1000)


def work_menu(cfg):
    from happier_work import validate_policy
    if select("Activar escritura aislada en Git", ["sí", "no"], "no") == "no":
        cfg.pop("work", None)
        return
    previous = cfg.get("work", {})
    policy = select("Validación local", ["syntax", "settlement"], previous.get("check", "syntax"))
    print("syntax solo analiza sintaxis. settlement ejecuta tests de liquidación en un checkout de confianza.")
    files = {}
    for alias in cfg["team"]:
        value = input(f"Archivo .py para {alias} (vacío para excluir): ").strip()
        if value:
            files[alias] = value
    context = input("Fuentes de contexto compartidas separadas por coma, sin secretos: ")
    cfg["work"] = dict(prefix=field("Prefijo de cambios", "Trabajo:"), files=files, check=policy,
                       context=[name.strip() for name in context.split(",") if name.strip()],
                       rules=field("Reglas de implementación", "Python de solo alcance local, sin efectos externos"))
    validate_policy(cfg)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, default=default_runtime())
    parser.add_argument("--config", type=Path)
    parser.add_argument("--startup", action="store_true")
    parser.add_argument("--panel-only", action="store_true", help="Activar el selector por chat sin crear un coordinador fijo")
    parser.add_argument("--checks", choices=["none", "pytest", "unittest"],
                        help="Pruebas locales que autorizas ejecutar en la copia de trabajo")
    parser.add_argument("--director", choices=["opus", "sonnet", "opus56", "sonnet56", "luna", "sol"])
    parser.add_argument("--participants")
    parser.add_argument("--rounds", type=int, choices=[1, 2], default=2)
    parser.add_argument("--yes", action="store_true", help="Confirma el alta rápida con los perfiles indicados")
    parser.add_argument("--work", action="store_true", help="Asignar rutas de escritura y pruebas")
    args = parser.parse_args()
    if args.panel_only and (args.director or args.yes or args.participants or args.work):
        parser.error("El panel selecciona al coordinador al crear cada chat")
    if args.work and args.yes:
        parser.error("La escritura requiere el menú interactivo")
    if any((args.yes, args.director, args.participants)) and not all((args.yes, args.director, args.participants)):
        parser.error("El alta rápida exige --director, --participants y --yes")
    project = Path.cwd().resolve()
    identity = json.loads((project / ".harness/project-identity.json").read_text(encoding="utf-8"))
    key = identity["identity_id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key):
        raise ValueError("Identidad no válida")
    runtime = args.runtime.resolve()
    path = (args.config or runtime / "happier-eval" / (key + ".json")).resolve()
    if path.is_relative_to(project):
        raise ValueError("Guarda el equipo fuera del proyecto")
    if path.exists():
        if args.yes:
            raise ValueError("Ya existe un equipo. Reconfigura en modo interactivo")
        cfg = json.loads(path.read_text(encoding="utf-8-sig"))
        if cfg["identity"] != key or Path(cfg["path"]).resolve() != project:
            raise ValueError("La configuración pertenece a otro proyecto")
    else:
        if not (runtime / "happier-client/node_modules/@happier-dev/cli/bin/happier.mjs").is_file():
            raise FileNotFoundError("Indica --runtime con la instalación local de Happier")
        setting = (lambda label, default: default) if args.yes or args.panel_only else field
        cfg = dict(path=str(project), project=project.name, identity=key, runtime=str(runtime),
                   relay=setting("Relay local", "http://127.0.0.1:18773"),
                   public=setting("Web de Happier", "http://happier.localhost"),
                   timeout=300, interval=30,
                   ollama=dict(url=setting("Ollama local", "http://127.0.0.1:18762"),
                               model=setting("Modelo local", "happier-qwen:4b")))
        if not re.fullmatch(r"http://127\.0\.0\.1:\d+", cfg["relay"]) or cfg["public"] != "http://happier.localhost":
            raise ValueError("Usa el relay local y http://happier.localhost")
    if "roles" in cfg and "team" not in cfg:
        raise ValueError("Usa otro --config para conservar el piloto anterior")
    if args.panel_only:
        if not cfg.get("team"):
            roles = presets(cfg["ollama"]["model"], exact=True)
            cfg.update(team={k:roles[k] for k in ("sonnet","luna","sol","local")},
                       coordinator=roles["local"],prefix="Debate:",dispatch="Reparto:",rounds=2,
                       since=int(time.time()*1000))
        cfg["panel_only"] = not bool(cfg.get("session"))
        cfg.setdefault("executables", {})
        for provider in ("claude","codex"):
            try:
                cfg["executables"][provider] = executable(provider)
            except (OSError, ValueError):
                pass
    elif args.yes:
        quick(cfg, args.director, args.participants, args.rounds)
    elif not configure(cfg):
        print("Cancelado")
        return
    if args.work:
        work_menu(cfg)
    elif cfg.get("work"):
        from happier_work import validate_policy
        validate_policy(cfg)
    if args.checks is not None:
        cfg["execution_checks"] = args.checks
    path.parent.mkdir(parents=True, exist_ok=True)
    if args.startup and not args.panel_only:
        cfg.setdefault("task_name", "Happier - " + key[:16])
    if not args.config or path.is_relative_to(runtime / "happier-eval"):
        panel = True
    elif args.panel_only:
        raise ValueError("El panel requiere un perfil local dentro de happier-eval")
    else:
        panel = False
    save(path, cfg)
    print("Equipo guardado:", path)
    from happier_projects import register_profile
    from install_happier_panel import install
    if panel:
        register_profile(path)
        print("Panel:", cfg["public"] + "/#equipo")
        if args.startup:
            [index] = (runtime / "happier-eval" / "ui-web").glob("*/index.html")
            install(index.parent, Path(__file__).with_name("happier_panel.js").read_bytes())
            register_panel(runtime)
    if args.panel_only:
        return
    print("Sesión de debate:", cfg["public"] + "/session/" + cfg["session"])
    if args.startup:
        register(path, project, cfg["task_name"])
    else:
        print("Inicia el puente con python -B", Path(__file__).with_name("happier_watch.py"), "--config", path)


if __name__ == "__main__":
    main()
