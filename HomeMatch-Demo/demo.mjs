import {spawn,execFileSync} from 'node:child_process'
import path from 'node:path'
const __dirname=import.meta.dirname
import fs from 'node:fs'
const dir=s=>path.resolve(__dirname,'..',s),app=dir('.'),graph=dir('../HomeMatch-Oxigraph'),children=[]
const env={...process.env,KG_PROVIDER:'service',KG_SERVICE_URL:'http://127.0.0.1:8765',HOUSING_PROVIDER:'kg',PYTHONUTF8:'1',NEXT_TELEMETRY_DISABLED:'1'}
function start(cwd,exe,args){
 const proc=spawn(exe,args,{cwd,env,stdio:['ignore','inherit','inherit'],windowsHide:true})
 children.push(proc)
}
process.on('exit',()=>children.forEach(p=>p.kill()))
process.on('SIGINT',()=>process.exit())
async function ok(port,url='/'){try{return (await fetch('http://127.0.0.1:'+port+url,{signal:AbortSignal.timeout(2500)})).ok}catch{return false}}
async function run(){
 if(!await ok(8765,'/api/health'))start(app+'/knowledge-agent/house-a-domain',process.env.HOMEMATCH_PYTHON || 'python',['app.py','--host','127.0.0.1','--port','8765'])
 if(!await ok(3000,'/zh-TW'))start(app,process.execPath,['node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p','3000'])
 if(fs.existsSync(graph+'/start.cjs')&&!await ok(7879,'/counts'))children.push(spawn(process.execPath,['start.cjs'],{cwd:graph,windowsHide:true,env:{...process.env,GEMINI_API_KEY:'',GOOGLE_GENERATIVE_AI_API_KEY:''}}))
 for(const [port,url] of [[3000,'/zh-TW'],[8765,'/api/health'],[7878,'/'],[7879,'/counts']]){
 if([7878,7879].includes(port)&&!fs.existsSync(graph+'/start.cjs'))continue
 let i=0;while(!await ok(port,url)&&i++<25)await new Promise(r=>setTimeout(r,650))
 console.log(port,i>25?'Unavailable - check Docker Desktop and port':'OK')
 }
 console.log('HomeMatch Demo | Keep open. Ctrl+C to stop newly launched servers.')
 if(!await ok(13752))await import('./dashboard.mjs')
 if(!process.argv.includes('--test'))execFileSync('cmd.exe',['/c','start','http://127.0.0.1:13752/'],{windowsHide:true})
}
run().catch(e=>{console.error(e.message);process.exit(1)})
