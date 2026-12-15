import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'

const browser=await chromium.launch({channel:'chrome'})
try{
 const page=await browser.newPage()
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 if(process.env.PREVIEW)await page.route('**/*',r=>{
  const path=new URL(r.request().url()).pathname
  return /\.(js|css|html)$/.test(path)?r.fulfill({path:'deployment/public'+path}):r.continue()
 })
 await page.goto((process.env.LOOPACT_BASE||'https://loopact-skill-exchange.vercel.app')+'/studio.html')
 for(const width of [320,375,768,851,1440]){
  await page.setViewportSize({width,height:850})
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
 await page.selectOption('#size','2')
 await page.fill('#give','Translation')
 await page.fill('#get','Design')
 await page.fill('#h1','7')
 await page.fill('#cap','')
 const sample=page.locator('#sample')
 await sample.click()
 await page.waitForSelector('.hour-check',{timeout:25000})
 assert.equal(await page.locator('tbody tr').count(),5)
 assert.match(await page.innerText('#result'),/give 4h and receive 3h/)
 await page.setViewportSize({width:375,height:850})
 await sample.click()
 await page.waitForSelector('.hour-check',{timeout:25000})
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await page.click('#restore')
 for(const [id,value] of Object.entries({size:'2',give:'Translation',get:'Design',s1:'Design',h1:'7',cap:''})){
  assert.equal(await page.inputValue('#'+id),value)
 }
 assert.equal(await page.innerText('#stage'),'Draft')
 assert.deepEqual(errors,[])
 console.log('Sample negotiation and draft restoration passed')
}finally{await browser.close()}
