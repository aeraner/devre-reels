"""Ders videoları (1-4). gen.py tarafından kullanılır."""
import math, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
_f={}
def F(s,b=True):
    if (s,b) not in _f:_f[s,b]=ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf",s)
    return _f[s,b]
BG,WIRE,GOLD,Y,C,RED,BLUE,WH,EN=(10,16,30),(130,150,180),(215,170,70),(255,205,60),(90,220,255),(255,85,85),(80,160,255),(240,245,255),(150,175,215)
FPS,DUR,T_ON=30,40,3.0
US,UN,PN=12.0,12.0,5.0; IN=PN/UN; K=0.55      # 12 V 5 W akkor lamba: I ∝ V^0.55
def solve(Rp):
    lo,hi=0.0,US
    for _ in range(60):
        v=(lo+hi)/2; i=IN*(v/UN)**K
        if v+i*Rp>US:hi=v
        else:lo=v
    return v, IN*(v/UN)**K
def light(v):return (v/UN)**3.4
def rp(t):                                   # reosta zaman çizelgesi (ohm)
    for a,b,x,y in ((11,14,0,25),(19,22,25,100)):
        if t<a:return x
        if t<b:
            s=(t-a)/(b-a);s=s*s*(3-2*s);return x+(y-x)*s
    return 100
def n(x,d=1):return f'{x:.{d}f}'.replace('.',',')

T,B,L,X=600,1080,150,930
RX0,RX1=610,850
def wiper(R):return RX0+(RX1-RX0)*max(R,3)/100
def zig(x0,x1,y):
    m=12;return [(x0,y)]+[(x0+(x1-x0)*(j+.5)/m,y+(22 if j%2 else -22)) for j in range(m)]+[(x1,y)]
def cut(p,xw):
    out=[p[0]]
    for a,b in zip(p,p[1:]):
        if b[0]<=xw:out.append(b)
        else:
            s=(xw-a[0])/(b[0]-a[0]);out.append((xw,a[1]+(b[1]-a[1])*s));break
    return out

def glow(im,x,y,r,col,al):
    yy,xx=np.mgrid[-r:r+1,-r:r+1];a=np.clip(1-np.hypot(xx,yy)/r,0,1)**1.5*al
    im.paste(Image.new('RGB',(2*r+1,2*r+1),col),(int(x)-r,int(y)-r),Image.fromarray(a.astype('uint8'),'L'))
dot=None
def fit(d,x,y,s,size,col,b=True,w=1020):
    while d.textlength(s,font=F(size,b))>w:size-=2
    d.text((x,y),s,font=F(size,b),fill=col,anchor='mm')
def sign(d,x,y,p):
    c=RED if p else BLUE;d.ellipse([x-15,y-15,x+15,y+15],fill=BG,outline=c,width=4);d.line([x-8,y,x+8,y],fill=c,width=4)
    if p:d.line([x,y-8,x,y+8],fill=c,width=4)
def r_meter(d,x,y,letter,value,col):
    d.ellipse([x-52,y-52,x+52,y+52],fill=(24,36,64),outline=col,width=7)
    d.text((x,y),letter,font=F(54),fill=col,anchor='mm')
    d.rounded_rectangle([x-88,y+66,x+88,y+118],10,fill=(5,30,25),outline=col,width=2)
    d.text((x,y+92),value,font=F(34),fill=(130,255,190),anchor='mm')

