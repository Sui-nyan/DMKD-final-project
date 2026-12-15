import { readFile } from "node:fs/promises";
import { createHash } from "node:crypto";
export const sources = {
 transaction: {id:"moi-actual-price",url:"https://plvr.land.moi.gov.tw/DownloadOpenData",license:"依內政部實價登錄下載使用規範"},
 school: {id:"taipei-school-districts", url:"https://data.taipei/dataset/detail?id=678c5215-f14a-47e3-92bd-da43f9d7c7a9", license:"政府資料開放授權條款-第1版"},
};
export function csv(text) {
 const rows=[];let row=[],cell="",quoted=false;
 text=text.replace(/^\uFEFF/,"");
 for(let i=0;i<text.length;i++){const c=text[i];if(c==='"'){if(quoted&&text[i+1]==='"'){cell+='"';i++;}else if(!quoted&&cell)throw Error("Invalid CSV quote");else quoted=!quoted;}
 else if(c===','&&!quoted){row.push(cell);cell="";}else if((c==='\n'||c==='\r')&&!quoted){if(c==='\r'&&text[i+1]==='\n')i++;row.push(cell);if(row.some(Boolean))rows.push(row);row=[];cell="";}else cell+=c;}
 if(quoted)throw Error("Unclosed CSV quote");if(cell||row.length){row.push(cell);rows.push(row);}
 const headers=rows.shift();if(!headers||new Set(headers).size!==headers.length)throw Error("Invalid CSV headers");
 return rows.map((r,i)=>{if(r.length!==headers.length)throw Error(`CSV row ${i+2}: column count mismatch`);return Object.fromEntries(headers.map((h,j)=>[h.trim(),r[j].trim()]));});
}
export const normalize=s=>String(s??"").trim().replaceAll("台","臺");
export function snapshot(kind,records,raw,extra={}){return {schemaVersion:1,source:{...sources[kind],retrievedAt:new Date().toISOString(),sha256:createHash("sha256").update(raw).digest("hex"),...extra},records};}
export async function load(kind){try{const x=JSON.parse(await readFile(`data/open-data/${kind}.json`,"utf8"));if(x.schemaVersion!==1||!Array.isArray(x.records)||x.source?.id!==sources[kind]?.id||!x.source?.retrievedAt)throw Error("Invalid snapshot");return {status:"ok",...x};}catch(e){return {status:e.code==="ENOENT"?"not_loaded":"invalid_data",items:[],records:[],source:null,failureStage:"snapshot_load"};}}
export function requireHeaders(rows,keys){if(!rows.length)throw Error("Empty dataset");for(const key of keys)if(!(key in rows[0]))throw Error(`Missing column: ${key}`);}
