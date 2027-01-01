import functools, http.server, json, os, sys, threading
from wd import start
here = os.path.dirname(os.path.abspath(__file__))
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 8123), functools.partial(http.server.SimpleHTTPRequestHandler, directory=here))
threading.Thread(target=srv.serve_forever, daemon=True).start()
s = start(f"ios:{sys.argv[1]}" if len(sys.argv) > 1 else "safari")
try:
    s.open("http://127.0.0.1:8123/matrix.html")
    if s.ios: s.capture()
    s.click("#go")
    try: s.wait("return window.R && window.R.done", 60)
    except TimeoutError: print("NOT DONE")
    r = s.js("return window.R")
    r["caps"] = {k: s.caps.get(k) for k in ("browserVersion", "platformName", "safari:platformVersion", "safari:platformBuildVersion")}
    os.makedirs("out", exist_ok=True)
    json.dump(r, open("out/matrix.json", "w"), indent=1)
    print(json.dumps(r, indent=1))
finally:
    s.quit()
