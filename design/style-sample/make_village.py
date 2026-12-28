"""Samples of the Village: python make_village.py <output folder>. Run make.py into the same folder first."""
import pathlib,re,sys
S=pathlib.Path(sys.argv[1]); A=pathlib.Path('design/assets'); rd=lambda n:(A/n).read_text(encoding='utf-8')
def cut(s,key):
    i=s.index(f'<g id="{key}"'); d=0
    for m in re.finditer(r'<(/?)g\b[^>]*?(/?)>',s[i:]):
        d+=-1 if m[1] else (0 if m[2] else 1)
        if d==0: return s[:i]+s[i+m.end():]
m=rd('map.svg')
HOUSES=['maple','brightpage','quicksheets','kapit','santos','steadyweek','northside','pointfive']
for h in HOUSES: m=cut(m,'map-house-'+h)
LOTS={'quicksheets':(236,306),'brightpage':(1000,226),'kapit':(1235,488),'steadyweek':(200,650),'maple':(560,176),'northside':(470,776),'pointfive':(848,782)}
PLACE={'quicksheets':(131,103.45,1.05),'brightpage':(902,28.56,.98),'kapit':(1120,251.88,1.15),'steadyweek':(102,472.61,.98)}
SIGN={'quicksheets':('QuickSheets Studio',236,354,80),'brightpage':('BrightPage',1000,264,70),'kapit':('Kapit Tutoring Co-op',1235,524,100),'steadyweek':('Steady Week',200,688,70)}
def art(svg,x,y,k,extra=''): return f'<div class="map-piece" style="position:absolute;left:{x}px;top:{y}px;transform:scale({k});transform-origin:0 0;{extra}">{svg}</div>'
face=re.sub('(?i)#ff7db4','#c9b3f7',rd('face-principal.svg'))
def puff(x,y):
    c=[(-95,20,34),(-60,-18,38),(-18,-46,40),(32,-44,42),(72,-14,38),(98,22,34),(-70,50,36),(-24,58,38),(26,58,40),(72,52,34)]
    return f'<svg class="map-piece" style="position:absolute;left:{x-160}px;top:{y-130}px" width=320 height=240 viewBox="-160 -120 320 240">'+''.join(f'<circle cx={a} cy={b} r={r} fill="{"var(--smoke2)" if i%3==0 else "var(--smoke)"}"/>' for i,(a,b,r) in enumerate(c))+'<path d="M-128 -62L-146 -80M0 -98V-118M126 -60L144 -78" stroke-width=5 stroke-linecap=round class=dash /></svg>'
def page(name,theme,built,title,line,msgs,choices,puffing=None,evicted=()):
    base=(S/f'{theme}.html').read_text(encoding='utf-8')
    head=base[:base.index('<div id=map>')].replace('</style>',''':root{--smoke:#fffaf0;--smoke2:#ded3f3}:root[data-theme=night]{--smoke:#a9a2dc;--smoke2:#8378b0}
.dash{stroke:var(--line)!important;stroke-width:5!important}.lot b{position:absolute;left:0;top:9px;width:170px;text-align:center;font:800 12px G;letter-spacing:.8px;text-transform:uppercase;color:#2a1f3d}
#win{left:auto!important;right:24px;top:auto!important;bottom:24px;width:420px!important;height:auto!important;padding:62px 16px 16px;display:grid;gap:10px}
#win .msg{position:relative;left:auto;right:auto;justify-self:start;max-width:330px}#win .msg.sun{justify-self:end}#win .picks{display:flex;gap:8px;flex-wrap:wrap}#win .in{display:flex;gap:10px}#win .in .msg{flex:1;max-width:none;color:var(--soft)}#win .in .btn{position:relative;width:52px;height:50px;--r:14px;font-size:26px}</style>''',1)
    b='<div id=map>'+m+'</div>'
    for k,(x,y) in LOTS.items():
        if k not in built: b+=f'<div class="map-piece lot" style="position:absolute;left:{x-85}px;top:{y-52}px">{rd("empty-lot.svg")}<b>{"Evicted" if k in evicted else "Empty lot"}</b></div>'
    b+=art(rd('town-hall.svg'),567,240,.9)
    for k in built:
        x,y,z=PLACE[k]; b+=art(rd(f'house-{k}.svg'),x,y,z)
    if puffing: b+=puff(*puffing)
    for k in evicted: b+='<div style="opacity:.8">'+puff(LOTS[k][0],LOTS[k][1]-85)+'</div>'+f'<div class="box sign bad" style="left:{LOTS[k][0]}px;top:{LOTS[k][1]-62}px;--bg:var(--tomato);color:#2a1f3d"><b>Evicted</b></div>'
    for k in built:
        n,x,y,s=SIGN[k]; b+=f'<div class="box sign {"hired" if puffing and k==built[-1] else ""}" style="left:{x}px;top:{y}px"><b>{n}</b><i>{s}</i></div>'
    b+='<div class="box sign sun" style="left:720px;top:612px;--bg:var(--sun);flex-direction:column;gap:0;padding:9px 22px 13px"><span class=let style="font-size:24px">Town Hall</span>Records and controls</div>'
    b+=f'<div class="box card" style="left:24px;top:20px"><span style="font-size:18px">The Village</span><div class=let>{title}</div>{line}</div>'
    b+=f'<div class="box btn" style="left:1140px;top:24px;width:138px;height:62px">{"Day" if theme=="night" else "Night"}</div>'+('<div class="box btn" style="left:1292px;top:24px;width:124px;height:62px;--bg:var(--tomato)"><span class=let>Stop</span></div>' if built else '')
    b+='<div class="box sun" style="right:24px;top:98px;padding:6px 14px 9px;--bg:var(--sun);--r:11px;font-size:18px">Sample data. All families are made up.</div><div class="box" style="right:24px;top:140px;padding:6px 14px 9px;--r:11px;font-size:18px">Claude sign-in</div>'
    b+=f'<div class=box id=win><div class=bar>{face}<span class=let>Mayor</span><u>-x</u></div>'+''.join(f'<div class="box msg {"sun" if w else ""}" style="{"--bg:var(--sun)" if w else ""}">{t}</div>' for w,t in msgs)
    if choices: b+='<div class=picks>'+''.join(f'<div class="box msg" style="{"--bg:var(--teal);color:#2a1f3d" if i==0 else ""}">{"&gt; " if i==0 else ""}{c}</div>' for i,c in enumerate(choices))+'</div>'
    b+='<div class=in><div class="box msg">Type a message...</div><div class="box btn sun" style="--bg:var(--sun)">&uarr;</div></div></div><div id=grain></div>'
    (S/f'{name}.html').write_text(head+b,encoding='utf-8')
page('v1-first-start','day',[],'A quiet village','Only the Town Hall is here so far.',[(0,'Welcome! I am the Mayor. What should Lia learn next?')],[])
page('v2-first-hire','day',['quicksheets'],'QuickSheets moves in','The Mayor just hired it.',[(0,'I hired QuickSheets. It has the higher score, 80 against 70.'),(1,'who is that?'),(0,'It makes fraction worksheets. Click its building to see its record.')],[],(236,215))
page('v4-evicted','day',['brightpage','kapit'],'QuickSheets is evicted','It sent 3 wrong answers. Score 80 to 60.',[(0,'Code found 3 wrong answers, so QuickSheets has to leave. I hired BrightPage. It has 70 against 60.')],[],None,['quicksheets'])
page('v3-night-later','night',['brightpage','kapit','steadyweek'],'The pack is ready','Read it in the Town Hall.',[(0,'Everyone finished. Do you approve the pack?')],['Approve pack','Reject pack','Look first'])
