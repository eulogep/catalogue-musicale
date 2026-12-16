import math
G='''<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffb38a"/><stop offset=".55" stop-color="#ff5c8a"/><stop offset="1" stop-color="#c2307a"/></linearGradient>
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a1d2e"/><stop offset="1" stop-color="#141016"/></linearGradient>
<radialGradient id="glow" cx=".5" cy=".45" r=".55"><stop offset="0" stop-color="#ff5c8a" stop-opacity=".35"/><stop offset="1" stop-color="#ff5c8a" stop-opacity="0"/></radialGradient>
</defs>'''
def wrap(inner,bg=True):
    b='<rect width="512" height="512" rx="116" fill="url(#bg)"/><rect width="512" height="512" rx="116" fill="url(#glow)"/>' if bg else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">{G}{b}{inner}</svg>'
# 1. Spirale-rose : une rose vue du dessus dessinée par un sillon qui s'enroule (son + fleur)
pts=[]
cx,cy=256,214
for i in range(0,700):
    t=i/700*4.3*math.pi
    r=10+t*10.5
    # ondulation = pétales qui s'ouvrent
    r*=1+0.13*math.sin(5*t/2+0.6)
    pts.append((cx+r*math.cos(t-1.2),cy+r*math.sin(t-1.2)))
d='M'+' L'.join(f'{x:.1f},{y:.1f}' for x,y in pts)
spiral=f'<path d="M250 318 C254 370 248 410 232 446" fill="none" stroke="#ffb38a" stroke-width="18" stroke-linecap="round"/><path d="M250 404 C280 380 318 382 336 396 C310 420 276 424 250 404 Z" fill="#ffb38a"/><path d="{d}" fill="none" stroke="url(#g)" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>'
open('A.svg','w').write(wrap(spiral))
# 2. Disque-pétale : un vinyle dont le centre est une rose à 5 pétales
grooves=''.join(f'<circle cx="256" cy="256" r="{r}" fill="none" stroke="#ffffff" stroke-opacity="{0.05+0.03*(i%2)}" stroke-width="2"/>' for i,r in enumerate(range(118,186,9)))
pet=''
for k in range(5):
    a=k*72-90
    pet+=f'<ellipse cx="256" cy="214" rx="34" ry="46" fill="url(#g)" opacity=".92" transform="rotate({a+90} 256 256)"/>'
disc=f'''<circle cx="256" cy="256" r="196" fill="#0c090d"/>{grooves}
<path d="M120 170 A170 170 0 0 1 210 96" fill="none" stroke="#fff" stroke-opacity=".18" stroke-width="10" stroke-linecap="round"/>
{pet}<circle cx="256" cy="256" r="26" fill="#141016"/><circle cx="256" cy="256" r="9" fill="#ffb38a"/>'''
open('B.svg','w').write(wrap(disc))
# 3. Monogramme R : fût + boucle-pétale + jambe en barres d'égaliseur
bars=''.join(f'<rect x="{262+i*42}" y="{300+i*0}" width="28" height="{h}" rx="14" fill="url(#g)"/>' for i,h in enumerate([118,84,140]))
mono=f'''<rect x="132" y="104" width="58" height="312" rx="29" fill="url(#g)"/>
<path d="M161 104 H272 C352 104 392 152 392 206 C392 260 352 296 288 296 H190" fill="none" stroke="url(#g)" stroke-width="58" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="282" cy="200" r="24" fill="#141016"/><circle cx="282" cy="200" r="8" fill="#ffb38a"/>
<path d="M272 306 L386 412" fill="none" stroke="url(#g)" stroke-width="58" stroke-linecap="round" stroke-dasharray="22 34"/>'''
open('C.svg','w').write(wrap(mono))