R_SLIDES=[  # (başlangıç, başlık TR, EN, [(TR, EN), ...])
 (0,'Bu derste','In this lesson',[('Lambanın ışığını reosta ile ayarlayacağız.','We will dim a lamp using a rheostat.'),
    ('Reosta: değeri değiştirilebilen dirençtir.','A rheostat is an adjustable resistor.')]),
 (4.5,'Ölçü aletleri','Measuring instruments',[('Ampermetre (A) devreye SERİ bağlanır.','An ammeter is connected in SERIES.'),
    ('Voltmetre (V) lambaya PARALEL bağlanır.','A voltmeter is connected in PARALLEL.')]),
 (8.5,'Reosta 0 Ω','Rheostat at 0 Ω',[('Gerilimin tamamı lambaya düşer.','The full voltage is across the lamp.'),
    ('Lamba tam parlaklıkta yanar.','The lamp shines at full brightness.')]),
 (11,'Reosta 25 Ω','Rheostat at 25 Ω',[('Direnç arttı, akım azaldı.','Resistance went up, current went down.'),
    ('Gerilimin bir kısmı reostada kaldı.','Part of the voltage is now across the rheostat.'),
    ('Güç düştüğü için ışık belirgin azaldı.','Less power means clearly less light.')]),
 (19,'Reosta 100 Ω','Rheostat at 100 Ω',[('Lambaya çok az gerilim kaldı.','Very little voltage is left for the lamp.'),
    ('Tel yeterince ısınamaz, ışık neredeyse yok.','The filament stays too cool to give much light.')]),
 (27,'Neden bu kadar sönük?','Why so dim?',[('Akkor lamba ışığı, teli ısıtarak üretir.','A filament lamp makes light by heating a wire.'),
    ('Gerilim yarıya inerse ışık yaklaşık onda bire iner.','At half voltage, light falls to about one tenth.'),
    ('Soğuk telin direnci de daha düşüktür.','A cooler filament also has lower resistance.')]),
 (33,'Sıra sende!','Your turn!',[('Ampermetreyi lambaya PARALEL bağlasaydık ne olurdu?','What if the ammeter were in PARALLEL with the lamp?'),
    ('Cevabını yorumlara yaz. (Evde deneme!)','Answer in the comments. (Do not try it!)')]),
]

