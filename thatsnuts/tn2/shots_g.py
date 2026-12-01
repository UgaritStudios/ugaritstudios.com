# That's Nuts #2 (Eupalinos) 2D templates: living blueprint (mode 3) + flat motion graphics (mode 4)
from shots_f import *
import math
LINE=(232,240,250); DIM=(150,190,235)
def pl(dr, pts, frac, col=LINE, w=6, dash=0):
    """draw polyline up to fraction frac of its length"""
    if frac <= 0 or len(pts) < 2: return None
    segs = [math.hypot(b[0]-a[0], b[1]-a[1]) for a, b in zip(pts, pts[1:])]
    L = sum(segs) * min(1, frac); acc = 0; last = pts[0]
    for (a, b), s in zip(zip(pts, pts[1:]), segs):
        if s == 0: continue
        if acc + s <= L:
            _seg(dr, a, b, col, w, dash); acc += s; last = b
        else:
            r = (L - acc) / s; e = (a[0]+(b[0]-a[0])*r, a[1]+(b[1]-a[1])*r); _seg(dr, a, e, col, w, dash); last = e; break
    return last
def _seg(dr, a, b, col, w, dash):
    if not dash: dr.line((a[0], a[1], b[0], b[1]), fill=col, width=w); return
    L = math.hypot(b[0]-a[0], b[1]-a[1]); n = int(L // (dash*2)) + 1
    for k in range(n):
        t0 = k*2*dash/L; t1 = min(1, (k*2+1)*dash/L)
        if t0 >= 1: break
        dr.line((a[0]+(b[0]-a[0])*t0, a[1]+(b[1]-a[1])*t0, a[0]+(b[0]-a[0])*t1, a[1]+(b[1]-a[1])*t1), fill=col, width=w)
def lab(img, x, y, txt, t, tin, size=38, anchor='mm', col=WHITE, box=True):
    label_pop(img, x, y, txt, t, tin, size, anchor, col, box)
def dimline(dr, a, b, frac, col=DIM, w=3):
    e = pl(dr, [a, b], frac, col, w)
    if frac > 0:
        ang = math.atan2(b[1]-a[1], b[0]-a[0]); px, py = -math.sin(ang)*14, math.cos(ang)*14
        dr.line((a[0]-px, a[1]-py, a[0]+px, a[1]+py), fill=col, width=w)
        if frac >= 1: dr.line((b[0]-px, b[1]-py, b[0]+px, b[1]+py), fill=col, width=w)
def person(dr, x, y, h, col=LINE):
    r = h*0.09; dr.ellipse((x-r, y-h, x+r, y-h+2*r), fill=col)
    dr.line((x, y-h+2*r, x, y-h*0.45), fill=col, width=max(3, int(h*0.07)))
    dr.line((x, y-h*0.45, x-h*0.14, y), fill=col, width=max(3, int(h*0.06))); dr.line((x, y-h*0.45, x+h*0.14, y), fill=col, width=max(3, int(h*0.06)))
    dr.line((x, y-h*0.75, x+h*0.22, y-h*0.62), fill=col, width=max(3, int(h*0.05)))
def ev(sp, k, d=0.3): return sp.get('ev', {}).get(k, d)

# ---- 1. length compare: 1,036 m vs ten football pitches ----
def cmpbar(sp, d):
    n = nfr(d)
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        title_top(img, 'TUNNEL LENGTH: 1,036 m', t, 0.1)
        x0, x1, y = 160, 1760, 420
        u = ease((t-0.3)/1.4)
        dr.rounded_rectangle((x0, y-28, x0+(x1-x0)*u, y+28), 10, fill=EMBER)
        if u > 0.98: text(img, ((x0+x1)/2, y), '1,036 m', mont(40), fill=WHITE, anchor='mm')
        tp = ev(sp, 'pitch', 1.6)
        pw = (x1-x0)/10.36
        for k in range(10):
            a = ease((t-tp-k*0.12)/0.3)
            if a <= 0: continue
            px = x0+k*pw+4; dr.rectangle((px, 560, px+pw-8, 560+int(170*a)), fill=(40, 120, 70), outline=LINE, width=3)
            if a > 0.9:
                cx = px+(pw-8)/2; dr.line((cx, 560, cx, 730), fill=LINE, width=2); dr.ellipse((cx-22, 623, cx+22, 667), outline=LINE, width=2)
        lab(img, W/2, 800, 'ROUGHLY TEN FOOTBALL PITCHES', t, tp+1.2, 36)
        yield img

# ---- 2. cross-section 1.8 x 1.8 m, two diggers ----
def xsec(sp, d):
    n = nfr(d); S = 300  # px per metre
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        title_top(img, 'TUNNEL CROSS-SECTION', t, 0.1)
        cx, by = W/2, 860; s = S*1.8
        u = ease((t-0.2)/1.0)
        dr.rectangle((cx-s/2-120, by-s-120, cx+s/2+120, by+20), fill=(110, 92, 70))
        dr.rectangle((cx-s/2, by-s*u, cx+s/2, by), fill=(30, 40, 58))
        if u >= 1:
            dimline(dr, (cx-s/2, by-s-60), (cx+s/2, by-s-60), ease((t-1.2)/0.5)); dimline(dr, (cx+s/2+60, by), (cx+s/2+60, by-s), ease((t-1.2)/0.5))
            lab(img, cx, by-s-100, '1.8 m', t, 1.5, 34); lab(img, cx+s/2+170, by-s/2, '1.8 m', t, 1.5, 34)
            ta = ev(sp, 'two', 2.0)
            if t > ta:
                person(dr, cx-s/4, by, 1.7*S*0.92, (240, 220, 170));
            if t > ta+0.3: person(dr, cx+s/4, by, 1.7*S*0.92, (240, 220, 170))
            lab(img, cx-s/2-330, by-s/2, 'ROOM FOR TWO DIGGERS', t, ta+0.6, 32)
        yield img

# ---- 3. dig rate: 12-15 cm a day -> 8+ years ----
def rate(sp, d):
    n = nfr(d)
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        a = ease((t-0.2)/0.4)
        if a > 0:
            im = brass_text('12-15 cm', 150); img.paste(im, (int(W/2-im.width/2), 230), im)
            text(img, (W/2, 450), 'OF LIMESTONE PER DAY, PER FACE', mont(40), fill=WHITE, anchor='mm', alpha=a)
        # a tiny bar growing: ruler
        ru = ease((t-0.4)/1.2); dr.rectangle((660, 520, 660+600*ru, 560), fill=EMBER)
        for k in range(0, 16):
            x = 660+k*40
            if x <= 660+600*ru: dr.line((x, 520, x, 500 if k % 5 == 0 else 510), fill=LINE, width=3)
        ts = ev(sp, 'split', 99)
        if t > ts:
            b = ease((t-ts)/0.4); text(img, (W/2, 660), 'TWO CREWS: NORTH + SOUTH', mont(46), fill=BRASS_L, anchor='mm', alpha=b)
        ty = ev(sp, 'years', 99)
        if t > ty:
            yrs = min(8, int(1+(t-ty)/0.08)); im = brass_text(f'{yrs}+ YEARS' if yrs == 8 else f'{yrs} YEARS', 120)
            img.paste(im, (int(W/2-im.width/2), 730), im)
        yield img

# ---- 4. sight line back to the entrance + the notch ----
def sight(sp, d):
    n = nfr(d)
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img, 'RGBA')
        title_top(img, 'PLAN VIEW: KEEPING THE LINE', t, 0.1)
        # tunnel walls (plan): entrance at left x=180, face moves right
        y0 = 560; hw = 46
        fx = 180+1350*ease((t-0.3)/2.5)
        tn = ev(sp, 'drift', 99); tc = ev(sp, 'notch', 99)
        # drift: after x=900 tunnel bends down (west) then back
        def cy(x):
            if t < tn or x < 900: return y0
            k = min(1, (x-900)/250); k2 = max(0, min(1, (x-1250)/250))
            return y0+70*math.sin(k*math.pi/2)-70*k2
        xs = list(range(180, int(fx)+1, 10))
        if len(xs) > 1:
            top = [(x, cy(x)-hw) for x in xs]; bot = [(x, cy(x)+hw) for x in xs]
            dr.polygon(top+bot[::-1], fill=(30, 40, 58, 255)); dr.line(top, fill=LINE, width=5); dr.line(bot, fill=LINE, width=5)
        # entrance light
        r = 40+6*math.sin(t*4); dr.ellipse((150-r, y0-r, 150+r, y0+r), fill=(255, 230, 150, 200))
        lab(img, 190, y0-140, 'ENTRANCE (DAYLIGHT)', t, 0.4, 30, anchor='lm')
        # sight ray from face back to entrance
        a = ease((t-1.2)/0.6)
        if a > 0 and len(xs) > 1:
            ex = xs[-1]; ey = cy(ex)
            blocked = t > tn and tn < 99 and ex > 1000 and t < tc+0.6
            col = (255, 90, 60, 255) if blocked else (255, 230, 150, 255)
            pl(dr, [(ex, ey), (150, y0)], a, col, 4, dash=14)
            if blocked: lab(img, 1000, y0+190, 'VIEW BLOCKED BY THE BEND', t, tn+0.8, 30)
        if t > tc and len(xs) > 1:
            b = ease((t-tc)/0.6)
            seg = [x for x in xs if 940 <= x <= 1400]
            if seg:
                wall = [(x, cy(x)-hw) for x in seg]
                cut = [(x, min(cy(x)-hw, cy(x)-hw+(y0-12-(cy(x)-hw))*b)) for x in seg]
                dr.polygon(wall+cut[::-1], fill=(30, 40, 58, 255)); dr.line(cut, fill=EMBER, width=5)
            lab(img, 1170, y0-150, 'NOTCH CUT TO RESTORE THE VIEW', t, tc+0.3, 30)
            if b >= 1: pl(dr, [(xs[-1], cy(xs[-1])), (150, y0)], 1.0, (255, 230, 150, 255), 4, dash=14)
        yield img

