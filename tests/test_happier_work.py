import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import happier_setup as setup
import happier_watch as watch
import happier_work as work


class BranchTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.root = base / "repo"
        self.root.mkdir()
        self.out = base / "reports"
        work.git(self.root, "init", "-b", "task")
        work.git(self.root, "config", "user.name", "QA")
        work.git(self.root, "config", "user.email", "qa@example.test")
        work.git(self.root, "config", "commit.gpgsign", "false")
        src = self.root / "worker/cruces"
        src.mkdir(parents=True)
        (src / "settlement.py").write_text("def three_way_scenarios():\n    return (1, 2, 3)\n")
        work.git(self.root, "add", ".")
        work.git(self.root, "commit", "-m", "base")
        self.base = work.git(self.root, "rev-parse", "HEAD")
        (src / "settlement.py").write_text("local changes")
        self.cfg = dict(path=str(self.root), runtime=str(base), prefix="Debate:", dispatch="Reparto:",
                        team=setup.presets("local"), project="demo", since=1)
        self.cfg["coordinator"] = self.cfg["team"].pop("opus")
        self.cfg["work"] = dict(prefix="Trabajo:", check="settlement", rules="test",
                                context=["worker/cruces/settlement.py"],
                                files={"sonnet":"worker/tests/test_a.py", "sol":"worker/tests/test_b.py"})
        self.topic = "sonnet=primer caso;sol=segundo caso"
        self.barrier = threading.Barrier(2, timeout=10)
        self.decision = "APROBAR"

    def agent(self, cfg, profile, prompt):
        self.assertNotIn("local changes", prompt)
        if profile == cfg["coordinator"]:
            self.assertIn("test_a.py", prompt)
            self.assertIn("test_b.py", prompt)
            return {"answer": self.decision + "\nRevisión de pruebas"}
        self.barrier.wait()
        n = 1 if profile["model"] == "sonnet" else 2
        return {"run": str(n), "answer": ("from cruces.settlement import three_way_scenarios\n\n\n"
                                          f"def test_case_{n}():\n    assert three_way_scenarios()[{n-1}] == {n}")}

    def test_parallel_integration(self):
        with patch.object(work.team, "consult", side_effect=self.agent):
            record = work.work(self.cfg, self.topic, self.out)
        self.assertEqual(record["state"], "verified")
        self.assertIn("2 passed", record["test"])
        self.assertEqual(record["workers"]["sonnet"]["effort"], "medium")
        self.assertEqual(work.git(self.root, "rev-parse", "HEAD"), self.base)
        self.assertEqual(work.git(self.root, "rev-parse", record["branch"]), record["head"])
        self.assertEqual(work.git(self.root, "status", "--porcelain"), "M worker/cruces/settlement.py")
        for row in record["workers"].values():
            self.assertEqual(work.git(self.root, "rev-parse", row["commit"] + "^"), self.base)

    def test_rejected(self):
        self.decision = "RECHAZAR"
        with patch.object(work.team, "consult", side_effect=self.agent), self.assertRaises(ValueError):
            work.work(self.cfg, self.topic, self.out)
        self.assertEqual(work.git(self.root, "branch", "--list", "feat/*"), "")
        data = json.loads((self.out / "integration.json").read_text(encoding="utf8"))
        self.assertEqual(data["state"], "blocked")

    def test_invalid_paths(self):
        for path in ("../x.py", ".git/config", "/abs.py", "C:/x.py", "a//x.py", "aux.py", "a./b.py"):
            with self.assertRaises(ValueError):
                work.safe_path(self.root, path)
        cfg = self.cfg
        with self.assertRaises(ValueError):
            work.plan(cfg, "local=foo")
        cfg["work"]["files"]["sol"] = "worker/tests/test_a.py"
        with self.assertRaises(ValueError):
            work.plan(cfg, self.topic)
        cfg["work"]["prefix"] = "Debate:"
        with self.assertRaises(ValueError):
            work.plan(cfg, self.topic)

    def test_restricted_tests(self):
        for body in ["import os", "open('a')", "exec('bad')", "x.__class__", "from sys import exit", "pass"]:
            with self.assertRaises(ValueError):
                work.check_unit("def test_bad():\n    " + body + "\n    assert True")
        with self.assertRaises(ValueError):
            work.check_unit("def test_empty():\n    x = 1")
        with self.assertRaises(RuntimeError):
            path = self.root / "worker/tests/test_wrong.py"
            path.parent.mkdir()
            path.write_text("def test_bad():\n    assert False\n")
            work.verify(self.root, "settlement", ["worker/tests/test_wrong.py"])

    def test_syntax_does_not_publish(self):
        self.cfg["work"]["check"] = "syntax"
        with patch.object(work.team, "consult", side_effect=self.agent):
            record = work.work(self.cfg, self.topic, self.out)
        self.assertEqual(record["state"], "review_only")
        self.assertNotIn("branch", record)
        self.assertEqual(work.git(self.root, "branch", "--list", "feat/*"), "")

    def test_prefix(self):
        messages = [{"role":"user","kind":"text","createdAt":2,"id":"1","text":"Trabajo: sol=prueba"},
                    {"role":"agent","kind":"acp","text":"inicio"}]
        self.assertEqual(list(watch.requests(self.cfg, messages)), [("1","sol=prueba","inicio","work")])
        del self.cfg["work"]
        self.assertEqual(list(watch.requests(self.cfg, messages)), [])

    def test_menu(self):
        with patch("builtins.input", side_effect=["1","2","worker/tests/test_a.py","","","","","",""]):
            setup.work_menu(self.cfg)
        self.assertEqual(set(self.cfg["work"]["files"]), {"sonnet"})
        with patch("builtins.input", return_value="2"):
            setup.work_menu(self.cfg)
        self.assertNotIn("work", self.cfg)



    def test_disabled_policy_and_context(self):
        self.cfg["work"]["context"] = ["secrets.txt"]
        with self.assertRaises(ValueError):
            work.validate_policy(self.cfg)
        self.cfg["work"]["context"] = []
        self.cfg["work"]["check"] = "exec"
        with self.assertRaises(ValueError):
            work.validate_policy(self.cfg)
        self.cfg["work"]["check"] = "settlement"
        self.cfg["work"]["files"]["sol"] = "worker/app.py"
        with self.assertRaises(ValueError):
            work.validate_policy(self.cfg)
        self.cfg["work"]["files"]["unknown"] = "worker/tests/test_other.py"
        with self.assertRaises(ValueError):
            work.validate_policy(self.cfg)

    def test_untrusted_payload(self):
        for value in ("", "x" * 12001, "a" + chr(0), ("~~~py\nhi\n~~~\n" * 2).replace("~", chr(96))):
            with self.assertRaises(ValueError):
                work.source(value)
        for value in ("assert True", "def test_no():\n    assert _reserved", "def nope():\n    assert True"):
            with self.assertRaises(ValueError):
                work.check_unit(value)
        with self.assertRaises(ValueError):
            work.verify(self.root, "remote", [])
        with self.assertRaises(ValueError):
            work.verify(self.root, "settlement", ["test.py"])
        with self.assertRaises(RuntimeError):
            work.git(self.root, "rev-parse", "--verify", "missing-ref")

    @patch("happier_watch.session")
    @patch("happier_work.work")
    def test_work_chat(self, engine, cli):
        messages = [dict(role="user",kind="text",createdAt=2,id="v",text="Trabajo: sol=prueba"),
                    dict(role="agent",kind="acp",text="inicio")]
        cli.return_value = {"messages": messages}
        for fail in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                engine.side_effect = ValueError("blocked") if fail else None
                engine.return_value = {"state":"verified","test":"1 passed"}
                self.assertTrue(watch.process(self.cfg, Path(tmp)))
                self.assertFalse(watch.process(self.cfg, Path(tmp)))
                data = json.loads(next(Path(tmp).glob("*.json")).read_text(encoding="utf8"))
                self.assertEqual(data["state"], "incomplete" if fail else "verified")
                self.assertEqual(engine.call_args.args[1], "sol=prueba")

    @patch("happier_setup.register")
    @patch("happier_setup.configure", return_value=True)
    def test_menu_saves_at_startup(self, configure, register):
        cfg = self.cfg
        cfg["identity"] = "demo123"
        cfg["public"] = "http://happier.localhost"
        cfg["session"] = "abcd"
        profile = self.out / "team.json"
        self.out.mkdir()
        setup.save(profile, cfg)
        identity = self.root / ".harness/project-identity.json"
        identity.parent.mkdir()
        identity.write_text('{"identity_id":"demo123"}')
        with patch.object(Path, "cwd", return_value=self.root), patch.object(
                sys, "argv", ["setup", "--config", str(profile), "--startup"]):
            setup.main()
            register.assert_called_once()
            self.assertEqual(register.call_args.args[1], self.root)
            identity.write_text('{"identity_id":"other"}')
            with self.assertRaises(ValueError):
                setup.main()
        with patch.object(sys, "argv", ["setup", "--work", "--yes"]), self.assertRaises(SystemExit):
            setup.main()


if __name__ == "__main__":
    unittest.main()
