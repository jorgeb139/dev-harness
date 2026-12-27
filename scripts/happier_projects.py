"""Local profiles registered by the harness, independently of the active checkout."""
import json
import hashlib
import os
from pathlib import Path
import re
import threading
import uuid

from happier_hub import Hub

PUBLIC = "http://happier.localhost"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def native_identity(project):
    canonical = os.path.normcase(str(Path(project).resolve()))
    return 'native-' + hashlib.sha256(canonical.encode('utf8')).hexdigest()


def validate_project(cfg, runtime):
    key = cfg["identity"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", key):
        raise ValueError("Identidad inválida")
    project = Path(cfg["path"]).resolve()
    if not project.is_dir() or Path(cfg["runtime"]).resolve() != runtime:
        raise ValueError("Proyecto o instalación incorrectos")
    if cfg["public"] != PUBLIC or not re.fullmatch(r"http://127\.0\.0\.1:\d+",cfg["relay"]):
        raise ValueError("Solo se acepta el servidor local")
    if cfg.get('native_session_only'):
        if key != native_identity(project):
            raise ValueError('Identidad local incorrecta')
    elif read(project / ".harness/project-identity.json")["identity_id"] != key:
        raise ValueError("Identidad de proyecto incorrecta")
    if not cfg["project"].strip() or len(cfg["project"]) > 100:
        raise ValueError("Comprueba el nombre del proyecto")
    return key


def register_profile(path):
    path = Path(path).resolve()
    cfg = read(path)
    runtime = Path(cfg["runtime"]).resolve()
    key = validate_project(cfg, runtime)
    home = runtime / "happier-eval"
    if not path.is_relative_to(home) or path.is_relative_to(Path(cfg["path"]).resolve()):
        raise ValueError("El perfil de equipo debe quedar en happier-eval, fuera del proyecto")
    index = home / "panel-projects"
    index.mkdir(exist_ok=True)
    dest = index / (key + ".json")
    if dest.exists():
        old = (home / read(dest)["config"]).resolve()
        if old != path and old.is_file() and Path(read(old)["path"]).resolve() != Path(cfg["path"]).resolve():
            raise ValueError("Existe otro checkout registrado para esa identidad")
    temp = dest.with_suffix("." + uuid.uuid4().hex + ".tmp")
    temp.write_text(json.dumps({"config": path.relative_to(home).as_posix()}), encoding="utf8")
    temp.replace(dest)
    return key


class Projects:
    def __init__(self, runtime, factory=Hub):
        self.runtime = Path(runtime).resolve()
        self.base = self.runtime / "happier-eval"
        self.lock = threading.Lock()
        self.hubs = {}
        self.factory = factory
        self.cfg = {"public":PUBLIC}

    def catalog(self):
        result = {}
        for entry in sorted((self.base / "panel-projects").glob("*.json")):
            try:
                path = (self.base / read(entry)["config"]).resolve()
                if not path.is_relative_to(self.base):
                    continue
                stamp = (entry.stat().st_mtime_ns, path.stat().st_mtime_ns)
                cached = self.hubs.get(entry.stem)
                if cached and cached[0] == stamp:
                    hub = cached[1]
                else:
                    cfg = read(path)
                    key = validate_project(cfg, self.runtime)
                    if key != entry.stem:
                        continue
                    if cached:
                        hub = cached[1]
                        if hub.active:
                            result[key] = hub
                            continue
                        if Path(hub.cfg["path"]).resolve() != Path(cfg["path"]).resolve():
                            continue
                        hub.refresh(cfg)
                    else:
                        hub = self.factory(cfg, self.base / "team-chats" / key)
                    self.hubs[key] = (stamp, hub)
                result[entry.stem] = hub
            except (OSError, KeyError, TypeError, ValueError):
                continue
        return result

    def choose(self, body):
        with self.lock:
            choices = self.catalog()
            if not choices:
                raise ValueError("Activa Equipo con el asistente del harness en un proyecto.")
            project = body.get("project")
            if body["op"] != "state" and not project:
                raise ValueError("Elige un proyecto antes de enviar")
            key = body.get("id")
            if not project and key:
                project = next((k for k,h in choices.items() if key in h.chats), None)
                if not project and body["op"] == "state":
                    body["id"] = ""
                    key = ""
            project = project or next(iter(choices))
            if not isinstance(project,str) or project not in choices:
                raise ValueError("Proyecto no disponible")
            hub = choices[project]
            if body["op"] != "state":
                validate_project(hub.cfg,self.runtime)
            if key and key not in hub.chats:
                raise ValueError("Este chat no pertenece al proyecto")
            entries = [dict(id=k, name=h.cfg["project"]) for k,h in choices.items()]
            return hub, project, entries


def dispatch(registry, body, handler):
    hub, selected, entries = registry.choose(body)
    if body["op"] == "create":
        validate_project(hub.cfg,registry.runtime)
    result = handler(hub, body)
    if "profiles" in result:
        result.update(project=selected,projects=entries)
    return result
