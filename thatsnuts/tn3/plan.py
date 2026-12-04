import json,re,math,sys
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
PH=json.load(open('photos.json'))
def pcred(k):
    p=PH[k]; a=re.sub(r'\s+',' ',p['art']).replace('&amp;','&').strip()
    if len(a)>34 or not a or a=='?' or 'uploader' in a: a='WIKIMEDIA COMMONS'
    lic=p['lic']
    if 'Public' in lic: return f'PHOTO: {a.upper()} (PUBLIC DOMAIN)'
    return f'PHOTO: {a.upper()}, {lic.upper()}'
def photo(k,mode='zoom',label=None,sub=None,**kw): return dict(type='photo',src=k,mode=mode,label=label,sub=sub,credit=pcred(k),**kw)
def stat(lines,**kw): return dict(type='stat',lines=lines,**kw)
B3={'reef':15.0,'islandx':18.0,'complex':20.0,'ssc':17.0,'weld':13.0,'clad':15.0,'lines':15.0}
def vlab(k,labels,label=None,sub=None): return dict(type='vlab',src=f'b3d/tn3d_{k}.mp4',track=f'b3d/track_{k}.json',labels=labels,label=label,sub=sub,speed=1.0)
def view(lon,lat,wd):
    h=wd*9/16*math.cos(math.radians(lat)); return (lon-wd/2,lat-h/2,lon+wd/2,lat+h/2)
S=[]
def add(t,spec,ev=None):
    spec['ev_abs']=ev or {}; S.append((round(t,3),spec))
