"""Install the local team selector into the configured, self-hosted Happier web build."""
from pathlib import Path
import hashlib
import json
import re
import sys


def install(directory, js):
    index = directory / "index.html"
    body = index.read_text(encoding="utf-8")
    if body.count("</body>") != 1:
        raise ValueError("Comprueba la versión de Happier")
    plain = re.sub(r'<script src="/cruces-team-ui(?:-[0-9a-f]+)?\.js" defer></script>', "", body)
    name = "cruces-team-ui-" + hashlib.sha256(js).hexdigest()[:16] + ".js"
    script = directory / name
    if not script.is_file() or script.read_bytes() != js:
        script.write_bytes(js)
    page = plain.replace("</body>", '<script src="/' + name + '" defer></script></body>')
    if page != body:
        tmp = index.with_suffix(".team.tmp")
        tmp.write_text(page, encoding="utf-8")
        tmp.replace(index)
    return name


if __name__ == "__main__":
    cfg = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    release = Path(cfg["runtime"]) / "happier-eval" / "ui-web"
    [index] = release.glob("*/index.html")
    print(install(index.parent, Path(__file__).with_name("happier_panel.js").read_bytes()))
