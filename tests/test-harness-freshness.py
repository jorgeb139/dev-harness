"""Release checks should be bounded, advisory and deterministic in tests."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness_freshness import MAX_AGE, VERSION, check_release
from harness_store import atomic_write_json


class FreshnessTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cache = Path(temp.name) / "published-version.json"
        cache = patch("harness_freshness._cache_path", return_value=self.cache)
        cache.start()
        self.addCleanup(cache.stop)

    def test_remote_then_cache_then_manual_refresh(self):
        with patch("harness_freshness._published_version", side_effect=["0.10.0", VERSION]) as fetch:
            self.assertIn("actualizacion disponible", check_release())
            self.assertIn("cache <24h", check_release())
            self.assertIn("actualizado", check_release(refresh=True))
            self.assertEqual(fetch.call_count, 2)

    def test_older_published_version_does_not_request_downgrade(self):
        with patch("harness_freshness._published_version", return_value="0.4.0"):
            self.assertIn("version de desarrollo", check_release())

    def test_expired_cache_is_replaced(self):
        atomic_write_json(self.cache, {"checked_at": 100.0, "latest": "0.4.0"})
        with patch("harness_freshness.time.time", return_value=101.0 + MAX_AGE):
            with patch("harness_freshness._published_version", return_value="0.10.0") as fetch:
                self.assertIn("actualizacion disponible", check_release())
                fetch.assert_called_once()

    def test_offline_is_reported_without_blocking_next_task(self):
        with patch("harness_freshness._published_version", side_effect=OSError) as fetch:
            self.assertIn("no se pudo verificar", check_release())
            self.assertIn("no se pudo verificar", check_release())
            fetch.assert_called_once()

    def test_corrupt_cache_does_not_hide_the_version(self):
        self.cache.write_text("{invalid json", encoding="utf-8")
        with patch("harness_freshness._published_version", return_value=VERSION):
            self.assertIn("actualizado", check_release())


if __name__ == "__main__":
    unittest.main()
