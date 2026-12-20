"""Tiny web server for the SmartMed frontend.   Run:  python serve.py   then open http://localhost:5500
Why not 'python -m http.server'? On some Windows PCs the registry says .js files are 'text/plain',
and the browser then refuses to run them (buttons/forms do nothing). This script forces correct types."""
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "5500"))


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".js": "application/javascript", ".css": "text/css", ".html": "text/html",
                      ".svg": "image/svg+xml", ".json": "application/json"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # always load the newest files while developing
        super().end_headers()


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))  # serve the folder this file is in
    print(f"SmartMed frontend running at http://localhost:{PORT}  (Ctrl+C to stop)")
    sys.stdout.flush()
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()
