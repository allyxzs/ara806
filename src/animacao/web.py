"""Página do zoótropo: tambor com fendas, tira de quadros e manivela."""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>ARA 806 · Animação — o zoótropo</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#2e2018;color:#f3e5cf;
font-family:Georgia,'Times New Roman',serif;text-align:center;padding:18px 10px 30px}
h1{margin:2px 0 0;font-size:30px;letter-spacing:2px}
.sub{color:#d8b98a;font-style:italic;margin:2px 0 14px}
.mesa{background:linear-gradient(#6b4a2f,#54381f);border-radius:14px;
max-width:780px;margin:0 auto;padding:22px 18px 16px;
box-shadow:0 18px 40px rgba(0,0,0,.55),inset 0 2px 0 #8a6238}
.tambor{position:relative;width:560px;max-width:92%;margin:0 auto}
.boca{height:54px;border-radius:50%;background:radial-gradient(ellipse at 50% 40%,
#17100b 55%,#3a2a1c 72%,#7a5a36 88%,#4a3220);
border:3px solid #2b1d12;position:relative;z-index:3}
.corpo{background:linear-gradient(90deg,#3a2a1c,#6b4a2f 18%,#8a6238 50%,#6b4a2f 82%,#3a2a1c);
border:3px solid #2b1d12;border-top:none;border-radius:0 0 46% 46%/0 0 34px 34px;
padding:10px 26px 20px;margin-top:-26px}
.fendas{display:flex;justify-content:space-between;padding:16px 6px 8px}
.fenda{width:9px;height:52px;background:#120b06;border-radius:5px;
box-shadow:inset 0 0 6px #000,1px 0 0 #97744a}
.janela{background:#fdf6e3;border:4px inset #b08968;border-radius:8px;overflow:hidden}
canvas{display:block;width:100%}
.tira{display:flex;gap:3px;margin-top:10px;background:#f7ead0;padding:6px;
border-radius:4px;overflow:hidden}
.quadro{flex:1;height:44px;background:#fffdf5;border:1px solid #cbb27f;
position:relative;border-radius:2px}
.quadro i{position:absolute;width:11px;height:11px;border-radius:50%;
background:#c0392b;transform:translate(-50%,-50%)}
.quadro.ativo{outline:3px solid #c0392b;outline-offset:-1px}
.base{width:640px;max-width:96%;margin:0 auto;background:linear-gradient(#7a5a36,#54381f);
border:3px solid #2b1d12;border-radius:10px;padding:12px 16px;
box-shadow:0 10px 24px rgba(0,0,0,.5)}
button,select{background:#fdf6e3;color:#4a3220;border:2px solid #2b1d12;
border-radius:20px;padding:7px 16px;font-family:inherit;font-size:15px;cursor:pointer}
button:hover{background:#f3d9a4}
label{font-size:14px;color:#f3e5cf}input[type=range]{accent-color:#c0392b}
.placa{margin-top:10px;font-family:'Courier New',monospace;font-size:13px;color:#e8cf9f}
</style></head><body>
<h1>ARA 806 · ANIMAÇÃO</h1>
<p class="sub">o zoótropo da oficina — gire o tambor e veja o desenho andar</p>
<div class="mesa">
 <div class="tambor">
  <div class="boca"></div>
  <div class="corpo">
   <div class="fendas" id="fendas"></div>
   <div class="janela"><canvas id="palco" width="560" height="300"></canvas></div>
   <div class="tira" id="tira"></div>
  </div>
 </div>
</div>
<div class="base">
 <button id="girar">▶ girar o tambor</button>
 <label>fps <input id="fps" type="range" min="2" max="24" value="12">
 <b id="fpsv">12</b></label>
 <label>easing da bola <select id="easing">
  <option>bounce</option><option>linear</option><option>ease-in</option>
  <option>ease-out</option><option>ease-in-out</option><option>elastic</option>
 </select></label>
 <label><input id="cebola" type="checkbox" checked> papel-cebola</label>
 <div class="placa" id="placa">cena da demo: “A bola e a estrela”, 2,0 s</div>
</div>
<script>
const EASING={linear:u=>u,'ease-in':u=>u*u,'ease-out':u=>1-(1-u)**2,
'ease-in-out':u=>u<.5?2*u*u:1-((-2*u+2)**2)/2,
bounce:u=>{const n=7.5625,d=2.75;if(u<1/d)return n*u*u;
 if(u<2/d){u-=1.5/d;return n*u*u+.75}if(u<2.5/d){u-=2.25/d;return n*u*u+.9375}
 u-=2.625/d;return n*u*u+.984375},
elastic:u=>(u===0||u===1)?u:Math.pow(2,-10*u)*Math.sin((u*10-.75)*(2*Math.PI/3))+1};
const cv=document.getElementById('palco'),ctx=cv.getContext('2d');
let tocando=false,quadro=0,ultimo=0;
const fendas=document.getElementById('fendas');
for(let i=0;i<14;i++){const f=document.createElement('div');f.className='fenda';fendas.appendChild(f)}
function bolaEm(t){ // mesma cena da demo: 2 s, keyframes em 0/1/2
 const nome=document.getElementById('easing').value;
 if(t<1){const e=EASING[nome](t);return{x:40+160*e,y:40+150*e,r:16}}
 const e=EASING['ease-in-out'](t-1);return{x:200+160*e,y:190,r:16+3*e}}
function palito(fase,cx,chao,cor,alfa){const a=2*Math.PI*fase,s=Math.sin(a),
 sobe=-3*Math.abs(Math.cos(a))+1.5,k=1.05;
 const q=[cx,chao-54*k+sobe],o=[cx+2*s,chao-90*k+sobe];
 ctx.strokeStyle=cor;ctx.globalAlpha=alfa;ctx.lineWidth=4;ctx.lineCap='round';
 const linha=(p,q2)=>{ctx.beginPath();ctx.moveTo(p[0],p[1]);ctx.lineTo(q2[0],q2[1]);ctx.stroke()};
 linha(o,q);
 for(const sg of[1,-1]){const lev=Math.max(0,sg*Math.cos(a))*10,
  pe=[cx+sg*26*s,chao-lev],jo=[(q[0]+pe[0])/2+4+lev*.7,(q[1]+pe[1])/2];
  linha(q,jo);linha(jo,pe);
  const mao=[o[0]-sg*20*s,chao-56*k+sobe],co=[(o[0]+mao[0])/2-3,(o[1]+mao[1])/2+4];
  linha(o,co);linha(co,mao)}
 ctx.beginPath();ctx.arc(o[0]+1,o[1]-15,11,0,7);ctx.stroke();ctx.globalAlpha=1}
function desenha(){
 const fps=+document.getElementById('fps').value;
 const total=Math.round(2*fps),t=(quadro%(total+1))/fps;
 ctx.fillStyle='#fdf6e3';ctx.fillRect(0,0,560,300);
 ctx.strokeStyle='#b08968';ctx.lineWidth=2;
 ctx.beginPath();ctx.moveTo(0,262);ctx.lineTo(560,262);ctx.stroke();
 for(let x=20;x<560;x+=46){ctx.beginPath();ctx.moveTo(x,262);ctx.lineTo(x-10,276);ctx.stroke()}
 if(document.getElementById('cebola').checked)
  for(const d of[-2,-1,1,2]){const b=bolaEm(Math.min(2,Math.max(0,t+d/fps)));
   ctx.globalAlpha=.16;ctx.fillStyle='#c0392b';
   ctx.beginPath();ctx.arc(b.x*1.4,b.y*1.25+8,b.r,0,7);ctx.fill();ctx.globalAlpha=1}
 const b=bolaEm(t);ctx.fillStyle='#c0392b';
 ctx.beginPath();ctx.arc(b.x*1.4,b.y*1.25+8,b.r,0,7);ctx.fill();
 ctx.fillStyle='rgba(255,255,255,.75)';
 ctx.beginPath();ctx.arc(b.x*1.4-5,b.y*1.25+2,5,0,7);ctx.fill();
 palito((t/2)%1,470,262,'#2471a3',1);
 ctx.fillStyle='#4a3220';ctx.font='14px Courier New';
 ctx.fillText('quadro '+(quadro%(total+1)+1)+'/'+(total+1)+' · t='+t.toFixed(2)+'s · '+fps+' fps',14,24);
 document.querySelectorAll('.quadro').forEach((el,i)=>
  el.classList.toggle('ativo',i===Math.floor(t/2*12)%12));
}
function montaTira(){const tira=document.getElementById('tira');tira.innerHTML='';
 for(let i=0;i<12;i++){const d=document.createElement('div');d.className='quadro';
  const b=bolaEm(i/12*2),p=document.createElement('i');
  p.style.left=(b.x/400*100)+'%';p.style.top=(b.y/240*100)+'%';
  d.appendChild(p);tira.appendChild(d)}}
function passo(ts){if(!tocando)return;
 const fps=+document.getElementById('fps').value;
 if(ts-ultimo>=1000/fps){quadro++;ultimo=ts;desenha()}
 requestAnimationFrame(passo)}
document.getElementById('girar').onclick=e=>{tocando=!tocando;
 e.target.textContent=tocando?'⏸ parar o tambor':'▶ girar o tambor';
 if(tocando)requestAnimationFrame(passo)};
document.getElementById('fps').oninput=e=>{
 document.getElementById('fpsv').textContent=e.target.value;desenha()};
document.getElementById('easing').onchange=()=>{montaTira();desenha()};
document.getElementById('cebola').onchange=desenha;
montaTira();desenha();
fetch('/api/demo').then(r=>r.json()).then(d=>{
 document.getElementById('placa').textContent=
  'demo: '+d.cena+' · '+d.quadros_12fps+' quadros a 12 fps · '+
  d.quadros_24fps+' a 24 fps · bounce no meio = '+d.easing_no_meio.bounce;
}).catch(()=>{});
</script></body></html>
"""
