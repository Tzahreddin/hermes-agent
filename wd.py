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
    def tap(self, code):
        """A real tap/click on the element *code* returns; the page's own click listener says whether it arrived."""
        if self.ios:  # taps do not arrive in the simulator; the page captures the mock microphone instead, which lifts Safari's tap rule
            self.js("""const b = (() => { %s })(); if (!b) throw new Error('nothing to tap'); b.scrollIntoView({block: 'nearest'})
              for (const t of ['pointerdown', 'pointerup']) b.dispatchEvent(new PointerEvent(t, {bubbles: true, cancelable: true, button: 0, isPrimary: true, pointerType: 'mouse'}))
              b.focus(); b.click()""" % code)
            return time.sleep(.6)
        seen = "if (!window.__taps) { window.__taps = 0; window.addEventListener('click', e => { if (e.isTrusted) window.__taps++ }, true) } return window.__taps"
        for how in ([self.how] if self.how else ["element", "mouse", "touch"]):
            before = self.js(seen); ref = self.js(code)
            if not ref: raise RuntimeError("nothing to tap: " + code[:120])
            try:
                if how == "element": self.cmd("POST", self.el(ref) + "/click", {})
                else:
                    r = self.js("const b = arguments[0]; b.scrollIntoView({block: 'nearest'}); const r = b.getBoundingClientRect(); return [Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2)]", ref)
                    self.cmd("POST", "/actions", {"actions": [{"type": "pointer", "id": "p" + how, "parameters": {"pointerType": how}, "actions": [
                        {"type": "pointerMove", "duration": 200, "x": r[0], "y": r[1], "origin": "viewport"}, {"type": "pause", "duration": 200}, {"type": "pointerDown", "button": 0},
                        {"type": "pause", "duration": 60}, {"type": "pointerUp", "button": 0}]}]})
            except RuntimeError as e: print("tap", how, str(e)[:160], flush=True)
            time.sleep(.6)
            if self.js(seen) > before:
                if self.ios and not self.how: print("taps arrive by", how, flush=True); self.how = how
                return
        raise RuntimeError("no tap arrived: " + code[:120])
    how = None
    ios = False
    def capture(self):
        self.js("""window.__mic = 'asked'; navigator.mediaDevices.getUserMedia({audio: true}).then(s => { window.__stream = s; window.__mic = 'on' }, e => { window.__mic = String(e) })""")
        for _ in range(40):
            time.sleep(.5)
            if self.js("return window.__mic") != "asked": break
        print("mock microphone:", self.js("return window.__mic"), flush=True)
    def click(self, css): return self.tap(f"return document.querySelector({json.dumps(css)})")
    def click_js(self, code): return self.tap(code)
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
                opts = {"args": ["--headless=new", "--no-sandbox", "--window-size=1300,900", "--mute-audio", "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"]}
                if len(parts) > 2: opts["mobileEmulation"] = {"deviceMetrics": {"width": 390, "height": 760, "pixelRatio": 2, "touch": True}}
                d = Driver([parts[1], f"--port={port}"], port, {"browserName": "chrome", "goog:chromeOptions": opts}); d.ios = kind.endswith(":mobile"); return d
            want = {"browserName": "safari"}
            if kind.startswith("ios:"):
                want |= {"platformName": "iOS", "safari:useSimulator": True, "safari:deviceUDID": kind[4:]}
            d = Driver(["/usr/bin/safaridriver", "-p", str(port)], port, want)
            d.ios = kind.startswith("ios:")
            return d
        except (RuntimeError, OSError) as e:
            print("session:", str(e)[:300], flush=True); time.sleep(20)
    sys.exit("no browser session")
