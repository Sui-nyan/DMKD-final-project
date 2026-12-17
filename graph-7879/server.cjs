const http=require('node:http'),fs=require('node:fs')
process.chdir(__dirname)
const port=Number(process.env.GRAPH_PORT||7879), dbPort=Number(process.env.OXI_PORT||7878)
const queries={graph:'PREFIX hm: <https://example.org/homematch/>\nSELECT ?s ?p ?v WHERE { ?s hm:property ?id ; ?p ?v . } ORDER BY ?s ?p',counts:fs.readFileSync('../oxigraph-7878/counts.rq','utf8'),kitchen:fs.readFileSync('../oxigraph-7878/kitchen.rq','utf8')}
http.createServer(async(req,res)=>{
 const send=(n,type,data)=>{res.writeHead(n,{'Content-Type':type+'; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'});res.end(data)}
 if(!['localhost:'+port,'127.0.0.1:'+port].includes(req.headers.host)||req.method!=='GET')return send(403,'text/plain','Forbidden')
 try{
 const key=req.url.slice(1)
 if(Object.hasOwn(queries,key)){
 const query=queries[key]
 const r=await fetch('http://127.0.0.1:'+dbPort+'/query',{method:'POST',headers:{Accept:'application/sparql-results+json','Content-Type':'application/sparql-query'},body:query,signal:AbortSignal.timeout(15000)})
 if(!r.ok)throw Error()
 const data=await r.json()
 return send(200,'application/json',JSON.stringify({query,rows:data.results.bindings.map(row=>Object.fromEntries(Object.entries(row).map(([k,v])=>[k,v.value]))) }))
 }
 if(['','index.html','app.js','style.css'].includes(key))return send(200,key.endsWith('js')?'text/javascript':key.endsWith('css')?'text/css':'text/html',fs.readFileSync(key||'index.html','utf8').replace('localhost:7878/', 'localhost:'+dbPort+'/'))
 send(404,'text/plain','404')
 }catch{send(503,'text/plain','Oxigraph 無法連線')}
}).listen(port,'127.0.0.1')

