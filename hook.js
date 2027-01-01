
if (!window.__probe) {
  const P = window.__probe = {events: [], speak: [], sockets: [], ctxs: [], els: new Set(), t0: performance.now(), errors: []}
  const now = () => Math.round(performance.now() - P.t0)
  const log = (...a) => P.events.push([now(), ...a])
  const connect = AudioNode.prototype.connect
  AudioNode.prototype.connect = function (to, ...rest) {
    if (to === this.context.destination && !this.__tap) {
      const an = this.context.createAnalyser(); an.fftSize = 2048; an.__tap = true
      connect.call(this, an); P.ctxs.push({ctx: this.context, an, peak: 0})
    }
    return connect.call(this, to, ...rest)
  }
  const play = HTMLMediaElement.prototype.play
  HTMLMediaElement.prototype.play = function () {
    const el = this
    if (!P.els.has(el)) {
      P.els.add(el)
      for (const e of ['error', 'playing', 'ended', 'stalled', 'loadedmetadata', 'pause'])
        el.addEventListener(e, () => log('el.' + e, (el.src || '').slice(0, 22), e === 'error' ? (el.error ? el.error.code + ' ' + el.error.message : 'none') : +el.currentTime.toFixed(2)))
    }
    const what = (el.src || '').slice(0, 22)
    log('play()', what)
    const r = play.call(el)
    r.then(() => log('play resolved', what), e => log('play rejected', what, String(e)))
    return r
  }
  const f = window.fetch
  window.fetch = async function (i, init) {
    const url = typeof i === 'string' ? i : i.url || String(i)
    const r = await f.apply(this, arguments)
    if (url.includes('/api/audio/speak')) {
      const body = await r.clone().text()
      P.speak.push({t: now(), status: r.status, request: init && init.body, head: body.slice(0, 60), body})
      log('POST speak', r.status, body.slice(0, 50))
    }
    return r
  }
  const WS = window.WebSocket
  window.WebSocket = new Proxy(WS, {construct (T, a) {
    const url = String(a[0])
    if (url.includes('speak-stream')) {
      if (window.__blockStream) { log('speak-stream blocked'); a[0] = url.replace('speak-stream', 'no-such-stream') }
      const ws = new T(...a); let bytes = 0
      ws.addEventListener('message', e => { if (typeof e.data === 'string') log('stream frame', e.data.slice(0, 200)); else { if (!bytes) log('stream pcm'); bytes += e.data.byteLength || e.data.size } })
      ws.addEventListener('close', e => log('stream close', e.code, bytes))
      return ws
    }
    return new T(...a)
  }})
  const buf = new Float32Array(2048)
  setInterval(() => { for (const c of P.ctxs) { c.an.getFloatTimeDomainData(buf); for (const x of buf) c.peak = Math.max(c.peak, Math.abs(x)) } }, 40)
  for (const k of ['warn', 'error']) { const o = console[k]; console[k] = (...a) => { P.errors.push(a.map(String).join(' ').slice(0, 300)); o.apply(console, a) } }
}
