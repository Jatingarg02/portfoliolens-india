// The database is read only after an explicit history action.
let records=[],savedBook='';
const bookName=()=>$('book').value.trim();
const signed=n=>n===null?'—':money(n);
const rateText=n=>n===null?'—':pct(100*n);
async function journal(action,args={}){
 const book=bookName();
 if(!book){$('journalNote').textContent='Enter a portfolio name.';return}
 if(action==='flow'&&book!==savedBook)return;
 if(action==='save'&&args.replace&&!confirm('Replace the saved positions for today in '+book+' with a fresh Kite import?'))return;
 $('journalNote').textContent=action==='save'?'Reading current Kite holdings…':'Opening history…';
 for(const id of ['saveDay','replaceDay','openBook','book'])$(id).disabled=true;
 try{
  const res=await fetch('/journal',{method:'POST',headers:{'X-PortfolioLens':'journal'},body:JSON.stringify({book,action,...args})});
  const msg=await res.json();if(!res.ok)throw Error(msg.error);
  paintBook(msg)
 }catch(e){$('journalNote').textContent='History request failed. '+e.message}
 finally{for(const id of ['saveDay','replaceDay','openBook','book'])$(id).disabled=false}
}
function paintBook(msg){
 savedBook=msg.book;records=msg.days;
 $('journalNote').textContent=msg.engine+' · '+savedBook+' · '+(msg.note||records.length+' dates recorded.');
 const list=$('ledgerRows');list.replaceChildren();
 $('bookExport').disabled=!records.length;
 $('journalCards').replaceChildren();
 const last=records.at(-1);
 if(!last){$('curve').textContent='No snapshots yet. Save your first day to begin.';return}
 for(const [label,val] of [['Latest value',money(last.value)],['Value change',signed(last.change)],['Unrealised P&L',money(last.gain)],['Linked price return',records.length>1?rateText(last.cumulative):'—']]){
  const box=txt($('journalCards'),'article','');txt(box,'p',label);txt(box,'b',val)
 }
 for(let i=records.length-1;i>=0;i--){
  const r=records[i],tr=list.insertRow();
  for(const s of [r.stamp,r.count,money(r.cost),money(r.value),signed(r.change),money(r.gain)])txt(tr,'td',s);
  const cell=txt(tr,'td','');
  if(i){
   const field=txt(cell,'input','','flow');field.type='number';field.step='0.01';field.placeholder='Unknown';field.value=r.flow??'';field.title='Net purchases ending '+r.day;
   const btn=txt(cell,'button','Save');
   btn.onclick=()=>{if(field.validity&&!field.validity.valid)return field.reportValidity();journal('flow',{day:r.day,flow:field.value})}
  }else cell.textContent='Baseline';
  txt(tr,'td',rateText(r.rate));txt(tr,'td',rateText(r.cumulative))
 }
 drawBook()
}
function drawBook(){
 const el=$('curve');el.replaceChildren();
 if(records.length<2){el.textContent='The chart needs two saved dates.';return}
 const key=$('series').value||'value';
 const rows=records.filter(d=>d[key]!==null);
 if(rows.length<2){el.textContent='Enter net purchases for each interval to unlock linked returns.';return}
 const fmt=n=>key==='cumulative'?rateText(n):money(n);
 const vals=rows.map(r=>r[key]),lo=Math.min(...vals),hi=Math.max(...vals);
 const start=Date.parse(rows[0].day),span=Date.parse(rows.at(-1).day)-start;
 const x=r=>70+770*(Date.parse(r.day)-start)/span;
 const y=r=>hi===lo?94:160-132*(r[key]-lo)/(hi-lo);
 const points=rows.map(r=>x(r)+','+y(r)).join(' ');
 el.innerHTML='<svg viewBox="0 0 900 190" width="100%" role="img" aria-label="Saved history"><path d="M70 28 H840 M70 94 H840 M70 160 H840" stroke="#d7e3eb"/><polyline points="'+points+'" fill="none" stroke="#128271" stroke-width="3"/>'+rows.map(r=>'<circle cx="'+x(r)+'" cy="'+y(r)+'" r="4" fill="#103f42"><title>'+r.day+' · '+fmt(r[key])+'</title></circle>').join('')+'</svg>';
 const label=txt(el,'p','');const slider=txt(el,'input','','scrub');
 slider.type='range';slider.min=0;slider.max=rows.length-1;slider.value=rows.length-1;slider.title='Inspect saved date';
 slider.oninput=()=>{const r=rows[slider.value];label.textContent=r.day+' · '+fmt(r[key])+'   |   Range '+fmt(lo)+' to '+fmt(hi)+(rows.length<records.length?' · Stops at first unknown flow':'')};slider.oninput()
}
$('series').onchange=drawBook;
$('openBook').onclick=()=>journal('read');
$('saveDay').onclick=()=>journal('save');
$('replaceDay').onclick=()=>journal('save',{replace:true});
$('book').oninput=()=>{$('onImport').checked=false;records=[];savedBook='';$('ledgerRows').replaceChildren();$('journalCards').replaceChildren();$('curve').replaceChildren();$('bookExport').disabled=true;$('journalNote').textContent='Open the named portfolio to see its history.'};
$('bookExport').onclick=()=>{
 if(!records.length)return;
 const keys=Object.keys(records[0]);const csv=[keys,...records.map(r=>keys.map(k=>r[k]??''))].map(row=>row.join(',')).join('\r\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='portfolio-daily.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
};
