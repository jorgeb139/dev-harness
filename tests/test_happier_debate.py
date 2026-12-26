import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import happier_debate as runner
import happier_watch as watch


class DebateTest(unittest.TestCase):
    def setUp(self):
        self.cfg = {"roles": {"claude": "design", "ollama": "qa"}, "project": "demo",
                    "rounds": 2, "prefix": "Debate:", "since": 3, "session": "parent"}
        self.messages = [
            dict(role="user", kind="text", text="Debate: antiguo", createdAt=1, id="old"),
            dict(role="user", kind="text", text="Hola", createdAt=4, id="ignored"),
            dict(role="user", kind="text", text="Debate: tema", createdAt=5, id="new"),
            dict(role="agent", kind="acp", text="propuesta", createdAt=6, id="reply")]

    @patch("happier_debate.urllib.request.build_opener")
    def test_local_rejects_empty_approval(self, opener):
        from io import BytesIO
        self.cfg.update(timeout=90, ollama={"url": "http://127.0.0.1:11434", "model": "local"})
        def response(text):
            return BytesIO(json.dumps(dict(response=text, done=True, model="local", created_at="now")).encode())
        request = opener.return_value.open
        request.side_effect = [response("Ok"), response("Ok")]
        with self.assertRaises(RuntimeError):
            runner.local(self.cfg, "tema")
        request.side_effect = [response("Probar dos procesos en paralelo y verificar un solo asiento")]
        self.assertEqual(runner.local(self.cfg, "tema")["model"], "local")
        self.cfg["ollama"]["url"] = "https://example.org"
        with self.assertRaises(ValueError):
            runner.local(self.cfg, "tema")

    @patch("happier_debate.subprocess.run")
    def test_cli_routes(self, cli):
        self.cfg.update(runtime="pilot", relay="http://127.0.0.1:1234", public="http://happier.localhost")
        cli.return_value.stdout = '{"ok":true,"data":{"messages":[]}}'
        watch.session(self.cfg, "history", "--limit", "30")
        self.assertEqual(cli.call_args.args[0][-5:], ["history", "parent", "--limit", "30", "--json"])
        cli.return_value.stdout = '{"ok":false,"error":{"code":"not_authenticated"}}'
        with self.assertRaises(RuntimeError):
            runner.call(self.cfg, "get", "parent", "job")

    @patch("happier_debate.time.sleep")
    @patch("happier_debate.call")
    def test_poll_and_timeout(self, cli, sleep):
        cli.side_effect = [{"runId": "a"}, {"run": {"status": "running"}},
                           {"run": {"status": "succeeded"}, "latestToolResult": {
                               "runId": "a", "summary": "Ejecutar la prueba concurrente y comprobar que existe un solo asiento."}}]
        self.assertEqual(runner.ask(self.cfg, "claude", "tema")["run"], "a")
        cli.side_effect = [{"runId": "b"}, {}]
        with self.assertRaises(TimeoutError):
            runner.ask(dict(self.cfg, timeout=0), "claude", "tema")
        self.assertEqual(cli.call_args.args[1:], ("stop", "parent", "b"))

    def test_once(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(watch, "process", return_value=True):
            project = Path(tmp)
            with patch.object(Path, "cwd", return_value=project), patch.object(Path, "read_text") as read:
                read.side_effect = [json.dumps(dict(self.cfg, path=tmp, identity="test")), '{"identity_id":"test"}']
                with patch.object(sys, "argv", ["watch", "--config", str(project / "config.json"), "--once"]):
                    watch.main()

    @patch("happier_debate.debate", return_value={"rounds": []})
    @patch("happier_debate.sys.stdout")
    def test_manual_report_checks_project(self, stdout, debate):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / ".harness").mkdir()
            identity = project / ".harness/project-identity.json"
            identity.write_text('{"identity_id":"demo"}', encoding="utf8")
            config = project / "config.json"
            config.write_text(json.dumps(dict(self.cfg, path=tmp, identity="demo")), encoding="utf8")
            with patch.object(sys, "argv", ["debate", "--config", str(config), "--topic", "problema", "--proposal", "idea"]):
                with self.assertRaises(ValueError):
                    runner.main()
                debate.assert_not_called()
                with patch.object(Path, "cwd", return_value=project):
                    runner.main()
                self.assertEqual(len(list((project / "debates").glob("*.json"))), 1)

    def test_cross_review(self):
        calls = []

        def agent(cfg, backend, prompt):
            calls.append((backend, prompt))
            return {"run": str(len(calls)), "answer": "idea-" + backend}

        report = runner.debate(self.cfg, "tema", "inicial", agent)
        self.assertEqual(len(report["rounds"]), 2)
        self.assertEqual(len(calls), 4)
        for name, prompt in calls[:2]:
            self.assertNotIn("inicial", prompt)
        for name, prompt in calls[2:]:
            self.assertIn("inicial", prompt)
            self.assertIn("idea-" + ("ollama" if name == "claude" else "claude"), prompt)

    def test_no_unrequested_execution(self):
        self.assertEqual(list(watch.pending(self.messages[:-1], "Debate:", 3)), [])
        self.assertEqual(list(watch.pending(self.messages, "Debate:", 3)), [("new", "tema", "propuesta")])
        for key, value in (("roles", {"untrusted": "qa"}), ("rounds", 3)):
            with self.assertRaises(ValueError):
                runner.debate(dict(self.cfg, **{key: value}), "tema", "propuesta")

    def test_once_and_failure(self):
        for fail in (True, False):
            with tempfile.TemporaryDirectory() as tmp, patch.object(watch, "invoke") as cli, patch.object(watch, "debate") as debate:
                cli.return_value = {"messages": self.messages}
                if fail:
                    debate.side_effect = TimeoutError()
                else:
                    debate.return_value = {"rounds": []}
                directory = Path(tmp)
                self.assertTrue(watch.process(self.cfg, directory))
                self.assertFalse(watch.process(self.cfg, directory))
                debate.assert_called_once()
                self.assertEqual(cli.call_args_list[0].args[2], "parent")
                record = json.loads(next(directory.glob("*.json")).read_text(encoding="utf8"))
                self.assertEqual(record["state"], "incomplete" if fail else "completed")

    @patch("happier_debate.time.sleep")
    @patch("happier_debate.call")
    def test_only_accept_matching_run(self, cli, sleep):
        cli.side_effect = [{"runId": "a"}, {"run": {"status": "succeeded"},
                           "latestToolResult": {"runId": "b", "summary": "wrong"}}]
        with self.assertRaises(RuntimeError):
            runner.ask(self.cfg, "claude", "tema")


if __name__ == "__main__":
    unittest.main()
