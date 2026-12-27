"""Loopback connector for the local Happier team panel. No remote API."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import urllib.request

from happier_projects import Projects, dispatch, register_profile, validate_project, native_identity
from happier_debate import invoke


def native_session(registry, sid, attach=False, lead='local'):
    if not re.fullmatch(r'[A-Za-z0-9_-]{12,80}', sid):
        raise ValueError('Sesión inválida')
    with registry.lock:
        hubs = registry.catalog()
    if not hubs:
        return {'available': False}
    for key, hub in hubs.items():
        if sid in hub.chats:
            data = hub.state(sid)
            data.update(available=True, managed=True, project=key)
            return data
    cfg = next(iter(hubs.values())).cfg
    metadata = invoke(cfg, 'status', sid, '--live')['session']
    if metadata.get('id') != sid or not metadata.get('path'):
        return {'available': False}
    path = Path(metadata['path']).resolve()
    match = next(((key, hub) for key, hub in hubs.items()
                  if Path(hub.cfg['path']).resolve() == path), None)
    if not match:
        if not path.is_dir():
            return {'available': False}
        if not attach:
            return dict(available=True, managed=False, project=native_identity(path),
                        profiles=next(iter(hubs.values())).roles, name=path.name)
        # Register only after an explicit activation, outside the project directory.
        key = native_identity(path)
        profile = {k: cfg[k] for k in ('runtime', 'relay', 'public', 'timeout', 'interval',
                                      'ollama', 'team', 'coordinator', 'prefix', 'dispatch', 'rounds')}
        profile.update(path=str(path), project=path.name, identity=key, native_session_only=True)
        if 'executables' in cfg:
            profile['executables'] = cfg['executables']
        target = registry.base / (key + '.json')
        if target.exists():
            raise ValueError('El perfil local ya existe; vuelve a abrir el chat')
        target.write_text(json.dumps(profile, ensure_ascii=False), encoding='utf8')
        register_profile(target)
        with registry.lock:
            hub = registry.catalog()[key]
    else:
        key, hub = match
    validate_project(hub.cfg, registry.runtime)
    if not attach:
        return dict(available=True, managed=False, project=key, profiles=hub.roles,
                    name=hub.cfg['project'])
    hub.check(lead)
    history = invoke(hub.cfg, 'history', sid, '--limit', '30', '--format', 'compact')['messages']
    hub.create('Conversación ' + sid[:12], lead, existing=sid, history=history)
    data = hub.state(sid)
    data.update(available=True, managed=True, project=key)
    return data


def execute(hub, body):
    op = body["op"]
    key = body.get("id", "")
    value = body.get("value", "")
    if not isinstance(value, str) or not isinstance(key, str):
        raise ValueError("Entrada inválida")
    if op == "create":
        key = hub.create(value, body["lead"])
    elif op == "models":
        local = hub.cfg["ollama"]["url"]
        if not re.fullmatch(r"http://127\.0\.0\.1:\d+", local):
            raise ValueError("Ollama debe estar en esta PC")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(local + "/api/ps", timeout=5) as response:
            loaded = [row["name"] for row in json.load(response)["models"]]
        with opener.open(local + "/api/version", timeout=5) as response:
            return {"loaded": loaded, "version": json.load(response)["version"]}
    elif op != "state":
        hub.action(key, op, value == "yes" if op == "auto" else value, files=body.get("files"))
    return hub.state(key)


class Handler(BaseHTTPRequestHandler):
    def allowed(self):
        return (self.headers.get("Host") == "127.0.0.1:" + str(self.server.server_port)
                and self.headers.get("Origin") == self.server.hub.cfg["public"]
                and self.path == "/team")

    def respond(self, status, value):
        data = json.dumps(value, ensure_ascii=False).encode("utf8")
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", self.server.hub.cfg["public"])
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Happier-Team")
        self.send_header("Access-Control-Allow-Methods", "POST")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Type", "application/json;charset=UTF-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        if self.allowed():
            self.respond(200, {})
        else:
            self.send_error(403)

    def do_POST(self):
        if not self.allowed() or self.headers.get("X-Happier-Team") != "1" or self.headers.get_content_type() != "application/json":
            self.send_error(403)
            return
        try:
            size = int(self.headers["Content-Length"])
            if not 1 <= size <= 6000000:
                raise ValueError("Petición demasiado larga")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or body.get("op") not in {
                    "state","create","send","work","lead","task","open","done","retry","cancel",
                    "pause","resume","sync","do","auto","models","native","attach"}:
                raise ValueError("Acción desconocida")
            if body['op'] in ('native', 'attach'):
                result = native_session(self.server.hub, body.get('id', ''), body['op'] == 'attach', body.get('lead', 'local'))
            else:
                result = dispatch(self.server.hub, body, execute)
            self.respond(200, result)
        except (ValueError, KeyError, TypeError, StopIteration) as exc:
            self.respond(400, {"error": str(exc)[:140] if type(exc) is ValueError else "Comprueba la selección"})
        except Exception as exc:
            self.respond(503, {"error": "No se pudo conectar: " + type(exc).__name__})

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--config", type=Path)
    source.add_argument("--runtime", type=Path)
    args = parser.parse_args()
    runtime = args.runtime
    if args.config:
        register_profile(args.config)
        runtime = Path(json.loads(args.config.read_text(encoding="utf-8-sig"))["runtime"])
    server = ThreadingHTTPServer(("127.0.0.1", 18796), Handler)
    server.hub = Projects(runtime)
    server.serve_forever()


if __name__ == "__main__":
    main()
