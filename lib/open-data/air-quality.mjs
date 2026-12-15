const SOURCE={id:"AQX_P_432",url:"https://data.moenv.gov.tw/dataset/detail/AQX_P_432",license:"依政府資料開放平臺使用規範"};
let cache=null;
function numeric(v){if(v===null||v===undefined||String(v).trim()==="")return null;const n=Number(v);return Number.isFinite(n)&&n>=0?n:null;}
export function distanceKm(a,b){const rad=n=>n*Math.PI/180;const x=Math.sin(rad(b.latitude-a.latitude)/2)**2+Math.cos(rad(a.latitude))*Math.cos(rad(b.latitude))*Math.sin(rad(b.longitude-a.longitude)/2)**2;return 6371*2*Math.asin(Math.sqrt(Math.min(1,x)));}
export function normalizeAir(payload){if(!Array.isArray(payload?.records)||payload.records.length>2000)throw Error("Invalid AQI records");const items=payload.records.map(row=>{const r=Object.fromEntries(Object.entries(row).map(([k,v])=>[k.toLowerCase(),v]));const latitude=numeric(r.latitude),longitude=numeric(r.longitude);if(latitude===null||longitude===null||latitude>90||longitude>180||!r.siteid||!r.sitename)return null;
 const text=String(r.publishtime??"").trim().replaceAll("/","-").replace(" ","T");const iso=/[Zz]$|[+-]\d\d:\d\d$/.test(text)?text:text+"+08:00";const time=Date.parse(iso);if(!Number.isFinite(time))return null;
 return {siteId:String(r.siteid),siteName:String(r.sitename),county:String(r.county??""),latitude,longitude,aqi:numeric(r.aqi),pm25:numeric(r['pm2.5']),publishedAt:new Date(time).toISOString(),time};}).filter(Boolean);
 const byId=new Map();for(const item of items){if(!byId.has(item.siteId)||item.time>byId.get(item.siteId).time)byId.set(item.siteId,item);}return [...byId.values()];}
export function nearestAir(records,location,now=Date.now()){if(!Number.isFinite(location.latitude)||!Number.isFinite(location.longitude)||Math.abs(location.latitude)>90||Math.abs(location.longitude)>180)throw Error("Invalid coordinates");
 const ranked=records.map(r=>({...r,distanceKm:distanceKm(location,r)})).filter(r=>r.distanceKm<=30).sort((a,b)=>a.distanceKm-b.distanceKm);
 if(!ranked.length)return {status:"no_nearby_station",items:[]};const station=ranked[0],ageMinutes=(now-station.time)/60000;
 return {status:ageMinutes>120||ageMinutes< -10?"stale":"ok",station:{...station,distanceKm:Math.round(station.distanceKm*100)/100},ageMinutes:Math.round(ageMinutes),measurementScope:"reference_station_not_property",distanceMethod:"haversine_straight_line",note:"附近參考測站數值，非房屋室內或門牌實測；單次讀值不代表長期環境品質。"};}
export async function lookupAir(location,options={}){const apiKey=options.apiKey??process.env.MOENV_API_KEY;const now=options.now??Date.now();if(!apiKey)return {status:"not_configured",failureStage:"air_configuration",source:SOURCE};
 if(cache&&now-cache.fetchedAt<600000&&now>=cache.fetchedAt)return {...nearestAir(cache.records,location,now),source:{...SOURCE,retrievedAt:new Date(cache.fetchedAt).toISOString()},cached:true};
 try{const url=new URL("https://data.moenv.gov.tw/api/v2/AQX_P_432");url.search=new URLSearchParams({api_key:apiKey,limit:"2000",format:"json"}).toString();const response=await (options.fetcher??fetch)(url,{signal:AbortSignal.timeout(10000),cache:"no-store"});if(!response.ok)return {status:"unavailable",failureStage:"air_fetch",httpStatus:response.status,source:SOURCE};
 const records=normalizeAir(await response.json());if(!records.length)return {status:"invalid_data",failureStage:"air_decode",source:SOURCE};cache={records,fetchedAt:now};return {...nearestAir(records,location,now),source:{...SOURCE,retrievedAt:new Date(now).toISOString()},cached:false};
 }catch{return {status:"unavailable",failureStage:"air_fetch_or_decode",source:SOURCE};}}
export function clearAirCache(){cache=null;}