# ---- 5. painted letters every 20.59 m + angle unit 7.5 deg ----
GL = 'ABΓΔEZHΘIKΛM'  # Latin lookalikes where the Greek capital is identical (font lacks those glyphs)
def letters(sp, d):
    n = nfr(d); ta = ev(sp, 'angle', 99)
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        if t < ta:
            title_top(img, 'WEST WALL: PAINTED LETTERS', t, 0.1)
            dr.rectangle((80, 380, 1840, 640), fill=(168, 146, 112))
            sp_ = 270
            for k in range(7):
                x = 160+k*sp_; a = ease((t-0.4-k*0.25)/0.3)
                if a > 0: text(img, (x, 470), GL[k], bitter(110), fill=(150, 40, 30), anchor='mm', alpha=a, shadow=False)
            u = ease((t-ev(sp, 'dist', 2.0))/0.6)
            if u > 0:
                dimline(dr, (160, 600), (430, 600), u); lab(img, 295, 700, '20.59 m', t, ev(sp, 'dist', 2.0)+0.4, 36)
            lab(img, W/2, 820, '20.59 m = 1/50 OF THE PLANNED ROUTE', t, ev(sp, 'fifty', 99), 36)
        else:
            tt = t-ta
            title_top(img, 'UNIT OF ANGLE: 7.5°', tt, 0.0)
            cx, cy0, R = W/2, 820, 520
            k = int(min(12, tt/0.15))
            for j in range(k+1):
                ang = math.radians(7.5*j)
                dr.line((cx, cy0, cx+R*math.cos(ang), cy0-R*math.sin(ang)), fill=BRASS if j in (0, 12) else LINE, width=5 if j in (0, 12) else 3)
            if tt > 1.9: dr.arc((cx-140, cy0-140, cx+140, cy0+140), 270, 360, fill=EMBER, width=6)
            lab(img, cx+300, cy0-620, '12 × 7.5° = 90°', tt, 2.0, 40)
        yield img

