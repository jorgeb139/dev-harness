import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import happier_execution as execution


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        def git(*args):
            subprocess.run(['git', '-C', str(self.repo), *args], check=True, capture_output=True)
        git('init')
        git('config', 'user.name', 'Test')
        git('config', 'user.email', 'test@example.invalid')
        (self.repo / 'first.py').write_text('value = 1\n')
        (self.repo / 'second.py').write_text('value = 2\n')
        git('add', '.')
        git('commit', '-m', 'base')
        self.cfg = {'path': str(self.repo), 'runtime': str(self.root / 'runtime'),
                    'team': {'a': {'role': 'Implementación'}, 'b': {'role': 'Pruebas'}}}

    def test_isolated_reviewed_work(self):
        def model(cfg, profile, prompt):
            if prompt.startswith('Planifica'):
                return {'answer': json.dumps({'jobs': [
                    {'agent': 'a', 'task': 'actualiza primero', 'files': ['first.py']},
                    {'agent': 'b', 'task': 'actualiza segundo', 'files': ['second.py']}]})}
            if prompt.startswith('Implementa'):
                return {'answer': chr(96)*3 + 'python\nvalue = 3\n' + chr(96)*3}
            return {'answer': 'APROBAR\nSintaxis revisada.'}
        result = execution.execute(self.cfg, {}, 'Actualiza ambos archivos', self.root / 'report', model)
        self.assertEqual(result['state'], 'reviewed')
        self.assertEqual((self.repo / 'first.py').read_text(), 'value = 1\n')
        self.assertEqual((self.repo / 'second.py').read_text(), 'value = 2\n')
        self.assertEqual(execution.git(self.repo, 'show', result['branch'] + ':first.py'), 'value = 3')
        self.assertEqual(execution.git(self.repo, 'show', result['branch'] + ':second.py'), 'value = 3')
        self.assertTrue((self.root / 'report' / 'execution.json').is_file())

    def test_rejects_unsafe_and_overlapping_paths(self):
        for files in [['../outside.py'], ['.env'], ['private.py'], ['first.py', 'FIRST.py']]:
            with self.subTest(files=files), self.assertRaises(ValueError):
                execution.parse_plan(json.dumps({'jobs': [{'agent': 'a', 'task': 'x', 'files': files}]}),
                                     self.cfg, self.repo)

    def test_rejected_review_keeps_original_checkout(self):
        def model(cfg, profile, prompt):
            if prompt.startswith('Planifica'):
                return {'answer': '{"jobs":[{"agent":"a","task":"x","files":["first.py"]}]}'}
            if prompt.startswith('Implementa'):
                return {'answer': 'value = 4'}
            return {'answer': 'RECHAZAR\nFalta cobertura'}
        with self.assertRaises(ValueError):
            execution.execute(self.cfg, {}, 'Cambio', self.root / 'report', model)
        record = json.loads((self.root / 'report' / 'execution.json').read_text())
        self.assertEqual(record['state'], 'blocked')
        self.assertNotIn('branch', record)
        self.assertEqual((self.repo / 'first.py').read_text(), 'value = 1\n')


if __name__ == '__main__':
    unittest.main()
