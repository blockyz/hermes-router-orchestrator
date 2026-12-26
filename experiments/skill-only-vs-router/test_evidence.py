import json
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / "skills/skill-only-orchestrator"


class Evidence(unittest.TestCase):
    def test_required_shape(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf8")
        self.assertIn("required execution shape", text)
        self.assertIn("not satisfied by computing the answer directly", text)

    def test_sheet(self):
        import csv

        p = HERE / "measurement-data/sheet.csv"
        self.assertTrue(p.exists())
        with p.open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 15)
        self.assertEqual(sum(x["outcome"] == "partial" for x in rows), 2)
        for arm in "AB":
            sample = [r for r in rows if r["paired"] == "yes" and r["arm"] == arm]
            self.assertEqual(len(sample), 2)
            self.assertEqual(sum(int(r["calls"]) for r in sample), 5)
            self.assertTrue(all(r["outcome"] == "accepted" for r in sample))

    def test_parallel_handoff(self):
        for arm in "AB":
            d = json.loads((HERE / f"measurement-data/chain-{arm}.json").read_text())
            self.assertEqual(d["steps"], [["sealion-coding"] * 2])
            p, a, b, z = d["requests"]
            self.assertLess(max(a["start"], b["start"]), min(a["finish"], b["finish"]))
            self.assertLess(max(a["finish"], b["finish"]), z["start"])
            self.assertEqual(z["results"], [str(37 * 47), str(29 * 89)])
            self.assertEqual(d["answer"], ":".join(z["results"]))
            self.assertEqual(p["skill"], arm == "B")
            self.assertEqual(z["history"], ["delegate_task"])
            self.assertTrue(
                all(
                    q["status"] == 200 and q["model"] == "sealion coding"
                    for q in d["requests"]
                )
            )

    def test_inventory(self):
        p = SKILL / "registry/provider-model-registry.yaml"
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding="utf8"))
        routes = data["routes"]
        self.assertEqual(len(routes), 4)
        self.assertEqual(
            [r["option"] for r in routes if r["main_match"]], ["sealion-coding"]
        )
        self.assertTrue(all(r["remaining"] is None for r in routes))
        self.assertTrue(
            all(r["policy"] == "withhold" for r in routes if r["pool"] == "koskon")
        )
        self.assertEqual(routes[2]["model"], routes[3]["model"])
        self.assertFalse(any(p.suffix == ".py" for p in SKILL.rglob("*")))


if __name__ == "__main__":
    unittest.main()
