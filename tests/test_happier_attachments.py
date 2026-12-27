import base64
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import json
import io
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import happier_attachments as attachments


def file(name, data):
    return {"name": name, "data": base64.b64encode(data).decode("ascii")}


class Attachments(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.session = "session_123456789"

    def test_text_and_image_are_scoped_to_session(self):
        files = attachments.store(self.tmp.name, self.session, [
            file("notas.md", "Información".encode()),
            file("captura.png", b"\x89PNG\r\n\x1a\n" + b"test")])
        cfg, prompt = attachments.decorate({}, self.tmp.name,
            {"id": self.session, "log": [{"attachments": files}]}, "Revisa")
        self.assertIn("Información", prompt)
        self.assertEqual(len(cfg["attachment_images"]), 1)
        self.assertTrue(Path(cfg["attachment_images"][0]).is_file())
        self.assertIn(self.session, cfg["attachment_images"][0])

    def test_rejects_invalid_and_oversized_files(self):
        for files in ([file("bad.png", b"not an image")],
                      [file("bad.exe", b"x")],
                      [file("big.txt", b"x" * (attachments.LIMIT + 1))]):
            with self.assertRaises(ValueError):
                attachments.store(self.tmp.name, self.session, files)

    def test_rejects_path_traversal_in_references(self):
        with self.assertRaises(ValueError):
            attachments.decorate({}, self.tmp.name, {"id": self.session, "log": [
                {"attachments": [{"id": "../bad", "ext": ".txt", "kind": "text"}]}]}, "")

    def test_ollama_without_vision_rejected_before_storage(self):
        cfg = {"ollama": {"url": "http://127.0.0.1:11434"}}
        with patch("urllib.request.build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(
                {"capabilities": ["completion"]}).encode())
            with self.assertRaisesRegex(ValueError, "no admite imágenes"):
                attachments.store(self.tmp.name, self.session,
                    [file("captura.png", b"\x89PNG\r\n\x1a\n")], cfg,
                    {"provider": "ollama", "model": "qwen"})
        self.assertFalse((Path(self.tmp.name) / "attachments").exists())

    def test_message_reaches_coordinator_with_attachment(self):
        from happier_hub import Hub
        from happier_setup import presets
        profiles = presets("local-qwen")
        cfg = dict(team=profiles, coordinator=profiles["local"], identity="demo",
                   path=self.tmp.name, ollama={"model": "local-qwen"}, dispatch="Reparto:")
        seen = []
        def run(config, profile, prompt):
            seen.append(prompt)
            return {"answer": "Respuesta de prueba con el contenido del archivo.", "model": "test"}
        hub = Hub(cfg, self.tmp.name, transport=lambda *args: {}, run=run)
        self.addCleanup(hub.pool.shutdown, wait=True)
        self.addCleanup(hub.mirror.shutdown, wait=True)
        hub.create("Prueba", "local", existing=self.session)
        with patch("happier_intent.decide", return_value="chat"):
            hub.action(self.session, "send", "Revisa el archivo", [file("notas.txt", b"contenido unico")])
            for _ in range(100):
                if not hub.state(self.session)["busy"]:
                    break
                time.sleep(.02)
        self.assertTrue(seen)
        self.assertIn("contenido unico", seen[0])


if __name__ == "__main__":
    unittest.main()
