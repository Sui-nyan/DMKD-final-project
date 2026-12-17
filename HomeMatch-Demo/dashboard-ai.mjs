import http from 'node:http'
import fs from 'node:fs'
const __dirname=import.meta.dirname
http.createServer(async(req,res)=>{
 if(req.headers.host!=='127.0.0.1:13753'||req.method!=='GET'){res.writeHead(403);return res.end()}
 const u=new URL('http://127.0.0.1:13753'+req.url)
 if(u.pathname==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');return res.end(fs.readFileSync(__dirname+'/index.html','utf8').replaceAll(':3000/',':13001/').replaceAll(':8765/',':18766/'))}
 const target=new Map([['/ask','18766/api/ask'],['/list','18766/api/housing/candidates'],['/compare','7879/kitchen'],['/status','18766/api/rag/status']]).get(u.pathname)
 if(!target){res.writeHead(404);return res.end()}
 try{const r=await fetch('http://127.0.0.1:'+target+u.search,{signal:AbortSignal.timeout(25000)})
 res.writeHead(r.status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(await r.text())}catch{res.writeHead(503);res.end()}
}).listen(13753,'127.0.0.1')
