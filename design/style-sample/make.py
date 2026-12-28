import pathlib,re
root=pathlib.Path('.'); S=pathlib.Path(__import__('sys').argv[1])
m=(root/'design/assets/map.svg').read_text(encoding='utf-8')
face=(root/'design/assets/face-principal.svg').read_text(encoding='utf-8')
LILAC='#c9b3f7'
face=re.sub('(?i)#ff7db4',LILAC,face)
spec=(root/'design/DESIGN_SPEC.md').read_text(encoding='utf-8')
blocks=re.findall(r'(:root(?:\[data-theme="night"\])? \{.*?\n\})',spec,re.S)
colors='\n'.join(blocks[:2])
storm=(root/'design/assets/storm-cloud.svg').read_text(encoding='utf-8')
signs=[('Maple Learning',560,214,'70','sand'),('BrightPage',1000,264,'70','hired'),('QuickSheets Studio',236,354,'80 to 60','bad'),('Kapit Tutoring Co-op',1235,524,'100',''),('Steady Week',200,688,'70',''),('Northside Math Club',470,814,'80','sand'),('Point Five Press',848,824,'40','sand')]
sg=''.join(f'<div class="box sign {k}" style="left:{x}px;top:{y}px"><b>{n}</b><i>{s}</i></div>' for n,x,y,s,k in signs)
rows=''.join(f'<li class="box row"><b>{a}</b><s>Key: {k}</s><b>Right: {r}</b><em>Wrong</em></li>' for a,k,r in [('2/3 - 1/2','7/6','1/6'),('3/4 - 2/3','13/12','1/12'),('1/2 + 2/5','19/10','9/10')])
for THEME in ('day','night'):
  html=f'''<!doctype html><html data-theme={THEME}><meta charset=utf-8><style>
@font-face{{font-family:G;src:url(Grandstander.ttf);font-weight:100 900}}@font-face{{font-family:P;src:url(PatrickHand.ttf)}}
{colors}
:root{{--paper:#fffaf0;--sun:var(--sunshine);--win:#e4d8fb;--bar:#a88be0;--line:#241a30;--soft:#5e5275}}
:root[data-theme=night]{{--paper:#2b2156;--win:#4a3a86;--bar:#7d62c4;--line:#120b26;--soft:#c9bee8;background:#17102e}}
:root[data-theme=night] #map-night-lights,:root[data-theme=night] .lighthouse-beam{{display:inline}}
:root[data-theme=night] .lighthouse-beam *,:root[data-theme=night] #map-night-lights *{{stroke-width:0!important}}
.sun,.hired,.bad i,em,.btn.sun{{color:#2a1f3d}}
*{{box-sizing:border-box;margin:0}}body{{width:1440px;height:900px;position:relative;overflow:hidden;font:20px/1.2 P;color:var(--ink)}}
#map>svg{{position:absolute;inset:0}}
#map-ground{{filter:url(#wob);transform:scale(1.03);transform-origin:50% 50%}} .map-piece{{filter:url(#wob)}}
.map-piece path,.map-piece rect,.map-piece circle,.map-piece ellipse{{stroke:var(--line);stroke-width:2.6;stroke-linejoin:round}}
.map-piece [fill*="ground"],.map-piece [stroke]{{stroke-width:0}}
.map-piece [stroke][fill="none"],.map-piece path[stroke]{{stroke:inherit;stroke-width:revert-layer}}
.box{{position:absolute;isolation:isolate}}
.box::before{{content:"";position:absolute;inset:0;z-index:-1;background:var(--bg,var(--paper));border:4px solid var(--line);border-bottom-width:8px;border-radius:var(--r,16px);filter:url(#wob)}}
.let{{font:800 26px/1.1 G;text-transform:uppercase;letter-spacing:2.5px;color:#fff;-webkit-text-stroke:6px var(--line);paint-order:stroke fill}}
.sign{{transform:translate(-50%,-50%);display:flex;gap:10px;align-items:center;padding:8px 12px 11px 16px;white-space:nowrap;font-size:20px;--r:13px}}
.sign b,.btn{{font:800 17px G;letter-spacing:.8px;text-transform:uppercase}}.sign i{{font:800 16px G;background:var(--sun);border:2.5px solid var(--line);border-radius:9px;padding:2px 8px}}
.sign.sand i{{background:var(--sand)}}.sign.bad i{{background:var(--tomato)}}.sign.hired{{--bg:var(--sun)}}.sign.hired i{{background:#fff}}.sign i{{color:#2a1f3d}}.sign.sand i{{color:var(--ink)}}
.card{{padding:16px 22px 20px;--r:22px}} .btn{{display:grid;place-items:center;font-size:24px;padding-bottom:4px}}
ul{{list-style:none;padding:0;display:grid;gap:9px;margin:10px 0}}.row{{position:relative;display:grid;grid-template-columns:92px 104px 116px 1fr;align-items:center;padding:7px 14px 10px;--bg:var(--cream);--r:12px;font-size:21px}}.row::before{{border-width:3px;border-bottom-width:5px}}
em{{font:800 15px G;text-transform:uppercase;background:var(--tomato);border:2.5px solid var(--line);border-radius:8px;padding:3px 9px;justify-self:end}}
.chat{{left:930px;top:300px;width:470px;height:0}}
#win{{left:24px;top:470px;width:430px;height:406px;--bg:var(--win);--r:18px}}
.bar{{position:absolute;left:4px;right:4px;top:4px;height:46px;background:var(--bar);border-bottom:4px solid var(--line);border-radius:13px 13px 0 0;display:flex;align-items:center;gap:10px;padding:0 12px}}
.bar .let{{font-size:19px;-webkit-text-stroke-width:5px}}.bar svg{{width:34px;height:34px}}.bar u{{margin-left:auto;text-decoration:none;font:800 24px G;color:#fff;-webkit-text-stroke:5px var(--line);paint-order:stroke fill;letter-spacing:8px}}
.msg{{padding:10px 14px 13px;--r:14px;font-size:20px}}
.pick{{display:grid;gap:7px;font-size:20px}}
#grain{{position:absolute;inset:0;filter:url(#grainf);opacity:.16;mix-blend-mode:multiply;pointer-events:none}}
</style><svg width=0 height=0 style="position:absolute"><filter id=wob x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type=fractalNoise baseFrequency=".016" numOctaves=1 seed=4 /><feDisplacementMap in=SourceGraphic scale=5 xChannelSelector=R yChannelSelector=G /></filter>
<filter id=grainf x=0 y=0 width="100%" height="100%"><feTurbulence type=fractalNoise baseFrequency=".8" numOctaves=2 seed=8 /><feColorMatrix values="0 0 0 0 .2  0 0 0 0 .15  0 0 0 0 .1  0 0 0 2.2 -.9"/></filter></svg>
<div id=map>{m}</div><div style="position:absolute;left:155px;top:96px;transform:scale(1.25);transform-origin:0 0" class="map-piece">{storm}</div>{sg}
<div class="box sign sun" style="left:720px;top:600px;--bg:var(--sun);flex-direction:column;gap:0;padding:9px 20px 13px"><span class=let style="font-size:24px">Your house</span>Santos family</div>
<div class="box card" style="left:24px;top:20px"><span style="font-size:18px">The Neighborhood</span><div class=let>Wrong answers caught</div>Principal hired BrightPage instead.</div>
<div class="box btn" style="left:1140px;top:24px;width:138px;height:62px">{"Day" if THEME=="night" else "Night"}</div><div class="box btn" style="left:1292px;top:24px;width:124px;height:62px;--bg:var(--tomato)"><span class=let>Stop</span></div>
<div class="box sun" style="right:24px;top:98px;padding:6px 14px 9px;--bg:var(--sun);--r:11px;font-size:18px">Sample data. All families are made up.</div>
<div class="box" style="right:24px;top:140px;padding:6px 14px 9px;--r:11px;font-size:18px">Claude sign-in</div>
<div class="box card" style="right:24px;top:622px;width:456px"><div class=let style="font-size:21px;letter-spacing:1.5px">Code found 3 wrong answers</div><ul>{rows}</ul><span style="font-size:17px">QuickSheets' dishonest owner changed the answers. Claude did not.</span></div>
<div class=box id=win><div class=bar>{face}<span class=let>Principal</span><u>-x</u></div>
<div class="box msg" style="left:18px;top:64px;right:60px">QuickSheets sent 3 wrong answers, so I hired BrightPage. Its score is 70 against 60.</div>
<div class="box msg sun" style="right:18px;top:146px;--bg:var(--sun)">show me the log</div>
<div class="box msg" style="left:18px;top:204px;right:60px">Here it is. What would you like to do?</div>
<div class="box msg" style="left:18px;top:262px;--bg:var(--teal);color:#2a1f3d">&gt; Keep watching</div><div class="box msg" style="left:178px;top:262px">Back to the map</div>
<div class="box msg" style="left:18px;right:78px;bottom:18px;color:var(--soft)">Type a message...</div><div class="box btn sun" style="right:16px;bottom:18px;width:52px;height:50px;--bg:var(--sun);--r:14px;font-size:26px">&uarr;</div></div>
<div id=grain></div>'''
  (S/f'{THEME}.html').write_text(html,encoding='utf-8')

