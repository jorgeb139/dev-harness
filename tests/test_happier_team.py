import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import happier_debate as debate
import happier_setup as setup
import happier_team as team
import happier_watch as watch


class TeamTest(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(project="demo", path="demo", ollama={"model": "qwen"},
                        rounds=2, prefix="Debate:", dispatch="Reparto:", since=1,
                        session="root", team=setup.presets("qwen"))
        self.cfg["coordinator"] = self.cfg["team"].pop("opus")

    def test_split(self):
        roles = self.cfg["team"]
        self.assertEqual(team.assignments("Sol = Q=A; luna=riesgos", roles), {"sol": "Q=A", "luna": "riesgos"})
        for invalid in ("x=algo", "sol=", "luna sin separador", "sol=A;SOL=B", "sol=a;"):
            with self.assertRaises(ValueError):
                team.assignments(invalid, roles)

    @patch("happier_team.consult")
    def test_independent_workers(self, worker):
        worker.side_effect = lambda cfg, item, text: {"answer": text, "run": item["model"]}
        result = debate.debate(self.cfg, "luna=riesgo A; sol=prueba B", "idea", dispatch=True)
        self.assertEqual(len(result["rounds"]), 1)
        self.assertEqual(worker.call_count, 2)
        self.assertNotIn("prueba B", result["rounds"][0]["luna"]["answer"])
        self.assertEqual(result["participants"]["sol"]["effort"], "medium")
        self.assertEqual(result["participants"]["luna"]["effort"], "high")
        self.assertEqual(result["coordinator"]["model"], "opus")

    @patch("happier_team.consult")
    def test_peer_review_multiple(self, worker):
        worker.side_effect = lambda cfg, item, text: {"answer": "idea-" + item["model"], "run": "x"}
        debate.debate(self.cfg, "tema", "propuesta")
        self.assertEqual(worker.call_count, 8)
        for call in worker.call_args_list[4:]:
            self.assertIn("propuesta", call.args[2])
            self.assertEqual(call.args[2].count("idea-"), 3)

    def test_reject_ambiguous_profiles(self):
        for bad in ({"model": "--help"}, {"provider": "shell"}, {"effort": "bad"}, {"role": " "}):
            with self.assertRaises(ValueError):
                team.validate({"sol": dict(self.cfg["team"]["sol"], **bad)})
        with self.assertRaises(ValueError):
            team.validate({})

    @patch("happier_setup.create")
    @patch("happier_setup.executable", return_value="exe")
    def test_wizard(self, binary, create):
        del self.cfg["session"]
        create.return_value = "new"
        with patch("builtins.input", side_effect=["1", "", "", "", "sonnet,luna,sol,local", "", "", "", "", "1"]):
            self.assertTrue(setup.configure(self.cfg))
        self.assertEqual(self.cfg["session"], "new")
        self.assertEqual(self.cfg["coordinator"]["model"], "opus")
        self.assertEqual(len(self.cfg["team"]), 4)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "profile.json"
            setup.save(path, self.cfg)
            self.assertEqual(json.loads(path.read_text(encoding="utf8")), self.cfg)

    @patch("happier_setup.invoke", return_value={"session": {"id": "abc"}})
    def test_pin_coordinator(self, invoke):
        self.assertEqual(setup.create(self.cfg, self.cfg["coordinator"]), "abc")
        self.assertIn("opus", invoke.call_args.args)
        self.assertIn("read_only", invoke.call_args.args)

    def test_selector(self):
        with patch("builtins.input", side_effect=["luna,luna"]):
            with self.assertRaises(ValueError):
                setup.choose(self.cfg)
        with patch("builtins.input", side_effect=["sol", "2", "1", "tema", "Tema:"]):
            with self.assertRaises(ValueError):
                setup.choose(self.cfg)

    @patch("happier_watch.session")
    @patch("happier_team.consult")
    def test_prefix_uses_parent_once(self, agent, cli):
        agent.return_value = {"answer": "aporte", "run": "local-1"}
        cli.return_value = {"messages": [
            dict(role="user", kind="text", text="REPARTO: local=propón prueba", id="id", createdAt=5),
            dict(role="agent", kind="acp", text="idea")]}
        with tempfile.TemporaryDirectory() as tmp:
            self.assertTrue(watch.process(self.cfg, Path(tmp)))
            self.assertFalse(watch.process(self.cfg, Path(tmp)))
            agent.assert_called_once()
            self.assertEqual(cli.call_args_list[1].args[1], "send")
            self.assertIn("aporte", cli.call_args_list[1].args[2])
            self.assertNotIn("Codex,", cli.call_args_list[1].args[2])



    @patch("happier_setup.create", return_value="configured")
    @patch("happier_setup.executable", return_value="native")
    def test_quick_entry(self, binary, create):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            project = root / "Demo"
            runtime = root / "runtime"
            identity = project / ".harness/project-identity.json"
            identity.parent.mkdir(parents=True)
            identity.write_text('{"identity_id":"abc"}')
            cli = runtime / "happier-client/node_modules/@happier-dev/cli/bin/happier.mjs"
            cli.parent.mkdir(parents=True)
            cli.touch()
            with patch.object(Path, "cwd", return_value=project), patch.object(
                    sys, "argv", ["setup", "--runtime", str(runtime), "--director", "opus",
                                  "--participants", "local,luna", "--yes"]):
                setup.main()
                target = runtime / "happier-eval/abc.json"
                data = json.loads(target.read_text(encoding="utf8"))
                self.assertEqual(set(data["team"]), {"local", "luna"})
                self.assertEqual(data["session"], "configured")
                self.assertEqual(data["coordinator"]["model"], "opus")
                with self.assertRaises(ValueError):
                    setup.main()
                create.assert_called_once()

    def test_duplicate_quick_names(self):
        with self.assertRaises(ValueError):
            setup.quick(self.cfg, "opus", "luna,luna", 2)
        with self.assertRaises(ValueError):
            setup.quick(self.cfg, "otro", "luna", 2)

    @patch("happier_team.subprocess.run")
    def test_native_profiles(self, cli):
        import types
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tmp").mkdir()
            self.cfg.update(runtime=tmp, timeout=45, executables={"claude": "claude", "codex": "codex"})
            def run(argv, **kwargs):
                self.assertNotIn(kwargs["input"], argv)
                if argv[0] == "claude":
                    self.assertEqual(argv[argv.index("--tools")+1], "")
                    return types.SimpleNamespace(returncode=0, stdout=json.dumps({
                        "result":"El riesgo es duplicar el cobro si hay dos reintentos.", "modelUsage":{"sonnet":{}}}))
                self.assertIn("read-only", argv)
                Path(kwargs["cwd"],"answer.txt").write_text("Probar la carrera y registrar solo una nueva fila.")
                return types.SimpleNamespace(returncode=0, stderr="model: " + argv[argv.index("--model")+1])
            cli.side_effect = run
            for alias in ("luna", "sol", "sonnet"):
                item = self.cfg["team"][alias]
                result = team.consult(self.cfg, item, "solo una propuesta")
                self.assertEqual(result["reported_models"], [item["model"]])
                self.assertTrue(any(item["effort"] in part for part in cli.call_args.args[0]))



    @patch("happier_team.shutil.which")
    def test_no_shell_shims(self, which):
        with tempfile.TemporaryDirectory() as tmp:
            native = Path(tmp) / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"
            native.parent.mkdir(parents=True)
            native.touch()
            which.return_value = str(Path(tmp) / "claude.cmd")
            self.assertEqual(team.executable("claude"), str(native))
            with self.assertRaises(ValueError):
                team.executable("codex")
            which.return_value = "binary"
            self.assertEqual(team.executable("codex"), "binary")
            which.return_value = None
            with self.assertRaises(FileNotFoundError):
                team.executable("missing")

    def test_bad_input(self):
        for answer in ("", "0", "3", "X"):
            with patch("builtins.input", return_value=answer), self.assertRaises(ValueError):
                setup.select("probar", ["a", "b"], "a") if answer else setup.field("dato")
        with self.assertRaises(ValueError):
            team.validate({"-mal": self.cfg["team"]["sol"]})
        with patch("builtins.input", side_effect=["otra", "4", "1", "modelo", "3", "QA", "1", "", ""]):
            setup.choose(self.cfg)
        self.assertEqual(self.cfg["team"]["otra"]["model"], "modelo")
        self.assertEqual(self.cfg["team"]["otra"]["role"], "QA")

    @patch("happier_team.subprocess.run")
    def test_worker_failures(self, cli):
        import types
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tmp").mkdir()
            self.cfg.update(runtime=tmp, timeout=60, executables={"claude":"claude"})
            for result in (types.SimpleNamespace(returncode=1),
                           types.SimpleNamespace(returncode=0, stdout='{"is_error":true}'),
                           types.SimpleNamespace(returncode=0, stdout='{"result":"Ok"}')):
                cli.return_value = result
                with self.assertRaises(RuntimeError):
                    team.consult(self.cfg, self.cfg["team"]["sonnet"], "test")
            with patch.object(debate, "local", return_value={"answer":"local"}) as ask:
                team.consult(self.cfg, self.cfg["team"]["local"], "test")
                self.assertEqual(ask.call_args.args[0]["ollama"]["model"], "qwen")

    @patch("happier_watch.session")
    @patch("happier_watch.debate", return_value={"rounds":[]})
    def test_unconfirmed_delivery(self, run, cli):
        cli.side_effect = [{"messages":[dict(role="user",kind="text",text="Debate: tema",createdAt=10,id="m"),
                                         dict(role="agent",kind="acp",text="idea")]}, RuntimeError()]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):
                watch.process(self.cfg, Path(tmp))
            record = json.loads(next(Path(tmp).glob("*.json")).read_text(encoding="utf8"))
            self.assertEqual(record["delivery"],"unconfirmed")


if __name__ == "__main__":
    unittest.main()