def r_frame(t,state):
    on=t>=T_ON;R=rp(t);V,I=solve(R) if on else (0,0)
    im=Image.new('RGB',(1080,1920),BG)
    b=light(V) if on else 0
    if on:glow(im,X,840,int(90+150*b),(255,200,80),int(40+210*b))
    d=ImageDraw.Draw(im);wc=GOLD if on else WIRE
    d.rounded_rectangle([260,90,820,180],34,fill=Y);fit(d,540,120,'DERS 4 • DEVRE ELEMANLARI',30,BG);fit(d,540,156,'LESSON 4 • CIRCUIT COMPONENTS',23,BG,False)
    fit(d,540,235,'Reosta ile lamba parlaklığı',56,Y);fit(d,540,290,'Dimming a lamp with a rheostat',34,EN,False)
    # teller
    xw=wiper(R);wy=T-75
    for p in ([(L,805),(L,T),(230,T)],[(350,T),(RX0,T)],[(xw,wy),(X,wy),(X,775)],[(X,905),(X,B),(L,B),(L,855)]):
        d.line(p,fill=wc,width=8,joint='curve')
    # reosta
    z=zig(RX0,RX1,T);d.line(z,fill=WIRE,width=7,joint='curve');d.line(cut(z,xw),fill=(255,225,130) if on else WH,width=8,joint='curve')
    d.line([(xw,wy),(xw,T-28)],fill=WH,width=8);d.polygon([(xw-17,T-46),(xw+17,T-46),(xw,T-14)],fill=WH)
    fit(d,730,T+60,f'Reosta: {R:.0f} Ω',34,WH);fit(d,730,T+98,'Rheostat (100 Ω, 25 W)',23,EN,False)
    # kaynak
    d.line([L-65,805,L+65,805],fill=RED,width=12);d.line([L-36,855,L+36,855],fill=BLUE,width=26)
    sign(d,L-95,775,True);sign(d,L-95,885,False)
    d.text((L+85,815),'12 V DC',font=F(36),fill=WH,anchor='lm');d.text((L+85,855),'Güç kaynağı',font=F(26),fill=WH,anchor='lm')
    d.text((L+85,887),'Power supply',font=F(22,False),fill=EN,anchor='lm')
    # anahtar
    k=min(1,max(0,(t-(T_ON-.15))/.15));a=math.radians(38*(1-k))
    d.line([230,T,230+120*math.cos(a),T-120*math.sin(a)],fill=WH,width=11)
    for x in (230,350):d.ellipse([x-11,T-11,x+11,T+11],fill=WH)
    # voltmetre (paralel)
    d.line([(X,720),(680,720),(680,788)],fill=C,width=5);d.line([(680,892),(680,960),(X,960)],fill=C,width=5)
    for y in (720,960):d.ellipse([X-11,y-11,X+11,y+11],fill=C)
    # lamba
    col=tuple(int(p+(q-p)*min(1,b**.45)) for p,q in zip((40,48,70),(255,235,150)))
    d.ellipse([X-65,775,X+65,905],fill=col,outline=WH,width=7)
    for s in (-1,1):d.line([X-45,840-45*s,X+45,840+45*s],fill=(90,70,20) if b>.2 else WH,width=7)
    fit(d,X,1000,'Lamba 12 V 5 W',26,WH,w=250);fit(d,X,1030,'Lamp',22,EN,False)
    r_meter(d,475,T,'A',f'{n(I,2)} A',Y);r_meter(d,680,840,'V',f'{n(V)} V',C)

    d.polygon([(L,690),(L-16,720),(L+16,720)],fill=Y);d.polygon([(560,B),(590,B-16),(590,B+16)],fill=Y)
    fit(d,430,1125,'Akım yönü: (+) → (−)',28,Y);fit(d,430,1160,'Current direction: (+) → (−)',23,EN,False)
    # akım noktaları: hız akımla orantılı; voltmetre ideal kabul edilir
    if on:
        path=[(L,830),(L,T),(RX0,T)]+cut(z,xw)[1:]+[(xw,wy),(X,wy),(X,B),(L,B),(L,830)]
        sp=60;s=state[0]%sp
        for u,v in zip(path,path[1:]):
            ln=math.dist(u,v)
            while s<ln:
                x=u[0]+(v[0]-u[0])*s/ln;y=u[1]+(v[1]-u[1])*s/ln
                if not(423<x<527 and abs(y-T)<52):
                    glow(im,x,y,17,(60,190,255),235);ImageDraw.Draw(im).ellipse([x-5,y-5,x+5,y+5],fill=(235,252,255))
                s+=sp
            s-=ln
        state[0]+=230*I/IN/FPS
        d=ImageDraw.Draw(im)
    # ışık göstergesi
    fit(d,200,1212,'Işık · Light',28,WH,w=260)
    d.rounded_rectangle([340,1198,900,1228],15,fill=(30,42,70))
    if b>0.005:d.rounded_rectangle([340,1198,340+max(30,560*min(1,b)),1228],15,fill=Y)
    d.text((920,1213),f'%{100*b:.0f}',font=F(32),fill=Y,anchor='lm')
    # ders paneli
    _,h,he,lines=[x for x in R_SLIDES if x[0]<=t][-1]
    d.rounded_rectangle([40,1260,1040,1700],30,fill=(20,31,58),outline=Y,width=3)
    fit(d,540,1305,h,44,Y);fit(d,540,1348,he,28,EN,False)
    y=1410
    for tr_,en in lines:
        fit(d,540,y,tr_,36,WH,w=960);fit(d,540,y+40,en,28,EN,False,960);y+=98
    d.rectangle([0,0,int(1080*t/DUR),10],fill=Y)
    return im

