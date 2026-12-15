import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:'chrome'})
try{
 const p=await browser.newPage({viewport:{width:375,height:850}})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 if(process.env.PREVIEW)await p.route('**/*',r=>{
  const path=new URL(r.request().url()).pathname
  return /\.(js|css|html)$/.test(path)?r.fulfill({path:'deployment/public'+path}):r.continue()
 })
 await p.goto((process.env.LOOPACT_BASE||'https://loopact-skill-exchange.vercel.app')+'/studio.html')
 const click=name=>p.getByRole('button',{name,exact:true}).click({timeout:6000})
 async function check(text){
  await p.locator('.hour-check').waitFor({timeout:18000})
  assert.match(await p.innerText('.hour-check'),text)
  assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
 await p.fill('#give','Translation')
 await p.fill('#get','Landing page design')
 await p.click('#run')
 await check(/25% less/)
 assert.equal(await p.locator('tbody tr').count(),5)
 await p.locator('#graph [role=button]').last().click()
 await click('Rebalance deal')
 await click('Keep current terms')
 await check(/give 4h and receive 3h/)
 await click('Rebalance deal')
 await click('Reduce my offer to 3h')
 await check(/give 3h and receive 3h/)
 assert.equal(await p.inputValue('#cap'),'3')
 await p.fill('#target','2')
 await p.click('#run')
 await check(/receive 2h/)
 await click('Rebalance deal')
 await click('Request 3h from Kai')
 await check(/Your hours match/)
 await p.selectOption('#size','2')
 await p.click('#run')
 await check(/Your hours match/)
 await p.fill('#cap','2')
 await p.click('#run')
 await check(/50% more/)
 await click('Rebalance deal')
 await click('Increase my offer to 3h')
 await check(/Your hours match/)
 await p.fill('#floor','5')
 assert.equal(await p.locator('.hour-check').count(),0)
 // Simulate signed-in responses without touching a real account.
 const proposal={status:'proposed',effort:[4,3],floor:2,events:[],approved:[],people:[
  {id:'a',name:'Taylor',offer:'Translation',need:'Design'},
  {id:'b',name:'Kim',offer:'Design',need:'Translation'}]}
 let counter
 await p.route('**/api/me',r=>r.fulfill({json:proposal}))
 await p.route('**/api/trade',r=>{
  counter=r.request().postDataJSON()
  return r.fulfill({json:{...proposal,effort:[counter.amount,3]}})
 })
 await p.goto(new URL('/workspace.html#home',p.url()).href)
 await check(/25% less/)
 await click('Counter hours')
 await p.fill('[name=amount]','3')
 await click('Send counteroffer')
 await p.locator('dialog').waitFor({state:'hidden',timeout:6000})
 await check(/Your hours match/)
 assert.equal(counter.action,'adjust')
 assert.equal(counter.incoming,false)
 assert.deepEqual(errors,[])
 console.log('Fairness checks passed')
}finally{await browser.close()}
