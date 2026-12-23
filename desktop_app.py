import threading
import webview
from http.server import ThreadingHTTPServer
import finder

server = ThreadingHTTPServer(
    ("127.0.0.1", 8000),
    finder.App
)

threading.Thread(
    target=server.serve_forever,
    daemon=True
).start()

webview.create_window(
    "Universal Username Finder",
    "http://127.0.0.1:8000",
    width=1250,
    height=850,
    min_size=(850, 600)
)

try:
    webview.start()
finally:
    server.shutdown()
    finder.db.close()