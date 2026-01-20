
import os
import subprocess
import time
import sys
import socket

def is_port_in_use(port):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def kill_process_on_port(port):
    try:
        # Find PID
        cmd = f"netstat -ano | findstr :{port}"
        result = subprocess.check_output(cmd, shell=True).decode()
        lines = result.strip().split('\n')
        for line in lines:
            parts = line.split()
            # Proto Local Address Foreign Address State PID
            # TCP    0.0.0.0:8000           0.0.0.0:0              LISTENING       1234
            if f":{port}" in parts[1]:
                pid = parts[-1]
                print(f"Killing process {pid} on port {port}...")
                subprocess.run(f"taskkill /PID {pid} /F", shell=True)
                return True
    except Exception as e:
        print(f"No process found or error killing: {e}")
    return False

def run_app():
    PORT = 8000
    if is_port_in_use(PORT):
        print(f"Port {PORT} is in use. Attempting to clear...")
        kill_process_on_port(PORT)
        time.sleep(2)
    
    print("Starting API server...")
    # Using Popen to run in background from this script's perspective, 
    # but the agent's run_command will handle it.
    # Actually, we want this script to be the runner.
    subprocess.run([sys.executable, "api.py"])

if __name__ == "__main__":
    run_app()
