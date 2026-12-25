// Offline fallback for CSV files. The Python versions also support Excel.
function csvRows(raw){
 const rows=[];let row=[],field='',quoted=false;
 const separator=raw.split(';').length>raw.split(',').length?';':',';
 for(let ch of raw+'\n'){
   if(ch==='"')quoted=!quoted;
   else if(!quoted && (ch===separator||ch==='\n')){
     row.push(field.trim());field='';
     if(ch==='\n'){if(row.some(Boolean))rows.push(row);row=[]}
   }else field+=ch;
 }
 if(quoted)throw Error('Unclosed CSV quote.');
 return rows
}
function number(s){
 const x=Number(String(s).replace(/[₹,]/g,''));
 if(!Number.isFinite(x)||x<=0||x>1e12)throw Error('Expected positive quantities and prices.');
 return x
}
function offline(raw,history){
 const rows=csvRows(raw),seen=new Set(),out=[];
 if(history){
   let header=rows.shift()||[];
   for(let row of rows){
     let DateText=row[header.indexOf('Date')];
     if(!/^\d{4}-\d\d-\d\d$/.test(DateText)||seen.has(DateText)||new Date(DateText).toISOString().slice(0,10)!==DateText)throw Error('Use unique YYYY-MM-DD dates.');
     seen.add(DateText);out.push({Date:DateText,Portfolio:number(row[header.indexOf('Portfolio')]),Nifty50:number(row[header.indexOf('Nifty50')])})
   }
   if(out.length<2)throw Error('Two dated levels are required.');
   out.sort((a,b)=>a.Date.localeCompare(b.Date));
   return out.map(d=>({Date:d.Date,Portfolio:d.Portfolio/out[0].Portfolio*100,Nifty50:d.Nifty50/out[0].Nifty50*100}))
 }
 let index;
 for(let row of rows){
   if(!index){
     let names=row.map(s=>s.toLowerCase().replace(/[^a-z0-9]/g,''));
     let cols=aliases.map(group=>group.map(k=>names.indexOf(k)).find(i=>i>=0));
     if(cols.slice(0,4).every(i=>i!==undefined))index=cols;
     continue
   }
   let [symbol,q,a,p,s]=index.map(i=>row[i]||'');
   let Symbol=symbol.toUpperCase();
   if(['TOTAL','GRAND TOTAL'].includes(Symbol))break;
   if(!/^[A-Z0-9][A-Z0-9&_. -]{0,60}$/.test(Symbol)||seen.has(Symbol))throw Error('Check missing or repeated symbols.');
   seen.add(Symbol);
   let Quantity=number(q),Average=number(a),Price=number(p),Cost=Quantity*Average,Value=Quantity*Price,Gain=Value-Cost;
   out.push({Symbol,Sector:/^[=+@-]/.test(s)?"'"+s:(['','unknown','unclassified','n/a','-'].includes(s.toLowerCase())?sectorsBySymbol[Symbol]||'Unclassified':s),Quantity,Average,Price,Cost,Value,Gain,ReturnPct:100*Gain/Cost})
 }
 if(!out.length)throw Error('Check headings against the holdings template.');
 let total=out.reduce((n,d)=>n+d.Value,0);
 for(let d of out)d.WeightPct=100*d.Value/total;
 return out.sort((a,b)=>b.Value-a.Value)
}
for(let link of document.querySelectorAll('a[download]')){
 let path=link.getAttribute('href');link.download=path.slice(1);link.href='data:text/csv;charset=utf-8,'+encodeURIComponent(samples[path])
}