def r_sound(path):
    sr=44100;a=np.zeros(sr*DUR);rng=np.random.default_rng(1)
    def add(at,s):
        i=int(at*sr);s=s[:len(a)-i];a[i:i+len(s)]+=s
    def tone(at,f,dur,vol,dec):
        t=np.arange(int(sr*dur))/sr;add(at,vol*np.sin(2*np.pi*f*t)*np.exp(-dec*t))
    for at,vol in ((T_ON,.95),(T_ON+.055,.45)):
        t=np.arange(int(sr*.02))/sr;no=np.diff(rng.uniform(-1,1,len(t)+1))/2
        add(at,vol*(no*np.exp(-500*t)+.6*np.sin(2*np.pi*2100*t)*np.exp(-350*t)+.5*np.sin(2*np.pi*240*t)*np.exp(-160*t)))
    for x in R_SLIDES[1:]:tone(x[0],880,.35,.16,9);tone(x[0]+.09,1320,.35,.12,9)
    for s,e in ((11,14),(19,22)):
        for at in np.arange(s,e,.18):tone(at,520,.03,.14,90)     # sürgü sesi
    with wave.open(path,'wb') as o:
        o.setnchannels(1);o.setsampwidth(2);o.setframerate(sr);o.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())

FPS,T_ON=30,3.0; T,B,L,X=600,1080,150,930
def cur(v):return IN*(v/UN)**K

def meter(d,x,y,letter,value,col,side='down'):
    d.ellipse([x-48,y-48,x+48,y+48],fill=(24,36,64),outline=col,width=7)
    d.text((x,y),letter,font=F(48 if len(letter)==1 else 38),fill=col,anchor='mm')
    cx,cy={'down':(x,y+88),'up':(x,y-84),'left':(x-138,y),'right':(x+138,y)}[side]
    d.rounded_rectangle([cx-78,cy-24,cx+78,cy+24],10,fill=(5,30,25),outline=col,width=2)
    d.text((cx,cy),value,font=F(32),fill=(130,255,190),anchor='mm')

def lamp(d,x,y,b,name):
    col=tuple(int(p+(q-p)*min(1,b**.45)) for p,q in zip((40,48,70),(255,235,150)))
    d.ellipse([x-58,y-58,x+58,y+58],fill=col,outline=WH,width=7)
    for s in (-1,1):d.line([x-40,y-40*s,x+40,y+40*s],fill=(90,70,20) if b>.2 else WH,width=7)
    d.text((x-72,y),name,font=F(28),fill=WH,anchor='rm')

# her ders: durum(t) -> teller, ölçü aletleri, lambalar
def d1(t,on):
    v=12 if on else 0; i=cur(v) if on else 0
    return dict(
      wires=[[(L,805),(L,T),(230,T)],[(350,T),(X,T),(X,782)],[(X,898),(X,B),(L,B),(L,855)]],
      flow=[([(L,830),(L,T),(X,T),(X,B),(L,B),(L,830)],i)],
      taps=[[(X,720),(680,720),(680,792)],[(680,888),(680,960),(X,960)]],
      meters=[(520,T,'A',f'{n(i,2)} A',Y,'up'),(680,840,'V',f'{n(v)} V',C,'down')],
      lamps=[(X,840,light(v),'Lamba')],bar=light(v))
def d2(t,on):
    broken=t>=27; v=6 if on and not broken else 0; i=cur(6) if v else 0
    return dict(
      wires=[[(L,805),(L,T),(230,T)],[(350,T),(X,T),(X,662)],[(X,778),(X,902)],[(X,1018),(X,B),(L,B),(L,855)]],
      flow=[([(L,830),(L,T),(X,T),(X,B),(L,B),(L,830)],i)],
      taps=[[(X,640),(690,640),(690,672)],[(690,768),(690,810),(X,810)]],
      meters=[(500,T,'A',f'{n(i,2)} A',Y,'up'),(690,720,'V',f'{n(v)} V',C,'left')],
      lamps=[(X,720,light(v),'L₁'),(X,960,light(v),None if broken else 'L₂')],bar=light(v))
