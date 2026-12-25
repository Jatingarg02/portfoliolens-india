// Exercise the generated offline page with a minimal DOM.
const fs=require('node:fs'), assert=require('node:assert/strict');
const page=fs.readFileSync('PortfolioLens.html','utf8');
const script=page.split('<script>')[1].split('</script>')[0];
function element(){
 return {style:{},children:[],value:'',append(x){this.children.push(x)},prepend(){},
 replaceChildren(){this.children=[]},insertRow(){let x=element();this.append(x);return x},
 click(){return this.onclick()}}
}
const nodes={};
global.document={getElementById:id=>nodes[id]??=element(),createElement:element,querySelectorAll:()=>[]};
new Function('assert',script+`
setImmediate(async()=>{
 assert.equal(data.length,8);
 assert.equal(data.reduce((s,d)=>s+d.Gain,0),34325);
 assert.equal($('rows').children.length,8);
 assert.ok($('comparison').children.length>=4);assert.equal($('bars').children.length,8);$('groupMode').value='Sector';pnl();assert.equal($('bars').children.length,5);
 $('search').value='banking';table();assert.equal($('rows').children.length,2);
 await load({name:'bad.csv',text:async()=> 'invalid'});
 assert.match($('error').textContent,/failed/);
 assert.equal(data.length,8);
 await load({name:'test.csv',text:async()=> 'Symbol,Qty,Avg cost,LTP\\nABC,2,"1,200",1500'});
 assert.equal(data[0].Gain,600);assert.equal($('comparison').children.length,0);
 console.log('Dashboard checks passed');
});`)(assert);
