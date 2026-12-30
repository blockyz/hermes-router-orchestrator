"""Focused tests for the disposable public-CLI acceptance boundary."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT/'scripts/offline_cli_guard.py'


def test_guard_blocks_remote_and_real_loopback(tmp_path):
    settings = {'port': 1, 'log': str(tmp_path/'guard.jsonl')}
    code = ('import runpy,socket; runpy.run_path('+repr(str(GUARD))+')["install"]('+repr(settings)+'); '
            '\nfor address in [("8.8.8.8",443),("127.0.0.1",8318)]:\n'
            ' try: socket.socket().connect(address)\n'
            ' except PermissionError: pass\n'
            ' else: raise AssertionError("egress escaped")\n'
            'try: socket.getaddrinfo("example.com",443)\n'
            'except PermissionError: pass\n'
            'else: raise AssertionError("DNS escaped")\n')
    p=subprocess.run([sys.executable,'-IB','-c',code],check=False,capture_output=True,text=True)
    assert p.returncode==0,p.stderr
    events=[json.loads(line) for line in (tmp_path/'guard.jsonl').read_text().splitlines()]
    assert [e['kind'] for e in events].count('blocked_connect')==2
    assert [e['kind'] for e in events].count('blocked_dns')==1


def test_isolated_worker_inherits_guard_without_pythonpath(tmp_path):
    worker=tmp_path/'worker.py'
    worker.write_text('import socket\ntry: socket.socket().connect(("8.8.8.8",443))\nexcept PermissionError: print("contained")\nelse: raise AssertionError("escaped")\n')
    settings = {'port': 1, 'log': str(tmp_path/'guard.jsonl')}
    code = ('import runpy,subprocess,sys; runpy.run_path('+repr(str(GUARD))+')["install"]('+repr(settings)+'); '
            'p=subprocess.run([sys.executable,"-IB",'+repr(str(worker))+'],env={k:v for k,v in __import__("os").environ.items() if k.upper() in ("SYSTEMROOT","WINDIR")},capture_output=True,text=True); '
            'assert p.returncode==0,p.stderr; assert p.stdout.strip()=="contained"')
    p=subprocess.run([sys.executable,'-IB','-c',code],check=False,capture_output=True,text=True)
    assert p.returncode==0,p.stderr
    events=[json.loads(line) for line in (tmp_path/'guard.jsonl').read_text().splitlines()]
    assert len({e['pid'] for e in events if e['kind']=='guard_installed'})==2
    assert any(e['kind']=='contained_worker_spawn' for e in events)


def test_native_subprocess_blocked(tmp_path):
    settings = {'port': 1, 'log': str(tmp_path/'guard.jsonl')}
    code = ('import runpy,subprocess; runpy.run_path('+repr(str(GUARD))+')["install"]('+repr(settings)+'); '
            '\ntry: subprocess.run(["curl","https://example.com"])\n'
            'except PermissionError: pass\nelse: raise AssertionError("native subprocess escaped")\n')
    p=subprocess.run([sys.executable,'-IB','-c',code],check=False,capture_output=True,text=True)
    assert p.returncode==0,p.stderr


def test_clean_environment_drops_credentials(tmp_path):
    spec=importlib.util.spec_from_file_location('offline_cli_acceptance',ROOT/'scripts/offline_cli_acceptance.py')
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    env=module.environment(tmp_path,tmp_path/'payload',tmp_path/'injection')
    assert env['HERMES_HOME']==str(tmp_path)
    assert env['OPENAI_API_KEY']=='synthetic-not-a-secret'
    assert 'ANTHROPIC_API_KEY' not in env
    assert 'HTTP_PROXY' not in env and 'HTTPS_PROXY' not in env
    assert env['USERPROFILE']==str(tmp_path)