"""Check the installed harness against the published version without installing anything."""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from urllib.request import urlopen

from harness_store import atomic_write_json, load_json

VERSION = "0.5.0"
MAX_AGE = 24 * 60 * 60
MANIFEST_URL = "https://raw.githubusercontent.com/jorgeb139/dev-harness/main/.codex-plugin/plugin.json"


def _cache_path() -> Path:
    base = os.environ.get("LOCALAPPDATA" if os.name == "nt" else "XDG_CACHE_HOME")
    return (Path(base) if base else Path.home() / ".cache") / "dev-harness" / "published-version.json"


def _version(value: object) -> tuple[int, ...]:
    if not isinstance(value, str) or not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", value):
        raise ValueError("invalid dev-harness version")
    return tuple(map(int, value.split(".")))


def _recent_check(path: Path, now: float) -> dict | None:
    try:
        cache = load_json(path)
        checked = cache["checked_at"]
        if type(checked) not in (int, float) or not 0 <= now - checked < MAX_AGE:
            return None
        if cache["latest"] is not None:
            _version(cache["latest"])
        return cache
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _published_version() -> str:
    with urlopen(MANIFEST_URL, timeout=3) as response:
        manifest = json.loads(response.read(8192))
    if not isinstance(manifest, dict) or manifest.get("name") != "dev-harness":
        raise ValueError("invalid dev-harness manifest")
    latest = manifest.get("version")
    _version(latest)
    return latest


def check_release(*, refresh: bool = False) -> str:
    """Return a status for this task, using the last remote check for up to 24 hours."""
    now = time.time()
    cache_path = _cache_path()
    cache = None if refresh else _recent_check(cache_path, now)
    if cache is None:
        try:
            latest = _published_version()
        except (OSError, ValueError):
            latest = None
        try:
            atomic_write_json(cache_path, {"checked_at": now, "latest": latest})
        except OSError:
            pass
        source = "live"
    else:
        latest = cache["latest"]
        source = "cache <24h"
    if latest is None:
        return f"harness: no se pudo verificar GitHub (instalada {VERSION}, {source})"
    if _version(VERSION) < _version(latest):
        return f"harness: actualizacion disponible ({VERSION} -> {latest}, {source})"
    if _version(VERSION) > _version(latest):
        return f"harness: version de desarrollo {VERSION} (publicada {latest}, {source})"
    return f"harness: actualizado ({VERSION}, {source})"