# ---- 6. detour plan: bad rock at 273 m, triangle 22.5/45/22.5, overshoot, south straight 390 m ----
def detour(sp, d):
    n = nfr(d); S = 0.75  # px per metre (vertical plan, north at top)
    X = 860; YN = 110; YS = YN+1036*S
    tb = ev(sp, 'bad', 0.8); tt = ev(sp, 'tri', 99); to = ev(sp, 'over', 99); ts = ev(sp, 'south', 99)
    y273 = YN+273*S
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img, 'RGBA')
        text(img, (X, YN-50), 'N', mont(40), fill=BRASS_L, anchor='mm'); text(img, (X, YS+60), 'S', mont(40), fill=BRASS_L, anchor='mm')
        pl(dr, [(X, YN), (X, YS)], 1.0, (90, 130, 180), 3, dash=12)
        a = ease((t-0.2)/0.8); pl(dr, [(X, YN), (X, y273)], a, LINE, 10)
        if t > tb:
            b = ease((t-tb)/0.5)
            for k in range(14):
                yy = y273+12+k*7; dr.line((X-260*b, yy, X+260*b, yy+18), fill=(140, 90, 60, 200), width=3)
            lab(img, X+330, y273+60, 'WATER, WEAK ROCK, MUD', t, tb+0.3, 30, anchor='lm')
            lab(img, X-330, y273, '273 m', t, tb+0.3, 32, anchor='rm')
        L = 115  # px (detour drawn slightly enlarged)
        ang = math.radians(22.5)
        p0 = (X, y273); p1 = (X-L*math.sin(ang), y273+L*math.cos(ang)); p2 = (X, y273+2*L*math.cos(ang))
        if t > tt:
            c = ease((t-tt)/1.6)
            pl(dr, [p0, p1, p2], c, BRASS_L, 5, dash=10)
            lab(img, p1[0]-40, p1[1], 'TURN 45°', t, tt+1.0, 30, anchor='rm')
            lab(img, X+60, y273+40, 'TURN 22.5°', t, tt+0.5, 30, anchor='lm'); lab(img, X-60, p2[1]+10, 'TURN 22.5°', t, tt+1.4, 30, anchor='lm')
            lab(img, 420, 900, 'ISOSCELES TRIANGLE: TWO EQUAL SIDES', t, tt+2.0, 30)
        if t > to:
            o = ease((t-to)/1.8)
            ys = YS-390*S; q1 = (p1[0]-25, p1[1]+18); q2 = (X+45, p2[1]+22); q3 = (X+38, (p2[1]+ys)/2+8); q4 = (X+34, ys-6)
            pl(dr, [p0, q1, q2, q3, q4], o, EMBER, 10)
            lab(img, X+150, p2[1]+30, 'OVERSHOT, THEN TURNED BACK EAST', t, to+1.4, 30, anchor='lm')
        if t > ts:
            s = ease((t-ts)/1.2); pl(dr, [(X, YS), (X, YS-390*S)], s, (120, 210, 255), 10)
            lab(img, X+150, YS-150*S, 'SOUTH: STRAIGHT, STOPPED AT ~390 m', t, ts+1.0, 30, anchor='lm')
        yield img