def d3(t,on):
    removed=t>=29; v=12 if on else 0; i1=cur(12) if on else 0; i2=0 if removed else i1; x1,x2=620,930
    return dict(
      wires=[[(L,805),(L,T),(230,T)],[(350,T),(x2,T),(x2,662)],[(x1,T),(x1,662)],[(x1,778),(x1,882)],[(x2,778),(x2,882)],
             [(x1,998),(x1,B)],[(x2,998),(x2,B),(L,B),(L,855)]],
      flow=[([(L,830),(L,T),(x1,T)],i1+i2),([(x1,T),(x1,B)],i1),([(x1,T),(x2,T),(x2,B),(x1,B)],i2),([(x1,B),(L,B),(L,830)],i1+i2)],
      taps=[[(x1,850),(410,850),(410,892)],[(410,988),(410,1030),(x1,1030)]],
      meters=[(470,T,'A',f'{n(i1+i2,2)} A',Y,'up'),(x1,720,'A₁',f'{n(i1,2)} A',Y,'left'),(x2,720,'A₂',f'{n(i2,2)} A',Y,'left'),(410,940,'V',f'{n(v)} V',C,'left')],
      lamps=[(x1,940,light(v),'L₁'),(x2,940,0 if removed else light(v),None if removed else 'L₂')],bar=light(v),nodes=[(x1,T),(x1,B)])

