// Component test. No browser, server, network or installed dependencies needed.
const fs=require('node:fs')
const vm=require('node:vm')
const assert=require('node:assert/strict')
const path=require('node:path')
const html=fs.readFileSync(path.join(__dirname,'../CityUHKDG-M1.2.html'),'utf8')
const data=html.match(/<script id="dataset" type="application\/json">([\s\S]+?)<\/script>/)[1]
const src=[...html.matchAll(/<script>([\s\S]+?)<\/script>/g)].map(m=>m[1]).join('\n')
const readJSON=name=>JSON.parse(fs.readFileSync(path.join(__dirname,'../data',name),'utf8'))
assert.deepEqual(JSON.parse(data),{...readJSON('building-outlines.json'),...readJSON('scene.json')})
function component(width,height,canvasLib=null){
 const ctx2d=new Proxy({measureText:t=>({width:t.length*8}),createLinearGradient:()=>({addColorStop(){}})},{get:(t,k)=>t[k]||(()=>{})})
 let elements={},canvases={}
 function id(k){
  if(!html.includes('id="'+k+'"'))throw Error('Unbound view control '+k)
  if(!elements[k])elements[k]={value:'',hidden:true,checked:true,dataset:{},style:{},textContent:k==='dataset'?data:'',
   setAttribute(a,v){this[a]=String(v)},classList:{toggle(){},contains(){return false}},
   addEventListener(name,cb){this['on'+name]=cb},getBoundingClientRect:()=>({width,height,left:0,top:0}),
   getContext:t=>t==='2d'?ctx2d:null,querySelector:()=>null,setPointerCapture(){},blur(){}}
  return elements[k]
 }
 if(canvasLib)for(const k of ['ink','base']){
  const c=canvases[k]=canvasLib.createCanvas(width,height)
  id(k).getContext=()=>c.getContext('2d')
 }
 let pending
 const context=vm.createContext({console,document:{getElementById:id,querySelectorAll:()=>[],addEventListener(){}},
  matchMedia:()=>({matches:width<600}),ResizeObserver:class{observe(){}},requestAnimationFrame:f=>pending=f,devicePixelRatio:1})
 const run=s=>vm.runInContext(s,context)
 run(src)
 function draw(){if(pending){let f=pending;pending=null;f()}}
 draw()
 return {run,draw,el:id,canvases}
}
module.exports=component
if(require.main===module){
 for(const [w,h] of [[1050,620],[395,490],[320,313]]){
  const {run,draw,el}=component(w,h)
  function fire(s){const ret=run(s);draw();return ret}
  assert.equal(run('selected'),2)
  assert.equal(run('parts.length'),21)
  assert.ok(run('badges.length')>2)
  assert.equal(run('hits.length')>20,true)
  assert.ok(run('parts.every(o=>o.tris.length===o.ring.length-2)'))
  for(const [word,code] of [['3 栋',3],['图例 3',3],['规划17栋',17],['学术楼三座',5],['AB3',5],['Academic Building 1',8],
                            ['图书馆',1],['2',2],['行政楼',2],['宿舍四座',12],['Library',1],['综合楼',13],['行政',2]]){
   el('query').value=word;el('query').oninput()
   assert.equal(run('results.length'),1,word)
   el('query').onkeydown({key:'Enter'});draw()
   assert.equal(run('selected'),code)
   if(code!==17)assert.ok(run('isVisible(selected)'))
  }
  for(const bad of ['图例 17','慢跑道','xyz-nothing']){
   el('query').value=bad;el('query').oninput();assert.equal(run('results.length'),0)
  }
  // A turned close-up should keep the current block on the screen.
  fire("select(3);focusSelected()")
  for(let i=0;i<10;i++)fire("canvas.onkeydown({key:'ArrowRight',preventDefault(){}})")
  assert.ok(run("isVisible(3)"))
  assert.ok(run('parts.every(o=>o.tris.every(t=>cross(...t.map(j=>o.ring[j]))>0))'))
  assert.ok(run('Object.entries(pinned).every(([n,p])=>parts.some(o=>o.n===Number(n)&&inside(p,o.ring)))'))
  fire("select(2);$('review').onclick()")
  assert.ok(run('detail && pitch===0 && D.markers.length===2'))
  assert.ok(run('D.markers.every(a=>{const [x,y]=proj(a.tip);return x>0&&y>0&&x<W&&y<H})'))
  fire("$('flat').onclick()")
  assert.equal(run('hits.length'),17)
  assert.equal(run('hit(...proj(avg(F[15])))'),2)
  fire("$('persp').onclick()")
  const y=run('yaw')
  fire('canvas.onpointerdown({clientX:153,clientY:170,pointerId:1,button:0});canvas.onpointermove({clientX:230,clientY:205,pointerId:1});canvas.onpointerup({pointerId:1})')
  assert.ok(run('yaw')>y)
  fire("$('plus').onclick()");assert.ok(run('zoom>1'))
  fire("$('home').onclick()");assert.equal(run('zoom'),1)
  fire("$('showApprox').checked=false;select(12)")
  fire('select(17)');assert.ok(el('note').textContent.includes('未分离'))
  // Exercise the 3D geometry submission path independently of graphics drivers.
  fire('let count=0;gpu=arr=>{count=arr.length;if(!arr.every(Number.isFinite)||count%18!==0)throw Error("invalid vertex data")};select(2)')
  assert.ok(run('count')>500)
  const reduced=run('count')
  fire("$('showApprox').checked=true;update()")
  assert.ok(run('count')>reduced)
  for(let n=1;n<=17;n++){
   fire('select('+n+');focusSelected()')
   assert.equal(run('selected'),n)
   assert.equal(run('isVisible(selected)'),n!==17)
  }
  fire("$('flat').onclick()")
  assert.equal(run('count'),0)
  console.log('Component checks passed at '+w+' × '+h)
 }
}
