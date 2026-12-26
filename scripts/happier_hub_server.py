"""Loopback connector for the local Happier team panel. No remote API."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import urllib.request

from happier_hub import Hub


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
        hub.action(key, op, value == "yes" if op == "auto" else value)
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
            if not 1 <= size <= 11000:
                raise ValueError("Petición demasiado larga")
            body = json.loads(self.rfile.read(size))
            if not isinstance(body, dict) or body.get("op") not in {
                    "state","create","send","lead","task","open","done","retry","cancel",
                    "pause","resume","sync","do","auto","models"}:
                raise ValueError("Acción desconocida")
            self.respond(200, execute(self.server.hub, body))
        except (ValueError, KeyError, TypeError, StopIteration) as exc:
            self.respond(400, {"error": str(exc)[:140] if type(exc) is ValueError else "Comprueba la selección"})
        except Exception as exc:
            self.respond(503, {"error": "No se pudo conectar: " + type(exc).__name__})

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    cfg = json.loads(args.config.read_text(encoding="utf-8-sig"))
    project = Path(cfg["path"]).resolve()
    if project != Path.cwd().resolve() or cfg["public"] != "http://happier.localhost":
        raise ValueError("Proyecto o servidor incorrecto")
    identity = json.loads((project / ".harness/project-identity.json").read_text(encoding="utf-8"))
    if identity["identity_id"] != cfg["identity"]:
        raise ValueError("Identidad incorrecta")
    server = ThreadingHTTPServer(("127.0.0.1", 18796), Handler)
    server.hub = Hub(cfg, args.config.parent / "team-chats" / cfg["identity"])
    server.serve_forever()


if __name__ == "__main__":
    main()
