const $=s=>document.querySelector(s), dialog=$('dialog'), input=$('input')
let rows=await fetch('demo.json').then(r=>r.json()), category='Todo', saved=false
const marks=new Map(JSON.parse(localStorage.getItem('olfato')||'[]'))
const colors=['#ffd1b7','#d5edc4','#dfd5ff','#bfe6fa','#ffe795','#ffcddd','#ece3ce']
function element(parent,tag,label,click){
 const e=document.createElement(tag)
 if(label)e.textContent=label
 if(click)e.onclick=click
 parent.append(e)
 return e
}
function openStory([cat,source,title,summary,why,url]){
 $('dialog small').textContent=source
 $('dialog h2').textContent=title
 $('dialog p').textContent=summary
 $('dialog b+p').textContent=why
 $('dialog a').href=url
 dialog.showModal()
}
function render(){
 const items=saved?[...marks.values()]:rows
 const cats=[...new Set(items.map(r=>r[0]))]
 $('#filters').replaceChildren()
 for(const label of ['Todo','★ Vale la pena probar',...cats]){
 const b=element($('#filters'),'button',label,()=>{category=label;render()})
 if(label===category)b.className='on'
 }
 $('#saved').className=saved?'on':''
 $('#home').className=saved?'':'on'
 $('#title').textContent=saved?'Guardados':category==='Todo'?'En portada':category
 const grid=$('#grid')
 grid.replaceChildren()
 for(const row of items){
 const [cat,source,title,summary,why,url,trial]=row
 if(category!=='Todo'&&category!==cat&&!(category.startsWith('★')&&trial))continue
 if(!row.slice(0,5).join(' ').toLowerCase().includes(input.value.trim().toLowerCase()))continue
 const card=element(grid,'article'), top=element(card,'div')
 card.style.animationDelay=Math.min(grid.children.length,8)*35+'ms'
 element(top,'small',cat).style.background=colors[cats.indexOf(cat)%colors.length]
 const marked=marks.has(url)
 const b=element(top,'button','',()=>{
 marked?marks.delete(url):marks.set(url,row)
 localStorage.setItem('olfato',JSON.stringify([...marks]))
 render()
 })
 b.ariaLabel=marked?'Quitar de guardados':'Guardar'
 b.innerHTML='<svg width="20" height="22" viewBox="0 0 20 22"><path stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" fill="'+(marked?'#ff925f':'none')+'" d="M3 2H17V20L10 15L3 20Z"/></svg>'
 element(element(card,'h2'),'button',title,()=>openStory(row))
 element(card,'p',summary)
 const bottom=element(card,'div')
 element(bottom,'div',source)
 element(bottom,'button','Leer más →',()=>openStory(row))
 }
 if(!grid.children.length)element(grid,'p',saved&&!items.length?'Usa el marcador de una noticia para guardarla aquí.':'Sin resultados para esta búsqueda.')
}
$('#close').onclick=()=>dialog.close()
$('#search').onclick=()=>{input.hidden=!input.hidden;input.value='';input.focus();render()}
input.oninput=render
for(const id of ['home','saved'])$('#'+id).onclick=()=>{saved=id==='saved';category='Todo';input.value='';render()}
render()
try{
 const config=await fetch('config.json',{cache:'no-store'}).then(r=>r.json())
 if(config.url){
 const [edition]=await fetch(config.url+'/rest/v1/editions?select=day,stories&order=day.desc&limit=1',{headers:{apikey:config.key},cache:'no-store'}).then(r=>r.json())
 if(edition?.stories?.length&&edition.stories.every(r=>Array.isArray(r)&&/^https:\/\//.test(r[5]))){
 rows=edition.stories
 $('#date').textContent='EDICIÓN · '+edition.day.split('-').reverse().join('/')
 render()
 }
 }
}catch{ $('#date').textContent='Sin conexión al radar · Muestra' }