A='AMPERMETRE';
LESSONS={
1:dict(state=d1,dur=33,events=[],tr='Basit lamba devresi',en='A simple lamp circuit',slides=[
 (0,'Bu derste','In this lesson',[('En basit elektrik devresini kuracağız.','We will build the simplest electric circuit.'),('Kaynak, anahtar, iletken tel ve lamba.','Source, switch, wire and lamp.')]),
 (5,'Kapalı devre','Closed circuit',[('Anahtar kapanınca yol tamamlanır.','Closing the switch completes the path.'),('Akım geçer ve lamba yanar.','Current flows and the lamp lights up.')]),
 (11,'Ampermetre','Ammeter',[('Akımı ölçer, devreye SERİ bağlanır.','It measures current and is in SERIES.'),('Bu devrede akım 0,42 A.','The current here is 0.42 A.')]),
 (17,'Voltmetre','Voltmeter',[('Gerilimi ölçer, PARALEL bağlanır.','It measures voltage and is in PARALLEL.'),('Lambanın uçlarında 12 V var.','There are 12 V across the lamp.')]),
 (23,'Lamba gücü','Lamp power',[('P = V × I = 12 × 0,42 ≈ 5 W','P = V × I = 12 × 0.42 ≈ 5 W'),('Anma geriliminde tam parlak yanar.','At rated voltage it shines fully.')]),
 (28,'Sıra sende!','Your turn!',[('Anahtar açılırsa voltmetre lambada ne ölçer?','With the switch open, what is across the lamp?'),('Cevabını yorumlara yaz.','Answer in the comments.')])],
 cap=[('Güç kaynağı','Devreye doğru gerilim sağlar.','Power supply','Provides DC voltage.'),('Anahtar','Devreyi açıp kapatır.','Switch','Opens and closes the circuit.'),
      ('Lamba','Elektrik enerjisini ışık ve ısıya çevirir.','Lamp','Turns electrical energy into light and heat.'),('Ampermetre','Akımı ölçer, seri bağlanır.','Ammeter','Measures current, connected in series.'),
      ('Voltmetre','Gerilimi ölçer, paralel bağlanır.','Voltmeter','Measures voltage, connected in parallel.'),('İletken tel','Akıma yol oluşturur.','Wire','Provides the current path.')]),
2:dict(state=d2,dur=38,events=[27],tr='Seri bağlı lambalar',en='Lamps in series',slides=[
 (0,'Bu derste','In this lesson',[('İki özdeş lambayı seri bağlıyoruz.','We connect two identical lamps in series.'),('Akımın izleyeceği tek bir yol var.','There is only one path for the current.')]),
 (6,'Aynı akım','Same current',[('İki lambadan da aynı akım geçer.','The same current flows through both.'),('Ampermetre 0,28 A gösteriyor.','The ammeter reads 0.28 A.')]),
 (12,'Gerilim paylaşılır','Voltage is shared',[('12 V iki lambaya eşit bölünür.','The 12 V splits equally between them.'),('Her lambaya 6 V düşer.','Each lamp gets 6 V.')]),
 (18,'Neden sönük?','Why so dim?',[('Her lamba 12 V yerine 6 V alıyor.','Each lamp gets 6 V instead of 12 V.'),('Işık yaklaşık onda bire iniyor.','Light drops to about one tenth.'),('Tel soğuk kaldığı için direnci de azalır.','A cooler filament has lower resistance.')]),
 (27,'Bir lamba sökülürse','If one lamp is removed',[('Yol kesilir, akım sıfır olur.','The path breaks and current becomes zero.'),('Diğer lamba da söner.','The other lamp goes out too.')]),
 (33,'Sıra sende!','Your turn!',[('Üç lamba seri olsaydı parlaklık ne olurdu?','What if three lamps were in series?'),('Cevabını yorumlara yaz.','Answer in the comments.')])],
 cap=[('Güç kaynağı','Devreye doğru gerilim sağlar.','Power supply','Provides DC voltage.'),('Anahtar','Devreyi açıp kapatır.','Switch','Opens and closes the circuit.'),
      ('Lambalar (L₁, L₂)','Elektrik enerjisini ışık ve ısıya çevirir.','Lamps','Turn electrical energy into light and heat.'),('Ampermetre','Akımı ölçer, seri bağlanır.','Ammeter','Measures current, connected in series.'),
      ('Voltmetre','Gerilimi ölçer, paralel bağlanır.','Voltmeter','Measures voltage, connected in parallel.'),('İletken tel','Akıma yol oluşturur.','Wire','Provides the current path.')]),
3:dict(state=d3,dur=50,events=[29],tr='Paralel bağlı lambalar',en='Lamps in parallel',slides=[
 (0,'Bu derste','In this lesson',[('İki özdeş lambayı paralel bağlıyoruz.','We connect two identical lamps in parallel.'),('Her lamba ayrı bir koldadır.','Each lamp is on its own branch.')]),
 (6,'Aynı gerilim','Same voltage',[('İki kol da kaynağın uçlarına bağlı.','Both branches connect to the source.'),('Her lambaya 12 V düşer, ikisi tam parlak.','Each gets 12 V, so both shine fully.')]),
 (12,'Akım kollara ayrılır','Current splits',[('Ana koldan 0,83 A geçer.','0.83 A flows in the main line.'),('Düğümde ikiye ayrılır: her kola 0,42 A.','At the node it splits: 0.42 A each.')]),
 (19,'Kolda akım neden az?','Why less in a branch?',[('Elektrik yükleri iki yola paylaşılır.','The charges are shared between two paths.'),('Yük kaybolmaz: I = I₁ + I₂','Charge is not lost: I = I₁ + I₂'),('Kollar birleşince akım yine 0,83 A olur.','Where they rejoin it is 0.83 A again.')]),
 (29,'Bir lamba sökülürse','If one lamp is removed',[('Diğer kol çalışmaya devam eder.','The other branch keeps working.'),('Ana kol akımı 0,42 A’e düşer.','The main current drops to 0.42 A.')]),
 (37,'Sık yapılan hata','A common mistake',[('Güç kaynağının GERİLİMİ sabittir (12 V).','The source keeps the VOLTAGE constant.'),('AKIM sabit değildir, yüke göre değişir.','CURRENT is not fixed, it depends on the load.'),('DC, akımın yönünün sabit olmasıdır.','DC means the direction stays the same.')]),
 (45,'Sıra sende!','Your turn!',[('Üçüncü bir lamba eklersek ana akım ne olur?','What if we add a third lamp?'),('Cevabını yorumlara yaz.','Answer in the comments.')])],
 cap=[('Güç kaynağı','Devreye doğru gerilim sağlar.','Power supply','Provides DC voltage.'),('Anahtar','Devreyi açıp kapatır.','Switch','Opens and closes the circuit.'),
      ('Lambalar (L₁, L₂)','Elektrik enerjisini ışık ve ısıya çevirir.','Lamps','Turn electrical energy into light and heat.'),('Ampermetreler','Ana kol ve kol akımlarını ölçer, seri bağlanır.','Ammeters','Measure main and branch currents, in series.'),
      ('Voltmetre','Gerilimi ölçer, paralel bağlanır.','Voltmeter','Measures voltage, connected in parallel.'),('İletken tel','Akıma yol oluşturur.','Wire','Provides the current path.')])}

