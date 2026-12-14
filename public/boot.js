if(location.hash)import('./member.js')
else import('./app.js')
window.addEventListener('hashchange',()=>location.reload())
