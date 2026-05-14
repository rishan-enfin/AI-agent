#!/usr/bin/env python3
import subprocess
import sys
import os

def start_uvicorn():
    # Change to project directory
    os.chdir("/home/rishan/Ai agent")
    # Start uvicorn detached
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8003"],
        stdout=open("/tmp/uvicorn_8003.log", "w"),
        stderr=subprocess.STDOUT,
        close_fds=True,
        start_new_session=True
    )
    print(f"Started uvicorn PID {proc.pid}")
    return 0

if __name__ == "__main__":
    sys.exit(start_uvicorn())
