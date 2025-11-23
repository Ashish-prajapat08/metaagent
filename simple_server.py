"""
Simple HTTP Server for Meta Agent
Wraps existing CLI code into a basic web API

Bhai, ye ek bahut simple server hai jo:
1. Tumhare existing main.py ko use karta hai
2. HTTP endpoint provide karta hai
3. CORS handle karta hai (frontend se call karne ke liye)
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import sys
from urllib.parse import urlparse, parse_qs

# Import existing MetaAgent
from main import MetaAgent


class SimpleAPIHandler(BaseHTTPRequestHandler):
    """Simple HTTP request handler."""
    
    def _set_headers(self, status_code=200, content_type='application/json'):
        """Set response headers with CORS support."""
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')  # Allow all origins
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
    
    def do_OPTIONS(self):
        """Handle CORS preflight requests."""
        self._set_headers()
    
    def do_GET(self):
        """Handle GET requests."""
        if self.path == '/health':
            self._set_headers()
            response = {'status': 'healthy', 'message': 'Server is running'}
            self.wfile.write(json.dumps(response).encode())
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())
    
    def do_POST(self):
        """Handle POST requests."""
        if self.path == '/generate':
            try:
                # Read request body
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                data = json.loads(post_data.decode('utf-8'))
                
                # Get parameters
                prompt = data.get('prompt', '')
                use_api = data.get('use_api', False)
                
                if not prompt:
                    self._set_headers(400)
                    self.wfile.write(json.dumps({'error': 'Prompt is required'}).encode())
                    return
                
                print(f"\n🤖 Generating agent for prompt: '{prompt[:50]}...'")
                print(f"   Mode: {'API' if use_api else 'Local'}")
                
                # Generate agent using existing code
                meta = MetaAgent(use_api=use_api)
                agent_config = meta.generate_agent(prompt)
                
                # Send response
                self._set_headers()
                self.wfile.write(json.dumps(agent_config, indent=2).encode())
                
                print(f"✅ Agent generated successfully!")
                
            except json.JSONDecodeError:
                self._set_headers(400)
                self.wfile.write(json.dumps({'error': 'Invalid JSON'}).encode())
            except Exception as e:
                print(f"❌ Error: {str(e)}")
                self._set_headers(500)
                self.wfile.write(json.dumps({'error': str(e)}).encode())
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({'error': 'Not found'}).encode())


def run_server(port=8000):
    """Run the simple HTTP server."""
    server_address = ('', port)
    httpd = HTTPServer(server_address, SimpleAPIHandler)
    
    print(f"""
╔══════════════════════════════════════════════════════╗
║          Meta Agent Simple Server                    ║
╚══════════════════════════════════════════════════════╝

🚀 Server running on http://localhost:{port}
📡 API endpoint: http://localhost:{port}/generate
🏥 Health check: http://localhost:{port}/health

📂 Open frontend/index.html in your browser to use the UI

Press Ctrl+C to stop the server
    """)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 Server stopped")
        httpd.server_close()


if __name__ == '__main__':
    run_server()