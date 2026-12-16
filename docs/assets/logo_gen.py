import math, random
random.seed(7)
DEF='''<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2b1730"/><stop offset="1" stop-color="#0f0b12"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ff5c8a" stop-opacity=".45"/><stop offset="1" stop-color="#ff5c8a" stop-opacity="0"/></radialGradient>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffc79a"/><stop offset=".5" stop-color="#ff5c8a"/><stop offset="1" stop-color="#9b3cf0"/></linearGradient>
<linearGradient id="g2" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="#ff5c8a"/><stop offset="1" stop-color="#ffc79a"/></linearGradient>
</defs>'''
def wrap(inner,glow=True):
    gl='<circle cx="256" cy="256" r="230" fill="url(#glow)"/>' if glow else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">{DEF}<rect width="512" height="512" rx="116" fill="url(#bg)"/>{gl}{inner}</svg>'
def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def hx(c): return '#%02x%02x%02x'%c
P=[(255,199,154),(255,92,138),(155,60,240),(255,92,138),(255,199,154)]
def pal(t):
    t=t%1*4; i=int(t); return hx(lerp(P[i],P[i+1],t-i))
# 1. Rose sonore : forme d'onde radiale dessinant une rose à 5 pétales
bars=''
N=90
for i in range(N):
    th=2*math.pi*i/N
    L=26+150*abs(math.cos(2.5*th))**0.9*(0.82+0.18*random.random())
    r0=52
    x1,y1=256+r0*math.cos(th-math.pi/2),256+r0*math.sin(th-math.pi/2)
    x2,y2=256+(r0+L)*math.cos(th-math.pi/2),256+(r0+L)*math.sin(th-math.pi/2)
    bars+=f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{pal(i/N)}" stroke-width="7" stroke-linecap="round"/>'
c1=bars+'<circle cx="256" cy="256" r="34" fill="url(#g)"/><path d="M247 241 L270 256 L247 271 Z" fill="#141016" stroke="#141016" stroke-width="6" stroke-linejoin="round"/>'
open('A.svg','w').write(wrap(c1))
# 2. Bouton de rose = bouton Play : une rose vue de dessus, inscrite dans le triangle Play
tri='M150 108 Q150 82 174 95 L398 230 Q420 244 398 258 L174 393 Q150 406 150 380 Z'
pet=''
cx,cy=232,246
for k,(r,a) in enumerate([(118,0),(96,40),(76,95),(58,150),(42,210),(28,260),(16,320)]):
    a0=math.radians(a); a1=a0+math.radians(250)
    x0,y0=cx+r*math.cos(a0),cy+r*math.sin(a0); x1,y1=cx+r*math.cos(a1),cy+r*math.sin(a1)
    pet+=f'<path d="M{x0:.1f} {y0:.1f} A{r} {r} 0 1 1 {x1:.1f} {y1:.1f}" fill="none" stroke="#5a1236" stroke-opacity="{0.35+k*0.07:.2f}" stroke-width="9" stroke-linecap="round"/>'
c2=f'<clipPath id="ct"><path d="{tri}"/></clipPath><path d="{tri}" fill="url(#g)"/><g clip-path="url(#ct)">{pet}</g><path d="{tri}" fill="none" stroke="#ffd9bd" stroke-opacity=".5" stroke-width="3"/>'
open('B.svg','w').write(wrap(c2))
# 3. Rose des sons : rose des vents dont le centre est un vinyle, la pointe nord une note
def point(ang,length,w,c1,c2):
    a=math.radians(ang-90); ax,ay=math.cos(a),math.sin(a); px,py=-ay,ax
    tip=(256+ax*length,256+ay*length); l=(256+px*w,256+py*w); r=(256-px*w,256-py*w)
    return f'<path d="M256 256 L{l[0]:.1f} {l[1]:.1f} L{tip[0]:.1f} {tip[1]:.1f} Z" fill="{c1}"/><path d="M256 256 L{r[0]:.1f} {r[1]:.1f} L{tip[0]:.1f} {tip[1]:.1f} Z" fill="{c2}"/>'
c3=''
for a in (45,135,225,315): c3+=point(a,130,26,'#7a3a8c','#a34bff')
for a in (90,180,270): c3+=point(a,190,38,'#ff5c8a','#ffb38a')
c3+=point(0,206,40,'#ff5c8a','#ffc79a')
c3+='<circle cx="256" cy="256" r="62" fill="#0f0b12"/>'+''.join(f'<circle cx="256" cy="256" r="{r}" fill="none" stroke="#fff" stroke-opacity=".09" stroke-width="2"/>' for r in (54,46,38))+'<circle cx="256" cy="256" r="22" fill="url(#g2)"/><circle cx="256" cy="256" r="5" fill="#0f0b12"/>'
c3+='<circle cx="256" cy="256" r="232" fill="none" stroke="#ffb38a" stroke-opacity=".25" stroke-width="2" stroke-dasharray="2 10"/>'
open('C.svg','w').write(wrap(c3))
# 4. Rose lumière : pétales translucides superposés, comme des vinyles colorés
cols=['#ffc79a','#ff8a7a','#ff5c8a','#e0458f','#b44bdc','#7d5cff']
c4='<g style="mix-blend-mode:screen">'
for k,c in enumerate(cols):
    a=k*60
    c4+=f'<ellipse cx="256" cy="176" rx="66" ry="102" fill="{c}" fill-opacity=".62" transform="rotate({a} 256 256)"/>'
c4+='</g>'
c4+='<g style="mix-blend-mode:screen">'
for k,c in enumerate(cols):
    a=k*60+30
    c4+=f'<ellipse cx="256" cy="214" rx="34" ry="58" fill="{c}" fill-opacity=".55" transform="rotate({a} 256 256)"/>'
c4+='</g><circle cx="256" cy="256" r="18" fill="#fff4ec"/>'
open('D.svg','w').write(wrap(c4,glow=False))

mark=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="30 30 452 452">{DEF}{c1}</svg>'
open('A_mark.svg','w').write(mark)
