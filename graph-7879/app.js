const $=id=>document.getElementById(id),esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const colors=['#087e76','#4869c9','#cc731b','#9256be']
const icons=['M3 10L12 3L21 10V21H15V14H9V21H3Z','M3 3H21V21H3Z M12 3V11H21 M3 14H8','M12 2L22 7V17L12 22L2 17V7Z M2 7L12 12L22 7 M12 12V22','M5 3H19V21H5Z M9 8H15 M9 12H15 M9 16H13']
const icon=(i,size)=>'<svg width="'+size+'" height="'+size+'" viewBox="0 0 24 24"><path d="'+icons[i]+'" stroke="white" stroke-width="1.7" stroke-linejoin="round" fill="none"/></svg>'
$('brand').insertAdjacentHTML('afterbegin','<span style="background:#087e76;padding:7px;border-radius:10px;display:flex">'+icon(0,23)+'</span>')
let data=[],nodes=[],root,selected,focus,mode=false,types,scale=1,x=0,y=0,drag
const short=s=>s.split('/').pop()
async function get(key){const r=await fetch('/'+key);if(!r.ok)throw Error();return r.json()}
async function load(){
 $('status').textContent='正在更新…';$('status').className=''
 try{
 const {rows}=await get('graph'), groups=new Map()
 for(const {s,p,v} of rows){if(!groups.has(s))groups.set(s,{uri:s});groups.get(s)[p.endsWith('#type')?'kind':short(p)]=v}
 data=[...groups.values()].filter(r=>r.kind&&r.location)
 if(!data.length)throw Error()
 $('status').textContent='●  Oxigraph 已連線 · '+data.filter(r=>r.markerId).length+' 個原站標記';$('status').className='ok';build()
 }catch(e){$('status').textContent='連線失敗';$('detail').textContent='無法讀取 HomeMatch。請啟動 Oxigraph 並按 ↻ 重試。';$('world').replaceChildren();console.error(e)}
}
let sourceMode='all'
const mediaTypes={gallery:'相簿圖片',videoplay:'影片',pdf:'PDF 文件',popup:'網站',point:'跳轉熱點'}
function asset(r){
 if(!r.assetUrl?.startsWith('https://'))return ''
 return '<p><a target="_blank" rel="noopener noreferrer" href="'+esc(r.assetUrl)+'">開啟'+esc(mediaTypes[r.markerType])+' ↗</a></p>'
}
const ofType=(r,k)=>r.kind.endsWith('/'+k)
function build(){
 if(!data.length)return; const records=data.filter(r=>mode===r.kind.endsWith('/Record')),locs=[...new Set(records.map(r=>r.location))].sort(),prev=$('place').value
 $('place').innerHTML=locs.map(l=>'<option>'+esc(l)+'</option>').join('')
 if(locs.includes(prev))$('place').value=prev
 const loc=$('place').value,rs=records.filter(r=>r.location===loc)
 $('all').className=!mode&&sourceMode==='all'?'active':'';$('sim').className=mode?'active':'';$('real').className=!mode&&sourceMode==='iStaging'?'active':'';$('project').className=!mode&&sourceMode==='project'?'active':''
 types=mode?['模擬房源','空間','物件','紀錄']:['房源','全景場景',sourceMode==='all'?'原站標記':sourceMode==='iStaging'?'原站標籤':'專題標籤','事物／主題']
 $('legend').innerHTML=types.map((t,i)=>'<span style="--c:'+colors[i]+'">'+t+'</span>').join('')
 nodes=[]
 function add(parent,name,r={},key=name){
 let n=parent?.kids.find(k=>k.key===key)
 if(!n){n={parent,name,key,r,id:nodes.length,kids:[],level:parent?parent.level+1:0};nodes.push(n);parent?.kids.push(n)}
 return n}
 root=add(null,loc,{property:rs[0]?.property})
 if(mode)for(const r of rs){
 const a=add(root,r.space||'住宅整體'),b=add(a,r.subject,r,r.subjectId)
 add(b,r.field+' · '+r.value+(r.unit||''),r,r.uri)
 }else{
 for(const r of rs.filter(r=>r.kind.endsWith('/Scene')))add(root,r.name,r,r.scene)
 const index=new Map(rs.map(r=>[r.uri,r]))
 for(const r of rs.filter(r=>ofType(r,'Tag')&&r.origin===(sourceMode==='all'?'iStaging':sourceMode))){
  const a=root.kids.find(n=>n.r.uri===r.inScene),obj=index.get(r.talksAbout)
  if(!a||!obj)continue
  const view={...r,feature:obj.name,evidence:r.description}
  const t=add(a,r.name,view,r.uri)
  add(t,obj.name,{...view,uri:obj.uri},obj.uri)
 }
 if(sourceMode==='all')for(const r of rs.filter(r=>ofType(r,'Media')||ofType(r,'Hotspot'))){
  const room=root.kids.find(n=>n.r.uri===r.inScene),dest=index.get(r.destination)
  if(!room)continue
  const type=mediaTypes[r.markerType]||'媒體',number=room.kids.filter(k=>k.r.markerType===r.markerType).length+1
  const label=type+' '+number,feature=dest?.name||r.name||room.name+'圖片 '+number
  const view={...r,feature,relation:dest?'跳轉至':r.markerType==='videoplay'?'播放':'開啟'}
  const t=add(room,label,view,r.uri)
  add(t,feature,{...view,uri:dest?.uri||r.uri},r.uri)
 }
 }
 $('search').value='';$('hits').replaceChildren()
 document.body.classList.toggle('tour',!mode);map.style.height='';if(!mode){setupTour();return}choose(root.kids.find(n=>n.name==='廚房')||root,true)
}
function choose(n,expand=false){
 if(!mode)return tourChoose(n,expand);selected=n
 if(expand||!visible().includes(n)){focus=n.kids.length?n:n.parent||root;reset()}
 draw()
 const r=n.r,c=colors[n.level],path=[]
 for(let a=n.parent;a;a=a.parent)path.unshift(a)
 const btn=k=>'<button class="row" style="--c:'+colors[k.level]+'" data-go="'+k.id+'"><b>›</b>'+esc(k.name)+'</button>'
 $('detail').innerHTML='<small style="color:'+c+'">● '+types[n.level]+'　 /　'+(mode?'模擬資料':'環景實景')+'</small><h2>'+esc(n.name)+'</h2><small>'+esc([root.r.property,...path.map(p=>p.name)].join(' › '))+'</small>'+
 (r.evidence?'<p>'+esc(r.evidence)+'</p>':'')+(n.level===3?'<p>'+esc(r.conditions)+'</p>':'')+
 (r.source?.startsWith('https://')?'<p><a target="_blank" rel="noopener" href="'+esc(r.source)+'">查看 iStaging 環景 ↗</a></p>':'')+
 (n.kids.length?'<button id="toggle">'+(focus===n&&n.parent?'收合此節點':'展開關聯')+'</button>':'')+
 (n.parent?'<h3>上層節點</h3>'+btn(n.parent):'')+
 (n.kids.length?'<h3>相連的'+types[n.level+1]+' · '+n.kids.length+'</h3>'+n.kids.map(btn).join(''):'')+
 (r.uri&&(n.level===3||!mode)?'<h3>RDF 識別碼</h3><p><small>'+esc(r.uri)+'</small></p>':'')
 $('detail').scrollTop=0
 if($('toggle'))$('toggle').onclick=()=>choose(focus===n&&n.parent?n.parent:n,true)
}
function visible(){return focus?[focus.parent,focus,...focus.kids,...(focus.parent?.kids||[])].filter(Boolean):[]}
function reset(){scale=1;x=y=0;for(const n of nodes)delete n.pos;transform()}
function transform(){$('world').setAttribute('transform','translate('+x+' '+y+') scale('+scale+')')}
function draw(){if(!mode)return tourDraw();
 const left=focus.parent||focus,mid=left.kids,right=focus===left?[]:focus.kids
 let lines='',dots=''
 function plot(n,a,b,size,side){
 const [u,v]=n.pos||[a,b];n.xy=[u,v]
 const c=colors[n.level],active=n===selected
 if(n!==left){
 const [px,py]=n.parent.xy,half=(px+u)/2
 lines+='<path d="M'+px+' '+py+' C'+half+' '+py+' '+half+' '+v+' '+u+' '+v+'" fill="none" stroke="'+(n===focus||active?c:'#b7cbd5')+'" stroke-width="'+(n===focus||active?3:1.8)+'"/>'
 }
 const text=n.name.length>16?n.name.slice(0,15)+'…':n.name
 dots+='<g data-id="'+n.id+'" transform="translate('+u+' '+v+')"><title>'+esc(n.name)+'</title>'+
 (active?'<circle r="'+(size+9)+'" fill="'+c+'" fill-opacity=".12" stroke="'+c+'" stroke-opacity=".4"/>':'')+
 '<circle r="'+size+'" fill="'+c+'" stroke="white" stroke-width="2"/><g transform="translate('+(-size*.55)+' '+(-size*.55)+')">'+icon(n.level,size*1.1)+'</g>'+
 '<text font-size="'+(side?16:19)+'" text-anchor="'+(side?'start':'middle')+'" x="'+(side?size+12:0)+'" y="'+(side?6:size+27)+'">'+esc(text)+'</text></g>'
 }
 let height=Math.max(680,mid.length*55+135,right.length*50+130)
 const at=(i,list,gap)=>height/2+(i-(list.length-1)/2)*Math.min(gap,(height-150)/list.length)
 $('map').setAttribute('viewBox','0 0 960 '+height)
 plot(left,147,height/2,43,false)
 mid.forEach((n,i)=>plot(n,focus===left?495:mid.length>5?340:415,at(i,mid,150),mid.length>5?19:n===focus?33:26,mid.length>5))
 right.forEach((n,i)=>plot(n,655,at(i,right,93),20,true))
 $('world').innerHTML=lines+dots
}
$('detail').onclick=e=>{const b=e.target.closest('[data-go]');if(b)choose(nodes[b.dataset.go],true)}
$('place').onchange=build
$('sim').onclick=()=>{mode=true;build()}
$('all').onclick=()=>{mode=false;sourceMode='all';build()}
$('real').onclick=()=>{mode=false;sourceMode='iStaging';build()}
$('project').onclick=()=>{mode=false;sourceMode='project';build()}
$('refresh').onclick=load
$('search').oninput=e=>{
 const q=e.target.value.trim().toLowerCase()
 $('hits').innerHTML=q?nodes.filter(n=>[n.name,n.r.evidence,n.r.conditions,n.r.id,n.r.markerId,n.r.category,n.r.markerType].join(' ').toLowerCase().includes(q)).map(n=>'<button data-go="'+n.id+'">'+esc(n.name)+'<br><small>'+esc(n.parent?.name||'')+' · '+types[n.level]+'</small></button>').join('')||'<p>目前房源與分類無符合項目</p>':''
}
$('hits').onclick=e=>{const b=e.target.closest('button');if(b){choose(nodes[b.dataset.go],true);$('hits').replaceChildren();$('search').value=''}}
document.addEventListener('click',e=>{if(!e.target.closest('.find'))$('hits').replaceChildren()})
const map=$('map'),point=e=>new DOMPoint(e.clientX,e.clientY).matrixTransform(map.getScreenCTM().inverse())
map.onpointerdown=e=>{
 const n=nodes[e.target.closest('[data-id]')?.dataset.id]
 drag={n,start:point(e),base:n?n.xy:[x,y]};map.setPointerCapture(e.pointerId)
}
map.onpointermove=e=>{
 if(!drag)return
 const p=point(e),{start,base,n}=drag,dx=p.x-start.x,dy=p.y-start.y
 if(Math.abs(dx)+Math.abs(dy)<5)return
 drag.moved=true
 if(n){n.pos=[base[0]+dx/scale,base[1]+dy/scale];draw()}else{x=base[0]+dx;y=base[1]+dy;transform()}
}
let last,time
map.onpointerup=()=>{if(drag?.n&&!drag.moved){const n=drag.n;choose(n,last===n&&Date.now()-time<450);last=n;time=Date.now()}drag=null}
map.onpointercancel=()=>drag=null
function zoom(k,p={x:480,y:map.viewBox.baseVal.height/2}){const next=Math.max(.35,Math.min(8,scale*k));x=p.x-(p.x-x)*next/scale;y=p.y-(p.y-y)*next/scale;scale=next;transform()}
map.onwheel=e=>{e.preventDefault();zoom(e.deltaY<0?1.15:1/1.15,point(e))}
$('plus').onclick=()=>zoom(1.25);$('minus').onclick=()=>zoom(.8);$('fit').onclick=()=>{reset();draw()}
async function run(){
 const key=$('preset').value
 $('results').textContent='查詢中…';$('code').textContent=''
 try{const {query,rows}=await get(key);if(key!==$('preset').value)return
 $('code').textContent=query
 $('results').innerHTML='共 '+rows.length+' 筆'+(rows.length>100?'，顯示前 100 筆':'')+'<table><tr>'+Object.keys(rows[0]||{}).map(k=>'<th>'+esc(k)+'</th>').join('')+'</tr>'+rows.slice(0,100).map(r=>'<tr>'+Object.values(r).map(v=>'<td>'+esc(v)+'</td>').join('')+'</tr>').join('')+'</table>'
 }catch{$('results').textContent='查詢失敗，請確認 Oxigraph 已啟動。'}
}
$('query').onclick=()=>{$('modal').showModal();run()};$('close').onclick=()=>$('modal').close();$('preset').onchange=$('run').onclick=run

