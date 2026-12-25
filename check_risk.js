const assert=require('node:assert/strict'),fs=require('node:fs');
const src=fs.readFileSync('analytics.js','utf8');
const stats=new Function(src.slice(src.indexOf('function stats('),src.indexOf('function showHistory('))+';return stats')();
const rows=[{Date:'2026-01-01',Portfolio:100,Nifty50:100}];
for(let i=1;i<=20;i++){
 const x=i%2?.01:-.01;
 rows.push({Date:new Date(Date.UTC(2026,0,i+1)).toISOString().slice(0,10),
  Portfolio:rows.at(-1).Portfolio*(1+2*x),Nifty50:rows.at(-1).Nifty50*(1+x)})
}
assert.ok(Math.abs(stats(rows).beta-2)<1e-9);
assert.ok(Math.abs(stats(rows).vol-2*Math.sqrt(252*20/19))<1e-9);
assert.equal(stats(rows.slice(0,20)).beta,null);
assert.equal(stats(rows.map(r=>({...r,Nifty50:100}))).beta,null);
assert.equal(stats([{Portfolio:100},{Portfolio:120},{Portfolio:90}]).dd,-25);
console.log('Risk math passed');