# "early": only the agents working now are in full color, everyone else is asleep.
t=(S/'day.html').read_text(encoding='utf-8')
css="""#map-house-maple,#map-house-brightpage,#map-house-kapit,#map-house-steadyweek,#map-house-northside,#map-house-pointfive{filter:url(#wob) grayscale(1) opacity(.38)}
.sign.asleep{opacity:.6}.sign.asleep b{font-size:14px}#route-quicksheets{display:inline}.storm{display:none}
#dots{left:325px;top:205px;padding:9px 14px 13px;display:flex;gap:9px;--r:14px}#dots span{width:13px;height:13px;border-radius:9px;border:2.5px solid var(--line)}"""
t=t.replace('</style>',css+'</style>',1).replace('class="map-piece"><svg width="130"','class="map-piece storm"><svg width="130"')
import re as r
i=t.index('<div class="box sign'); j=t.index('<div class="box sign sun"')
def zz(n,x,y): return f'<div class="box sign asleep" style="left:{x}px;top:{y}px"><b>{n}</b></div>'
t=t[:i]+'<div class="box sign hired" style="left:236px;top:354px"><b>QuickSheets Studio</b><i>80</i></div>'+''.join(zz(n,x,y) for n,x,y,_,_ in signs if n!='QuickSheets Studio')+t[j:]
t=t.replace('Wrong answers caught','Making the worksheet').replace('Principal hired BrightPage instead.','QuickSheets is writing 5 questions.')
i=t.index('<div class="box card" style="right:24px;top:622px'); j=t.index('<div class=box id=win>'); t=t[:i]+'<div class=box id=dots><span style="background:#f4553b"></span><span style="background:#ffc629;margin-top:-6px"></span><span style="background:#12b5a6"></span></div>'+t[j:]
t=t.replace('QuickSheets sent 3 wrong answers, so I hired BrightPage. Its score is 70 against 60.','I hired QuickSheets. It has the higher score, 80 against 70.').replace('show me the log','who is working now?').replace('Here it is. What would you like to do?','Only QuickSheets. The others are asleep.').replace('&gt; Keep watching','&gt; Show the log')
(S/'early.html').write_text(t,encoding='utf-8')
