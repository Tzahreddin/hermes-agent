"""Tiny WebDriver client (stdlib) for the real Safari."""
import json, subprocess, time, urllib.request, urllib.error

class Safari:
    def __init__(self, port=4455, **want):
        self.proc = subprocess.Popen(["/usr/bin/safaridriver", "-p", str(port)])
        self.base = f"http://127.0.0.1:{port}"
        for _ in range(60):
            try:
                self.raw("GET", "/status"); break
            except OSError:
                time.sleep(.5)
        r = self.raw("POST", "/session", {"capabilities": {"alwaysMatch": {"browserName": "safari", **want}}})
        self.caps, self.s = r["capabilities"], "/session/" + r["sessionId"]
        self.cmd("POST", "/timeouts", {"script": 120000, "pageLoad": 120000})

    def raw(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data, {"Content-Type": "application/json"}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=150) as r:
                return json.load(r)["value"]
        except urllib.error.HTTPError as e:
            raise RuntimeError(e.read().decode()[:600]) from None

    def cmd(self, method, path, body=None):
        return self.raw(method, self.s + path, body)

    def open(self, url): return self.cmd("POST", "/url", {"url": url})
    def js(self, code, *args): return self.cmd("POST", "/execute/sync", {"script": code, "args": list(args)})
    def find(self, css): return list(self.cmd("POST", "/element", {"using": "css selector", "value": css}).values())[0]
    def click(self, css): return self.cmd("POST", f"/element/{self.find(css)}/click", {})
    def keys(self, css, text): return self.cmd("POST", f"/element/{self.find(css)}/value", {"text": text})
    def shot(self, path):
        import base64
        open(path, "wb").write(base64.b64decode(self.cmd("GET", "/screenshot")))

    def wait(self, code, timeout=60, what=""):
        end = time.time() + timeout
        while time.time() < end:
            v = self.js(code)
            if v: return v
            time.sleep(.3)
        raise TimeoutError(what or code)

    def quit(self):
        try: self.cmd("DELETE", "")
        except Exception as e: print("quit:", e)
        self.proc.terminate()
