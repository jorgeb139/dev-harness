from pathlib import Path
import sys
import threading
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import happier_hub_server as server
from happier_projects import native_identity, validate_project


class NativeSessionTests(unittest.TestCase):
    def setUp(self):
        self.sid = 'abcdefghijklmnop'
        self.hub = Mock()
        self.hub.cfg = {'path': str(Path('project').resolve()), 'project': 'Proyecto'}
        self.hub.chats = {}
        self.hub.roles = {'local': {}}
        self.hub.state.return_value = {'chat': {'id': self.sid}}
        self.registry = Mock()
        self.registry.lock = threading.Lock()
        self.registry.runtime = Path('runtime').resolve()
        self.registry.catalog.return_value = {'project': self.hub}

    @patch.object(server, 'validate_project')
    @patch.object(server, 'invoke')
    def test_attach_checks_project_and_preserves_history(self, invoke, validate):
        invoke.side_effect = [
            {'session': {'id': self.sid, 'path': self.hub.cfg['path']}},
            {'messages': [{'role': 'user', 'kind': 'text', 'text': 'Hola'}]}]
        result = server.native_session(self.registry, self.sid, True, 'local')
        self.assertTrue(result['managed'])
        validate.assert_called_once_with(self.hub.cfg, self.registry.runtime)
        self.assertEqual(self.hub.create.call_args.kwargs['history'][0]['text'], 'Hola')

    @patch.object(server, 'invoke')
    def test_unregistered_project_cannot_attach(self, invoke):
        invoke.return_value = {'session': {'id': self.sid, 'path': str(Path('other').resolve())}}
        self.assertFalse(server.native_session(self.registry, self.sid, True)['available'])
        self.hub.create.assert_not_called()

    @patch.object(server, 'invoke')
    def test_existing_session_is_not_created_twice(self, invoke):
        self.hub.chats[self.sid] = {}
        self.assertTrue(server.native_session(self.registry, self.sid, True)['managed'])
        invoke.assert_not_called()
        self.hub.create.assert_not_called()

    def test_invalid_id(self):
        with self.assertRaises(ValueError):
            server.native_session(self.registry, '../invalid')

    def test_native_identity_does_not_require_project_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            project = root / 'project'
            project.mkdir()
            runtime = root / 'runtime'
            cfg = dict(identity=native_identity(project), path=str(project), runtime=str(runtime),
                       project='Proyecto', native_session_only=True, public='http://happier.localhost',
                       relay='http://127.0.0.1:18773')
            self.assertEqual(validate_project(cfg, runtime), cfg['identity'])
            self.assertFalse((project / '.harness').exists())
            cfg['identity'] = 'wrong'
            with self.assertRaises(ValueError):
                validate_project(cfg, runtime)
