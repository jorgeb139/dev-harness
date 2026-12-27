import json
import sys
import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from threading import Event
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import happier_hub as hub
import happier_team as team
from happier_hub_server import execute
from happier_setup import presets


class Transfers(unittest.TestCase):
    def setUp(self):
        self.intent = patch('happier_intent.decide', return_value='chat')
        self.intent.start()
        self.addCleanup(self.intent.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.cfg = dict(team=presets("local-qwen"), identity="demo", path=str(self.dir),
                        ollama={"model":"local-qwen"}, dispatch="Reparto:")
        self.cfg["coordinator"] = self.cfg["team"].pop("opus")
        self.key = "test_0123456789a"
        self.calls = []
        self.sent = []
        self.start()

    def start(self):
        def mirror(cfg, action, *args):
            self.sent.append((action, args))
            return {"session":{"id":self.key}}
        self.h = hub.Hub(self.cfg, self.dir, transport=mirror, run=self.agent)
        self.addCleanup(self.h.mirror.shutdown)
        self.addCleanup(self.h.pool.shutdown)
        if self.key not in self.h.chats:
            self.h.create("Prueba", "local")

    def agent(self, cfg, model, prompt):
        self.calls.append((model["provider"], prompt))
        return {"model": model["model"], "answer": "Se completó la tarea con el código alfanumérico ALCE-9996 de control."}

    def current(self):
        return self.h.state(self.key)["chat"]

    def act(self, op, value=""):
        self.h.action(self.key, op, value)
        for _ in range(200):
            if not self.h.state(self.key)["busy"]:
                return self.current()
            Event().wait(.01)
        self.fail("No finalizó el turno")

    def test_real_handoff_contract(self):
        self.act("task","Primera")
        self.act("task","Segunda")
        self.act("do","T1")
        self.act("lead","sonnet")
        self.act("send","¿Quién respondió?")
        self.act("lead","sol")
        self.act("send","¿Qué queda?")
        self.h.mirror.shutdown()
        self.start()
        self.assertEqual(self.current()["lead"], "sol")
        self.assertIn("ALCE-9996", self.calls[-1][1])
        self.assertIn("Segunda", self.calls[-1][1])
        with self.assertRaises(ValueError):
            self.act("do","T1")
        self.act("lead","local")
        self.act("do","T2")
        self.assertEqual([t["status"] for t in self.current()["tasks"]], ["done","done"])
        self.assertEqual([k for k,_ in self.calls], ["ollama","claude","codex","ollama"])
        self.assertEqual(len([m for m in self.current()["log"] if m["role"]=="user"]),4)

    def test_automatic_routes_code_request(self):
        self.intent.stop()
        with patch('happier_execution.execute', return_value={'branch': 'feat/test', 'checks': 'syntax'} ) as work:
            data = self.act('send', 'Corrige el archivo de pruebas')
        self.assertEqual(work.call_count, 1, data['log'][-1]['text'])
        self.assertFalse(data['pending'])
        self.assertTrue(any('feat/test' in entry['text'] for entry in data['log']))

    def test_automatic_keeps_questions_in_chat(self):
        self.intent.stop()
        with patch('happier_execution.execute') as work:
            data = self.act('send', '¿Cómo funciona el selector?')
        work.assert_not_called()
        self.assertFalse(data['pending'])

    def test_natural_debate_uses_real_participants_and_synthesizes(self):
        self.act('lead', 'sonnet')
        data = self.act('send', 'Necesito que la tarea la discutan Luna, Sonnet y local, no solo tú')
        self.assertFalse(data['pending'], data['log'][-1]['text'])
        rounds = [e for e in data['log'] if e.get('round')]
        self.assertEqual(len(rounds), 6)
        self.assertEqual({e['role'] for e in rounds}, {'luna', 'sonnet', 'local'})
        self.assertEqual(len(self.calls), 7)
        self.assertIn('Critica los análisis', self.calls[3][1])
        self.assertIn('ALCE-9996', self.calls[3][1])

    def test_debate_retry_preserves_completed_rounds(self):
        self.h.run = Mock(side_effect=[
            {'model': 'luna', 'answer': 'Primera opinión'}, team.Quota('límite')])
        data = self.act('send', 'Que debatan Luna y local sobre las pruebas')
        self.assertTrue(data['pending'])
        self.assertEqual(len(data['progress']['round_1']), 1)
        provider = self.h.check('local')['provider']
        self.act('resume', provider)
        self.h.run = self.agent
        data = self.act('retry')
        self.assertFalse(data['pending'], data['log'][-1]['text'])
        self.assertEqual(len(self.calls), 4)

    def test_quota_not_auth(self):
        for provider, msg in (("claude","You've hit your session limit"),("codex","usage_limit_reached")):
            raw = json.dumps({"is_error":True,"result":msg}) if provider=="claude" else msg
            with self.assertRaises(team.Quota):
                team.check_limit(CompletedProcess([],1,raw,""),provider)
            team.check_limit(CompletedProcess([],1,"","401 unauthorized"),provider)
            team.check_limit(CompletedProcess([],0,'{"result":"usage_limit_reached"}',""),provider)

    def test_local_failover(self):
        self.act("lead","sonnet")
        self.act("task","Prueba")
        failed = Mock(side_effect=[team.Quota("límite de Claude"), {"model":"local","answer":"De acuerdo"}])
        self.h.run = failed
        data = self.act("do","T1")
        self.assertEqual(data["lead"],"local")
        self.assertIn("claude",data["paused"])
        self.assertEqual(data["tasks"][0]["status"],"done")
        self.assertEqual(failed.call_count,2)
        with self.assertRaises(ValueError):
            self.act("lead","opus")
        self.act("resume","claude")
        self.act("lead","opus")

    def test_restart_after_block(self):
        self.act("auto",False)
        self.act("lead","luna")
        self.act("task","Conservar")
        self.h.run = Mock(side_effect=team.Quota("límite de Codex"))
        chat = self.act("do","T1")
        self.assertEqual(chat["tasks"][0]["status"],"interrupted")
        self.h.mirror.shutdown()
        self.start()
        self.assertTrue(self.current()["pending"])
        self.act("lead","local")
        self.act("retry")
        self.assertEqual(self.current()["tasks"][0]["status"],"done")
        self.assertEqual(len(self.calls),1)
        self.assertEqual(sum(x["role"]=="user" for x in self.current()["log"]),1)

    def test_non_quota_does_not_replay(self):
        self.act("lead","sol")
        self.h.run=Mock(side_effect=TimeoutError())
        data=self.act("send","Único turno")
        self.assertEqual(data["lead"],"sol")
        self.assertFalse(data["paused"])
        self.assertEqual(data["pending"],"Único turno")
        self.h.run.assert_called_once()
        self.act("cancel")
        self.assertFalse(self.current()["pending"])

    def test_partial_worker_result(self):
        self.act("lead","local")
        self.h.run=Mock(side_effect=[{"answer":"Primera revisión","model":"sonnet"},
                                   team.Quota("límite de Codex")])
        data=self.act("send","Reparto: sonnet=revisa api; sol=diseña pruebas")
        self.assertEqual(data["progress"]["sonnet"], "Primera revisión")
        self.act("resume","codex")
        self.h.run = self.agent
        chat=self.act("retry")
        self.assertEqual([k for k,_ in self.calls], ["codex","ollama"])
        self.assertFalse(chat.get("progress"))
        self.assertFalse(chat["pending"])
        self.assertIn("Primera revisión",self.calls[-1][1])

    def test_isolation_and_reopen(self):
        self.act("task","privada")
        self.act("done","T1")
        self.act("open","T1")
        self.assertEqual(self.current()["tasks"][0]["status"],"pending")
        other="test_234567891234"
        self.h.create("Otra","luna",other)
        self.assertEqual(self.h.state(other)["chat"]["tasks"],[])
        self.act("pause","sol")
        self.assertNotIn("codex",self.h.state(other)["chat"]["paused"])
        with self.assertRaises(ValueError):
            self.act("lead","luna")
        self.assertEqual(self.h.state(other)["chat"]["lead"],"luna")
        with self.assertRaises(ValueError):
            self.h.create("Uno","unknown")
        with self.assertRaises(ValueError):
            self.h.create("malo\nsudo","local")

    def test_history_lookup(self):
        data=self.current()
        hub.event(data,"user","Decisión: idempotencia en RUTA-951")
        for _ in range(20):
            hub.event(data,"sol","tema"*500)
        self.assertIn("RUTA-951",hub.context(data,"Recuérdame la decisión de idempotencia"))

    def test_api(self):
        self.assertEqual(execute(self.h,dict(op="state",id=self.key))["chat"]["lead"],"local")
        self.assertEqual(execute(self.h,dict(op="lead",id=self.key,value="opus"))["chat"]["lead"],"opus")
        with self.assertRaises(ValueError):
            execute(self.h,dict(op="send",id=self.key,value=[]))
        for name in ("", "a"*1700):
            with self.assertRaises(ValueError):
                self.act("send",name)



    def test_pending_after_interruption(self):
        self.act("task","Sobrevivir al reinicio")
        self.h.mirror.shutdown()
        row=self.h.chats[self.key]
        row["tasks"][0]["status"]="running"
        row["pending"]="Resuelve en modo análisis T1: Sobrevivir al reinicio"
        hub.event(row,"user",row["pending"])
        self.h.save(row)
        self.start()
        self.assertEqual(self.calls,[])
        self.assertEqual(self.current()["tasks"][0]["status"],"interrupted")
        self.act("lead","sol")
        self.act("retry")
        self.assertEqual(self.current()["tasks"][0]["status"],"done")
        self.assertEqual(len(self.calls),1)
        self.assertEqual(sum(row["role"]=="user" for row in self.current()["log"]),1)

    def test_switch_during_turn(self):
        started=Event()
        ready=Event()
        def long_run(*args):
            started.set()
            ready.wait(3)
            return self.agent(*args)
        self.h.run=long_run
        self.h.action(self.key,"send","Primera vez")
        self.assertTrue(started.wait(2))
        try:
            for op,value in (("send","Primera vez"),("lead","sol"),("task","Evitar la carrera")):
                with self.assertRaises(ValueError):
                    self.h.action(self.key,op,value)
        finally:
            ready.set()
        self.h.pool.shutdown()
        self.assertEqual(len(self.calls),1)
        self.assertEqual(self.current()["lead"],"local")

    def test_offline_sync_is_idempotent(self):
        self.h.mirror.submit(lambda:None).result()
        self.h.transport=Mock(side_effect=TimeoutError)
        self.act("task","Una sola vez")
        self.h.mirror.submit(lambda:None).result()
        self.assertEqual(self.current()["sync"],"pendiente")
        first=self.h.transport.call_args.args[-1]
        self.h.transport.side_effect=None
        self.act("sync")
        self.h.mirror.submit(lambda:None).result()
        self.assertEqual(self.h.transport.call_args.args[-1],first)
        self.assertEqual(self.current()["sync"],"al día")
        self.assertEqual(len(self.current()["tasks"]),1)

    def test_no_failover_to_paused_local(self):
        self.act("lead","opus")
        self.act("pause","local")
        self.h.run=Mock(side_effect=team.Quota("Límite de Claude"))
        c=self.act("send","No repetir sin confirmación")
        self.assertEqual(c["lead"],"opus")
        self.h.run.assert_called_once()
        self.act("lead","luna")
        self.h.run=self.agent
        c=self.act("retry")
        self.assertEqual(c["pending"],"")
        self.assertEqual(self.calls[0][0],"codex")
        self.assertEqual(len([m for m in c["log"] if m["role"]=="user"]),1)

    def test_panel_install(self):
        from install_happier_panel import install
        page=self.dir/"index.html"
        page.write_text("<html><body>Happier</body></html>")
        first=install(self.dir,b"first")
        self.assertEqual(first,install(self.dir,b"first"))
        second=install(self.dir,b"second")
        self.assertNotEqual(first,second)
        self.assertNotIn(first,page.read_text())
        self.assertEqual(page.read_text().count(second),1)
        page.write_text("Unsupported build")
        with self.assertRaises(ValueError):
            install(self.dir,b"third")

if __name__ == "__main__":
    unittest.main()