# ---- 7. level floor vs spring water 3 m lower (section) ----
def level(sp, d):
    n = nfr(d); tw = ev(sp, 'water', 1.5)
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img, 'RGBA')
        title_top(img, 'SIDE SECTION (NOT TO SCALE)', t, 0.1)
        y = 520; a = ease((t-0.2)/1.0)
        dr.rectangle((160, y-110, 160+1600*a, y), fill=(30, 40, 58)); pl(dr, [(160, y), (1760, y)], a, LINE, 6); pl(dr, [(160, y-110), (1760, y-110)], a, LINE, 4)
        lab(img, 960, y-170, 'TUNNEL FLOOR: ALMOST PERFECTLY LEVEL', t, 0.8, 32)
        if t > tw:
            b = ease((t-tw)/0.8); wy = y+3*70
            dr.rectangle((100, wy, 100+260*b, wy+40), fill=(60, 140, 230, 230)); lab(img, 230, wy+90, 'SPRING WATER', t, tw+0.3, 30)
            dimline(dr, (420, y), (420, wy), b, EMBER, 5); lab(img, 560, (y+wy)/2, '≈ 3 m', t, tw+0.6, 36)
        yield img

# ---- 8. slope 0.36 % = 36 cm per 100 m ----
def slope(sp, d):
    n = nfr(d)
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        im = brass_text('0.36 %', 150); a = ease((t-0.1)/0.4)
        if a > 0: img.paste(im, (int(W/2-im.width/2), 160), im)
        u = ease((t-0.6)/1.2)
        x0, x1, y0 = 260, 1660, 560; drop = 36*1.6
        pl(dr, [(x0, y0), (x1, y0)], u, (90, 130, 180), 3, dash=12)
        pl(dr, [(x0, y0), (x1, y0+drop)], u, (120, 200, 255), 10)
        if u >= 1:
            dimline(dr, (x0, y0+120), (x1, y0+120), ease((t-1.9)/0.4)); lab(img, W/2, y0+190, '100 m', t, 2.1, 34)
            dimline(dr, (x1+60, y0), (x1+60, y0+drop), ease((t-2.0)/0.3), EMBER, 5); lab(img, x1+60, y0+drop+80, '36 cm', t, 2.2, 34)
        yield img

