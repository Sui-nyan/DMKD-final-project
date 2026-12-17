const {execFileSync}=require('node:child_process')
const fs=require('node:fs')
const path=require('node:path')
const port=Number(process.env.OXI_PORT||7878)
const name='homematch-oxigraph'+(port===7878?'':'-'+port)
const url='http://127.0.0.1:'+port
const image='ghcr.io/oxigraph/oxigraph@sha256:85b1102114e7d6d234fe893adad291c6dfa2fb0967fe95c4761bf9d54b430f19'
const docker=(...args)=>execFileSync('docker',args,{encoding:'utf8',stdio:['ignore','pipe','inherit']}).trim()
async function request(endpoint,body,type){
 const r=await fetch(url+endpoint,{method:'POST',headers:{'Content-Type':type,'Accept':'*/*'},body,signal:AbortSignal.timeout(20000)})
 if(!r.ok)throw Error('Oxigraph HTTP '+r.status)
 return r
}
async function count(){
 const r=await fetch(url+'/query?query='+encodeURIComponent('SELECT (COUNT(*) AS ?n) WHERE {?s ?p ?o}'),{headers:{Accept:'application/sparql-results+json'},signal:AbortSignal.timeout(3000)})
 return Number((await r.json()).results.bindings[0].n.value)
}
async function start(){
 if(!Number.isInteger(port)||port<1024||port>65535)throw Error('Invalid port')
 if(!docker('ps','-a','--format','{{.Names}}').split(/\r?\n/).includes(name)){
  console.log('Creating '+name)
  docker('run','-d','--name',name,'-p','127.0.0.1:'+port+':7878','-v',name+'-data:/data',image,'serve','--location','/data','--bind','0.0.0.0:7878')
 }else{
  if(!docker('inspect','-f','{{.Config.Image}}',name).startsWith('ghcr.io/oxigraph/oxigraph'))throw Error('Unexpected container '+name)
  docker('start',name)
 }
 if(!docker('port',name,'7878/tcp').split(/\r?\n/).includes('127.0.0.1:'+port))throw Error('Unexpected port mapping')
 let n
 for(let i=0;i<45;i++){
  try{n=await count();break}catch{await new Promise(r=>setTimeout(r,1000))}
 }
 if(n===undefined)throw Error('Oxigraph did not start')
 if(n===0){
  const ttl=['HomeMatch.ttl','iStaging.ttl'].map(f=>fs.readFileSync(path.join(__dirname,'oxigraph-7878',f),'utf8')).join('\n')
  await request('/store?default',ttl,'text/turtle')
  n=await count()
  if(n!==7783)throw Error('Unexpected triple count: '+n)
 }else console.log('Existing database preserved. Import skipped.')
 console.log('Oxigraph: '+url+'  Triples: '+n)
 if(process.argv.includes('--db-only'))return
 const ui='http://127.0.0.1:'+Number(process.env.GRAPH_PORT||7879)
 const live=await fetch(ui+'/graph',{signal:AbortSignal.timeout(3000)}).then(r=>r.json()).catch(()=>null)
 if(!live?.rows)require('./graph-7879/server.cjs')
 console.log('HomeMatch: '+ui)
}
start().catch(e=>{console.error(e.message);process.exitCode=1})
