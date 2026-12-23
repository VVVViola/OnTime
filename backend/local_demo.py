"""Start the local demo without touching an existing MongoDB or API process."""
import os
from pathlib import Path
import shutil
import socket
import subprocess
import time

from dotenv import load_dotenv
import uvicorn

ROOT = Path(__file__).resolve().parent
PORT = 8010
LOCAL = "mongodb://127.0.0.1:27017"


def listening(port):
    with socket.socket() as sock:
        sock.settimeout(0.4)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def main():
    load_dotenv(ROOT/".env", interpolate=False)
    docs = f"http://127.0.0.1:{PORT}/docs"
    if listening(PORT):
        print(f"Port {PORT} already in use. Check {docs} for POST /agent.")
        return
    db = None
    if (os.getenv("MONGODB_URI") or LOCAL) == LOCAL and not listening(27017):
        exe = ROOT.parent/".venv/mongodb-win32-x86_64-windows-8.0.16/bin/mongod.exe"
        binary = str(exe) if exe.is_file() else shutil.which("mongod")
        if not binary:
            raise SystemExit("Start MongoDB or put mongod on PATH.")
        path = ROOT.parent/".local-mongo"
        path.mkdir(exist_ok=True)
        db = subprocess.Popen([binary,"--dbpath",str(path),"--bind_ip","127.0.0.1",
                               "--port","27017","--logpath",str(path/"mongod.log"),"--logappend"])
        for _ in range(60):
            if db.poll() is not None:
                raise SystemExit("MongoDB startup failed. See .local-mongo/mongod.log")
            if listening(27017):
                break
            time.sleep(0.25)
        else:
            raise SystemExit("MongoDB is still starting. See .local-mongo/mongod.log")
    print(f"Open {docs} when startup completes. Keep this window open.",flush=True)
    uvicorn.run("main:app", host="127.0.0.1", port=PORT, app_dir=str(ROOT))


if __name__ == "__main__":
    main()
