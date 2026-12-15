// Run with Node and playwright-core installed. No wallet or saved data required.
import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const base = process.env.LOOPACT_BASE || 'https://loopact-skill-exchange.vercel.app'
const browser = await chromium.launch({channel: 'chrome'})
try {
  const page = await browser.newPage({viewport:{width:375,height:860}})
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto(base+'/deals.html')
  await page.waitForSelector('#summary b')
  const original = await page.inputValue('#brief')
  await page.fill('#brief', 'I need a logo. I have ₹2000.')
  for (const id of ['save','cash','time']) assert(await page.isDisabled('#'+id))
  await page.click('#undoBrief')
  assert.equal(await page.inputValue('#brief'),original)
  assert(await page.isEnabled('#save'))

  await page.fill('#brief','I need a logo. I have ₹2000.')
  await page.click('#split')
  await page.waitForFunction(()=>!document.querySelector('#save').disabled)
  assert.equal(await page.locator('#tasks .task').count(),1)
  assert.equal(await page.inputValue('[name=cash]'),'2000')

  const linked = await browser.newPage({viewport:{width:375,height:860}})
  linked.on('pageerror', e => errors.push(e.message))
  await linked.goto(base+'/deals.html#brief='+encodeURIComponent('I need a website and a logo. My budget is ₹6000.'))
  await linked.waitForFunction(()=>document.querySelector('[name=cash]').value==='6000')
  assert.equal(await linked.locator('#tasks .task').count(),2)
  assert.equal(await linked.evaluate(()=>document.documentElement.scrollWidth),375)
  assert.deepEqual(errors,[])
  console.log('Brief editing, undo, rebuild and agent draft import passed.')
} finally {
  await browser.close()
}
