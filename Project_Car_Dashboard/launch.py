"""Open the existing dashboard or start its local server without a console window."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen,Request
import json
import webbrowser

ROOT=Path(__file__).resolve().parent
URL='http://127.0.0.1:8091'
def running():
    try:
        with urlopen(URL+'/api/state',timeout=.5) as response:return b'"phase"' in response.read(4096)
    except OSError:return False
# A supervisor keeps the server running from now on (restarts it if it ever stops).
(ROOT/'results').mkdir(exist_ok=True)
subprocess.Popen([sys.executable.replace('python.exe','pythonw.exe') if sys.executable.endswith('python.exe') else sys.executable,
                  str(ROOT/'supervise_dashboard.py')],cwd=ROOT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'DETACHED_PROCESS',0))
if not running():
    with (ROOT/'results/dashboard_server.log').open('a') as log:
        subprocess.Popen([sys.executable,str(ROOT/'server.py'),'--no-browser','--port','8091'],cwd=ROOT,
                         stdout=log,stderr=log,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    for _ in range(30):
        if running():break
        time.sleep(.25)
    else:raise SystemExit('Dashboard did not start. Read results/dashboard_server.log.')
# Opening the app starts the saved connection; motion still requires held controls.
try:
    token=json.load(urlopen(URL+'/api/token',timeout=2))['token']
    request=Request(URL+'/api/start',data=b'{}',headers={'Content-Type':'application/json','X-Dashboard-Token':token})
    urlopen(request,timeout=3).close()
except OSError:
    pass  # The dashboard exposes the connection error and retry control.
webbrowser.open(URL)
