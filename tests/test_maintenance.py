from __future__ import annotations

import importlib.util
import unittest
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("maintenance_report", ROOT / "scripts" / "maintenance_report.py")
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class MaintenanceTests(unittest.TestCase):
    def test_age_days(self) -> None:
        now = datetime(2026, 11, 19, tzinfo=UTC)
        self.assertEqual(mod.age_days("2026-11-12T00:00:00Z", now), 7)
        self.assertEqual(mod.age_days("2026-11-01T00:00:00Z", now), 18)
        self.assertEqual(mod.age_days("2026-11-20T00:00:00Z", now), 0)


if __name__ == "__main__":
    unittest.main()
