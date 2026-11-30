#!/usr/bin/env python3
"""Post-process v2 renders (light vignette) and build a single offline HTML with before/after sliders."""
import base64, io, os, html
from PIL import Image, ImageFilter, ImageEnhance, ImageDraw

ROOT = os.path.abspath(os.environ.get('PROJ', '.'))   # project folder (set PROJ=... or run from it)
VER = os.environ.get('VER', 'v1')                       # version label -> output/<VER>, work/<VER>
R = ROOT + '/output/' + VER + '/renders'
OUT = ROOT + '/output/' + VER + ''
os.makedirs(OUT + '/img', exist_ok=True)


def vignette(im, strength=0.16):
    w, h = im.size
    mask = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse((-w * 0.25, -h * 0.25, w * 1.25, h * 1.25), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(min(w, h) * 0.18))
    dark = ImageEnhance.Brightness(im).enhance(1 - strength)
    return Image.composite(im, dark, mask)


def post(name):
    im = Image.open(f'{R}/{name}.png').convert('RGB')
    im = vignette(im)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=40, threshold=2))
    im.save(f'{OUT}/img/{name}.jpg', quality=90)
    return im


def b64(path, maxw=1920, q=86):
    im = Image.open(path).convert('RGB')
    if im.width > maxw:
        im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


NAMES = ['current1', 'current2', 'current3', 'title', 'desk', 'deskdetail', 'exitdoor', 'hall']
for n in NAMES:
    post(n)

PAIRS = [
    ('current1', 'current_01.jpg', '현재모습 1 시점', '원목 벤치·기둥·방석은 그대로 두고, 위 큐브 책장만 4칸으로 쌓아 베이지로 칠했습니다. 끝 창가에는 청음 테이블이 들어갑니다.', True),
    ('current2', 'current_02.jpg', '현재모습 2 시점', '연두 벽과 원목은 그대로입니다. 책장은 4칸으로 올리고 베이지 도색, 맨 위는 연두 띠판에 「DONGI LIBRARY」 타이틀입니다.', False),
    ('current3', 'current_03.jpg', '현재모습 3 시점 (문 → 비상문)', '원본처럼 비상문 바로 옆이 원목 기둥입니다. 오른쪽 앞에는 원래 있던 입구 책장을 표지가 보이는 서가형으로 고쳐 다시 두었습니다. 창가 하부장 위 큐브 책장과 화분은 치우고, 비상문은 커튼을 걷고 「ABC Forest」 시트지(시안 D)로 정리했습니다.', False),
]
GALLERY = [
    ('title', '책장 4칸 + 영어 타이틀', '기존 큐브 책장, 입구 책장, 창가 책장을 모아 4칸씩 쌓고 베이지로 칠했습니다. 원목 벤치와 맞추려고 흰색 대신 베이지를 썼습니다. 맨 위는 목공 띠판에 원래 간판 스타일(흰 테두리 글자, 둥근 나무)로 「DONGI LIBRARY」를 넣었습니다.'),
    ('desk', '측면 창가 청음 테이블 (5석)', '창가 짧은 벽을 따라 깊이 50cm 테이블 5석과 의자. 상판은 원목 톤, 칸막이는 베이지 패브릭으로 원목·베이지 책장과 맞췄습니다.'),
    ('deskdetail', '청음 테이블 자리 디테일', '자리마다 콘센트 2구와 USB, 앞 모서리 아래 헤드셋 걸이, 오디오북·펜북 받침. 가운데 자리는 노트북 예시입니다. 책상 밑에 전선 정리 트레이가 있습니다.'),
    ('exitdoor', '비상문 시트지 「ABC Forest」', '커튼을 걷고 문은 그대로 둡니다. 영어 컨셉 시안 D 「ABC Forest」를 두 문짝과 위 고정창에 붙였습니다. 알파벳 블록 나무와 주황·하늘색 동그라미가 연두 벽 장식과 이어집니다.'),
    ('hall', '방 전체 (창가 쪽에서)', '왼쪽은 유리 폴딩도어, 오른쪽은 원목 벤치와 베이지 책장 벽입니다. 하얀 책상은 그대로입니다.'),
]
REQS = [
    ('창가쪽 작업', '측면 창가 청음 테이블 5석 + 의자, 콘센트·USB·헤드셋 걸이·펜북 받침', 'desk · deskdetail'),
    ('전체 미감 맞추기', '원목(기둥·벤치·하부장)은 그대로, 새로 칠하는 것은 베이지·원목 톤으로 맞춤', 'current1 · current2 · hall'),
    ('책장 재활용 4칸 + 도색', '큐브·입구·창가 책장을 4칸씩 쌓아 베이지 도색. 오른쪽 벽은 낮은 책장 2칸 위에 4칸', 'title · current2'),
    ('영어 타이틀', '맨 위 목공 띠판에 「DONGI LIBRARY」, 원래 간판 스타일', 'title'),
    ('비상문 시트지', '커튼 철거, 연두 벽 그림과 이어지는 나무 일러스트 시트지', 'exitdoor · current3'),
    ('입구 창가 책장 치우기', '창가 하부장 위 큐브 책장을 치워 책장 벽에 재사용', 'current3'),
    ('서가형 책장 (남은 예산)', '원래 입구 책장을 같은 자리에 두고 경사 선반을 달아 표지 진열(양면 18권), 베이지 도장', 'current3 · hall'),
]

