// play.py adds this file to the game's page, and it does four things:
//   1. tells the game this is a practice run, so it starts on your island every time
//   2. reloads the game when you save a file, and when your map in MAPVIS is a newer one when you come back to this page
//   3. sends what your island prints and what goes wrong in it to play.py for the terminal,
//      and shows what went wrong on top of the game
//   4. tells the game how much of a first island works, and the game shows it in the corner
(function () {
  if (window.__blhsPlay) return
  // 1. the game looks for this before it does anything else
  window.__blhsPlay = true

  let stamp = null
  let turn = null

  // the box over the game that says what's wrong
  let box = null
  function show(errors) {
    if (box) box.remove()
    box = null
    if (!errors || !errors.length) return
    if (!document.body) return void setTimeout(() => show(errors), 50)
    box = document.createElement('div')
    box.id = 'play-errors'
    box.className = 'kit-card'
    box.setAttribute('role', 'alert')
    box.style.cssText = 'position:fixed;z-index:99999;left:50%;top:3.5rem;transform:translateX(-50%);' +
      'width:max-content;max-width:min(40rem,calc(100vw - 2rem));max-height:50vh;overflow:auto;' +
      'padding:.2rem .5rem;font:var(--type)/1.4 var(--kit-face-body)'
    errors.forEach((e, i) => {
      const said = document.createElement('div')
      if (i) said.style.marginTop = '.6rem'
      // in the game's letters () looks just like a zero, so there's a little room between them here
      said.textContent = e.say.replace(/\(\)/g, '(\u00a0)')
      box.append(said)
      if (!e.code) return
      const code = document.createElement('code')
      code.style.cssText = 'display:block;margin-top:.2rem;color:var(--kit-alarm);white-space:pre-wrap;font-family:Consolas,Menlo,monospace'
      code.textContent = e.code
      box.append(code)
    })
    document.body.append(box)
  }

  // 3. the game says every print() and every mistake in the order they happened, and they go
  // to play.py in that order too
  const waiting = []
  let sending = false
  window.addEventListener('island-news', (e) => {
    // this tells the game somebody is listening, so it doesn't have to say it by itself
    e.preventDefault()
    waiting.push(e.detail)
    if (waiting.length > 500) waiting.shift()
    send()
  })
  async function send() {
    if (sending) return
    sending = true
    while (waiting.length) {
      const news = waiting.splice(0, 100)
      try {
        const answer = await fetch('/_play/log', { method: 'POST', body: JSON.stringify({ stamp, news }) })
        show((await answer.json()).errors)
      } catch (e) { /* play.py isn't running, so there's nobody to tell */ }
    }
    sending = false
  }

  // 4. the game may not be listening yet, so it can also find them on the window
  function tell(works) {
    if (!works || works === window.__blhsWorks) return
    window.__blhsWorks = works
    window.dispatchEvent(new Event('island-works'))
  }

  // 2. somebody who was on another page may have changed their map in MAPVIS, so play.py looks when they come back
  let away = false
  function left() { away = true }
  function back() {
    if (!away || document.visibilityState === 'hidden') return
    away = false
    fetch('/_play/back', { method: 'POST' }).catch(() => { /* play.py isn't running */ })
  }
  window.addEventListener('blur', left)
  window.addEventListener('focus', back)
  document.addEventListener('visibilitychange', () => { document.visibilityState === 'hidden' ? left() : back() })

  // 2. ask play.py a few times a second if something is new, and reload if it is
  async function check() {
    try {
      const state = await (await fetch(stamp === null ? '/_play/state?fresh=1' : '/_play/state', { cache: 'no-store' })).json()
      if (state.stamp === (stamp ?? state.stamp)) tell(state.works)
      if (stamp === null) {
        stamp = state.stamp
        turn = state.turn
        show(state.errors)
      } else if (state.stamp !== stamp) {
        // the same island comes back in the school year you were trying
        const year = new URLSearchParams(location.search).get('year')
        location.replace(state.turn === turn && year ? '/?year=' + year : '/')
        return
      }
    } catch (e) { /* play.py isn't running, so there's nothing to do until it's back */ }
    setTimeout(check, 700)
  }
  check()
})()
