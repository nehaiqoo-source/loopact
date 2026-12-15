// Each person receives the previous person's contribution in the loop.
export function hourCheck(people, effort) {
 const give=effort[0], get=effort.at(-1), delta=get-give
 const panel=document.createElement('article')
 panel.className='hour-check'+(delta?' uneven':'')
 const title=document.createElement('b')
 title.textContent=delta?'Uneven hours':'Your hours match'
 const summary=document.createElement('p')
 summary.textContent='You give '+give+'h and receive '+get+'h.'
 if(delta){
  const percent=Number((100*Math.abs(delta)/give).toFixed(1))
  summary.textContent+=' You receive '+percent+'% '+(delta<0?'less':'more')+' time than you give.'
 }
 const note=document.createElement('small')
 note.textContent='Hours alone don’t measure value. Compare the scope and skills before agreeing.'
 const table=document.createElement('table')
 table.innerHTML='<caption>Hours by participant</caption><thead><tr><th>Person</th><th>Gives</th><th>Gets</th><th>Net</th></tr></thead>'
 const body=table.createTBody()
 people.forEach((person,i)=>{
  const row=body.insertRow(), incoming=effort.at(i-1), diff=incoming-effort[i]
  const name=document.createElement('th')
  name.scope='row'
  name.textContent=i?person.name:'You'
  row.append(name)
  for(const value of [effort[i]+'h',incoming+'h',(diff>0?'+':'')+diff+'h'])row.insertCell().textContent=value
 })
 panel.append(title,summary,table,note)
 return panel
}