# ---- 9. timeline of the tunnel's life ----
def tline(sp, d):
    n = nfr(d); evs = sp['events']  # [(label, sub, t_in)]
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        y = 520; x0, x1 = 140, 1780
        pl(dr, [(x0, y), (x1, y)], ease((t-0.1)/0.8), BRASS, 6)
        k = len(evs)
        for j, (l1, l2, tin) in enumerate(evs):
            x = x0+60+(x1-x0-120)*j/max(1, k-1); a = ease((t-tin)/0.4)
            if a <= 0: continue
            r = 16*eob(min(1, (t-tin)/0.4)); dr.ellipse((x-r, y-r, x+r, y+r), fill=EMBER)
            up = j % 2 == 0; yy = y-120 if up else y+120
            dr.line((x, y, x, yy+(30 if up else -30)), fill=LINE, width=3)
            text(img, (x, yy-10 if up else yy+10), l1, mont(40), fill=BRASS_L, anchor='mb' if up else 'mt', alpha=a)
            f = fit_font(l2, 330, 26, mont); text(img, (x, yy-62 if up else yy+64), l2, f, fill=WHITE, anchor='mb' if up else 'mt', alpha=a)
        yield img

# ---- 10. two badges (UNESCO 1992 / ASCE 2017) ----
def badges(sp, d):
    n = nfr(d); items = sp['items']  # [(big, l1, l2, tin)]
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        for j, (big, l1, l2, tin) in enumerate(items):
            a = eob(min(1, max(0, (t-tin)/0.5)))
            if a <= 0.01: continue
            cx = W/2+(j-(len(items)-1)/2)*640; cy = 470; R = 230*a
            dr.ellipse((cx-R, cy-R, cx+R, cy+R), fill=(14, 36, 66), outline=BRASS, width=8)
            if a > 0.9:
                text(img, (cx, cy-40), big, bitter(96), fill=BRASS_L, anchor='mm')
                text(img, (cx, cy+50), l1, fit_font(l1, 380, 30, mont), fill=WHITE, anchor='mm')
                text(img, (cx, cy+92), l2, fit_font(l2, 380, 26, mont), fill=WHITE, anchor='mm')
        yield img

# ---- 11. known vs theory ----
def known(sp, d):
    n = nfr(d); K = sp['known']; T = sp['theory']
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img, 'RGBA')
        for col, (hd, items, x) in enumerate((('WE KNOW (IT\'S IN THE ROCK)', K, 500), ('STILL THEORY', T, 1420))):
            a = ease((t-0.2-0.5*col)/0.4)
            if a <= 0: continue
            dr.rounded_rectangle((x-420, 180, x+420, 860), 18, fill=(10, 20, 36, int(200*a)), outline=BRASS+(int(255*a),), width=4)
            text(img, (x, 240), hd, fit_font(hd, 760, 38, mont), fill=BRASS_L, anchor='mm', alpha=a)
            for j, (txt, tin) in enumerate(items):
                b = ease((t-tin)/0.35)
                if b > 0: text(img, (x-370, 330+j*95), ('+ ' if col == 0 else '? ')+txt, fit_font(txt, 700, 34, mont), fill=WHITE, anchor='lm', alpha=b)
        yield img

