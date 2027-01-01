"""matrix.html#auto in the simulator's Safari, without WebDriver. auto.py <udid>"""
import http.server, json, os, subprocess, sys, threading, time
here = os.path.dirname(os.path.abspath(__file__)); got = []
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a): super().__init__(*a, directory=here)
    def do_POST(self):
        got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); self.send_response(204); self.end_headers()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8124), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
for _ in range(4):
    print(subprocess.run(["xcrun", "simctl", "openurl", sys.argv[1], "http://127.0.0.1:8124/matrix.html#auto"], capture_output=True, text=True))
    for _ in range(60):
        if got: break
        time.sleep(1)
    if got: break
print("AUTO", json.dumps(got[0]) if got else "nothing")
