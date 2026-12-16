/* Read-only review controls. Human decisions are committed through evidence-based CLI. */
document.addEventListener('DOMContentLoaded',()=>{
  const byId=id=>document.getElementById(id);
  const safe=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const home=()=>byId('house').value||'HOUSE-A';
  const get=async(path,p)=>{const response=await fetch(path+'?'+new URLSearchParams(p));const value=await response.json();if(!response.ok)throw new Error(value.error||response.status);return value;};
  byId('loadIdentityQueue').onclick=async()=>{
    try{const d=await get('/api/identity',{house:home()});byId('identityQueueResult').innerHTML=`<p>${safe(d.houseId)}：${d.confirmed} 筆確證綁定，${d.pending} 筆待實體確認。</p><div class="scroll"><table><tr><th>標記</th><th>位置／場景</th><th>審核狀態</th></tr>${d.items.map(r=>`<tr><td>${safe(r.markerId)}<br>${safe(r.label)}</td><td>${safe(r.anchor)}<br>${safe(r.sceneIds.join('、'))}</td><td>${safe(r.reviewStatus)}<br>${safe(r.physicalAssetId||'保留假設')}</td></tr>`).join('')}</table></div>`;}catch(e){byId('identityQueueResult').textContent=e.message;}
  };
  byId('lookupEnergy').onclick=async()=>{
    try{const d=await get('/api/open-data/energy',{house:home(),model:byId('energyModel').value.trim(),manufacturer:byId('energyManufacturer').value.trim()});byId('energyResult').textContent=JSON.stringify(d,null,2);}catch(e){byId('energyResult').textContent=e.message;}
  };
  byId('publicationMode').onchange=()=>{byId('answer').textContent='已切換答案模式，請重新查詢。';};
});
