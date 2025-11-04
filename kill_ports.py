"""
Script to kill processes running on ports 8000 and 3001.
"""

import subprocess
import sys
import time


def kill_port(port):
    """Kill process running on specified port."""
    try:
        # Find process using the port
        result = subprocess.run(
            f'netstat -ano | findstr :{port}',
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.stdout:
            lines = result.stdout.strip().split('\n')
            for line in lines:
                if f':{port}' in line and 'LISTENING' in line:
                    parts = line.split()
                    if len(parts) >= 5:
                        pid = parts[-1]
                        print(f"Killing process {pid} on port {port}")
                        subprocess.run(f'taskkill /F /PID {pid}', shell=True)
                        time.sleep(1)
                        return True
        
        print(f"No process found on port {port}")
        return False
        
    except Exception as e:
        print(f"Error killing port {port}: {e}")
        return False


def main():
    """Kill processes on ports 8000 and 3001."""
    print("Killing processes on ports 8000 and 3001...")
    
    ports = [8000, 3001]
    for port in ports:
        kill_port(port)
    
    print("Port cleanup completed")
    time.sleep(2)


if __name__ == "__main__":
    main()