const palette=['','#19375e','#f69bc2','#a0abb9']
let routes,only
function setupTour(){
 routes={}
 for(const r of root.kids){
  r.links=data.filter(h=>ofType(h,'Hotspot')&&h.inScene===r.r.uri).map(h=>root.kids.find(k=>k.r.uri===h.destination)).filter(Boolean)
  routes[r.key]=r.links.map(d=>d.key)
  r.media=data.filter(h=>ofType(h,'Media')&&h.inScene===r.r.uri)
 }
 const room=(sourceMode==='all'&&root.kids.find(n=>n.name==='接待廳'))||root.kids.find(n=>n.name==='廚房')||root.kids[0]
 only=nodes.length>35?room:null
 reset();tourChoose(room)
}
function roomOf(n){while(n.level>1)n=n.parent;return n}
function tourChoose(n,expand=false){
 if(!n||!n.level)n=root.kids[0]
 if(!n)return
 const room=roomOf(n)
 if(expand||only&&only!==room){
 only=expand&&only===room&&n===room?null:room;reset()
 }
 selected=n;tourDraw()
 const r=n.r
 const go=k=>'<button class="row" style="--c:'+(k.r.destination?'#57baa3':k.r.assetUrl?'#efb84f':palette[k.level])+'" data-go="'+k.id+'"><b>›</b>'+esc(k.name)+(k.level===2?'　'+esc(k.r.feature):'')+'</button>'
 $('detail').innerHTML='<small>'+esc(root.name)+'　/　'+types[n.level]+'</small><h2>'+esc(n.name)+'</h2><small>'+esc(room.r.scene)+' · '+esc(room.name)+'</small>'+
 (n.level>1?'<p><strong>'+esc(r.feature)+'</strong><br>'+esc(r.evidence)+'</p>':'')+
 asset(r)+(r.destination?go(root.kids.find(k=>k.r.uri===r.destination)):'')+
 (r.category?'<p>分類 · '+esc(r.category)+'</p>':'')+
 (r.markerId?'<details><summary>原站標記資訊</summary><small>'+esc(r.markerType)+' · '+esc(r.markerId)+'<br>XYZ　'+[r.x,r.y,r.z].map(v=>Number(v).toFixed(2)).join(' / ')+'</small></details>':'')+
 (room.r.source?.startsWith('https://')?'<p><a href="'+esc(room.r.source)+'" target="_blank" rel="noopener">查看 iStaging 環景 ↗</a></p>':'')+
 '<button id="toggle">'+(only?'顯示全部場景':'聚焦此場景')+'</button>'+
 (n.level>1?'<h3>所屬場景</h3>'+go(room):'')+
 '<h3>'+types[2]+' · '+room.kids.length+'</h3>'+room.kids.map(go).join('')+
 '<p><small>'+(sourceMode!=='project'?'未命名圖片按場景編號。標籤採用原站名稱，主題取自說明。大雅報修系統為依描述歸納的名稱。':'專題標籤依環景觀察自行命名。')+'</small></p>'+
 '<h3 id="links">跳轉熱點 · '+room.links.length+'</h3>'+room.links.map((k,i)=>'<button class="row" data-go="'+k.id+'">熱點 '+(i+1)+' → '+esc(k.name)+'</button>').join('')+
 (room.media.length&&sourceMode!=='all'?'<h3>多媒體 · '+room.media.length+'</h3>'+room.media.map(m=>'<p>'+esc(m.name||'未命名')+' · '+esc(m.markerType)+'</p>'+asset(m)).join(''):'')+
 '<h3>來源 RDF</h3><small>'+esc(r.uri)+'</small>'
 $('detail').scrollTop=0
 $('toggle').onclick=()=>{only=only?null:room;reset();tourChoose(room)}
 }
