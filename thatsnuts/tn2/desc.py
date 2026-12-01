import json,re
D=json.load(open('words.json')); OFFS=D['offs']; GAP=D['gap']; plan=json.load(open('plan.json')); PH=json.load(open('photos.json'))
def mmss(t): t=int(t); return f"{t//60}:{t%60:02d}"
ch=[(0,'Two crews, one mountain'),(OFFS[1]-GAP,'A city running out of water'),(OFFS[2]-GAP,'The problem of digging blind'),(OFFS[3]-GAP,'How to aim through a mountain'),(OFFS[4]-GAP,'The detour'),(OFFS[5]-GAP,'The catching trick'),(OFFS[6]-GAP,'A tunnel inside a tunnel'),(OFFS[7]-GAP,'The hidden spring and a thousand years of water'),(OFFS[8]-GAP,'Where they met')]
used=[]
for p in plan:
    for k in (p.get('src'),p.get('pbg'),p.get('photo')):
        if k in PH and k not in used: used.append(k)
L=[]
L.append("Two crews. One mountain. More than a kilometre of solid limestone between them. In the 6th century BC, on the Greek island of Samos, the engineer Eupalinos had two teams dig toward each other by lamplight, and they met almost dead on. Here's how he aimed a tunnel through a mountain with nothing but geometry: the mountain line, the 22.5° detour, the deliberate 'catching' dog-leg, the vertical safety window and the hidden water channel underneath.")
L.append("")
L.append("CHAPTERS")
for t,n in ch: L.append(f"{mmss(t)} {n}")
L.append("")
L.append("SOURCES")
L+=["Wikipedia, \"Tunnel of Eupalinos\" (citing H. J. Kienast's survey for the German Archaeological Institute): https://en.wikipedia.org/wiki/Tunnel_of_Eupalinos",
"American Society of Civil Engineers, \"Tunnel of Eupalinos\" (International Historic Civil Engineering Landmark, 2017): https://www.asce.org/about-civil-engineering/history-and-heritage/historic-landmarks/tunnel-of-eupalinos",
"Herodotus, Histories 3.60",
"Visit Greece (Greek National Tourism Organisation), \"The Tunnel of Eupalinos\": https://www.visitgreece.gr/en/experiences/culture/archaeological-sites-monuments/the-tunnel-of-eupalinos",
"GreekReporter (Dec 2025), \"Eupalinos Tunnel, a Masterpiece of Ancient Engineering\": https://greekreporter.com/2025/12/12/eupalinos-tunnel-a-masterpiece-of-ancient-engineering-opens-to-public/",
"Note: the surveying method shown (mountain line, sight lines) is the reconstruction researchers favour; the instruments Eupalinos used are not known, and the start date is debated (c. 550 vs c. 530 BC)."]
L.append("")
L.append("VIDEO EXCERPTS (short clips used for commentary and education)")
L+=["\"The Tunnel of Samos\", Project MATHEMATICS! (Tom M. Apostol, California Institute of Technology, 1995), via the Internet Archive"]
L.append("")
L.append("PHOTOS (Wikimedia Commons)")
from collections import OrderedDict
G=OrderedDict()
for k in used:
    x=PH[k]; a=re.sub(r'\s+',' ',x['art']).replace('&amp;','&').strip()[:50] or 'unknown'
    a=re.sub(r' at (English|German) Wikipedia','',a)
    G.setdefault((a,x['lic']),[]).append(re.sub(r'\.(jpg|JPG|jpeg)$','',x['title'][5:]))
for (a,lic),ts in G.items():
    L.append(f"{a} ({lic}): " + '; '.join(ts))
L.append("3D cutaways, isometric models, diagrams and maps: That's Nuts! (Blender + code). Map data: Natural Earth (public domain).")
L.append("")
L.append("MUSIC")
for n in ['Lightless Dawn','Aurea Carmina','Mining by Moonlight','Thinking Music','Hidden Agenda','Heroic Age','Investigations','Arcadia','Ascending the Vale']:
    L.append(f"\"{n}\" Kevin MacLeod (incompetech.com), Licensed under Creative Commons: By Attribution 4.0 License, http://creativecommons.org/licenses/by/4.0/")
L.append("")
L.append("Business inquiries: thatsnuts@ugaritstudios.com")
L.append("")
L.append("#engineering #ancientgreece #tunnel #history #howitworks")
open('description.txt','w').write('\n'.join(L))
print(len('\n'.join(L)))
