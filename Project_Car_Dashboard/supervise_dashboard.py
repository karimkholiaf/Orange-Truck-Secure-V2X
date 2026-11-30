"""Keeps exactly one dashboard server running (started by launch.py, no window).

If the server process stops for any reason, it is started again within a few seconds and
automatically reconnects to the car (live mode). Only one supervisor runs at a time: it
holds 127.0.0.1:8098 as a lock.
"""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
URL = 'http://127.0.0.1:8091'


def running():
    try:
        with urlopen(URL + '/api/state', timeout=1) as r:
            return b'"phase"' in r.read(4096)
    except OSError:
        return False


def start_server():
    with (ROOT / 'results/dashboard_server.log').open('a') as log:
        # python.exe with a hidden console (not pythonw): the server's ssh children then
        # share that hidden console instead of each opening a cmd window.
        python = sys.executable.replace('pythonw.exe', 'python.exe')
        subprocess.Popen([python, str(ROOT / 'server.py'), '--no-browser', '--port', '8091'], cwd=ROOT,
                         stdout=log, stderr=log, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    for _ in range(40):
        if running():
            break
        time.sleep(.25)
    try:   # reconnect to the car straight away
        token = json.load(urlopen(URL + '/api/token', timeout=2))['token']
        urlopen(Request(URL + '/api/start', data=b'{}', headers={'Content-Type': 'application/json',
                                                                 'X-Dashboard-Token': token}), timeout=3).close()
    except OSError:
        pass


if __name__ == '__main__':
    lock = socket.socket()
    try:
        lock.bind(('127.0.0.1', 8098))
    except OSError:
        sys.exit(0)            # another supervisor is already watching
    (ROOT / 'results').mkdir(exist_ok=True)
    misses = 0
    while True:
        if running():
            misses = 0
        else:
            misses += 1
            if misses >= 2:    # two checks in a row (about 6 s) so a busy server is not restarted
                start_server(); misses = 0
        time.sleep(3)
