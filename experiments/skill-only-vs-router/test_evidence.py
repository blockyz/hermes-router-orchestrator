import json, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1] / 'skills/skill-only-orchestrator'

class Evidence(unittest.TestCase):
    def test_inventory(self):
        p = SKILL / 'registry/provider-model-registry.yaml'
        self.assertTrue(p.exists())
        data = json.loads(p.read_text(encoding='utf8'))
        routes = data['routes']
        self.assertEqual(len(routes), 4)
        self.assertEqual([r['option'] for r in routes if r['main_match']], ['sealion-coding'])
        self.assertTrue(all(r['remaining'] is None for r in routes))
        self.assertTrue(all(r['policy']=='withhold' for r in routes if r['pool']=='koskon'))
        self.assertEqual(routes[2]['model'], routes[3]['model'])
        self.assertFalse(any(p.suffix=='.py' for p in SKILL.rglob('*')))

if __name__=='__main__': unittest.main()