function tourDraw(){
 const rooms=root.kids,shown=only?[only]:rooms
 const count=shown.reduce((a,r)=>a+r.kids.length,0)
 const H=Math.max(680,140+count*48+shown.length*22)
 map.setAttribute('viewBox','0 0 960 '+H)
 $('legend').innerHTML='<span style="--c:#19375e">場景 Rooms</span><span style="--c:#f69bc2">標籤</span>'+(sourceMode==='all'?'<span style="--c:#efb84f">媒體</span><span style="--c:#57baa3">熱點</span>':'')+'<span style="--c:#a0abb9">對象</span><button id="allTags">'+(only?'全部場景':'聚焦場景')+'</button><button id="editRoutes">'+'→ 原站熱點'+'</button>'
 $('editRoutes').onclick=()=>{$('links').scrollIntoView({block:'center',behavior:'smooth'})}
 $('allTags').onclick=()=>$('toggle').click()
 let lines='<defs><marker id="tip" markerWidth="9" markerHeight="9" refX="8" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#536a83"/></marker></defs>',shapes=''
 const txt=(x,y,s,cls='',size=16)=>'<text class="'+cls+'" text-anchor="middle" x="'+x+'" y="'+y+'" font-size="'+size+'">'+esc(s)+'</text>'
 function box(n,a,b){
 const [u,v]=n.pos||[a,b];n.xy=[u,v]
 const l=n.level,active=n===selected,edge=active?'#008579':['','#19375e','#e486af','#adb7c4'][l]
 const fill=l===2&&n.r.relation?(n.r.destination?'#bcecdf':'#ffe6ae'):['','#19375e','#fbd0e1','#e7ebef'][l]
 const w=[0,80,82,109][l],h=[0,32,16,20][l]
 shapes+='<g data-id="'+n.id+'" transform="translate('+u+' '+v+')"><title>'+esc(n.r.evidence||n.name)+'</title>'+
 (l===3?'<ellipse rx="109" ry="20"':'<rect x="'+(-w)+'" y="'+(-h)+'" width="'+w*2+'" height="'+h*2+'" rx="5"')+
 ' fill="'+fill+'" stroke="'+(l===2&&n.r.relation&&!active?(n.r.destination?'#54b59f':'#dfa954'):edge)+'" stroke-width="'+(active?3.5:1.3)+'"/>'+
 (l===1?txt(0,-9,n.r.scene,'white num')+txt(0,15,n.name,'white',19):txt(0,5,n.name.length>13?n.name.slice(0,12)+'…':n.name,l===2&&!n.r.relation?'pink':'',15))+'</g>'
 }
 const gap=(H-140-shown.length*22)/Math.max(1,count)
 let cursor=80
 rooms.forEach((r,i)=>{
 const center=only?80+(H-140)*(i+.5)/rooms.length:cursor+gap*r.kids.length/2
 box(r,167,center)
 if(only&&r!==only)return
 r.kids.forEach(t=>{
 const thing=t.kids[0],cy=cursor+gap/2
 box(t,450,cy);box(thing,808,cy)
 const [u,v]=r.xy,[a,b]=t.xy,[c,d]=thing.xy
 lines+='<path d="M'+(u+80)+' '+v+' C'+(u+150)+' '+v+' '+(a-120)+' '+b+' '+(a-82)+' '+b+'" stroke="#9cabbf" fill="none" stroke-width="1.6"/>'
 lines+='<path d="M'+(a+82)+' '+b+' L'+(c-109)+' '+d+'" stroke="#536a83" stroke-width="1.5" marker-end="url(#tip)"/>'+txt((a+c-27)/2,(b+d)/2-5,t.r.relation||'介紹 talks about','edgeLabel')
 cursor+=gap
 });cursor+=22
 })
 rooms.forEach((r,i)=>{
 const targets=rooms.filter(k=>routes[r.key].includes(k.key))
 for(const k of targets){
 const [u,v]=r.xy,[a,b]=k.xy,dy=Math.sign(b-v)||1,adj=Math.abs(i-rooms.indexOf(k))===1
 const shift=routes?dy*18:0
 const lane=64-i*12
 const path=adj?'M'+(u+shift)+' '+(v+32*dy)+' L'+(a+shift)+' '+(b-32*dy):'M'+(u-80)+' '+v+' H'+lane+' V'+b+' H'+(a-80)
 lines+='<path d="'+path+'" fill="none" stroke="#536a83" stroke-width="1.8" '+(routes?'':'stroke-dasharray="5 5"')+' marker-end="url(#tip)"/>'
 if(adj&&(!routes||dy>0||!routes[k.key]?.includes(r.key)))lines+=txt((u+a)/2-38,(v+b)/2+4,'熱點','edgeLabel')
 }
 })
 $('world').innerHTML=lines+shapes
}
load()