# ---- 12. name card / date card ----
def card(sp, d):
    n = nfr(d); lines = sp['lines']  # [(text, size, col, tin)]
    ph = sp.get('photo')
    pim = contain(load(ph), 560, 700) if ph else None
    for i in range(n):
        t = i/FPS; img = blueprint_bg(t); dr = ImageDraw.Draw(img)
        x = 1180 if pim else W/2
        if pim:
            a = eout(min(1, t/0.5)); s = 1.0+0.05*t/d
            p2 = pim.resize((int(pim.width*s), int(pim.height*s)))
            px = int(140+(1-a)*-200); py = int(H/2-p2.height/2-30)
            dr.rectangle((px-9, py-9, px+p2.width+9, py+p2.height+9), fill=BRASS); img.paste(p2, (px, py))
        y = sp.get('y0', 300)
        for (txt, sz, col, tin) in lines:
            a = ease((t-tin)/0.35)
            if a > 0:
                if col == 'brass':
                    im = brass_text(txt, sz)
                    if im.width > (W-pim.width-400 if pim else W-160): r = (W-(pim.width+400 if pim else 160))/im.width; im = im.resize((int(im.width*r), int(im.height*r)))
                    img.paste(im, (int(x-im.width/2), int(y)), im)
                else:
                    text(img, (x, y+sz*0.6), txt, fit_font(txt, (W-pim.width-420) if pim else W-200, sz, mont), fill=col, anchor='mm', alpha=a)
            y += sz*1.35
        credit(img, sp.get('credit'))
        yield img

def endcard2(sp, d):
    n = nfr(d); logo = Image.open(KIT+'/logo.png').convert('RGBA').resize((560, 560), Image.LANCZOS)
    mk = Image.new('L', (560, 560), 0); ImageDraw.Draw(mk).ellipse((14, 14, 546, 546), fill=255); logo.putalpha(mk)
    for i in range(n):
        t = i/FPS; img = charcoal_bg(t); a = eob(min(1, t/0.6))
        L = logo.resize((max(1, int(560*a)), max(1, int(560*a)))); img.paste(L, (W//2-L.width//2-480, H//2-L.height//2-40), L)
        text(img, (1220, 380), 'FOR MORE MIND-BLOWING', mont(46), fill=WHITE, anchor='mm', alpha=min(1, t/0.8))
        text(img, (1220, 450), 'ENGINEERING', mont(46), fill=WHITE, anchor='mm', alpha=min(1, t/0.8))
        if t > 0.6:
            im = brass_text('SUBSCRIBE', 110); img.paste(im, (1220-im.width//2, 520), im)
        yield img

def stat(sp, d):
    """big brass number + subtitle on blurred photo or blueprint"""
    n = nfr(d); pb = Image.eval(cover(load(sp['pbg'])).filter(ImageFilter.GaussianBlur(14)), lambda v: int(v*0.42)) if sp.get('pbg') else None
    for i in range(n):
        t = i/FPS
        if pb: s = 1+0.10*t/d; img = pb.resize((int(W*s), int(H*s))).crop((0, 0, W, H))
        else: img = blueprint_bg(t)
        y = sp.get('y0', 330)
        for (txt, sz, col, tin) in sp['lines']:
            a = (t-tin)/0.35
            if a > 0:
                if col == 'brass':
                    im = brass_text(txt, sz); s2 = eob(min(1, a)); im2 = im.resize((max(1, int(im.width*s2)), max(1, int(im.height*s2))))
                    if im2.width > W-120: im2 = im2.resize((W-120, int(im2.height*(W-120)/im2.width)))
                    img.paste(im2, (int(W/2-im2.width/2), int(y+sz*0.6-im2.height/2)), im2)
                else:
                    text(img, (W/2, y+sz*0.6), txt, fit_font(txt, W-200, sz, mont), fill=col, anchor='mm', alpha=min(1, a))
            y += sz*1.3
        credit(img, sp.get('credit'))
        yield img
