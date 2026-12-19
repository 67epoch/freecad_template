"""The architecture and numerical summary track a single checked register."""
import json
from collections import Counter
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class IssueRegisterTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "quality/cad_issue_register.json").read_text())
        self.rows = self.data["issues"]
        self.readme = (ROOT / "quality/README.md").read_text()

    def test_ids_unique_stable_and_documented(self):
        ids = [r["id"] for r in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            set(ids), set(re.findall(r"^\| ([A-Z]+-\d{3}) \|", self.readme, re.M))
        )
        self.assertTrue(all(re.fullmatch(r"(SRC|GEO|SM|ASM|OUT|OPS)-\d{3}", i) for i in ids))
        self.assertIn("quality/README.md", (ROOT / "ARCHITECTURE.md").read_text())

    def test_counters_and_status_match_records(self):
        summary = self.data["statistics"]
        by_status = dict(Counter(r["status"] for r in self.rows))
        by_cat = dict(Counter(r["category"] for r in self.rows))
        self.assertEqual(summary, {"total": len(self.rows), "category": by_cat, "status": by_status})
        self.assertEqual(set(by_status), {"已防护", "待核", "待改进"})
        self.assertIn(f"**{len(self.rows)} 类**", self.readme)
        for key, count in by_status.items():
            self.assertIn(f"{key} {count} 类", self.readme)
        for key, count in by_cat.items():
            self.assertIn(f"| {key} | {count} |", self.readme)

    def test_every_issue_has_an_architecture_guard_and_a_verification_target(self):
        for row in self.rows:
            self.assertTrue(row["observation"].strip())
            self.assertTrue(row["gate"].strip())
            self.assertTrue(row["verification"])
            for reference in row["verification"]:
                if reference != "运行前检查":
                    self.assertTrue((ROOT / "cad_batch" / f"{reference}.py").is_file(), reference)
