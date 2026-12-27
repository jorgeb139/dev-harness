from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from happier_intent import decide


class IntentTests(unittest.TestCase):
    def test_direct_requests(self):
        def unexpected(_):
            self.fail('No debería consultar al modelo para una petición explícita')
        for message in ['Dale, corrige el error de liquidación', 'Implementa el selector',
                        'Agrega pruebas unitarias', 'Refactoriza el módulo de pagos']:
            with self.subTest(message=message):
                self.assertEqual(decide(message, [], unexpected), 'work')

    def test_questions_and_boundaries(self):
        for message in ['¿Cómo implementas el selector?', '¿Qué cambios propones?',
                        'No modifiques archivos, explica el error',
                        'Solo analiza el código', 'Hola', 'Cambia de coordinador a Ollama']:
            with self.subTest(message=message):
                self.assertEqual(decide(message, [], lambda _: '{"mode":"work"}'), 'chat')

    def test_followup_uses_context(self):
        history = [{'role': 'local', 'text': 'Propongo corregir el archivo de liquidación.'}]
        def classify(prompt):
            self.assertIn('liquidación', prompt)
            return '{"mode":"work","reason":"El usuario aprobó la implementación propuesta anteriormente."}'
        self.assertEqual(decide('Dale, hazlo', history, classify), 'work')

    def test_bad_classifier_is_read_only(self):
        for reply in ['texto', '{"mode":"deploy"}', '{}']:
            self.assertEqual(decide('Sigamos', [], lambda _: reply), 'chat')

    def test_classifier_failure_is_read_only(self):
        def fail(_):
            raise RuntimeError('sin cuota')
        self.assertEqual(decide('Sigamos', [], fail), 'chat')
