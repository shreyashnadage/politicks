import subprocess
import sys
import os
import time

def run():
    # 1. Start the Backend
    print("🚀 Starting SHASN Backend (FastAPI)...")
    backend_proc = subprocess.Popen(
        [sys.executable, "-m", "src.main"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    # 2. Start the Frontend
    print("🌐 Starting SHASN Frontend (Vite)...")
    frontend_proc = subprocess.Popen(
        ["npm", "run", "dev"],
        cwd="ui",
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True
    )

    print("\n✅ Game is starting!")
    print("👉 Backend: http://localhost:8000")
    print("👉 Frontend: http://localhost:5173")
    print("\n(Press Ctrl+C to stop both processes)\n")

    try:
        while True:
            # Check if processes are still running
            if backend_proc.poll() is not None:
                print("❌ Backend stopped unexpectedly.")
                break
            if frontend_proc.poll() is not None:
                print("❌ Frontend stopped unexpectedly.")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping game...")
        backend_proc.terminate()
        frontend_proc.terminate()
        print("Done.")

if __name__ == "__main__":
    run()
