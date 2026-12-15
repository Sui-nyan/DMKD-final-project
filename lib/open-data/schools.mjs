import {csv,normalize,requireHeaders} from "./common.mjs";
export function parseNeighbors(value){const text=String(value).replace(/\s/g,"");if(/^(全鄰|全部|全里)$/.test(text))return null;
 const tokens=text.replaceAll("鄰","").split(/[,，、]/);const result=[];
 for(const token of tokens){const m=token.match(/^(\d+)(?:[-~～至](\d+))?$/);if(!m)throw Error(`Unsupported neighbor rule: ${value}`);const a=Number(m[1]),b=Number(m[2]??m[1]);if(a<1||b<a||b>999)throw Error("Invalid neighbor range");for(let n=a;n<=b;n++)result.push(n);}
 return [...new Set(result)];}
export function importSchools(text,year){if(!Number.isInteger(year)||year<100||year>200)throw Error("Invalid school year");const rows=csv(text);requireHeaders(rows,["學等","學校名稱","學校代碼","縣市","鄉鎮市區","村里","鄰"]);
 for (const row of rows) for (const key of ['學等','學校名稱','學校代碼','縣市','鄉鎮市區','村里','鄰']) if (!row[key]) throw Error(`Empty required field: ${key}`);
 return rows.map((r,i)=>({id:`${year}:${r['學校代碼']}:${i}`,year,level:r['學等'],school:r['學校名稱'],schoolCode:r['學校代碼'],city:normalize(r['縣市']),district:normalize(r['鄉鎮市區']),village:normalize(r['村里']),neighbors:parseNeighbors(r['鄰']),rawRule:r['鄰']}));}
export function querySchools(records,q){if(!q.city||!q.district||!q.village||!Number.isInteger(q.year))return {status:"needs_clarification",required:["city","district","village","year"]};
 const matching=records.filter(r=>r.year===q.year&&r.city===normalize(q.city)&&r.district===normalize(q.district)&&r.village===normalize(q.village)&&(!q.level||r.level===q.level));
 if(matching.some(r=>r.neighbors!==null)&&!Number.isInteger(q.neighbor))return {status:"needs_clarification",required:["neighbor"],items:[]};
 const items=matching.filter(r=>r.neighbors===null||r.neighbors.includes(q.neighbor));return {status:items.length?"ok":"no_match",items,schoolYear:q.year,note:"依年度里鄰對照表；非就近學校推定，入學資格以教育局公告為準。"};}
