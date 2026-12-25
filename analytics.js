// Snapshot concentration is independent of historical price behaviour.
function showConcentration(){
 const weights=new Map(), alerts=[];
 let hhi=0;
 for(const d of data){
  hhi+=(d.WeightPct/100)**2;
  weights.set(d.Sector,(weights.get(d.Sector)||0)+d.WeightPct);
  if(d.WeightPct>=15)alerts.push(d.Symbol+' '+pct(d.WeightPct));
 }
 for(const [name,w] of weights)if(w>=30)alerts.push(name+' '+pct(w));
 const area=$('warnings');area.replaceChildren();
 txt(area,'b','Concentration score '+(100*Math.sqrt(hhi)).toFixed(1)+' / 100');
 txt(area,'p','Equivalent to '+(1/hhi).toFixed(1)+' equally weighted positions.');
 txt(area,'div',alerts.length?'Watch · '+alerts.join(' · '):'No concentration flags',alerts.length?'flag':'up');
 txt(area,'small','Flags at 15% per position or 30% per group. Score = 100 × square root of summed squared weights. Higher means more concentrated, not a loss probability.');
}
function pnl(){
 const bySector=$('groupMode').value==='Sector', relative=$('unitMode').value==='Percent';
 const grouped=new Map();
 for(const row of data){
  const key=bySector?row.Sector:row.Symbol;
  const item=grouped.get(key)||{key,gain:0,cost:0};
  item.gain+=row.Gain;item.cost+=row.Cost;grouped.set(key,item)
 }
 const entries=[...grouped.values()];
 for(const item of entries)item.metric=relative?100*item.gain/item.cost:item.gain;
 entries.sort((a,b)=>b.metric-a.metric);
 const max=entries.reduce((m,d)=>Math.max(m,Math.abs(d.metric)),0)||1;
 const bars=$('bars');bars.replaceChildren();
 for(const d of entries){
  const row=txt(bars,'button','','barRow');
  txt(row,'span',d.key);
  const rail=txt(row,'span','','rail'),bar=txt(rail,'i','','fill');
  const width=Math.abs(d.metric)/max*50;
  bar.style.width=width+'%';bar.style.left=(d.metric<0?50-width:50)+'%';
  bar.style.background=d.metric<0?'#c64b4b':'#138271';
  txt(row,'b',relative?pct(d.metric):money(d.metric),tone(d.metric));
  row.title='Invested '+money(d.cost)+' · P&L '+money(d.gain)+' · '+pct(100*d.gain/d.cost);
  row.onclick=()=>{$('barInfo').textContent=d.key+' · '+row.title};
 }
 $('barInfo').textContent='Select a bar for invested amount, gain and return.';
}
$('groupMode').onchange=pnl;$('unitMode').onchange=pnl;

function stats(rows){
 let peak=rows[0].Portfolio,dd=0,maxGap=0;
 const x=[],y=[],draw=[];
 for(let i=0;i<rows.length;i++){
  const d=rows[i];peak=Math.max(peak,d.Portfolio);
  const decline=100*(d.Portfolio/peak-1);draw.push(decline);dd=Math.min(dd,decline);
  if(!i)continue;
  const prior=rows[i-1];x.push(d.Nifty50/prior.Nifty50-1);y.push(d.Portfolio/prior.Portfolio-1);
  maxGap=Math.max(maxGap,(Date.parse(d.Date)-Date.parse(prior.Date))/86400000);
 }
 const n=x.length, days=(Date.parse(rows.at(-1).Date)-Date.parse(rows[0].Date))/86400000;
 if(n<20||maxGap>7||days/n>2.2)return {dd,draw,beta:null,vol:null};
 const mean=a=>a.reduce((s,v)=>s+v,0)/n,mx=mean(x),my=mean(y);
 let xx=0,xy=0,yy=0;
 for(let i=0;i<n;i++){
  xx+=(x[i]-mx)**2;xy+=(x[i]-mx)*(y[i]-my);yy+=(y[i]-my)**2
 }
 return {dd,draw,beta:xx/(n-1)>1e-16?xy/xx:null,vol:100*Math.sqrt(252*yy/(n-1))};
}

