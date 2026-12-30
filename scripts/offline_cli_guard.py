"""Synthetic CLI acceptance guard, injected only into disposable test processes.

Not a product gate or OS sandbox. Blocks Python socket egress, including real
loopback proxy :8317; redirects that exact worker endpoint to our fixture.
Wraps isolated Python worker startup so -I cannot discard containment.
"""
import json
import os
import socket
import subprocess
import sys
import threading
from pathlib import Path


def install(settings):
    if getattr(socket, '_offline_cli_guard', False):
        return
    socket._offline_cli_guard = True
    target = int(settings['port'])
    log = Path(settings['log'])
    lock = threading.Lock()

    def event(kind, **fields):
        with lock, log.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(pid=os.getpid(), kind=kind, **fields)) + '\n')

    event('guard_installed', executable=sys.executable, argv=sys.argv)
    original = socket.socket.connect
    original_ex = socket.socket.connect_ex
    original_dns = socket.getaddrinfo

    def checked(addr):
        if isinstance(addr, tuple) and addr[0] == '127.0.0.1':
            if addr[1] == 8317:
                event('redirect_fixture', requested=list(addr), actual=['127.0.0.1', target])
                return ('127.0.0.1', target)
            if addr[1] in (target, settings.get('gateway_port')):
                return addr
            # asyncio creates a private socket pair, not an HTTP transport.
            if any('socketpair' in frame.f_code.co_name for frame in frames()):
                return addr
        event('blocked_connect', address=str(addr))
        raise PermissionError('OFFLINE_CLI_EGRESS_BLOCKED')

    def frames():
        frame = sys._getframe(1)
        while frame:
            yield frame
            frame = frame.f_back

    socket.socket.connect = lambda self, addr: original(self, checked(addr))
    socket.socket.connect_ex = lambda self, addr: original_ex(self, checked(addr))

    def dns(host, *args, **kwargs):
        if host not in ('127.0.0.1', b'127.0.0.1', None):
            event('blocked_dns', host=str(host))
            raise PermissionError('OFFLINE_CLI_DNS_BLOCKED')
        return original_dns(host, *args, **kwargs)

    socket.getaddrinfo = dns
    def no_datagram(*args, **kwargs):
        event('blocked_datagram')
        raise PermissionError('OFFLINE_CLI_DATAGRAM_BLOCKED')
    socket.socket.sendto = no_datagram
    socket.socket.sendmsg = no_datagram if hasattr(socket.socket, 'sendmsg') else None
    popen = subprocess.Popen

    def contained_popen(args, *positional, **kwargs):
        command = list(args) if isinstance(args, (list, tuple)) else []
        if (len(command) >= 2 and Path(str(command[-1])).name == 'hermes_kernel_runner.py'
                and Path(str(command[-2])).name.lower() in ('python.exe', 'python3.exe')):
            runner = Path(command[-1]).resolve()
            home = Path(settings['log']).parent/'home'
            if runner.is_relative_to(home) and runner.parent.name.startswith('hermes_kernel_'):
                event('contained_kernel_spawn')
                boot = ('import sys,runpy; runpy.run_path(' + repr(str(Path(__file__).resolve()))
                        + ')["install"](' + repr(settings) + '); sys.argv=sys.argv[1:]; '
                        'sys.path.insert(0,' + repr(str(runner.parent)) + '); '
                        'runpy.run_path(sys.argv[0],run_name="__main__")')
                return popen([*command[:-1], '-c', boot, str(runner)], *positional, **kwargs)
        if command and str(command[-1]).endswith('worker.py') and '-IB' in command:
            worker = str(command[-1])
            boot = ('import runpy,sys; g=runpy.run_path(' + repr(str(Path(__file__).resolve())) + '); '
                    'g["install"](' + repr(settings) + '); sys.argv=[' + repr(worker) + ']; '
                    'runpy.run_path(' + repr(worker) + ',run_name="__main__")')
            event('contained_worker_spawn', worker=worker)
            return popen([*command[:-1], '-c', boot], *positional, **kwargs)
        if command and Path(str(command[0])).name.lower() in ('python.exe','python3.exe') and '-c' in command:
            index=command.index('-c')
            original_code=command[index+1]
            boot=('import asyncio,runpy; runpy.run_path('+repr(str(Path(__file__).resolve()))+')["install"]('+repr(settings)+');\n'+original_code)
            event('contained_python_probe')
            return popen([*command[:index+1],boot,*command[index+2:]],*positional,**kwargs)
        event('blocked_subprocess', command=str(args)[:300])
        raise PermissionError('OFFLINE_CLI_SUBPROCESS_BLOCKED')
    subprocess.Popen = contained_popen