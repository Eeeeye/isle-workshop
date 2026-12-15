;(() => {
  const form = document.querySelector('#ask')
  const output = document.querySelector('#response')
  const send = form.querySelector('button')
  const fragment = window.location.hash
  const token = () =>
    Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join(
      '',
    )
  const local =
    ['localhost', '127.0.0.1', 'workshop'].includes(location.hostname) &&
    location.pathname.replace(/index\.html$/, '') === '/show/' + form.dataset.industry + '/' + form.dataset.lang + '/'
  if (!local) {
    send.disabled = true
    output.textContent = form.dataset.offline
    return
  }
  send.disabled = false
  const campaign = new URLSearchParams(location.search).get('via')
  const channel = ['search', 'show', 'partner'].includes(campaign) ? campaign : 'direct'
  for (const a of document.querySelectorAll('[hreflang].language')) {
    const url = new URL(a.href)
    if (channel !== 'direct') url.searchParams.set('via', channel)
    a.href = url.href + (fragment === '#ask' ? fragment : '')
  }
  let requestId = token()
  let busy = false
  form.addEventListener('input', () => {
    if (busy) return
    requestId = token()
    output.textContent = ''
  })
  form.addEventListener('submit', async (ev) => {
    ev.preventDefault()
    if (busy || !form.reportValidity()) return
    busy = true
    const payload = Object.fromEntries(new FormData(form))
    const fields = form.querySelector('fieldset')
    fields.disabled = true
    send.disabled = true
    output.textContent = '…'
    try {
      const response = await fetch('/api/desks/' + form.dataset.industry + '/inquiries', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        redirect: 'error',
        body: JSON.stringify({
          ...payload,
          quantity: Number(payload.quantity),
          consent: payload.consent === 'yes',
          token: requestId,
          lang: form.dataset.lang,
          version: form.dataset.version,
          channel,
        }),
      })
      if (!response.ok) throw Error('check')
      const receipt = await response.json()
      output.textContent = form.dataset.success + ' · ' + receipt.id
      output.focus()
      form.reset()
      requestId = token()
    } catch {
      output.textContent = form.dataset.failure
      output.focus()
    } finally {
      busy = false
      fields.disabled = false
      send.disabled = false
    }
  })
})()