img = {n: b64(f'{OUT}/img/{n}.jpg') for n in NAMES}
before = {f: b64(f'{OUT}/before/{f}') for _, f, *_ in PAIRS}

compare_html = ''
for n, f, title, cap, portrait in PAIRS:
    compare_html += f'''
<figure class="cmp{' portrait' if portrait else ''}">
  <div class="slider" style="--pos:50%">
    <img class="after" src="{img[n]}" alt="{html.escape(title)} 제안 렌더">
    <img class="before" src="{before[f]}" alt="{html.escape(title)} 현재 사진">
    <span class="tag l">현재</span><span class="tag r">제안</span>
    <div class="handle" aria-hidden="true"></div>
    <input type="range" min="0" max="100" value="50" aria-label="{html.escape(title)} 비교 위치">
  </div>
  <figcaption><b>{html.escape(title)}</b>{html.escape(cap)}</figcaption>
</figure>'''

gal_html = ''
for n, t, c in GALLERY:
    gal_html += f'''
<figure class="shot"><a href="#v-{n}"><img src="{img[n]}" alt="{html.escape(t)}" loading="lazy"></a>
<figcaption><b>{html.escape(t)}</b>{html.escape(c)}</figcaption></figure>
<a class="lightbox" id="v-{n}" href="#gallery"><img src="{img[n]}" alt=""></a>'''

req_html = ''.join(f'<tr><td>{i}</td><td>{html.escape(a)}</td><td>{html.escape(b)}</td><td class="mono">{html.escape(c)}</td></tr>'
                   for i, (a, b, c) in enumerate(REQS, 1))

