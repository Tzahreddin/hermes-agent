"""Real Webapp, real gateway, scratch home: one reply, one "Read aloud", what the browser did.

rig.py <hermes checkout> <browser> <out dir> <case> ...
case: <tts format>[+nostream][+noffmpeg][+auto]   e.g. mp3+nostream
"""
import functools, json, os, re, shutil, signal, socket, subprocess, sys, time
from pathlib import Path
print = functools.partial(print, flush=True)
here = Path(__file__).resolve().parent
tree, browser, out, cases = Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve(), sys.argv[4:]
sys.path.insert(0, str(tree))
sys.path.insert(0, str(here))
from wd import start
from tests.fakes.fake_llm_provider import FakeLLMServer, write_hermes_home
out.mkdir(parents=True, exist_ok=True)
REPLY = "The library opens at nine on Saturday and closes at five."
FF = shutil.which("ffmpeg")

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0)); return s.getsockname()[1]

def boot(case, llm):
    home = out / case / "home"; port = free_port()
    fmt = case.split("+")[0]
    write_hermes_home(home / ".hermes", llm.base_url, extra_config=f"""webapp:
  enabled: true
  host: 127.0.0.1
  port: {port}
voice:
  auto_tts: {'true' if 'auto' in case else 'false'}
tts:
  provider: standin
  providers:
    standin:
      type: command
      command: "{sys.executable} {here}/tts.py {{output_path}} {FF}"
      output_format: {fmt}
      voice_compatible: true
""")
    path = os.environ["PATH"]
    if "noffmpeg" in case:
        path = os.pathsep.join(p for p in path.split(os.pathsep) if not os.path.exists(os.path.join(p, "ffmpeg")))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("HERMES_", "XDG_", "DBUS_")) and not k.endswith(("_KEY", "_TOKEN", "_SECRET"))}
    env |= {"HOME": str(home), "HERMES_HOME": str(home / ".hermes"), "PYTHONPATH": os.pathsep.join([str(tree), *[p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if "site-packages" in p]]), "PATH": path, "NO_COLOR": "1",
            "HERMES_GATEWAY_LOCK_DIR": str(home / "locks"), "XDG_RUNTIME_DIR": str(home / "run"), "HERMES_STATE_DB_GUARD_BYPASS": "1",
            "HERMES_DISABLE_LAZY_INSTALLS": "1"}
    (home / "run").mkdir(mode=0o700)
    log = open(out / case / "gateway.log", "w")
    gw = subprocess.Popen([sys.executable, "-m", "hermes_cli.main", "gateway", "run", "--force"], env=env, cwd=home, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    for _ in range(90):
        r = subprocess.run([sys.executable, "-m", "hermes_cli.main", "webapp", "--no-open", "--skip-build"], env=env, cwd=home, capture_output=True, text=True, stdin=subprocess.DEVNULL)
        m = re.search(r"http://\S+", r.stdout)
        if m and r.returncode == 0: return gw, m.group(0), home
        time.sleep(1)
    print(r.stdout, r.stderr); os.killpg(gw.pid, signal.SIGTERM); raise SystemExit("gateway did not serve the Webapp")

COMPOSER = '[data-slot="composer-root"] [contenteditable="true"]'
BOX = f"return [...document.querySelectorAll('{COMPOSER}')].find(e => e.getClientRects().length) || null"
TOP = f"""const e = [...document.querySelectorAll('{COMPOSER}')].find(e => e.getClientRects().length); if (!e) return false
 const r = e.getBoundingClientRect(); const t = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2)
 return Boolean(t && (e.contains(t) || t.contains(e)) && !document.body.innerText.includes('Welcome to Hermes'))"""
READ = """
 const seen = b => b.getClientRects().length
 return [...document.querySelectorAll('button,[role=menuitem]')].find(b => seen(b) && /^(Read aloud)/.test(b.getAttribute('aria-label') || b.textContent.trim())) || null"""
MORE = """return [...document.querySelectorAll('.aui-message-actions-touch button[aria-label]')].filter(b => b.getClientRects().length).pop() || null"""

def run(case):
    (out / case).mkdir()
    with FakeLLMServer(default_text=REPLY, aux=lambda _r: __import__("tests.fakes.fake_llm_provider", fromlist=["Text"]).Text("Library hours")) as llm:
        gw, link, home = boot(case, llm)
        print("gateway up", time.strftime("%T"))
        d = start(browser)
        try:
            d.open(link)
            d.wait("return document.body.innerText.length > 200", 120, "app")
            clear = there = 0
            for _ in range(150):
                clear = clear + 1 if d.js(TOP) else 0
                there += bool(d.js(BOX))
                if clear >= 4 or there > 20: break
                if d.js("return document.body.innerText.includes('Welcome to Hermes')"): d.escape()
                time.sleep(1)
            d.js((here / "hook.js").read_text())
            d.js("window.__blockStream = arguments[0]", "nostream" in case)
            if "deaf" in case: d.js("HTMLMediaElement.prototype.canPlayType = t => /ogg/.test(t) ? '' : 'maybe'")
            time.sleep(2)
            if d.ios: d.capture()
            d.click_js(BOX)
            if d.ios or browser.endswith(":mobile"):
                d.js("document.activeElement.focus(); document.execCommand('insertText', false, 'When does the library open on Saturday?')")
                time.sleep(1)
                d.tap("return [...document.querySelectorAll('button')].filter(b => b.getClientRects().length).find(b => /^send/i.test(b.getAttribute('aria-label') || '') ) || null")
            else:
                d.cmd("POST", d.el(d.js(BOX)) + "/value", {"text": "When does the library open on Saturday?\ue007"})
            d.wait(f"return document.body.innerText.includes({json.dumps(REPLY)})", 60, "reply")
            time.sleep(3)
            if "auto" not in case:
                more = d.js(MORE)
                if more:
                    d.click_js(MORE); time.sleep(1); d.click_js(READ)
                else:
                    d.js(READ.replace("return [", "const b = [", 1).replace("|| null", "; b.closest('[data-slot=aui_msg-actions]').parentElement.parentElement.dispatchEvent(new PointerEvent('pointerover',{bubbles:true}))"))
                    d.click_js(READ)
            samples = []
            shot = False
            for i in range(40 if "stall" not in case else 120):
                time.sleep(.25)
                samples.append(d.js("""const P = window.__probe; return {t: Math.round(performance.now()-P.t0),
                  els: [...P.els].map(e => [(e.src||'').slice(0,18), +e.currentTime.toFixed(2), e.paused]), peak: P.ctxs.map(c => [c.ctx.state, +c.peak.toFixed(3)]),
                  alert: [...document.querySelectorAll('[role=alert],[data-sonner-toast],[data-slot*=toast],[data-slot*=notification]')].map(e => e.innerText.trim()).filter(Boolean)}"""))
                if not shot and (samples[-1]["alert"] or i == 6):
                    d.shot(str(out / case / f"{'notice' if samples[-1]['alert'] else 'playing'}.png")); shot = bool(samples[-1]["alert"])
            r = d.js("""const P = window.__probe; return {ua: navigator.userAgent, events: P.events, errors: P.errors,
              can: new Audio().canPlayType('audio/ogg; codecs="opus"'), speak: P.speak.map(s => ({...s, body: undefined})), body: P.speak.length ? P.speak.at(-1).body : ''}""")
            body = r.pop("body")
            r["samples"] = samples
            r["case"], r["version"] = case, [d.caps.get("browserName"), d.caps.get("browserVersion"), d.caps.get("platformName"), d.caps.get("safari:platformVersion")]
            r["maxTime"] = max([e[1] for s in samples for e in s["els"] if "wav" not in e[0]] or [0])
            # Decode the delivered bytes in the same browser: is what was played non-silent?
            if body.startswith("{") and '"data_url"' in body:
                r["decoded"] = d.js("""const u = arguments[0]; const c = new OfflineAudioContext(1, 8000, 24000); window.__dec = null
                  ;(async () => { try { const a = await c.decodeAudioData(await (await fetch(u)).arrayBuffer()); let p = 0; for (const x of a.getChannelData(0)) p = Math.max(p, Math.abs(x)); window.__dec = {ok: true, duration: a.duration, peak: p} } catch (e) { window.__dec = {ok: false, error: String(e)} } })()""", json.loads(body)["data_url"]) or d.wait("return window.__dec", 10)
            r["alerts"] = sorted({a for s in samples for a in s["alert"]})
            r["streamPeak"] = max([p[1] for s in samples for p in s["peak"]] or [0])
            (out / case / "result.json").write_text(json.dumps(r, indent=1))
            show = {k: r[k] for k in ("case", "version", "can", "maxTime", "streamPeak", "alerts", "speak") } | {"decoded": r.get("decoded"), "errors": r["errors"][-3:]}
            print("RESULT", time.strftime("%T"), json.dumps(show)); [print("  ", e) for e in r["events"]]
        except Exception as e:
            try: d.shot(str(out / case / "fail.png")); print("PAGE", d.js("return document.body.innerText")[:800])
            except Exception: pass
            print("FAILED", case, repr(e)); raise
        finally:
            d.quit()
            try: os.killpg(gw.pid, signal.SIGTERM)
            except PermissionError: gw.terminate()
            try: gw.wait(20)
            except subprocess.TimeoutExpired: os.killpg(gw.pid, signal.SIGKILL)

bad = 0
for c in cases:
    try: run(c)
    except Exception as e: bad = 1; print("case", c, "failed", repr(e))
sys.exit(bad)
