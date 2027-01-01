"""Tiny WebDriver client (stdlib) for the real Safari (and Chrome as a control)."""
import json, subprocess, sys, time, urllib.request, urllib.error

class Driver:
    def __init__(self, argv, port, want):
        self.proc = subprocess.Popen([*argv])
        self.base = f"http://127.0.0.1:{port}"
        for _ in range(60):
            try:
                self.raw("GET", "/status"); break
            except OSError:
                time.sleep(.5)
        try:
            r = self.raw("POST", "/session", {"capabilities": {"alwaysMatch": want}})
        except Exception:
            self.proc.terminate(); raise
        self.caps, self.s = r["capabilities"], "/session/" + r["sessionId"]
        self.cmd("POST", "/timeouts", {"script": 120000, "pageLoad": 120000})

    def raw(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base + path, data, {"Content-Type": "application/json"}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.load(r)["value"]
        except urllib.error.HTTPError as e:
            raise RuntimeError(e.read().decode()[:600]) from None

    def cmd(self, method, path, body=None):
        return self.raw(method, self.s + path, body)

    def open(self, url): return self.cmd("POST", "/url", {"url": url})
    def js(self, code, *args): return self.cmd("POST", "/execute/sync", {"script": code, "args": list(args)})
    def el(self, ref): return f"/element/{list(ref.values())[0]}"
    def find(self, css): return self.cmd("POST", "/element", {"using": "css selector", "value": css})
    def click(self, css): return self.cmd("POST", self.el(self.find(css)) + "/click", {})
    def click_js(self, code): return self.cmd("POST", self.el(self.js(code)) + "/click", {})
    def keys(self, css, text): return self.cmd("POST", self.el(self.find(css)) + "/value", {"text": text})
    def escape(self):
        self.cmd("POST", "/actions", {"actions": [{"type": "key", "id": "k", "actions": [{"type": "keyDown", "value": "\ue00c"}, {"type": "keyUp", "value": "\ue00c"}]}]})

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

def start(kind):
    """safari | ios:<udid> | chrome:<chromedriver>[:<binary>]"""
    for attempt in range(6):
        port = 4455 + attempt
        try:
            if kind.startswith("chrome:"):
                parts = kind.split(":")
                opts = {"args": ["--headless=new", "--no-sandbox", "--window-size=1300,900", "--mute-audio"]}
                if len(parts) > 2: opts["binary"] = parts[2]
                return Driver([parts[1], f"--port={port}"], port, {"browserName": "chrome", "goog:chromeOptions": opts})
            want = {"browserName": "safari"}
            if kind.startswith("ios:"):
                want |= {"platformName": "iOS", "safari:useSimulator": True, "safari:deviceUDID": kind[4:]}
            return Driver(["/usr/bin/safaridriver", "-p", str(port)], port, want)
        except (RuntimeError, OSError) as e:
            print("session:", str(e)[:300], flush=True); time.sleep(20)
    sys.exit("no browser session")
