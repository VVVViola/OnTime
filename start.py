"""Start only missing local services, then open the web interface."""
from pathlib import Path
import json
import subprocess
import sys
import time
import webbrowser
from urllib.request import build_opener, ProxyHandler

root = Path(__file__).resolve().parent
site = root / 'frontend'
vite = site / 'node_modules/vite/bin/vite.js'
opener = build_opener(ProxyHandler({}))
web = 'http://127.0.0.1:5173/'
api = 'http://127.0.0.1:8010/'


def ready(url, kind):
    try:
        with opener.open(url, timeout=2) as r:
            if kind == 'api':
                return '/agent' in json.load(r)['paths']
            return b'OnTime' in r.read()
    except (OSError, ValueError, KeyError):
        return False


def ensure(command, directory, url, kind):
    if ready(url, kind):
        return
    proc = subprocess.Popen(command, cwd=directory)
    for _ in range(70):
        if ready(url, kind):
            return
        if proc.poll() is not None:
            break
        time.sleep(0.5)
    raise SystemExit(f'Could not start {kind}. Check the logs and port at {url}')


if __name__ == '__main__':
    try:
        subprocess.run(['node', str(vite), 'build'], cwd=site, check=True)
        ensure([sys.executable, 'local_demo.py'], root/'backend', api+'openapi.json', 'api')
        ensure(['node',str(vite),'preview','--strictPort'],site,web,'frontend')
        print('OnTime is ready at', web, 'Keep this window open. Press Ctrl+C to stop.',flush=True)
        webbrowser.open(web)
        while ready(web,'frontend'):
            time.sleep(5)
    except KeyboardInterrupt:
        print('Closing OnTime.')
