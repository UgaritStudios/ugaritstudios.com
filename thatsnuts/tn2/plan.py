import json,re,math
D=json.load(open('words.json')); WD=D['words']; OFFS=D['offs']; GAP=D['gap']
def norm(w): return re.sub(r"[^a-z0-9]","",w.lower())
NW=[norm(w['w']) for w in WD]
def at(phrase,after=0.0,end=False):
    toks=[norm(x) for x in phrase.split() if norm(x)]
    for i in range(len(WD)):
        if WD[i]['s']<after-0.3: continue
        if NW[i:i+len(toks)]==toks:
            return WD[i+len(toks)-1]['e'] if end else WD[i]['s']
    raise Exception('phrase not found: '+phrase+' after '+str(after))
CALC=(0.0,0.125,1.0,0.875); CALCR='VIDEO: PROJECT MATHEMATICS! (CALTECH), 1995'
def cal(ss,se,label=None,sub=None,speed=1.0):
    return dict(type='clip',src='cv/samos_cal.mp4',ss=ss,se=se,crop=CALC,framed=True,credit=CALCR,label=label,sub=sub,speed=speed)
PH=json.load(open('photos.json'))
def pcred(k):
    a=re.sub(r'\s+',' ',PH[k]['art']).replace('&amp;','&').strip()
    a=re.sub(r' at (English|German|de|en)\.? ?[Ww]ikipedia.*','',a); a=re.sub(r'^The original uploader was ','',a); a=re.sub(r'^Original uploader was ','',a)
    a=a.split(' / ')[-1] if ' / ' in a else a
    if len(a)>30 or not a or 'uploader' in a: a='WIKIMEDIA COMMONS'
    lic=PH[k]['lic']
    if 'Public' in lic: return f'PHOTO: {a.upper()} (PUBLIC DOMAIN)'
    if lic=='Attribution': lic='CC BY'
    return f'PHOTO: {a.upper()}, {lic.upper()}'
def photo(k,mode='zoom',label=None,sub=None,**kw): return dict(type='photo',src=k,mode=mode,label=label,sub=sub,credit=pcred(k),**kw)
def stat(lines,**kw): return dict(type='stat',lines=lines,**kw)
B3={'island':16.0,'miss':14.0,'line':16.0,'catch':14.0,'window':12.0,'channel':18.0,'pipe':10.0,'spring':14.0}
def vlab(k,labels,label=None,sub=None,speed=1.0): return dict(type='vlab',src=f'b3d/tn3d_{k}.mp4',track=f'b3d/track_{k}.json',labels=labels,label=label,sub=sub,speed=speed)
def view(lon,lat,wd):
    h=wd*9/16*math.cos(math.radians(lat)); return (lon-wd/2,lat-h/2,lon+wd/2,lat+h/2)
S=[]
def add(t,spec,ev=None):
    spec['ev_abs']=ev or {}; S.append((round(t,3),spec))
