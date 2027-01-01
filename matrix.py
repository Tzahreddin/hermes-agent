import functools, http.server, json, os, sys, threading
from wd import Safari
here = os.path.dirname(os.path.abspath(__file__))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8123), functools.partial(http.server.SimpleHTTPRequestHandler, directory=here))
threading.Thread(target=srv.serve_forever, daemon=True).start()
s = Safari()
try:
    s.open("http://127.0.0.1:8123/matrix.html")
    s.click("#go")
    s.wait("return window.R && window.R.done", 90)
    r = s.js("return window.R")
    r["caps"] = {k: s.caps.get(k) for k in ("browserVersion", "platformName", "safari:platformVersion", "safari:platformBuildVersion")}
    os.makedirs("out", exist_ok=True)
    json.dump(r, open("out/matrix.json", "w"), indent=1)
    print(json.dumps(r, indent=1))
finally:
    s.quit()
