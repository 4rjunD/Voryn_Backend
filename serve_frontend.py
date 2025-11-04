"""
Simple HTTP server to serve the Voryn frontend.
Run this to serve the frontend on http://localhost:3000
"""
import http.server
import socketserver
import os
import webbrowser
from pathlib import Path

def serve_frontend():
    """Serve the frontend on localhost:3000"""
    # Change to frontend directory
    frontend_dir = Path(__file__).parent / "frontend"
    os.chdir(frontend_dir)
    
    # Set up server
    PORT = 3001
    Handler = http.server.SimpleHTTPRequestHandler
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print("Voryn Frontend Server")
        print(f"Serving from: {frontend_dir}")
        print(f"URL: http://localhost:{PORT}")
        print(f"Backend API: http://localhost:8000")
        print(f"Documentation: http://localhost:8000/docs")
        print("\nNo Login Required - Direct Access to Dashboard!")
        print("\nPress Ctrl+C to stop the server")
        
        # Open browser automatically
        try:
            webbrowser.open(f'http://localhost:{PORT}')
        except:
            pass
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print(f"\nServer stopped")
            httpd.shutdown()

if __name__ == "__main__":
    serve_frontend()