B=lambda c:OFFS[c]
TITLES=[None,'A CITY RUNNING OUT OF WATER','THE PROBLEM OF DIGGING BLIND','HOW TO AIM THROUGH A MOUNTAIN','THE DETOUR','THE CATCHING TRICK','A TUNNEL INSIDE A TUNNEL','THE HIDDEN SPRING','WHERE THEY MET']
def chap(c): add(B(c)-GAP, dict(type='chapter',num=(f'CHAPTER {c}' if c<8 else None),title=TITLES[c]))
# ================= COLD OPEN =================
add(0.0, photo('gr_a','zoom',focus=(0.5,0.45,1.35)))
a=at('More than a kilometre'); add(a, cal(1257.3,1264.0,label='TUNNEL OF EUPALINOS',sub='SAMOS, GREECE'))
a=at('No compass',a); add(a, stat([('NO COMPASS','brass',150,0),('NO GPS','brass',150,0),('NO LASERS','brass',150,0)],pbg='tunnel_of_eupalinos_10_jpg',credit=pcred('tunnel_of_eupalinos_10_jpg'),y0=200),ev={'l0':a,'l1':at('no GPS',a),'l2':at('no lasers',a)})
a=at('They start digging',a); add(a, photo('tunnel_of_eupalinos_08_jpg','zoom',focus=(0.3,0.55,1.3)))
a=at('Years later',a); add(a, photo('gr13','zoom',focus=(0.5,0.4,1.3)))
a=at('And when engineers',a); add(a, stat([('MEETING POINT','w',56,0),('OFF BY ONLY A FEW','brass',110,0),('TENS OF CENTIMETRES','brass',110,0)],pbg='gr03',credit=pcred('gr03'),y0=260),ev={'l0':a+0.3,'l1':at('off in height',a),'l2':at('off in height',a)+0.3})
a=at('This is the Tunnel',a); add(a, dict(type='map',v0=view(25.5,38.5,16),v1=view(26.9,37.72,1.4),pins=[(26.94,37.695,'TUNNEL OF EUPALINOS, SAMOS',None)],hl=['Greece'],tz=(0.2,2.6)),ev={'pin':at('Samos',a)})
a=at('It was dug in',a); add(a, photo('eupalinian_aqueduct_jpg','card',label='TUNNEL OF EUPALINOS',sub='DUG IN THE 6TH CENTURY BC'))
a=at("And it's one of the first",a); add(a, photo('tunnel_of_eupalinos_09_jpg','zoom',focus=(0.45,0.5,1.3)))
a=at('So how do you aim',a); add(a, cal(999.6,1004.5,label='LOOKING BACK TO THE ENTRANCE'))
# ================= CH1 =================
chap(1); a=B(1)
add(a, dict(type='map',v0=view(26.5,38.4,10),v1=view(26.8,37.75,1.3),pins=[(26.94,37.695,'SAMOS, GREECE',None)],hl=['Greece'],tz=(0.2,2.8),notes=[('TURKEY',0)]),ev={'pin':a+1.0,'n0':at('modern Turkey',a)})
a=at('In the 6th century BC, its capital',a); add(a, cal(209.8,213.3,label='THE HARBOUR OF THE OLD CAPITAL',sub='TODAY PYTHAGOREION',speed=0.5))
a=at('Today the town',a); add(a, photo('pythagorio_5_jpg','zoom',label='PYTHAGOREION, SAMOS',focus=(0.6,0.45,1.3)))
a=at('the mathematician Pythagoras',a); add(a, photo('kapitolinischer_pythagoras_adjusted_jpg','card',label='PYTHAGORAS',sub='BUST, CAPITOLINE MUSEUMS, ROME'))
a=at('The city had a problem',a); add(a, cal(250.3,256.4,label='ANCIENT CITY WALLS',sub='SAMOS'))
a=at('It had outgrown',a); add(a, photo('pythagorion_jpg','zoom',focus=(0.5,0.5,1.25)))
a=at('There was a good spring',a); add(a, cal(324.0,328.5,label='WATER ON SAMOS'))
a=at('Mount Kastro',a); add(a, stat([('MOUNT KASTRO','brass',120,0),('ABOUT 900 FEET HIGH','w',56,0),('ACCORDING TO HERODOTUS','w',38,0)],pbg='samos_pythagoreio_harbour_view_of_turkey',credit=pcred('samos_pythagoreio_harbour_view_of_turkey'),y0=300),ev={'l0':a,'l1':at('900 feet',a),'l2':at('900 feet',a)+0.3})
a=at('There was a second problem',a)
add(a, vlab('island',[('city','THE CITY',1),('spring','THE SPRING',-1),('pipe','EXPOSED PIPE = EASY TARGET',1),('tunnel','HIDDEN TUNNEL',1)],speed=0.70),ev={'l0':a+0.2,'o0':at('A water pipe',a)+2,'l1':a+0.5,'o1':at('A water pipe',a)+2,'l2':at('easy target',a),'o2':at('So the solution',a),'l3':at('go through the mountain',a)})
a=at('The man hired',a); add(a, dict(type='card',lines=[('EUPALINOS','brass',130,0),('OF MEGARA','w',60,0),('THE ENGINEER IN CHARGE','w',40,0)],y0=330),ev={'l0':a+0.3,'l1':at('Megara',a),'l2':at('engineer',a)})
a1=at('from the city of Megara',a); add(a1, dict(type='map',v0=view(25.0,38.1,6.5),v1=view(25.0,38.1,6.5),pins=[(23.35,37.99,'MEGARA',None),(26.94,37.695,'SAMOS',None)],hl=['Greece'],tz=(0,1)),ev={'p0':a1+0.3,'p1':a1+1.4})
a=at('Herodotus, writing',a); add(a, dict(type='card',photo='portrait_head_of_herodotus_ancient_agora',lines=[('HERODOTUS','brass',110,0),('HISTORIAN, WRITING','w',44,0),('AROUND 440 BC','w',44,0)],credit=pcred('portrait_head_of_herodotus_ancient_agora'),y0=330),ev={'l0':a+0.2,'l1':at('writing around',a),'l2':at('440',a)})
a=at('called the tunnel one',a); add(a, stat([('ONE OF THE THREE','brass',120,0),('GREATEST ENGINEERING FEATS','w',54,0),('IN THE GREEK WORLD','w',54,0),('HERODOTUS, HISTORIES 3.60','w',30,0)],y0=250),ev={'l0':at('three greatest',a),'l1':at('engineering feats',a),'l2':at('Greek world',a),'l3':at('Greek world',a)+0.3})
a=at('Its exact date',a); add(a, stat([('EXACT DATE?','brass',140,0),('NOT CERTAIN','w',60,0)],pbg='gr12',credit=pcred('gr12'),y0=340),ev={'l0':a,'l1':at('certain',a)})
a=at('the ruler Polycrates',a); add(a, photo('salvator_rosa_polycrates_and_the_fisherm','card',label='POLYCRATES, RULER OF SAMOS',sub='PAINTING BY SALVATOR ROSA, 17TH CENTURY'))
a=at('who ruled from',a); add(a, dict(type='tline',events=[('c. 540-522 BC','POLYCRATES RULES SAMOS',0),('c. 530 BC','ASCE: WORK STARTS',0),('EARLIER?','SOME HISTORIANS',0)]),ev={'e0':a+0.2,'e1':at('around 530',a),'e2':at('could be earlier',a)})
# ================= CH2 =================
chap(2); a=B(2)
add(a, cal(1405.8,1412.6,label='INSIDE THE TUNNEL'))
a=at('The tunnel is about',a); add(a, dict(type='cmpbar'),ev={'pitch':at('ten football',a)})
a=at("It's only about",a); add(a, dict(type='xsec'),ev={'two':at('two diggers',a)})
a=at('Archaeologist Hermann',a); add(a, dict(type='rate'),ev={'split':at('split the job',a),'years':at('at least eight',a)})
a=at('But splitting the job',a); add(a, vlab('miss',[('sface','SOUTH CREW',-1),('nface','NORTH CREW',1),('gap','THEY MISS',1)],speed=0.85),ev={'l0':a+0.5,'l1':a+0.8,'l2':at('never touching',a)})
a=at('Picture two people',a); add(a, photo('tunnel_of_eupalinos_10_jpg','zoom',focus=(0.75,0.4,1.4)))
a=at("And you can't stand",a); add(a, cal(199.8,204.2,label='SAMOS FROM THE HILLS',speed=0.55))
a=at('You have to work out',a); add(a, photo('gr_b','zoom',focus=(0.5,0.45,1.3)))
# ================= CH3 =================
chap(3); a=B(3)
add(a, photo('gr03','zoom',focus=(0.5,0.45,1.3)))
a=at('First, he laid out',a)
add(a, vlab('line',[('poles','MOUNTAIN LINE',1),('south','SOUTH LINE',-1),('north','NORTH LINE',1)],speed=0.52),ev={'l0':at('mountain line',a),'l1':at('south line',a),'l2':at('north line',a)})
a=at('Underground, the diggers',a); add(a, cal(999.6,1004.5,label='LOOKING BACK TO THE ENTRANCE',speed=0.8) if False else dict(type='sight'),ev={'drift':at('drifted west',a),'notch':at('notch cut',a)})
a=at("There's more evidence painted",a); add(a, photo('tunnel_of_eupalinos_13_jpg','zoom',focus=(0.3,0.5,1.25)))
a=at('On the west wall',a); add(a, dict(type='letters'),ev={'dist':at('20.59',a),'fifty':at('one-fiftieth',a),'angle':at('For angles',a)})
a=at('So, a measured',a); add(a, stat([('UNIT OF LENGTH','brass',110,0),('+ UNIT OF ANGLE','brass',110,0),('+ STRAIGHT LINES','brass',110,0)],y0=260),ev={'l0':a+0.2,'l1':at('unit of angle',a),'l2':at('straight lines',a)})
a=at('Pure geometry',a); add(a, photo('gr10','zoom',focus=(0.45,0.4,1.3)))
# ================= CH4 =================
chap(4); a=B(4)
add(a, photo('tunnel_of_eupalinos_12_jpg','zoom',focus=(0.4,0.4,1.3)))
a=at('About 273',a); add(a, dict(type='detour'),ev={'bad':at('hit trouble',a)})
a=at('Keep going straight',a); add(a, photo('tunnel_of_eupalinos_07_jpg','zoom',label='STEEL SUPPORTS IN THE TUNNEL TODAY',focus=(0.5,0.5,1.25)))
a=at('And he did it with',a); add(a, dict(type='detour'),ev={'bad':0.0+a,'tri':at('He planned the detour',a),'over':at('In practice',a),'south':at('Meanwhile',a)})
a=at('Now Eupalinos had a crisis',a); add(a, cal(1274.6,1283.0,label='DEEP INSIDE THE MOUNTAIN'))
a=at('Both crews were',a); add(a, photo('gr11','zoom',focus=(0.4,0.5,1.25)))
# ================= CH5 =================
chap(5); a=B(5)
add(a, photo('tunnel_of_eupalinos_14_jpg','zoom',focus=(0.6,0.5,1.25)))
a=at('Eupalinos knew',a)
add(a, vlab('catch',[('south','SOUTH TUNNEL',-1),('north','NORTH TUNNEL',1),('zone','CATCH ZONE',1)],speed=0.45),ev={'l0':a+0.4,'l1':a+0.7,'l2':at('deliberately bent',a)})
a=at('Think of trying',a); add(a, stat([('ONE FINGER','brass',120,0),('VS','w',50,0),('ARMS SPREAD WIDE','brass',120,0)],y0=260),ev={'l0':at('one finger',a),'l1':at('versus',a),'l2':at('arms spread',a)})
a=at('According to Kienast',a); add(a, stat([('+17 m','brass',180,0),('WIDER CATCHING ZONE','w',56,0),('KIENAST\'S ANALYSIS','w',36,0)],y0=280),ev={'l0':at('17 metres',a),'l1':at('17 metres',a)+0.3,'l2':a+0.2})
a=at('Even if the tunnels',a); add(a, photo('gr08','zoom',focus=(0.3,0.5,1.25)))
a=at("There's also a final",a); add(a, stat([('≈ 12 m','brass',170,0),('WITHIN EARSHOT','w',56,0)],pbg='gr04',credit=pcred('gr04'),y0=330),ev={'l0':at('12 metres',a),'l1':at('earshot',a)})
a=at('He used the same idea',a); add(a, cal(1559.2,1567.0,label='SAME TRICK, UP AND DOWN'))
a=at('So near the meeting',a); add(a, vlab('window',[('roof','NORTH ROOF RAISED 2.5 m',1),('floor','SOUTH FLOOR LOWERED 0.6 m',-1),('person','PERSON FOR SCALE',-1)],speed=1.0),ev={'l0':at('2.5',a),'l1':at('0.6',a),'l2':a+0.4})
a=at("And here's the kicker",a); add(a, stat([('VERTICAL ERROR','w',56,0),('A FEW TENS OF CM','brass',120,0),('ASCE: ABOUT 2 FT','w',56,0)],pbg='gr07',credit=pcred('gr07'),y0=300),ev={'l0':at('vertical error',a),'l1':at('few tens',a),'l2':at('two feet',a)})
a=at('After years of digging',a); add(a, photo('tunnel_of_eupalinos_jpg','zoom',focus=(0.5,0.45,1.3)))
# ================= CH6 =================
chap(6); a=B(6)
add(a, dict(type='level'),ev={'water':at('3 metres higher',a)})
a=at('So the water',a); add(a, photo('samoseupalinpstunnel_retouched_jpg','zoom',focus=(0.5,0.5,1.25)))
a=at('The fix',a); add(a, vlab('channel',[('tunnel','WALKING TUNNEL',1),('chN','4 m DEEP (NORTH)',1),('chS','8.5 m DEEP (SOUTH)',-1),('pipe','WATER PIPE',1)],speed=0.73),ev={'l0':a+0.5,'l1':at('4 metres',a),'l2':at('8.5',a),'l3':at('That gave the water',a),'o0':at('4 metres',a)})
a=at('The American Society of Civil Engineers gives',a); add(a, dict(type='slope'))
a=at('How do you dig',a); add(a, photo('tunnel_of_eupalinos_01_jpg','card',label='TUNNEL OF EUPALINOS'))
a=at('After construction',a); add(a, photo('tunnel_of_eupalinos_02_jpg','card'))
a=at('Inside the channel',a); add(a, stat([('TERRACOTTA PIPE','brass',110,0),('72 cm LONG × 26 cm ACROSS','w',56,0),('≈ 5,000 SECTIONS','brass',110,0)],y0=280),ev={'l0':at('terracotta',a),'l1':at('72',a),'l2':at('5,000',a)})
a=at('joined with lime',a); add(a, vlab('pipe',[('joint','LIME MORTAR JOINT',1),('cut','TOP QUARTER CUT OPEN',-1),('water','MUD SCOOPED OUT',1)],speed=0.39),ev={'l0':a+0.2,'l1':at('top quarter',a),'l2':at('scoop out',a)})
# ================= CH7 =================
chap(7); a=B(7)
add(a, photo('gr09','zoom',focus=(0.3,0.5,1.25)))
a=at('It sits about',a); add(a, stat([('52 m','brass',110,0),('ABOVE SEA LEVEL','w',46,0),('≈ 400 m³ A DAY','brass',110,0),('= 400,000 LITRES','w',56,0)],y0=180),ev={'l0':at('52',a),'l1':at('above sea',a),'l2':at('400 cubic',a),'l3':at("That's 400,000",a)})
a=at('Builders covered it',a)
add(a, vlab('spring',[('reservoir','15 STONE PILLARS',1),('church','LATER: A CHURCH ON TOP',1),('channel','890 m BURIED CHANNEL',1),('straight','370 m STRAIGHT LINE',-1)],speed=0.55),ev={'l0':at('fifteen',a),'l1':at('church',a),'l2':at('890',a),'l3':at('370',a),'o0':at('church',a),'o1':at('890',a)})
a=at('At the south end',a); add(a, cal(1436.0,1444.0,label='DOWN TO THE CITY'))
a=at('And it worked',a); add(a, dict(type='tline',events=[('6th c. BC','TUNNEL BUILT',0),('1,100-1,200 YRS','WATER FLOWS',0),('7th c. AD','REFUGE + CISTERN',0)]),ev={'e0':a+0.3,'e1':at('around 1,100',a),'e2':at('7th century AD',a)})
a=at('Then it was forgotten',a); add(a, photo('tunnel_of_eupalinos_11_jpg','zoom',focus=(0.6,0.55,1.25)))
a=at('in 1853',a); add(a, dict(type='tline',events=[('1853','SPRING IDENTIFIED: V. GUÉRIN',0),('1884','FABRICIUS PUBLISHES',0)]),ev={'e0':a+0.2,'e1':at('in 1884',a)})
a1=at('published the first',a); add(a1, cal(1387.5,1396.0,label='ERNST FABRICIUS, 1884',sub='SURVEY MAP OF ANCIENT SAMOS'))
a=at("Today it's part of",a); add(a, dict(type='badges',items=[('1992','UNESCO WORLD','HERITAGE SITE',0),('2017','HISTORIC CIVIL','ENGINEERING LANDMARK',0)]),ev={'b0':at('1992',a),'b1':at('2017',a)})
a=at("So here's what we know",a); add(a, dict(type='known',known=[('LENGTH: 1,036 m',0),('THE DETOUR',0),('PAINTED MEASURING MARKS',0),('THE BENT MEETING POINT',0),('THE DEEP WATER CHANNEL',0)],theory=[('SURFACE INSTRUMENTS',0),('EXACT START DATE',0)]),ev={'k0':at('the length',a),'k1':at('the detour',a),'k2':at('painted measuring',a),'k3':at('bent meeting',a),'k4':at('deep water',a),'t0':at('which instruments',a),'t1':at('when the work',a)})
a=at('What survived',a); add(a, photo('gr07','zoom',label='VISITORS IN THE TUNNEL TODAY',focus=(0.5,0.5,1.2)))
a=at('Two crews, one mountain',a); add(a, photo('gr_a','zoom',focus=(0.5,0.6,1.25)))
# ================= OUTRO =================
chap(8); a=B(8)
add(a, cal(1265.0,1273.5,label='WHERE THE CREWS MET',sub='THE TUNNEL OF EUPALINOS'))
a=at("That's nuts",a); add(a-0.3, dict(type='sting',src='gr13',credit=pcred('gr13')),ev={'pop':at("That's nuts",a)})
a=at('For more mind-blowing',a); add(a, dict(type='endcard2'))
END=D['total']+10.0
S.sort(key=lambda x:x[0])
plan=[]
for i,(t,sp) in enumerate(S):
    e=S[i+1][0] if i+1<len(S) else END
    d=round(e-t,3)
    sp['ev']={k:round(v-t,3) for k,v in sp.pop('ev_abs').items()}
    if sp['type'] in ('stat','card'):
        sp['lines']=[(txt,sz,'brass' if c=='brass' else (255,255,255),sp['ev'].get(f'l{j}',0.2+0.4*j)) for j,(txt,c,sz,_) in enumerate([(l[0],l[1],l[2],l[3]) for l in sp['lines']])] if sp['type']=='stat' else [(txt,sz,'brass' if c=='brass' else (255,255,255),sp['ev'].get(f'l{j}',0.2+0.4*j)) for j,(txt,c,sz,_) in enumerate(sp['lines'])]
    if sp['type']=='map':
        sp['pins']=[(lo,la,lab,sp['ev'].get(f'p{j}',sp['ev'].get('pin',0.6))) for j,(lo,la,lab,_) in enumerate(sp['pins'])]
    if sp['type']=='tline':
        sp['events']=[(a1,b1,sp['ev'].get(f'e{j}',0.3+j)) for j,(a1,b1,_) in enumerate(sp['events'])]
    if sp['type']=='badges':
        sp['items']=[(x1,x2,x3,sp['ev'].get(f'b{j}',0.3)) for j,(x1,x2,x3,_) in enumerate(sp['items'])]
    if sp['type']=='known':
        sp['known']=[(x,sp['ev'].get(f'k{j}',0.5)) for j,(x,_) in enumerate(sp['known'])]; sp['theory']=[(x,sp['ev'].get(f't{j}',5)) for j,(x,_) in enumerate(sp['theory'])]
    sp['logo']=[]
    if sp['type']=='clip':
        avail=(sp['se']-sp['ss'])/sp['speed']
        if avail+0.05<d:
            sp['speed']=round(sp['speed']*avail/(d+0.1),3); print(f'slowed #{i} to {sp["speed"]}')
    if sp['type']=='vlab':
        k=sp['src'].split('_')[-1][:-4]; need=d*sp['speed']
        if need>B3[k]+0.5: print(f'NOTE vlab {k} holds last frame {need-B3[k]:.1f}s of clip time (#{i})')
    if d<1.0: print('WARN short shot',i,t,d,sp['type'])
    plan.append(dict(i=i,t=t,d=d,**sp))
json.dump(plan,open('plan.json','w'),indent=0,default=str)
print('shots',len(plan),'end',round(END,2))
from collections import Counter; print(Counter(p['type'] for p in plan))