function showHistory(rows,label){
 if(rows.length<2)throw Error('Two or more dates are required.');
 const c=$('comparison'),first=rows[0],last=rows.at(-1),m=stats(rows);
 c.replaceChildren();
 txt(c,'b',label+' · '+first.Date+' to '+last.Date+' · '+rows.length+' observations');
 const cards=txt(c,'div','','grid historyCards');
 const card=(k,v)=>{let box=txt(cards,'article','');txt(box,'p',k);txt(box,'b',v)};
 card('Period return',pct(last.Portfolio-100));card('Nifty 50',pct(last.Nifty50-100));
 card('Beta vs Nifty 50',m.beta===null?'N/A':m.beta.toFixed(2));
 card('Annualised volatility',m.vol===null?'N/A':pct(m.vol));
 txt(c,'p','Difference '+(last.Portfolio-last.Nifty50).toFixed(2)+' percentage points · Maximum drawdown '+pct(m.dd));
 if(m.vol===null)txt(c,'small','Beta and volatility need at least 21 closely spaced daily observations. Drawdown uses the available dates.');
 else if(m.beta===null)txt(c,'small','Beta unavailable because Nifty 50 returns have no measurable variance.');
 const controls=txt(c,'div','','actions chartTools'),growth=txt(controls,'button','Growth of 100'),fall=txt(controls,'button','Drawdown');
 const plot=txt(c,'div','','plot'),readout=txt(c,'p',''),slider=txt(c,'input','','scrub');
 slider.type='range';slider.min=0;slider.max=rows.length-1;slider.value=rows.length-1;slider.title='Inspect date';
 function paint(isDD){
  const lines=isDD?[m.draw]:[rows.map(r=>r.Portfolio),rows.map(r=>r.Nifty50)];
  let lo=Infinity,hi=-Infinity;
  for(let line of lines)for(let v of line){lo=Math.min(lo,v);hi=Math.max(hi,v)}
  const range=hi-lo||1;
  const xpos=i=>60+820*i/(rows.length-1);
  const ypos=v=>192-170*(v-lo)/range;
  const grid=[0,0.5,1].map(f=>'<path d="M60 '+ypos(lo+range*f)+'H880" stroke="#dfe8eb"/><text x="2" y="'+(ypos(lo+range*f)+5)+'">'+(lo+range*f).toFixed(1)+'</text>').join('');
  const paths=lines.map((line,k)=>'<polyline fill="none" stroke="'+(isDD?'#bd4646':k?'#486ac6':'#087466')+'" stroke-width="3" points="'+line.map((v,i)=>xpos(i)+','+ypos(v)).join(' ')+'"/>').join('');
  plot.innerHTML='<svg viewBox="0 0 900 218" width="100%" role="img" aria-label="Historical series by observation">'+grid+paths+'<line id="marker" y1="10" y2="201" stroke="#526674" stroke-dasharray="4 4"/></svg>';
  function inspect(){
   const i=Number(slider.value),r=rows[i];
   const marker=$('marker');if(marker?.setAttribute)for(let key of ['x1','x2'])marker.setAttribute(key,xpos(i));
   readout.textContent=r.Date+' · '+(isDD?'Drawdown '+pct(m.draw[i]):'Portfolio (green) '+r.Portfolio.toFixed(2)+' · Nifty 50 (blue) '+r.Nifty50.toFixed(2));
  }
  slider.oninput=inspect;inspect();
  plot.onpointermove=e=>{let rect=plot.getBoundingClientRect();slider.value=Math.round(((e.clientX-rect.left)*900/rect.width-60)/820*(rows.length-1));inspect()};
 }
 growth.onclick=()=>paint(false);fall.onclick=()=>paint(true);paint(false);
 txt(c,'small','Move the slider to inspect each observation. Volatility uses 252 sessions per year. Beta measures sensitivity to Nifty 50 returns.');
}
