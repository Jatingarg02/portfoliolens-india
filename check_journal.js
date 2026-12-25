const assert=require('node:assert/strict'),fs=require('node:fs');
const nodes={};
function el(){return {children:[],value:'',replaceChildren(){this.children=[];this.textContent=''},insertRow(){return el()}}}
const $=id=>nodes[id]??=el();
const txt=(parent,tag,text)=>{const child=el();child.textContent=text;parent.children.push(child);return child};
new Function('$','txt','money','pct','assert',fs.readFileSync('journal.js','utf8')+`
const days=[{stamp:'2026-01-01 15:30',day:'2026-01-01',cost:80,value:100,gain:20,count:1,change:null,flow:null,rate:null,cumulative:0}];
paintBook({book:'A',days,engine:'SQLite'});
assert.match($('curve').textContent,/two saved dates/);
days.push({...days[0],day:'2026-01-02',value:110,change:10,rate:null,cumulative:null});
paintBook({book:'A',days,engine:'SQLite'});
assert.match($('curve').innerHTML,/polyline/);
$('series').value='cumulative';drawBook();
assert.match($('curve').textContent,/net purchases/);
$('book').oninput();assert.equal(records.length,0);
console.log('History UI passed');`)($,txt,String,String,assert);