B=lambda c:OFFS[c]
TITLES=[None,'THE PRIZE UNDER THE SEA','FIVE PROBLEMS AT ONCE','BUILDING ISLANDS IN A FROZEN SEA','LATE, AND VERY EXPENSIVE','THE GAS THAT EATS STEEL','STARTING OVER, PIPE BY PIPE','STILL FIGHTING IN 2026']
def chap(c): add(B(c)-GAP, dict(type='chapter',num=f'CHAPTER {c}',title=TITLES[c]))
# ================= COLD OPEN =================
a=0.0; add(a, dict(type='counter',v1=50000000000,fmt='${:,.0f}',size=170,pbg='planet',t0=0.4,t1=3.2,sub='THIRTEEN YEARS OF WORK',sub2='SEA THAT FREEZES SOLID',credit=pcred('planet')),ev={'sub':at('Thirteen years',a),'sub2':at('Artificial islands',a)})
a=at('And on September',a); add(a, photo('planet','zoom',focus=(0.55,0.5,1.5),label='KASHAGAN, NORTHERN CASPIAN SEA'))
a=at('Within a month',a); add(a, stat([('SHUT DOWN','brass',190,0),('WITHIN A MONTH','w',64,0)],pbg='nasa',credit=pcred('nasa'),y0=330),ev={'l0':a+0.1,'l1':at('whole thing',a)})
a=at('The pipes were cracking',a); add(a, photo('hic','zoom',focus=(0.5,0.5,1.4),label='HYDROGEN-INDUCED CRACKS IN STEEL',sub='ILLUSTRATIVE LAB IMAGE'))
a=at('This is Kashagan',a); add(a, dict(type='map',v0=view(52,46,16),v1=view(52.6,46.2,3.2),pins=[(51.9,47.1,'ATYRAU',None),(52.6,45.9,'KASHAGAN FIELD',None)],hl=['Kazakhstan'],tz=(0.2,3.0),label=None),ev={'p0':a+1.5,'p1':at('Caspian Sea',a)})
a=at('When it was discovered',a); add(a, dict(type='tline',events=[('2000','DISCOVERY',0),('2005','FIRST OIL PROMISED',0),('2013','FIRST OIL FLOWS',0)]),ev={'e0':at('discovered in 2000',a),'e1':at('And it became',a)-1.0,'e2':at('one of the hardest',a)})
a=at('So what makes',a); add(a, photo('freeze','zoom',focus=(0.45,0.5,1.5),label='NORTHERN CASPIAN SEA, ICE-UP',sub='SENTINELHUB SATELLITE'))
# ================= CH1 =================
chap(1); a=B(1)
add(a, photo('eia','zoom',focus=(0.45,0.45,1.5),label='CASPIAN REGION OIL AND GAS',sub='US ENERGY INFORMATION ADMINISTRATION'))
a=at('Kashagan holds an estimated',a); add(a, stat([('38 BILLION','brass',150,0),('BARRELS OF OIL IN PLACE','w',50,0),('≈ 13 BILLION RECOVERABLE','brass',100,0)],pbg='nasa',credit=pcred('nasa'),y0=250),ev={'l0':at('38 billion',a),'l1':at('38 billion',a)+0.6,'l2':at('13 billion',a)})
a=at('In 2012, the BBC',a); add(a, stat([('UP TO 5 MONTHS','brass',150,0),('OF WORLD OIL USE','w',54,0),('BBC, 2012','w',34,0)],pbg='meris',credit=pcred('meris'),y0=300),ev={'l0':at('five months',a)-1.0,'l1':at('five months',a),'l2':at('five months',a)+0.4})
a=at('The oil sits inside',a)
add(a, vlab('reef',[('reef','LIMESTONE REEF',1),('oil','OIL COLUMN > 1 km',1),('top','TOP ≈ 4.5 km DOWN',-1),('water','SHALLOW SEA',-1)]),ev={'l0':a+0.8,'l1':at('And the oil column',a)-0.4,'l2':at('The top of the reservoir',a),'l3':a+0.3})
a=at('But there is a catch',a) if False else at('But there',a); add(a, dict(type='bars',title='OIL EXPECTED TO COME OUT',subtitle='SHARE OF OIL IN PLACE',items=[('RECOVERED',20,'15–25%',0.6,None),('STAYS IN THE ROCK',80,'75–85%',1.6,(80,110,150))],max=100,credit=None),ev={})
a=at('Imagine trying to drink',a); add(a, photo('seal','zoom',focus=(0.5,0.5,1.0),label=None) if False else photo('rig','zoom',focus=(0.5,0.55,1.3),label='OFFSHORE OIL RIG',sub='ILLUSTRATIVE, NOT KASHAGAN'))
a=at('Even so, the world',a); add(a, dict(type='card',lines=[('NCOC','brass',170,0),('NORTH CASPIAN OPERATING COMPANY','w',48,0)],y0=330),ev={'l0':at('NCOC',a),'l1':at('NCOC',a)+0.5})
a=at('Eni, Shell',a); add(a, dict(type='bars',title='WHO OWNS KASHAGAN',subtitle='SHARES (APPROX.)',items=[('ENI',16.8,'≈ 17%',0.2,None),('SHELL',16.8,'≈ 17%',0.6,None),('TOTALENERGIES',16.8,'≈ 17%',1.0,None),('EXXONMOBIL',16.8,'≈ 17%',1.4,None),('KAZMUNAYGAS',16.8,'≈ 17%',1.8,None),('CNPC + INPEX',16.4,'THE REST',3.4,(120,150,200))],max=20),ev={})
a=at('On paper',a); add(a, photo('smoke','zoom',focus=(0.5,0.45,1.3),label='CASPIAN SEA FROM SPACE',sub='NASA ASTRONAUT PHOTOGRAPH'))
# ================= CH2 =================
chap(2); a=B(2)
add(a, stat([('PROBLEM 1','w',54,0),('TOO SHALLOW','brass',170,0),('3–9 METRES DEEP','w',64,0)],pbg='nasa',credit=pcred('nasa'),y0=250),ev={'l0':a+0.2,'l1':a+0.4,'l2':at('3 to 9',a)})
a=at('That sounds easy',a); add(a, photo('rig','zoom',focus=(0.4,0.6,1.35),label='DEEP-WATER PLATFORM',sub='ILLUSTRATIVE, NOT KASHAGAN'))
a=at('Problem two',a); add(a, photo('ice24','zoom',focus=(0.45,0.45,1.5),label='NORTH CASPIAN ICE-UP',sub='NASA MODIS'))
a=at('This part of the Caspian',a); add(a, stat([('PROBLEM 2','w',54,0),('ICE','brass',200,0),('UP TO 5 MONTHS A YEAR','w',60,0)],pbg='iceN',credit=pcred('iceN'),y0=240),ev={'l0':a-1.0,'l1':a-0.8,'l2':at('five months',a)})
a=at('And sea ice',a); add(a, photo('ice20','zoom',focus=(0.4,0.5,1.5),label='ICE ON THE CASPIAN',sub='NASA MODIS'))
a=at('Problem three',a); add(a, dict(type='bars',title='PROBLEM 3: TEMPERATURE',subtitle='AIR TEMPERATURE EXTREMES (°C)',items=[('WINTER',35,'−35 °C',0.8,(110,170,235)),('SUMMER',40,'+40 °C',2.2,(236,108,44))],max=45),ev={})
a=at('Problem four',a); add(a, stat([('PROBLEM 4','w',54,0),('PRESSURE','brass',190,0),('A BURIED PRESSURE COOKER','w',56,0)],y0=250),ev={'l0':a,'l1':a+0.2,'l2':at('giant, buried',a)})
a=at('And problem five',a); add(a, stat([('PROBLEM 5','w',54,0),('POISON GAS','brass',180,0),('H2S: HYDROGEN SULPHIDE','w',56,0)],pbg='flare1',credit=pcred('flare1'),y0=240),ev={'l0':a,'l1':a+0.2,'l2':at('hydrogen sulphide',a)})
a=at('It is the gas',a) if False else at('rotten eggs',a); add(a, photo('flare2','zoom',focus=(0.5,0.5,1.35),label='SOUR GAS BEING FLARED',sub='ILLUSTRATIVE, NOT KASHAGAN'))
a=at('Depending on the source',a); add(a, dict(type='bars',title='H2S SHARE OF KASHAGAN GAS',subtitle='ONE OF THE HIGHEST IN THE WORLD',items=[('H2S','17–19','17–19%',0.8,(236,108,44)),('OTHER GAS','81–83','81–83%',1.8,(80,110,150))],max=100) if False else dict(type='counter',v0=0,v1=18,fmt='{:.0f}',unit='%',size=230,t0=0.3,t1=2.2,sub='OF THE GAS IS H2S',sub2='RANGE QUOTED: 17–19%',pbg='flare1',credit=pcred('flare1')),ev={'sub':at('one of the highest',a)})
a=at('Engineers call gas',a); add(a, photo('hic','zoom',focus=(0.3,0.5,1.45),label='STEEL ATTACKED BY HYDROGEN',sub='ILLUSTRATIVE LAB IMAGE'))
a=at('Shallow water, ice',a); add(a, dict(type='badges',items=[('1','SHALLOW','WATER',0.3),('2','ICE','',0.9),('3','EXTREME','TEMPERATURE',1.5),('4','CRUSHING','PRESSURE',2.1),('5','POISON','GAS',2.7)]),ev={})
# ================= CH3 =================
chap(3); a=B(3)
add(a, photo('planet','zoom',focus=(0.5,0.5,1.7),label='THE MAN-MADE ISLANDS OF KASHAGAN',sub='PLANET LABS SATELLITE'))
a=at('Fly about 20 minutes',a); add(a, dict(type='map',v0=view(52,46.5,6),v1=view(52.2,46.3,2.2),pins=[(51.9,47.1,'ATYRAU',None),(52.6,45.9,'KASHAGAN',None)],hl=['Kazakhstan'],tz=(0.2,3.0)),ev={'p0':a+1.0,'p1':a+2.2})
a=at('Every single one',a); add(a, dict(type='clip',src='ph/landsat.mp4',ss=0,se=12,framed=True,credit='VIDEO: YEVGENIY KADRANOV, LANDSAT 2000–2026, CC BY-SA 4.0',label='KASHAGAN FROM SPACE, 2000–2026',speed=1.0,crop=(0,0.1,1,0.9)))
a=at('The project',a); add(a, dict(type='counter',v1=13000000,fmt='{:,.0f}',unit=' t',size=170,pbg='nasa',credit=pcred('nasa'),t0=0.3,t1=2.6,sub='OF LIMESTONE',sub2='≈ 35 EMPIRE STATE BUILDINGS'),ev={'sub':at('13 million tonnes',a)+0.5,'sub2':at('35 Empire',a)})
a=at('Here is how an island',a) if False else at('Here',a)
a=at('how an island like this works',a)-0.5
add(a, vlab('islandx',[('core','ROCK CORE',1),('armour','ARMOURED SLOPE',1),('mound','ICE-BARRIER MOUND',-1),('ice','SEA ICE',-1),('membrane','WATERPROOF MEMBRANE',1)]),ev={'l0':at('a ring of rock',a),'l1':at('armoured',a),'l2':at('mounds around',a),'l3':at('When the ice moves',a),'l4':at('impermeable membrane',a)})
a=at('Under the islands',a); add(a, photo('seal','zoom',focus=(0.5,0.5,1.2),label='CASPIAN SEAL',sub='BREEDS ON THE ICE'))
a=at('That matters',a); add(a, photo('ice24b','zoom',focus=(0.5,0.4,1.5),label='THE FROZEN NORTH CASPIAN',sub='NASA MODIS'))
a=at('The heart of it all',a)
add(a, vlab('complex',[('D','ISLAND D',1),('flare','FLARE',1),('barge','ACCOMMODATION BARGE',-1),('sat','SATELLITE ISLAND',-1),('lines','OIL + GAS PIPELINES',1),('plant','TO BOLASHAK (ONSHORE)',-1)]),ev={'l0':a+0.4,'l1':at('flare',a) if False else at('huge power',a),'l2':at('floating accommodation',a),'l3':a+3.0,'l4':at('two pipelines',a),'l5':at('processing plant',a)})
a=at('Island D has',a) if False else at('It has 12',a); add(a, stat([('12 WELLS','brass',150,0),('≈ 5,000 PEOPLE (2012)','w',64,0),('SLEEPING ON BARGES','w',52,0)],pbg='planet',credit=pcred('planet'),y0=300),ev={'l0':at('12 wells',a),'l1':at('5,000',a),'l2':at('floating',a)})
a=at('The plan worked',a); add(a, dict(type='tline',events=[('1','WELLS','',0),('2','SEPARATE AT ISLAND D','',0),('3','SOUR GAS BACK DOWN','',0),('4','PIPELINES TO SHORE','',0)]) if False else dict(type='tline',events=[('STEP 1','OIL AND GAS COME UP',0),('STEP 2','SEPARATED ON ISLAND D',0),('STEP 3','SOME GAS PUMPED BACK DOWN',0),('STEP 4','TWO PIPELINES TO SHORE',0)]),ev={'e0':a+0.3,'e1':at('On Island D',a),'e2':at('pumped straight back',a),'e3':at('The rest travels',a)})
a=at('That journey under the sea',a); add(a, vlab('lines',[('D','ISLAND D',1),('lines','≈ 95 km UNDER THE SEA',1),('plant','BOLASHAK PLANT',-1)]),ev={'l0':a+0.2,'l1':at('95',a),'l2':a+2.0})
# ================= CH4 =================
chap(4); a=B(4)
add(a, dict(type='tline',events=[('2000','DISCOVERY',0),('2005','FIRST OIL PROMISED',0),('2008','STATE FIRM DOUBLES STAKE',0),('2013','FIRST OIL',0)]),ev={'e0':a+0.3,'e1':at('supposed to start',a),'e2':at('In 2008',a),'e3':at('Instead',a)+4})
a=at('Under the original deal',a) if False else at('and one day reach',a); add(a, dict(type='counter',v1=1.6,fmt='{:.1f}',unit=' M BARRELS/DAY',size=140,pbg='atyrau',credit=pcred('atyrau'),t0=0.3,t1=2.2,sub='THE ORIGINAL PROMISE',sub2='STARTING IN 2005'),ev={'sub':a+1.5})
a=at('And the cost',a); add(a, photo('atybr','zoom',focus=(0.5,0.5,1.3),label='ATYRAU, KAZAKHSTAN',sub='THE CITY NEAREST THE FIELD'))
a=at('How much did it really',a); add(a, dict(type='bars',title='WHAT DID KASHAGAN COST?',subtitle='ESTIMATES VARY BY SOURCE',items=[('BBC, 2012',46,'$46 bn',0.8,None),('QUARTZ, 2014',50,'$50 bn',2.2,None),('CNN MONEY, 2012',116,'$116 bn (TOTAL EST.)',4.0,(236,108,44))],max=120),ev={})
a=at('Either way',a); add(a, stat([('A NATIONAL BUDGET','brass',130,0),('NOT ONE OIL FIELD','w',60,0)],pbg='planet',credit=pcred('planet'),y0=330),ev={'l0':a,'l1':at('not a single',a)})
a=at('Investors still',a); add(a, stat([('≈ $5 BILLION','brass',160,0),('CNPC BUYS IN, SEPTEMBER 2013','w',54,0)],y0=320),ev={'l0':at('5 billion',a)-0.5,'l1':a+0.3})
a=at('Then, on September',a); add(a, dict(type='counter',v0=0,v1=11,fmt='SEPT {:.0f}, 2013',size=140,pbg='nasa',credit=pcred('nasa'),t0=0.2,t1=1.4,sub='THE OIL FINALLY FLOWED'),ev={'sub':at('finally flowed',a)})
a=at('Less than two weeks',a); add(a, dict(type='tline',events=[('SEPT 11','FIRST OIL',0),('< 2 WEEKS LATER','GAS LEAK FOUND',0),('OCT 9','ANOTHER LEAK',0),('3 YEARS','SHUT DOWN',0)]),ev={'e0':a-3.5,'e1':a+0.3,'e2':at('October 9th',a),'e3':at('three years',a)})
# ================= CH5 =================
chap(5); a=B(5)
add(a, photo('rem','zoom',focus=(0.5,0.5,1.4),label='CRACKING UNDER A MICROSCOPE',sub='ILLUSTRATIVE LAB IMAGE'))
a=at('In December 2013',a); add(a, stat([('SULPHIDE STRESS','brass',130,0),('CRACKING','brass',150,0),('THE CAUSE, DECEMBER 2013','w',46,0)],y0=250),ev={'l0':at('sulphide stress cracking',a),'l1':at('sulphide stress cracking',a)+0.3,'l2':a+0.2})
a=at('When hydrogen sulphide meets',a)
add(a, vlab('ssc',[('film','WET H2S AT THE SURFACE',1),('atoms','HYDROGEN ATOMS',-1),('hard','HARD, BRITTLE ZONE',1),('crack','CRACK',-1)]),ev={'l0':at('on the inside of a steel',a),'l1':at('frees single',a),'l2':at('gather at weak',a),'l3':at('Sulphide stress cracking is',a)-1.0,'o0':at('Hydrogen atoms are',a)})
a=at('A corrosion engineer',a); add(a, stat([('3 THINGS AT ONCE','brass',120,0),('1  MOIST H2S','w',64,0),('2  STEEL TOO HARD','w',64,0),('3  TENSION','w',64,0)],y0=180),ev={'l0':at('three things',a),'l1':at('a corrosive environment',a),'l2':at('a susceptible material',a),'l3':at('tensile stress',a)})
a=at('Welding is where',a)
add(a, vlab('weld',[('weld','WELD',1),('haz','HARD ZONE BESIDE THE WELD',1),('stress','LOCKED-IN STRESS',-1)]),ev={'l0':a+0.5,'l1':at('The heat of welding',a),'l2':at('locks in stress',a)})
a=at('That is why welds',a) if False else at('Get that wrong',a); add(a, photo('hic','zoom',focus=(0.7,0.5,1.5),label='HYDROGEN-INDUCED CRACKS',sub='ILLUSTRATIVE LAB IMAGE'))
a=at('The consortium said',a); add(a, stat([('SUDDENLY','brass',170,0),('WITHOUT WARNING','w',66,0)],y0=330),ev={'l0':at('suddenly',a),'l1':at('without warning',a)})
a=at('So the engineers',a); add(a, photo('planet','zoom',focus=(0.4,0.45,1.5),label='ISLANDS BUILT FOR ICE'))
a=at('There was another cost',a); add(a, photo('flare1','zoom',focus=(0.5,0.35,1.25),label='GAS FLARE',sub='ILLUSTRATIVE, NOT KASHAGAN'))
a=at('In 2014, Kazakhstan',a); add(a, stat([('≈ $737 MILLION','brass',150,0),('FINE FOR FLARING, 2014','w',56,0)],pbg='flare2',credit=pcred('flare2'),y0=320),ev={'l0':at('737',a),'l1':a+0.3})
# ================= CH6 =================
chap(6); a=B(6)
add(a, stat([('2 PIPELINES','brass',150,0),('≈ 95 km EACH','w',64,0),('ALL TO BE REPLACED','w',56,0)],pbg='planet',credit=pcred('planet'),y0=280),ev={'l0':at('both pipelines',a),'l1':at('95',a),'l2':at('Two lines',a)+1.0})
a=at('The obvious answer',a); add(a, dict(type='bars',title='NICKEL ALLOY VS ORDINARY PIPELINE STEEL',subtitle='RELATIVE COST',items=[('ORDINARY STEEL',1,'1×',0.6,(150,155,165)),('NICKEL ALLOY','12.5','10–15×',1.8,(236,108,44))],max=15) if False else dict(type='bars',title='NICKEL ALLOY VS ORDINARY PIPELINE STEEL',subtitle='RELATIVE COST',items=[('ORDINARY STEEL',1,'1×',0.6,(150,155,165)),('NICKEL ALLOY',12.5,'10–15×',1.8,(236,108,44))],max=15),ev={})
a=at('So the engineers took',a)
add(a, vlab('clad',[('carbon','CARBON STEEL: THE STRENGTH',1),('inconel','INCONEL LINING',-1),('gas','SOUR GAS',-1)]),ev={'l0':at('outside is ordinary',a),'l1':at('inside is lined',a),'l2':at('The lining is the only',a)})
a=at('In 2015',a); add(a, photo('seven','zoom',focus=(0.5,0.5,1.25),label='PIPELAY VESSEL',sub='ILLUSTRATIVE, NOT AT KASHAGAN'))
a=at('Saipem won',a) if False else at('Earlier reports',a); add(a, stat([('$1.8 BILLION','brass',150,0),('SAIPEM CONTRACT, 2015','w',54,0),('REPAIR: UP TO $3.6 BN','w',46,0)],pbg='solitaire',credit=pcred('solitaire'),y0=270),ev={'l0':a-5.2,'l1':a-4.8,'l2':a+0.3})
a=at('Then, in October 2016',a); add(a, vlab('lines',[('D','ISLAND D',1),('lines','NEW LINES',1),('plant','BOLASHAK',-1)]) if False else photo('atyrau','zoom',focus=(0.5,0.5,1.3),label='ATYRAU REGION',sub='EXPORT CRUDE SHIPPED, OCTOBER 2016'))
a=at('By 2019',a); add(a, dict(type='bars',title='KASHAGAN OUTPUT (BARRELS A DAY)',subtitle='PROMISE VS REALITY',items=[('PROMISED',1600,'1.6 MILLION',0.5,(80,110,150)),('2019 RECORD',400,'≈ 400,000',2.0,(236,108,44))],max=1700),ev={})
# ================= CH7 =================
chap(7); a=B(7)
add(a, photo('sulphur','zoom',focus=(0.5,0.5,1.25),label='SOLID SULPHUR STOCKPILE',sub='ILLUSTRATIVE, NOT KASHAGAN'))
a=at('In 2022, inspectors',a); add(a, dict(type='bars',title='SULPHUR STOCKPILE AT KASHAGAN',subtitle='MILLION TONNES, 2022',items=[('PERMITTED LIMIT',0.73,'730,000 t',0.6,(80,110,150)),('ACCUMULATED',1.7,'> 1.7 MILLION t',2.0,(236,108,44))],max=1.9),ev={})
a=at('Kazakhstan responded',a); add(a, stat([('≈ 2.3 TRILLION TENGE','brass',110,0),('MORE THAN $5 BILLION','w',60,0),('FINE OVER THE SULPHUR','w',46,0)],y0=260),ev={'l0':at('2.3 trillion',a),'l1':at('more than 5 billion',a),'l2':a+0.3})
a=at('In June 2026',a); add(a, dict(type='tline',events=[('JUNE 2026','ATYRAU COURT UPHOLDS FINE',0),('JULY','PROPERTY + TRANSPORT FROZEN (REUTERS)',0),('SEPTEMBER','ENFORCEMENT RESUMES',0)]),ev={'e0':a+0.3,'e1':at('In July',a),'e2':at('in September',a)})
a=at('The partners are fighting',a); add(a, stat([('> $100 BILLION','brass',150,0),('KAZAKHSTAN\'S CLAIM FOR LOST REVENUE','w',46,0),('INTERNATIONAL ARBITRATION','w',52,0)],y0=270),ev={'l0':at('well over 100',a),'l1':at('much bigger claim',a),'l2':at('international arbitration',a)})
a=at('In August, Bloomberg',a); add(a, stat([('$80 BILLION','brass',160,0),('EXPANSION REPORTEDLY PROPOSED BY EXXONMOBIL','w',42,0),('KAZMUNAYGAS CALLED THE REPORT INACCURATE','w',38,0)],pbg='planet',credit=pcred('planet'),y0=270),ev={'l0':at('80 billion',a),'l1':a+0.3,'l2':at('inaccurate',a)})
a=at('Meanwhile, a new gas',a); add(a, dict(type='counter',v0=0,v1=65,fmt='{:.0f}',unit='%',size=240,pbg='atyrau',credit=pcred('atyrau'),t0=0.3,t1=2.4,sub='NEW GAS PLANT COMPLETE',sub2='NOVEMBER 2026 REPORT'),ev={'sub':at('65 percent',a)-1.5,'sub2':at('65 percent',a)})
a=at('So more than a quarter',a); add(a, dict(type='clip',src='ph/landsat.mp4',ss=0,se=12,framed=True,credit='VIDEO: YEVGENIY KADRANOV, LANDSAT 2000–2026, CC BY-SA 4.0',label='KASHAGAN, 2000–2026',speed=1.0,crop=(0,0.1,1,0.9)))
a=at('And that is the lesson',a) if False else at('the lesson of Kashagan',a); add(a, vlab('ssc',[('hard','HARD ZONE',1),('atoms','HYDROGEN ATOMS',-1),('crack','CRACK',-1)]),ev={'l0':at('a chemical reaction',a)-1.0,'l1':at('a few atoms wide',a),'l2':at('beside a weld',a)})
# ================= OUTRO =================
a=at('Sometimes the biggest',a); add(a, photo('planet','zoom',focus=(0.5,0.5,1.0),label='KASHAGAN'))
a=at("That's nuts",a); add(a-0.3, dict(type='sting',src='planet',credit=pcred('planet')),ev={'pop':at("That's nuts",a)})
a=at('For more mind-blowing',a); add(a, dict(type='endcard2'))
END=D['total']+10.0
S.sort(key=lambda x:x[0])
plan=[]
for i,(t,sp) in enumerate(S):
    e=S[i+1][0] if i+1<len(S) else END
    d=round(e-t,3)
    sp['ev']={k:round(v-t,3) for k,v in sp.pop('ev_abs').items()}
    if sp['type'] in ('stat','card'):
        sp['lines']=[(txt,sz,'brass' if c=='brass' else (255,255,255),sp['ev'].get(f'l{j}',0.2+0.4*j)) for j,(txt,c,sz,_) in enumerate([(l[0],l[1],l[2],l[3]) for l in sp['lines']])]
    if sp['type']=='map':
        sp['pins']=[(lo,la,lab,sp['ev'].get(f'p{j}',sp['ev'].get('pin',0.6))) for j,(lo,la,lab,_) in enumerate(sp['pins'])]
    if sp['type']=='tline':
        sp['events']=[(a1,b1,sp['ev'].get(f'e{j}',0.3+0.8*j)) for j,(a1,b1,_) in enumerate(sp['events'])]
    if sp['type']=='badges':
        sp['items']=[(x1,x2,x3,sp['ev'].get(f'b{j}',x4)) for j,(x1,x2,x3,x4) in enumerate(sp['items'])]
    if sp['type']=='bars':
        sp['items']=[(l,v,vt,tin,c) for (l,v,vt,tin,c) in sp['items']]
    sp['logo']=[]
    if sp['type']=='clip':
        avail=(sp['se']-sp['ss'])/sp['speed']
        if avail+0.05<d: sp['speed']=round(max(0.35,sp['speed']*avail/(d+0.1)),3)
    if sp['type']=='vlab':
        k=sp['src'].split('_')[-1][:-4]
        sp['speed']=round(min(1.6,max(0.6,B3[k]/d)),3)
        need=d*sp['speed']
        if need>B3[k]+0.5: print(f'NOTE vlab {k} holds last frame {need-B3[k]:.1f}s (#{i}, d={d:.1f})')
    if d<1.0: print('WARN short shot',i,t,d,sp['type'])
    if d>12 and sp['type'] in ('photo','stat','bars','card'): print('NOTE long static-ish shot',i,round(t,1),round(d,1),sp['type'])
    plan.append(dict(i=i,t=t,d=d,**sp))
json.dump(plan,open('plan.json','w'),indent=0,default=str)
print('shots',len(plan),'end',round(END,2))
from collections import Counter; print(Counter(p['type'] for p in plan))
