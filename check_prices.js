const assert=require('node:assert/strict'),fs=require('node:fs');
const script=fs.readFileSync('dashboard.html','utf8').split('<script>')[1].split('</script>')[0].replace('// analytics module',fs.readFileSync('analytics.js','utf8'));
function element(){
 return {style:{},children:[],value:'',append(x){this.children.push(x)},prepend(){},
 replaceChildren(){this.children=[]},insertRow(){let x=element();this.append(x);return x},
 click(){return this.onclick()}}
}
const nodes={};
global.document={getElementById:id=>nodes[id]??=element(),createElement:element,querySelectorAll:()=>[]};
global.fetch=async path=>({ok:true,blob:async()=>'',json:async()=>({
 '/holdings':[{Symbol:'INFY',Exchange:'NSE',Sector:'Tech',Quantity:2,Average:100,Price:90,Cost:200,Value:180,Gain:-20,ReturnPct:-10,WeightPct:100}],
 '/quotes':{checked:'12:00 IST',prices:{'NSE:INFY':{Price:120,Source:'Kite',TimeIST:'11:59'}}},
 '/history':[{Date:'2026-01-01',Portfolio:100,Nifty50:100}]
})[path]});
new Function('assert',script+`
setImmediate(async()=>{
 assert.equal(data[0].Price,90);
 await $('refresh').click();
 assert.equal(data[0].Value,240);
 assert.equal(data[0].Gain,40);
 assert.equal(data[0].ReturnPct,20);
 global.fetch=async()=>({ok:false,json:async()=>({error:'Timeout'})});
 await $('refresh').click();
 assert.match($('error').textContent,/unchanged/);
 assert.equal(data[0].Price,120);
 $('restore').click();
 assert.equal(data[0].Price,90);
 global.fetch=async()=>({ok:true,json:async()=>({rows:[{...data[0],Symbol:'SBIN',Sector:'Banking',TimeIST:'Unknown'}],checked:'10:02 IST',note:''})});
 await $('kite').click();
 assert.equal(data[0].Symbol,'SBIN');
 assert.match($('source').textContent,/Zerodha Kite/);
 assert.equal($('comparison').children.length,0);
 assert.equal($('coverage').textContent.startsWith('1 of 1'),true);
 global.fetch=async()=>({ok:false,json:async()=>({error:'Session expired'})});
 await $('kite').click();
 assert.equal(data[0].Symbol,'SBIN');
 assert.match($('error').textContent,/unchanged/);
 console.log('Quote and import UI checks passed');
});`)(assert);
