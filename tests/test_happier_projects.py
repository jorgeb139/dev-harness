import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import happier_projects as projects
import happier_setup as setup
import happier_hub_server as server
import happier_team as team
from happier_hub import Hub, context
from subprocess import CompletedProcess


class MultiProjectTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.runtime = self.tmp / "runtime"
        self.home = self.runtime / "happier-eval"
        self.home.mkdir(parents=True)
        cli = self.runtime / "happier-client/node_modules/@happier-dev/cli/bin/happier.mjs"
        cli.parent.mkdir(parents=True)
        cli.touch()
        self.sent = []
        self.registry = projects.Projects(self.runtime, self.factory)

    def factory(self, cfg, directory):
        def transport(profile, action, *args):
            self.sent.append((profile["project"], action, args))
            return {"session":{"id":profile["identity"] + "_test_session"}}
        service = Hub(cfg, directory, transport=transport)
        self.addCleanup(service.mirror.shutdown)
        self.addCleanup(service.pool.shutdown)
        return service

    def project(self, key):
        project = self.tmp / ("Demo "+key)
        marker = project / ".harness/project-identity.json"
        marker.parent.mkdir(parents=True)
        marker.write_text(json.dumps(dict(identity_id=key)), encoding="utf8")
        with patch.object(Path, "cwd",return_value=project), patch.object(sys,"argv",
                ["setup","--panel-only","--runtime",str(self.runtime)]), patch.object(
                setup,"executable",return_value="cli"), patch.object(setup,"create") as create:
            setup.main()
            create.assert_not_called()
        return project

    def api(self, project="", op="state", key="", value="", lead="local"):
        return projects.dispatch(self.registry,dict(op=op,id=key,value=value,lead=lead,project=project),
                                 server.execute)

    def test_detect_new_checkout_live(self):
        self.project("demo1")
        first=self.api()
        self.assertEqual([v["name"] for v in first["projects"]],["Demo demo1"])
        self.assertEqual(first["profiles"]["opus56"]["model"],"claude-opus-5-6")
        self.assertEqual(first["profiles"]["sonnet56"]["model"],"claude-sonnet-5-6")
        self.assertEqual(first["profiles"]["sonnet56"]["effort"],"medium")
        project=self.project("demo2")
        listing=self.api()
        self.assertEqual(len(listing["projects"]),2)
        self.assertFalse(listing["chats"])
        session=self.api("demo2","create",value="Plan de prueba",lead="sonnet56")["chat"]
        self.assertEqual(session["lead"],"sonnet56")
        self.assertIn(str(project),next(args for name,action,args in self.sent if action=="create"))
        self.api("demo2","task",session["id"],"Clasificar eventos")
        self.assertEqual(self.api("demo2","lead",session["id"],"local")["chat"]["lead"],"local")
        self.assertEqual(self.api(key=session["id"])["project"],"demo2")
        self.assertEqual(self.api("demo1")["chats"],[])
        with self.assertRaises(ValueError):
            self.api("demo1","task",session["id"],"Otra tarea")
        with self.assertRaises(ValueError):
            self.api("","send",session["id"],"Mensaje")
        with self.assertRaises(ValueError):
            self.api("demo1","state",session["id"])
        self.assertEqual(len(self.api("demo2",key=session["id"])["chat"]["tasks"]),1)

    def test_detect_changed_checkout(self):
        self.project("demo1")
        directory=self.project("demo2")
        chat=self.api("demo2","create",value="Interrumpida")["chat"]
        (directory/".harness/project-identity.json").write_text('{"identity_id":"different"}')
        with self.assertRaises(ValueError):
            self.api("demo2","send",chat["id"],"privado")
        with self.assertRaises(ValueError):
            self.api("demo2","create",value="otra")
        self.assertEqual(self.api("demo1")["project"],"demo1")

    def test_no_unregistered_repositories(self):
        self.project("demo1")
        cfg=self.home / "demo1.json"
        content=cfg.read_bytes()
        cfg.unlink()
        with self.assertRaises(ValueError):
            self.api()
        cfg.write_bytes(content)
        projects.register_profile(cfg)
        self.assertEqual(self.api()["project"],"demo1")
        with self.assertRaises(ValueError):
            self.api("../secret")
        settings=json.loads(content.decode("utf-8-sig"))
        settings.update(relay="https://example.org")
        cfg.write_text(json.dumps(settings),encoding="utf8")
        with self.assertRaises(ValueError):
            projects.register_profile(cfg)

    def test_project_name_in_context(self):
        self.assertIn("Demo local", context({"tasks":[],"log":[]}, "estado", "Demo local"))
        self.assertNotIn("Cruces", context({"tasks":[],"log":[]}, "estado", "Demo local"))

    def test_login_not_quota(self):
        with self.assertRaises(team.LoginExpired):
            team.check_limit(CompletedProcess([],1,'{"is_error":true,"result":"Run claude auth login"}',''),"claude")


if __name__ == "__main__":
    unittest.main()