def frame(k,t,off):
    les=LESSONS[k];on=t>=T_ON;s=les['state'](t,on)
    im=Image.new('RGB',(1080,1920),BG)
    for x,y,b,_ in s['lamps']:
        if b>.005:glow(im,x,y,int(80+120*b),(255,200,80),int(40+200*b))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle([260,90,820,180],34,fill=Y);fit(d,540,120,f'DERS {k} • TEMEL DEVRELER',30,BG);fit(d,540,156,f'LESSON {k} • BASIC CIRCUITS',23,BG,False)
    fit(d,540,250,les['tr'],60,Y);fit(d,540,310,les['en'],36,EN,False)
    for p in s['wires']:d.line(p,fill=GOLD if on else WIRE,width=8,joint='curve')
    for p in s['taps']:
        d.line(p,fill=C,width=5)
        for q in (p[0],p[-1]):
            if q[0] in (620,930):d.ellipse([q[0]-10,q[1]-10,q[0]+10,q[1]+10],fill=C)
    for x,y in s.get('nodes',[]):d.ellipse([x-13,y-13,x+13,y+13],fill=GOLD if on else WIRE)
    d.line([L-65,805,L+65,805],fill=RED,width=12);d.line([L-36,855,L+36,855],fill=BLUE,width=26)
    sign(d,L-95,775,True);sign(d,L-95,885,False)
    d.text((L+40,720),'12 V DC',font=F(32),fill=WH,anchor='lm');d.text((L+40,757),'Güç kaynağı',font=F(24),fill=WH,anchor='lm')
    a=math.radians(38*(1-min(1,max(0,(t-(T_ON-.15))/.15))))
    d.line([230,T,230+120*math.cos(a),T-120*math.sin(a)],fill=WH,width=11)
    for x in (230,350):d.ellipse([x-11,T-11,x+11,T+11],fill=WH)
    for x,y,b,name in s['lamps']:
        if name:lamp(d,x,y,b,name)
        else:
            for yy in (y-58,y+58):d.ellipse([x-9,yy-9,x+9,yy+9],fill=WH)
    for m in s['meters']:meter(d,*m)
    d.polygon([(L,660),(L-16,690),(L+16,690)],fill=Y);d.polygon([(520,B),(550,B-16),(550,B+16)],fill=Y)
    if on:
        centers=[(m[0],m[1]) for m in s['meters']]+[(x,y) for x,y,_,nm in s['lamps'] if nm is None]
        for j,(path,i) in enumerate(s['flow']):
            if i<=0:continue
            pos=off.get(j,0)%58
            for u,v in zip(path,path[1:]):
                ln=math.dist(u,v)
                while pos<ln:
                    x=u[0]+(v[0]-u[0])*pos/ln;y=u[1]+(v[1]-u[1])*pos/ln
                    if all(math.hypot(x-cx,y-cy)>54 for cx,cy in centers):
                        glow(im,x,y,17,(60,190,255),235);ImageDraw.Draw(im).ellipse([x-5,y-5,x+5,y+5],fill=(235,252,255))
                    pos+=58
                pos-=ln
            off[j]=off.get(j,0)+170*i/IN/FPS
        d=ImageDraw.Draw(im)
    fit(d,540,1128,'Akım yönü: (+) → (−)',28,Y);fit(d,540,1163,'Current direction: (+) → (−)',23,EN,False)
    fit(d,200,1215,'Işık · Light',28,WH,w=260);d.rounded_rectangle([340,1200,900,1230],15,fill=(30,42,70))
    if s['bar']>.005:d.rounded_rectangle([340,1200,340+max(30,560*s['bar']),1230],15,fill=Y)
    d.text((920,1215),f"%{100*s['bar']:.0f}",font=F(32),fill=Y,anchor='lm')
    _,h,he,lines=[x for x in les['slides'] if x[0]<=t][-1]
    d.rounded_rectangle([40,1260,1040,1700],30,fill=(20,31,58),outline=Y,width=3)
    fit(d,540,1308,h,44,Y);fit(d,540,1352,he,28,EN,False)
    y=1415
    for tr_,en in lines:
        fit(d,540,y,tr_,36,WH,w=960);fit(d,540,y+40,en,28,EN,False,960);y+=98
    d.rectangle([0,0,int(1080*t/les['dur']),10],fill=Y)
    return im

