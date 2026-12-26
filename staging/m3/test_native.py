import unittest


class Native(unittest.TestCase):
    def test_destination(self):
        from staging.m3.run import Local
        with self.assertRaises(ValueError):
            Local(8317)
        client = Local(49151)
        for url in ('http://127.0.0.1:8317/v1/chat/completions','https://example.invalid','http://127.0.0.1:49152/v1/chat/completions'):
            with self.assertRaises(ValueError):
                client.post(url, {}, b'', 1)
    def test_disposable_payload(self):
        import json
        import os
        import subprocess
        import sys
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            env = {k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','COMSPEC','PATHEXT') if k in os.environ}
            env.update(dict.fromkeys(['HOME', 'USERPROFILE', 'HERMES_HOME', 'APPDATA', 'LOCALAPPDATA', 'TMP', 'TEMP', 'TMPDIR'], folder))
            result = subprocess.run([sys.executable, '-IB', str(Path(__file__).resolve().with_name('run.py'))],
                                    cwd=folder, env=env, text=True, capture_output=True, check=False, timeout=25)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data['receipt']['http'], 200)
            self.assertEqual(data['grant'], [[1]])
            self.assertEqual(data['approval'], [[1]])
            self.assertEqual(data['settlement'][0][0], 'CONSUMED')
            self.assertEqual(data['result']['task_outputs']['m3proof']['acceptance_outcome'], 'passed')
            self.assertEqual([e[1][0] for e in data['network'] if e[0]=='socket.connect'], ['127.0.0.1'])

    def test_saved_native_chain(self):
        import json
        from pathlib import Path
        record = json.loads(Path(__file__).with_name('trace.json').read_text())
        rows = record['events']
        self.assertEqual([e['event'] for e in rows], ['register','command','pre_tool_call','handler','worker','checked_return','cleanup'])
        self.assertEqual(len({e['call'] for e in rows[1:4]}), 1)
        self.assertIn('handle_function_call', [f[1] for f in rows[3]['stack']])
        self.assertIn('M3 OK fixture mock-ok consumed '+rows[1]['call'][:8]+' ControlType.ListItem False', record['after'])
        self.assertFalse(any(rows[-1]['active']))
        self.assertFalse(any(rows[-1][k] for k in ('tool','hook','command')))
