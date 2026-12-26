"""Starts the server and one worker together. Press Ctrl+C once to stop both."""
import subprocess
import sys
import time
from pathlib import Path

FOLDER = Path(__file__).parent

def main():
    #sys.executable is the Python running this file, so both programs use the same one
    programs = [
        subprocess.Popen([sys.executable, "-m", "uvicorn", "api:app"], cwd=FOLDER),
        subprocess.Popen([sys.executable, "worker.py"], cwd=FOLDER),
    ]
    try:
        while all(p.poll() is None for p in programs):   #poll() is None means "still running"
            time.sleep(0.5)
        print("One of the programs stopped, so the other one is being stopped too.")
    except KeyboardInterrupt:
        #Ctrl+C reaches both programs as well, so give them time to finish up on their own
        for p in programs:
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                pass
    finally:
        for p in programs:
            if p.poll() is None:
                p.terminate()
                p.wait()
        print("Everything is stopped.")

if __name__ == "__main__":
    main()
