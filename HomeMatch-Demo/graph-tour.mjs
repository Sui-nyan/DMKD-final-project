import {spawn,execFileSync} from 'node:child_process'
import path from 'node:path'
const __dirname=import.meta.dirname
const root=path.resolve(__dirname,'..')
const kg='http://127.0.0.1:18767',web='http://127.0.0.1:13002'
const children=[]
async function ok(url){try{return (await fetch(url,{signal:AbortSignal.timeout(3500)})).ok}catch{return false}}
async function launch(url,cwd,exe,args,extra){
 if(await ok(url))return
 const proc=spawn(exe,args,{env:{...process.env,...extra},cwd,stdio:'inherit',windowsHide:true})
 children.push(proc)
 for(let i=0;i<40;i++){
  await new Promise(r=>setTimeout(r,750))
  if(proc.exitCode!==null)break
  if(await ok(url))return
 }
 throw Error('Could not start '+url)
}
process.on('exit',()=>children.forEach(p=>p.kill()))
process.on('SIGINT',()=>process.exit())
;(async()=>{
 await launch(kg+'/api/health',root+'/knowledge-agent/house-a-domain',process.env.HOMEMATCH_PYTHON || 'python',['app.py','--host','127.0.0.1','--port','18767'],{PYTHONUTF8:'1'})
 await launch(web+'/zh-TW',root,process.execPath,['node_modules/next/dist/bin/next','dev','-H','127.0.0.1','-p','13002'],{KG_PROVIDER:'service',KG_SERVICE_URL:kg,NEXT_TELEMETRY_DISABLED:'1'})
 console.log('Ready. Keep this window open. '+web)
 if(!process.argv.includes('--test'))execFileSync('cmd.exe',['/c','start',web+'/zh-TW/tour/house-b?scene=B-SC04'],{windowsHide:true})
})().catch(error=>{console.error(error.message);process.exit(1)})