def sound(les,path):
    sr=44100;a=np.zeros(sr*les['dur']);rng=np.random.default_rng(1)
    def add(at,s):
        i=int(at*sr);s=s[:len(a)-i];a[i:i+len(s)]+=s
    def click(at,vol):
        t=np.arange(int(sr*.02))/sr;no=np.diff(rng.uniform(-1,1,len(t)+1))/2
        add(at,vol*(no*np.exp(-500*t)+.6*np.sin(2*np.pi*2100*t)*np.exp(-350*t)+.5*np.sin(2*np.pi*240*t)*np.exp(-160*t)))
    for at in [T_ON]+les['events']:click(at,.95);click(at+.055,.45)
    for x in les['slides'][1:]:
        for dt,f in ((0,880),(.09,1320)):
            t=np.arange(int(sr*.35))/sr;add(x[0]+dt,.13*np.sin(2*np.pi*f*t)*np.exp(-9*t))
    with wave.open(path,'wb') as o:
        o.setnchannels(1);o.setsampwidth(2);o.setframerate(sr);o.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())

def caption(k):
    l=LESSONS[k]
    return (f"💡 {l['tr']}\n\nDevre elemanları:\n"+'\n'.join(f'• {a}: {b}' for a,b,_,_ in l['cap'])+
            f"\n\n💡 {l['en']}\n\nComponents:\n"+'\n'.join(f'• {c}: {e}' for _,_,c,e in l['cap'])+'\n\n#elektrik #elektronik #devre #fizik #electronics')


_CAP4=[('Güç kaynağı','Devreye doğru gerilim sağlar.','Power supply','Provides DC voltage.'),('Anahtar','Devreyi açıp kapatır.','Switch','Opens and closes the circuit.'),
 ('Reosta','Direnci değiştirilerek akımı ayarlar.','Rheostat','Adjusts the current by changing resistance.'),('Lamba','Elektrik enerjisini ışık ve ısıya çevirir.','Lamp','Turns electrical energy into light and heat.'),
 ('Ampermetre','Akımı ölçer, seri bağlanır.','Ammeter','Measures current, connected in series.'),('Voltmetre','Gerilimi ölçer, paralel bağlanır.','Voltmeter','Measures voltage, connected in parallel.'),
 ('İletken tel','Akıma yol oluşturur.','Wire','Provides the current path.')]
LESSONS[4]=dict(tr='Reosta ile lamba parlaklığı',en='Dimming a lamp with a rheostat',dur=40,cap=_CAP4)

def render(k,out):
    import tempfile,os
    wav=os.path.join(tempfile.mkdtemp(),'s.wav');les=LESSONS[k];state=[0.0] if k==4 else {}
    r_sound(wav) if k==4 else sound(les,wav)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',wav,
        '-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for j in range(les['dur']*FPS):
        im=r_frame(j/FPS,state) if k==4 else frame(k,j/FPS,state);p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait():raise SystemExit('ffmpeg hatası')
