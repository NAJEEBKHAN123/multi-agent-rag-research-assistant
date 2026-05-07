import subprocess
import sys
import time
import os

def run():
    print("🚀 Starting Multi-Agent RAG Assistant...")

    # 1. Start the API Server (server.py)
    print("📡 Starting Backend API Server (port 8000)...")
    server_process = subprocess.Popen(
        [sys.executable, "server.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True
    )

    # 2. Start the LiveKit Agent (agent_main.py)
    print("🎙️ Starting LiveKit Voice Agent...")
    agent_process = subprocess.Popen(
        [sys.executable, "agent_main.py", "dev"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        universal_newlines=True
    )

    try:
        while True:
            # Check server output
            line = server_process.stdout.readline()
            if line:
                print(f"[SERVER] {line.strip()}")
            
            # Check agent output
            line = agent_process.stdout.readline()
            if line:
                print(f"[AGENT] {line.strip()}")
            
            # Check if processes are still running
            if server_process.poll() is not None:
                print("❌ Server process exited unexpectedly.")
                break
            if agent_process.poll() is not None:
                print("❌ Agent process exited unexpectedly.")
                break
            
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n🛑 Stopping services...")
        server_process.terminate()
        agent_process.terminate()
        print("✅ Services stopped.")

if __name__ == "__main__":
    run()
