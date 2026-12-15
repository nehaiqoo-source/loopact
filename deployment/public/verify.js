'use strict'
const el = id => document.getElementById(id)
const key = 'loopact.delivery.latest'
const units = v => Number(v.toFixed(3)) + 's'
let file, busy = false

function show(state, title, reason, expected, measured) {
  el('report').dataset.state = state
  el('status').textContent = title
  el('reason').textContent = reason
  el('target').textContent = expected ? units(expected) : '—'
  el('actual').textContent = measured != null ? units(measured) : '—'
  const scale = Math.max(expected || 0, measured || 0, 1)
  el('goal').style.width = (expected || 0) * 100 / scale + '%'
  el('bar').style.width = state === 'busy' ? '30%' : (measured || 0) * 100 / scale + '%'
  el('details').hidden = true
  el('note').hidden = false
}
function reset() {
  const target = el('seconds').validity.valid ? Number(el('seconds').value) : 0
  show('', file ? 'Ready to verify' : 'Waiting for video', file ? 'Verify delivery to check this file and save the report.' : 'Choose an MP4 to check its duration and resolution.', target)
}
function choose(next) {
  if (busy) return
  el('consent').checked = false
  file = next
  const invalid = file && (!/\.mp4$/i.test(file.name) || !file.size || file.size > 3*1024*1024)
  if (invalid) {
    file = null
    el('file').value = ''
  }
  el('fileName').textContent = file ? file.name : 'Choose an MP4 or drop it here'
  el('size').textContent = file ? (file.size/1048576).toFixed(2)+' MB · Click to replace' : 'Up to 3 MB · Use non-sensitive footage'
  reset()
  if (invalid) show('error','Choose another file','Select a non-empty MP4 up to 3 MB.')
}
el('file').onchange = e => choose(e.target.files[0])
el('seconds').oninput = reset
el('drop').ondragover = e => {e.preventDefault();el('drop').classList.add('over')}
el('drop').ondragleave = () => el('drop').classList.remove('over')
el('drop').ondrop = e => {
  e.preventDefault()
  el('drop').classList.remove('over')
  if (busy || !e.dataTransfer.files.length) return
  el('file').files = e.dataTransfer.files
  choose(e.dataTransfer.files[0])
}
function display(r) {
  const expected = Number(r.expected_seconds)
  const duration = r.duration == null ? null : Number(r.duration)
  if (!['pass','revision','unverified'].includes(r.status) || !(expected>0) ||
      (duration != null && !Number.isFinite(duration))) throw Error('Incomplete report. Retry the check.')
  const diff = duration - expected
  let label = {pass:'Duration verified', revision:'Revision needed', unverified:'Unable to verify'}[r.status]
  if (r.status === 'revision' && duration != null && diff !== 0) {
    label = units(Math.abs(diff)) + (diff < 0 ? ' too short' : ' too long')
  }
  show(r.status,label,r.reason || '',expected,duration)
  el('note').hidden=true
  el('engine').textContent=r.engine
  el('details').hidden=false
  el('copy').hidden=!r.report_id
  if(!r.report_id){
    el('note').hidden=false
    el('note').textContent='Archil storage unavailable. This result was not saved.'
  }
  el('resolution').textContent = (r.status==='revision' ? 'Revision needed · ' : '') + (r.width && r.height ? r.width+' × '+r.height+' px' : 'Resolution unavailable')
  el('identifier').textContent = r.report_id || 'Not saved'
  el('hash').textContent = r.sha256 || 'Unavailable'
  el('reportId').value = r.report_id || ''
  el('copy').textContent='Copy'
  if(r.report_id)try { localStorage.setItem(key,r.report_id) } catch { el('memory').textContent='Copy the report ID to keep it.' }
}
async function run(upload) {
  if (busy) return
  const seconds = Number(el('seconds').value)
  const id = el('reportId').value.trim()
  if (upload && (!file || !el('consent').checked || !el('seconds').validity.valid)) return
  if (!upload && !id) return
  busy = el('controls').disabled = el('retrieve').disabled = el('reportId').disabled = true
  show('busy', upload ? 'Checking delivery…' : 'Opening report…', upload ? 'Reading MP4 metadata and checking the agreed length.' : 'Looking up the saved report ID.',upload ? seconds : null)
  if (matchMedia('(max-width:760px)').matches) el('report').scrollIntoView({block:'nearest'})
  const controller = new AbortController()
  const timer = setTimeout(()=>controller.abort(),60000)
  try {
    const response = await fetch('/api/verify?' + (upload ? 'seconds='+seconds : 'id='+encodeURIComponent(id)), {
      method: upload ? 'POST' : 'GET', cache:'no-store', signal:controller.signal,
      ...(upload ? {headers:{'Content-Type':'video/mp4'}, body:file} : {})
    })
    const data = await response.json().catch(()=>null)
    if (!response.ok || !data || data.error) throw Error(data?.error || 'The verification service is unavailable. Please try again.')
    display(data)
  } catch(e) {
    show('error',upload?'Check unavailable':'Report unavailable',e.name==='AbortError' ? 'The service took too long to reply.' : e.message)
  } finally {
    clearTimeout(timer)
    busy = el('controls').disabled = el('retrieve').disabled = el('reportId').disabled = false
  }
}
el('upload').onsubmit = e => { e.preventDefault();run(true) }
el('lookup').onsubmit = e => { e.preventDefault();run(false) }
el('copy').onclick = async () => {
  try {await navigator.clipboard.writeText(el('identifier').textContent);el('copy').textContent = 'Copied'}
  catch {el('reportId').select();el('copy').textContent='Select & copy'}
}
try { el('reportId').value = localStorage.getItem(key) || '' } catch { el('memory').textContent='Copy your report ID to keep it.' }