import json, math
PANO_DIR = OUT + '/pano'
SPOTS = [
    dict(id='entry', label='문 안쪽', pos=[1.1, 1.1, 1.5], thetaC=0.0, yaw=0.75,
         links=[dict(to='center', at=[5.8, 3.0, 0.0], label='하얀 책상 옆'), dict(to='desk', at=[10.2, 1.25, 0.0], label='창가 테이블')]),
    dict(id='center', label='하얀 책상 옆', pos=[5.8, 3.0, 1.5], thetaC=0.0, yaw=1.45,
         links=[dict(to='entry', at=[1.1, 1.1, 0.0], label='문 안쪽'), dict(to='desk', at=[10.2, 1.25, 0.0], label='창가 테이블')]),
    dict(id='desk', label='창가 테이블 앞', pos=[10.2, 1.25, 1.45], thetaC=0.0, yaw=0.35,
         links=[dict(to='center', at=[5.8, 3.0, 0.0], label='하얀 책상 옆'), dict(to='entry', at=[1.1, 1.1, 0.0], label='문 안쪽')]),
]
have_pano = all(os.path.exists(f'{PANO_DIR}/pano_{s["id"]}.png') for s in SPOTS)
tour_html = ''
if have_pano:
    for s in SPOTS:
        s['img'] = b64(f'{PANO_DIR}/pano_{s["id"]}.png', maxw=3072, q=84)
    tour_html = r'''
<style>
.tour{position:relative;border-radius:12px;overflow:hidden;background:#111;aspect-ratio:16/9;margin-top:8px;touch-action:none;cursor:grab;outline:none}
.tour.drag{cursor:grabbing}
.tour canvas{position:absolute;inset:0;width:100%;height:100%;display:block}
.tour .hs{position:absolute;transform:translate(-50%,-50%);display:flex;flex-direction:column;align-items:center;gap:6px;border:0;background:none;padding:0;cursor:pointer;font:inherit}
.tour .hs i{width:44px;height:44px;border-radius:50%;border:3px solid #fff;background:rgba(47,93,80,.55);box-shadow:0 2px 12px rgba(0,0,0,.45);transition:transform .15s}
.tour .hs:hover i,.tour .hs:focus-visible i{transform:scale(1.15);background:rgba(47,93,80,.85)}
.tour .hs span{padding:3px 10px;border-radius:99px;background:rgba(0,0,0,.6);color:#fff;font-size:13px;white-space:nowrap}
.tour .spots{position:absolute;left:12px;bottom:12px;display:flex;gap:6px;flex-wrap:wrap}
.tour .spots button{border:0;border-radius:99px;padding:6px 12px;background:rgba(0,0,0,.55);color:#fff;font-size:13px;font-family:inherit;cursor:pointer}
.tour .spots button[aria-pressed=true]{background:#fff;color:#111}
.tour .hint{position:absolute;right:12px;top:12px;padding:4px 10px;border-radius:99px;background:rgba(0,0,0,.55);color:#fff;font-size:13px;pointer-events:none;transition:opacity .4s}
.tour .fs{position:absolute;right:12px;bottom:12px;border:0;border-radius:8px;padding:6px 10px;background:rgba(0,0,0,.55);color:#fff;font-size:13px;font-family:inherit;cursor:pointer}
.tour:fullscreen{aspect-ratio:auto;border-radius:0}
.tour .fallback{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
</style>
<h2>360° 둘러보기</h2>
<p>마우스로 끌어 둘러보고, 휠이나 두 손가락으로 확대합니다. 바닥의 동그라미를 누르면 그 지점으로 이동합니다.</p>
<div class="tour" id="tour" tabindex="0" aria-label="360도 둘러보기. 화살표 키로 회전, +와 - 키로 확대">
  <canvas></canvas><div class="layer"></div>
  <div class="spots" role="group" aria-label="지점 고르기"></div>
  <div class="hint">드래그해서 둘러보기</div>
  <button class="fs" type="button">전체 화면</button>
</div>
<script>
(()=>{
const SPOTS=__DATA__;
const el=document.getElementById('tour'),cv=el.querySelector('canvas'),layer=el.querySelector('.layer'),bar=el.querySelector('.spots'),hint=el.querySelector('.hint');
const gl=cv.getContext('webgl',{antialias:false});
let cur=SPOTS[0],yaw=cur.yaw,pitch=-0.08,fov=1.45,auto=true,tex=null,loc={};
if(!gl){const im=document.createElement('img');im.className='fallback';im.src=cur.img;el.prepend(im);cv.remove();hint.textContent='이 브라우저는 3D를 지원하지 않아 펼친 사진으로 보여 줍니다';return;}
const vs='attribute vec2 p;varying vec2 q;void main(){q=p;gl_Position=vec4(p,0.,1.);}';
const fs='precision highp float;uniform sampler2D t;uniform float yw,pt,tf,asp,tc;varying vec2 q;'+
'void main(){vec3 d=normalize(vec3(q.x*tf*asp,q.y*tf,1.));float cp=cos(pt),sp=sin(pt);vec3 e=vec3(d.x,d.y*cp+d.z*sp,-d.y*sp+d.z*cp);'+
'float cy=cos(yw),sy=sin(yw);vec3 w=e.z*vec3(cy,sy,0.)+e.x*vec3(sy,-cy,0.)+e.y*vec3(0.,0.,1.);'+
'float th=atan(w.y,w.x),ph=asin(clamp(w.z,-1.,1.));gl_FragColor=texture2D(t,vec2(fract(.5-(th-tc)/6.2831853),.5+ph/3.1415927));}';
function sh(type,src){const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);return s;}
const pr=gl.createProgram();gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(pr);gl.useProgram(pr);
const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,1,-1,-1,1,1,1]),gl.STATIC_DRAW);
const ap=gl.getAttribLocation(pr,'p');gl.enableVertexAttribArray(ap);gl.vertexAttribPointer(ap,2,gl.FLOAT,false,0,0);
['yw','pt','tf','asp','tc'].forEach(k=>loc[k]=gl.getUniformLocation(pr,k));
const cache={};
function load(s,cb){if(cache[s.id])return cb(cache[s.id]);const im=new Image();im.onload=()=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im);['TEXTURE_WRAP_S','TEXTURE_WRAP_T'].forEach(k=>gl.texParameteri(gl.TEXTURE_2D,gl[k],gl.CLAMP_TO_EDGE));
gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);cache[s.id]=t;cb(t);};im.src=s.img;}
function go(id,keepYaw){const s=SPOTS.find(x=>x.id===id);load(s,t=>{tex=t;cur=s;if(!keepYaw)yaw=s.yaw;build();});}
function build(){layer.innerHTML='';cur.links.forEach(l=>{const bt=document.createElement('button');bt.className='hs';bt.type='button';
bt.innerHTML='<i></i><span>'+l.label+'</span>';bt.onclick=e=>{e.stopPropagation();const dx=l.at[0]-cur.pos[0],dy=l.at[1]-cur.pos[1];yaw=Math.atan2(dy,dx);go(l.to,true);};bt._l=l;layer.appendChild(bt);});
bar.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x.dataset.id===cur.id));}
SPOTS.forEach(s=>{const bt=document.createElement('button');bt.type='button';bt.textContent=s.label;bt.dataset.id=s.id;bt.onclick=e=>{e.stopPropagation();go(s.id)};bar.appendChild(bt);});
function frame(){const W=cv.clientWidth,H=cv.clientHeight,dpr=Math.min(devicePixelRatio||1,2);
if(cv.width!==Math.round(W*dpr)||cv.height!==Math.round(H*dpr)){cv.width=Math.round(W*dpr);cv.height=Math.round(H*dpr);}
if(auto)yaw+=0.0008;
const tf=Math.tan(fov/2),asp=W/H;gl.viewport(0,0,cv.width,cv.height);
if(tex){gl.bindTexture(gl.TEXTURE_2D,tex);gl.uniform1f(loc.yw,yaw);gl.uniform1f(loc.pt,pitch);gl.uniform1f(loc.tf,tf);gl.uniform1f(loc.asp,asp);gl.uniform1f(loc.tc,cur.thetaC);gl.drawArrays(gl.TRIANGLE_STRIP,0,4);}
const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
const f=[cy*cp,sy*cp,sp],u=[-cy*sp,-sy*sp,cp],r=[sy,-cy,0];
layer.querySelectorAll('.hs').forEach(bt=>{const l=bt._l;const w=[l.at[0]-cur.pos[0],l.at[1]-cur.pos[1],l.at[2]-cur.pos[2]];
const z=w[0]*f[0]+w[1]*f[1]+w[2]*f[2],x=w[0]*r[0]+w[1]*r[1],y=w[0]*u[0]+w[1]*u[1]+w[2]*u[2];
if(z<0.15){bt.style.display='none';return;}const sx=x/(z*tf*asp),syy=y/(z*tf);
if(Math.abs(sx)>1.1||Math.abs(syy)>1.1){bt.style.display='none';return;}
bt.style.display='flex';bt.style.left=((sx+1)/2*W)+'px';bt.style.top=((1-syy)/2*H)+'px';});
requestAnimationFrame(frame);}
let drag=null,pts=new Map(),pinch=0;
function stop(){auto=false;hint.style.opacity=0;}
el.addEventListener('pointerdown',e=>{if(e.target.closest('button'))return;stop();el.setPointerCapture(e.pointerId);pts.set(e.pointerId,[e.clientX,e.clientY]);drag=[e.clientX,e.clientY];el.classList.add('drag');});
el.addEventListener('pointermove',e=>{if(!pts.has(e.pointerId))return;pts.set(e.pointerId,[e.clientX,e.clientY]);
if(pts.size===2){const [a,c]=[...pts.values()];const d=Math.hypot(a[0]-c[0],a[1]-c[1]);if(pinch)fov=Math.min(1.9,Math.max(0.5,fov*pinch/d));pinch=d;return;}
const k=fov/cv.clientHeight;yaw+=(e.clientX-drag[0])*k;pitch=Math.max(-1.35,Math.min(1.35,pitch+(e.clientY-drag[1])*k));drag=[e.clientX,e.clientY];});
const up=e=>{pts.delete(e.pointerId);pinch=0;if(!pts.size)el.classList.remove('drag');else drag=[...pts.values()][0];};
el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up);
el.addEventListener('wheel',e=>{e.preventDefault();stop();fov=Math.min(1.9,Math.max(0.5,fov*Math.exp(e.deltaY*0.001)));},{passive:false});
el.addEventListener('keydown',e=>{const m={ArrowLeft:[.06,0],ArrowRight:[-.06,0],ArrowUp:[0,.05],ArrowDown:[0,-.05]}[e.key];
if(m){e.preventDefault();stop();yaw+=m[0];pitch=Math.max(-1.35,Math.min(1.35,pitch+m[1]));}
if(e.key==='+'||e.key==='=')fov=Math.max(0.5,fov*0.9);if(e.key==='-')fov=Math.min(1.9,fov*1.1);});
el.querySelector('.fs').onclick=e=>{e.stopPropagation();document.fullscreenElement?document.exitFullscreen():el.requestFullscreen&&el.requestFullscreen();};
go(cur.id);requestAnimationFrame(frame);
})();
</script>'''.replace('__DATA__', json.dumps(SPOTS, ensure_ascii=False))

page = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>도서관 공간 재구성안 v14 · ABC Forest 시트지</title>
<style>
:root{{--bg:#f6f4ef;--ink:#23211d;--mut:#6c675d;--line:#dcd6ca;--acc:#2f5d50;--card:#fffdf8}}
@media (prefers-color-scheme:dark){{:root{{--bg:#191816;--ink:#ece8df;--mut:#a39d90;--line:#36332e;--acc:#8cc2ac;--card:#22211e}}}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 -apple-system,"Apple SD Gothic Neo","Pretendard",system-ui,sans-serif}}
main{{max-width:1180px;margin:0 auto;padding:48px 24px 80px}}
header h1{{font-size:clamp(26px,3.4vw,38px);line-height:1.25;margin:0 0 10px;letter-spacing:-.01em}}
header p{{margin:0;color:var(--mut);max-width:760px}}
.meta{{display:flex;gap:18px;flex-wrap:wrap;margin-top:16px;font-size:14px;color:var(--mut)}}
.meta span b{{color:var(--ink);font-weight:600}}
h2{{font-size:20px;margin:56px 0 6px}}
h2+p{{margin:0 0 20px;color:var(--mut)}}
.cmp{{margin:0 0 36px}}
.slider{{position:relative;overflow:hidden;border-radius:10px;background:#000;aspect-ratio:4/3;user-select:none}}
.cmp.portrait .slider{{aspect-ratio:3/4;max-width:620px}}
.slider img{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;display:block}}
.slider .before{{clip-path:inset(0 calc(100% - var(--pos)) 0 0)}}
.slider input{{position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:ew-resize;margin:0}}
.slider .handle{{position:absolute;top:0;bottom:0;left:var(--pos);width:2px;background:#fff;transform:translateX(-1px);box-shadow:0 0 0 1px rgba(0,0,0,.25);pointer-events:none}}
.slider .handle::after{{content:"";position:absolute;top:50%;left:50%;width:38px;height:38px;border-radius:50%;background:#fff;transform:translate(-50%,-50%);box-shadow:0 2px 10px rgba(0,0,0,.35)}}
.slider input:focus-visible ~ .handle::after,.slider input:focus-visible + .handle::after{{outline:3px solid var(--acc)}}
.tag{{position:absolute;top:12px;padding:3px 10px;border-radius:99px;background:rgba(0,0,0,.55);color:#fff;font-size:13px;pointer-events:none}}
.tag.l{{left:12px}}.tag.r{{right:12px}}
figcaption{{margin-top:10px;color:var(--mut);font-size:15px}}
figcaption b{{display:block;color:var(--ink);font-weight:600}}
.grid{{display:grid;grid-template-columns:repeat(2,1fr);gap:28px}}
@media (max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.shot{{margin:0}}
.shot img{{width:100%;aspect-ratio:3/2;object-fit:cover;border-radius:10px;display:block}}
.lightbox{{display:none}}
.lightbox:target{{display:flex;position:fixed;inset:0;z-index:9;background:rgba(10,10,10,.92);align-items:center;justify-content:center;padding:24px}}
.lightbox img{{max-width:100%;max-height:100%;border-radius:6px}}
table{{width:100%;border-collapse:collapse;font-size:15px;background:var(--card);border-radius:10px;overflow:hidden}}
th,td{{text-align:left;padding:11px 14px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:13px;color:var(--mut);font-weight:600}}
td:first-child{{width:36px;color:var(--mut);font-variant-numeric:tabular-nums}}
.mono{{font:13px/1.6 ui-monospace,Menlo,monospace;color:var(--mut);white-space:nowrap}}
.notes{{font-size:15px;color:var(--mut)}}
.notes li{{margin:4px 0}}
</style></head><body><main>
<header>
<h1>도서관 공간 재구성안 v14<br>ABC Forest 시트지 · 360° 둘러보기 · 견적서 (안)</h1>
<p>원본에서 너무 꾸민 부분을 걷어 낸 현실안입니다. 원목(기둥·벤치·하부장)과 연두 벽은 그대로 두고, 창가 청음 테이블, 책장 재활용 4칸과 베이지 도색, 영어 타이틀, 비상문 「ABC Forest」 시트지만 합니다.</p>
<div class="meta"><span><b>360° 지점</b> 3곳</span><span><b>시점 렌더</b> 8개</span><span><b>렌더</b> Blender 5.2 Cycles · 노이즈 제거</span><span><b>재질</b> Poly Haven CC0</span><span><b>가정 치수</b> 방 11.7 × 4.5m, 천장 2.7m</span></div>
</header>
{tour_html}

<h2>현재 사진과 비교</h2>
<p>사진 속 사람은 흐리게 처리했습니다. 렌더 시점은 사진과 비슷한 위치에 놓았지만 렌즈까지 똑같지는 않습니다.</p>
{compare_html}

<h2 id="gallery">장면별 렌더</h2>
<p>사진을 누르면 크게 보입니다.</p>
<div class="grid">{gal_html}</div>

<h2>메일 요구사항 대조</h2>
<p>메일에서 요청한 7개 항목이 어느 렌더에 보이는지 정리했습니다.</p>
<table><thead><tr><th>#</th><th>요청</th><th>반영</th><th>보이는 렌더</th></tr></thead><tbody>{req_html}</tbody></table>

<h2 id="estimate">견적 (안)</h2>
<p>시트지, 책장 리폼·목공, 창가 테이블, 의자, 배선, 서가형 책장 여섯 항목입니다. 수량은 모델 치수, 단가는 시세 추정입니다. <a href="estimate.html">세부 견적서 보기 →</a></p>
<table><thead><tr><th>항목</th><th style="text-align:right">금액 (원)</th></tr></thead><tbody><tr><td>1. 시트지 작업 (비상문)</td><td class="mono" style="text-align:right">800,000</td></tr><tr><td>2. 책장 리폼 및 목공</td><td class="mono" style="text-align:right">4,020,000</td></tr><tr><td>3. 창가 테이블 (3.8 × 0.5m, 5석)</td><td class="mono" style="text-align:right">2,120,000</td></tr><tr><td>4. 의자</td><td class="mono" style="text-align:right">550,000</td></tr><tr><td>5. 배선</td><td class="mono" style="text-align:right">850,000</td></tr><tr><td>6. 오픈형 책장 (기존 입구 책장 재사용)</td><td class="mono" style="text-align:right">400,000</td></tr>
<tr><td><b>공급가액</b></td><td class="mono" style="text-align:right"><b>8,740,000</b></td></tr>
<tr><td>부가세 10%</td><td class="mono" style="text-align:right">874,000</td></tr>
<tr><td><b>합계</b> (예산 1,000만 원, 남는 금액 386,000원)</td><td class="mono" style="text-align:right"><b>9,614,000</b></td></tr></tbody></table>

<h2>알아 둘 점</h2>
<ul class="notes">
<li>실측 자료가 없어 사진 원근으로 치수를 추정한 개념안입니다. 시공 도면으로 쓸 수 없습니다.</li>
<li>방 치수는 창가 샷시(교실 반 칸)와 책장 22칸으로 추정했습니다. 선반 조명, 빅북 서가, 소파 변경처럼 예산 밖 항목은 넣지 않았습니다. 연두 벽의 그림 액자와 나무 장식은 책장이 높아져 가리는 만큼 옮겨 걸어야 합니다.</li>
<li>빅북 표지는 저작권 문제가 없도록 따로 그린 가상 표지입니다.</li>
<li>편집 원본: <span class="mono">output/v14/library_v14.blend</span> (텍스처 포함) · 장면 스크립트: <span class="mono">work_v14/build_v14.py</span></li>
</ul>
</main>
<script>
document.querySelectorAll('.slider').forEach(s=>{{const r=s.querySelector('input');const f=()=>s.style.setProperty('--pos',r.value+'%');r.addEventListener('input',f);f();}});
document.addEventListener('keydown',e=>{{if(e.key==='Escape'&&location.hash.startsWith('#v-'))location.hash='gallery';}});
</script>
</body></html>'''
open(OUT + '/index.html', 'w').write(page)
print('wrote', OUT + '/index.html', round(len(page) / 1e6, 1), 'MB')
