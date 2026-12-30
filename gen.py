"""Kullanım: python gen.py [adet]  -> sıradaki videoları üretir, paneli günceller."""
import os, sys, json, math, random, wave, subprocess, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
_fc={}
def F(s,b=True):
    if (s,b) not in _fc:_fc[s,b]=ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf",s)
    return _fc[s,b]
BG,WIRE,Y,C,RED,BLUE,WH,EN=(10,16,30),(130,150,180),(255,205,60),(90,220,255),(255,85,85),(80,160,255),(240,245,255),(150,175,215)
FPS,DUR=30,13
T_ON,T_END=4.0,10.0                               # anahtar, kapanış (cevaplar videoda gösterilmez)
VF=2                                              # LED üzerindeki gerilim (kabul)
R=[100,120,150,180,220,270,330,390,470,560,680,820,1000,1200,1500,1800,2200]
def num(x):
    s=f'{x:.2f}'.rstrip('0').rstrip('.');return s.replace('.',',')
def val(x,unit):
    return ('≈ ' if abs(round(x,2)-x)>1e-9 else '')+f'{num(x)} {unit}'
def both(s):return s.replace(',','.')            # İngilizce satırda ondalık nokta

def make(n,used):
    first=(n+1)//2 if n<=12 else (2,3,4,5,6)[n%5]
    for lv in (first,6,4,3):                      # bir seviyede kombinasyon biterse diğerine geç
        e=_make(n,lv,used)
        if e:return e
    raise SystemExit('Yeni kombinasyon kalmadı')

def _make(n,lv,used):
    g=random.Random(n*7919+lv)
    for _ in range(2000):
        V=g.choice([5,6,9,12,15,18,24]);a,b,c=g.sample(R,3);leds=[]
        if lv==1:
            i=(V-VF)/a*1000;leds=[i];top=[('R',a),('L',i)];par=[]
            name=('Tek LED’li devre','Single LED circuit')
            q=[('Dirençte kaç volt düşer?','How many volts drop across the resistor?',f'{V} − 2',val(V-VF,'V')),
               ('LED’den kaç mA akım geçer?','How many mA flow through the LED?',f'I = {V-VF} / {a}',val(i,'mA'))]
        elif lv==2:
            V=max(V,9);i=(V-2*VF)/a*1000;leds=[i];top=[('R',a),('L',i),('L',i)];par=[]
            name=('Seri bağlı LED’ler','LEDs in series')
            q=[('Dirençte kaç volt düşer?','How many volts drop across the resistor?',f'{V} − 2 − 2',val(V-2*VF,'V')),
               ('Devreden kaç mA akım geçer?','How many mA flow through the circuit?',f'I = {V-2*VF} / {a}',val(i,'mA'))]
        elif lv==3:
            i=V/(a+b)*1000;top=[('R',a),('R',b)];par=[]
            name=('Seri dirençler','Resistors in series')
            q=[('Toplam direnç kaç ohm?','What is the total resistance in ohms?',f'{a} + {b}',val(a+b,'Ω')),
               ('Devreden kaç mA akım geçer?','How many mA flow through the circuit?',f'I = {V} / {a+b}',val(i,'mA'))]
        elif lv==4:
            i=V/(a+b)*1000;top=[('R',a),('R',b)];par=[]
            name=('Gerilim bölücü','Voltage divider')
            q=[('Devreden kaç mA akım geçer?','How many mA flow through the circuit?',f'I = {V} / ({a} + {b})',val(i,'mA')),
               ('Alttaki dirençte kaç volt var?','What is the voltage across the bottom resistor?',f'V = {V} × {b} / ({a} + {b})',val(V*b/(a+b),'V'))]
        elif lv==5:
            i1=(V-VF)/a*1000;i2=(V-VF)/b*1000;i=i1+i2;leds=[i1,i2];top=[];par=[[('R',a),('L',i1)],[('R',b),('L',i2)]]
            name=('Paralel bağlı LED’ler','LEDs in parallel')
            q=[('Soldaki LED’den kaç mA geçer?','How many mA flow through the left LED?',f'I₁ = ({V} − 2) / {a}',val(i1,'mA')),
               ('Güç kaynağından kaç mA çekilir?','What total current is drawn from the power supply?',f'I = ({V} − 2)/{a} + ({V} − 2)/{b}',val(i,'mA'))]
        else:
            re=a+b*c/(b+c);i=V/re*1000;top=[('R',a)];par=[[('R',b)],[('R',c)]]
            name=('Karışık (seri-paralel) devre','Series-parallel circuit')
            q=[('Eşdeğer direnç kaç ohm?','What is the equivalent resistance in ohms?',f'{a} + ({b} ∥ {c})',val(re,'Ω')),
               ('Güç kaynağından kaç mA çekilir?','What total current is drawn from the power supply?',f'I = {V} / {num(re)}',val(i,'mA'))]
        key=f'{lv}-{V}-{top}-{par}' if not leds else f'{lv}-{V}-{a}-{b if lv==5 else 0}'
        ok=all(4<=x<=25 for x in leds)
        if lv==5:ok=ok and max(leds)/min(leds)>=2       # parlaklık farkı görülsün
        if not leds:ok=V*V/min(a,b,c)<=2 and i>=2
        if key not in used and ok:
            return dict(n=n,lv=lv,V=V,top=top,par=par,q=q,name=name,key=key,I=i)
    return None

def caption(e):
    """Yalnızca o devrede bulunan elemanlar anlatılır."""
    k={x for x,_ in e['top']}|{x for br in e['par'] for x,_ in br}
    tr_=["• Güç kaynağı: Uçları arasında potansiyel farkı oluşturarak kapalı devrede doğru akım (DC) geçmesini sağlar.",
         '• Anahtar: Devreyi açıp kapatan elemandır. Açıkken akım geçmez, kapalıyken devre tamamlanır.']
    en=["• Power supply: Creates a potential difference that drives direct current (DC) through a closed circuit.",
        '• Switch: Opens or closes the circuit. No current flows when it is open; closing it completes the circuit.']
    if 'R' in k:
        tr_.append('• Direnç: Elektrik akımına karşı zorluk gösteren pasif devre elemanıdır. Birimi ohm (Ω) olup Ohm yasasına uyar: V = I × R.')
        en.append("• Resistor: A passive component that opposes electric current. It is measured in ohms (Ω) and obeys Ohm's law: V = I × R.")
    if 'L' in k:
        tr_.append('• LED (ışık yayan diyot): Akımı yalnızca anottan (+) katoda (−) doğru ileten ve iletimdeyken ışık yayan yarı iletken elemandır.')
        en.append('• LED (light-emitting diode): A semiconductor device that conducts from anode (+) to cathode (−) and emits light while conducting.')
    tr_.append('• İletken tel: Direnci çok küçük olan ve elemanlar arasında akım yolunu oluşturan bağlantıdır.')
    en.append('• Conducting wire: A very low-resistance link that provides the current path between components.')
    return (f"⚡ {e['name'][0]}\n\nDevre elemanları:\n"+'\n'.join(tr_)+
            f"\n\n⚡ {e['name'][1]}\n\nComponents:\n"+'\n'.join(en)+
            '\n\n#elektrik #elektronik #devre #fizik #electronics')     # Instagram en çok 5 etikete izin veriyor

# ---------- çizim ----------
T,B,L=690,1190,170
def zig(x,m,h):
    return [(x,m-h),(x,m-h*.7)]+[(x+(30 if j%2 else -30),m-h*.55+j*h*.22) for j in range(6)]+[(x,m+h*.7),(x,m+h)]

def layout(e):
    """Tel parçaları (noktalar, akım mA) ve elemanlar. Akım yönü: + ucundan − ucuna."""
    I=e['I'];X=780 if not e['par'] else 690
    paths=[];parts=[];nodes=[]
    paths.append(([(L,925),(L,T),(250,T)],I));paths.append(([(250,T),(390,T)],I))   # ikinci parça: anahtar
    paths.append(([(390,T),(X,T)],I))
    def chain(x,y0,y1,items,cur):
        h=(y1-y0)/len(items);half=min(75,h/2-9);p=[(x,y0)]
        for j,(k,v) in enumerate(items):
            m=y0+h*(j+.5);parts.append((k,x,m,half,v))
            p+=zig(x,m,half) if k=='R' else [(x,m-half),(x,m+half)]
        p.append((x,y1));return p
    if not e['par']:
        paths.append((chain(X,T,B,e['top'],I),I))
    elif not e['top']:                        # iki kol: düğüm soldaki kolun üstünde
        x1,x2=500,920;X=x1;i1,i2=(br[1][1] for br in e['par'])
        paths.pop();paths.append(([(390,T),(x1,T)],I))
        paths.append((chain(x1,T,B,e['par'][0],i1),i1))
        paths.append(([(x1,T),(x2,T)]+chain(x2,T,B,e['par'][1],i2)[1:]+[(x1,B)],i2))
        nodes+=[(x1,T),(x1,B)]
    else:                                     # seri direnç + iki paralel kol
        y=T+200;z=B-55;paths.append((chain(X,T,y,e['top'],I),I))
        r=[br[0][1] for br in e['par']]
        for j,(x,br) in enumerate(zip((X-190,X+230),e['par'])):
            cur=I*r[1-j]/(r[0]+r[1])
            paths.append(([(X,y)]+chain(x,y,z,br,cur)+[(X,z)],cur))
        paths.append(([(X,z),(X,B)],I));nodes+=[(X,y),(X,z)]
    paths.append(([(X,B),(L,B),(L,975)],I));paths.append(([(L,975),(L,925)],I))
    return paths,parts,nodes

_gl={}
def glow(r,col,alpha):
    k=(r,col,alpha)
    if k not in _gl:
        yy,xx=np.mgrid[-r:r+1,-r:r+1];a=np.clip(1-np.hypot(xx,yy)/r,0,1)**1.6*alpha
        _gl[k]=(Image.new('RGB',(2*r+1,2*r+1),col),Image.fromarray(a.astype('uint8'),'L'))
    return _gl[k]
def halo(im,x,y,r,col,alpha):
    s,m=glow(r,col,alpha);im.paste(s,(int(x)-r,int(y)-r),m)
def mix(a,b,t):return tuple(int(p+(q-p)*t) for p,q in zip(a,b))
def bright(i):return max(.12,min(1,(i/22)**1.5))

def sign(d,x,y,plus):
    col=RED if plus else BLUE;d.ellipse([x-15,y-15,x+15,y+15],fill=BG,outline=col,width=4)
    d.line([x-8,y,x+8,y],fill=col,width=4)
    if plus:d.line([x,y-8,x,y+8],fill=col,width=4)

def arrow(d,x,y,dx,dy):
    d.polygon([(x+dx*18,y+dy*18),(x-dx*12-dy*15,y-dy*12+dx*15),(x-dx*12+dy*15,y-dy*12-dx*15)],fill=Y)

def fit(d,x,y,s,size,col,b=True,w=1000):
    while d.textlength(s,font=F(size,b))>w and size>20:size-=2
    d.text((x,y),s,font=F(size,b),fill=col,anchor='mm')

def frame(e,t):
    on=t>=T_ON
    im=Image.new('RGB',(1080,1920),BG);d=ImageDraw.Draw(im)
    for gx in range(30,1080,60):
        for gy in range(630,1250,60):d.point((gx,gy),fill=(45,60,90))
    paths,parts,nodes=layout(e)
    leds=[p for p in parts if p[0]=='L']
    if on:
        ramp=min(1,(t-T_ON)/.35)
        for _,x,m,h,i in leds:
            b=bright(i)*ramp;halo(im,x,m,int(50+130*b),(255,60,60),int(70+180*b))
        d=ImageDraw.Draw(im)
    wc=(215,170,70) if on else WIRE
    for k,(p,_) in enumerate(paths):
        if k==1 or (p[0]==(L,975) and p[-1]==(L,925)):continue
        d.line(p,fill=wc,width=8,joint='curve')
    for x,y in nodes:d.ellipse([x-12,y-12,x+12,y+12],fill=wc)
    # pil
    d.line([L-70,925,L+70,925],fill=RED,width=12);d.line([L-38,975,L+38,975],fill=BLUE,width=26)
    sign(d,L-100,900,True);sign(d,L-100,1000,False)
    d.text((L+90,950),f"{e['V']} V DC",font=F(36),fill=WH,anchor='lm')
    # anahtar: T_ON anında kapanır
    k=min(1,max(0,(t-(T_ON-.15))/.15));a=math.radians(38*(1-k))
    d.line([250,T,250+140*math.cos(a),T-140*math.sin(a)],fill=WH,width=11)
    for x in (250,390):d.ellipse([x-11,T-11,x+11,T+11],fill=WH)
    if 0<=t-T_ON<.25:
        halo(im,390,T,70,(255,255,200),int(255*(1-(t-T_ON)/.25)));d=ImageDraw.Draw(im)
    # elemanlar
    for k_,x,m,h,v in parts:
        if k_=='R':
            d.line(zig(x,m,h),fill=(255,225,130) if on else WH,width=8,joint='curve')
            d.text((x-48,m),f'{v} Ω',font=F(36),fill=WH,anchor='rm')
        else:
            b=bright(v) if on else 0
            col=mix((95,45,55),(255,140,120),b);s=min(46,h*.62)
            d.line([x,m-h,x,m+h],fill=wc,width=8)
            d.polygon([(x-s,m-s*.75),(x+s,m-s*.75),(x,m+s*.65)],fill=col,outline=WH)
            d.line([x-s,m+s*.75,x+s,m+s*.75],fill=col,width=11)
            if on:
                for ang in (-35,0,35):
                    ca,sa=math.cos(math.radians(ang)),math.sin(math.radians(ang));ln=14+52*b
                    d.line([x+(s+12)*ca,m+(s+12)*sa,x+(s+12+ln)*ca,m+(s+12+ln)*sa],fill=mix(BG,(255,215,90),.35+.65*b),width=int(3+4*b))
            d.text((x-s-14,m-16),'LED',font=F(34),fill=WH,anchor='rm')
    # akım: nokta hızı akımla orantılı, yolu birebir izler
    if on:
        for n_,(p,cur) in enumerate(paths):
            seg=[(p[j],p[j+1],math.dist(p[j],p[j+1])) for j in range(len(p)-1) if p[j]!=p[j+1]]
            total=sum(s[2] for s in seg);sp=58;s=((t-T_ON)*230*cur/e['I'])%sp
            while s<total:
                r=s
                for u,v,ln in seg:
                    if r<=ln:
                        x=u[0]+(v[0]-u[0])*r/ln;y=u[1]+(v[1]-u[1])*r/ln
                        halo(im,x,y,19,(60,190,255),230);ImageDraw.Draw(im).ellipse([x-5,y-5,x+5,y+5],fill=(235,252,255))
                        break
                    r-=ln
                s+=sp
        d=ImageDraw.Draw(im)
    arrow(d,L,780,0,-1);arrow(d,455,T,1,0);arrow(d,400,B,-1,0)
    # metinler (Türkçe + altında İngilizce)
    d.rounded_rectangle([230,105,850,215],36,fill=Y)
    fit(d,540,142,f"DEVRE #{e['n']} • SEVİYE {e['lv']}",36,BG)
    fit(d,540,188,f"CIRCUIT #{e['n']} • LEVEL {e['lv']}",28,BG,False)
    fit(d,540,265,e['name'][0],58,Y);fit(d,540,318,e['name'][1],34,EN,False)
    for j,(qt,qe,_,_) in enumerate(e['q']):
        y=390+j*105;fit(d,540,y,f'{j+1}) {qt}',44,WH);fit(d,540,y+45,qe,32,EN,False)
    if leds:
        fit(d,540,587,'LED gerilimi 2 V kabul edilmiştir.',27,C);fit(d,540,619,'LED voltage is assumed to be 2 V.',23,EN,False)
    fit(d,540,1232,'Akım yönü: (+) → (−)',32,Y);fit(d,540,1270,'Current direction: (+) → (−)',26,EN,False)
    if t<T_ON:
        fit(d,540,1370,'Anahtar kapanıyor...',46,WH);fit(d,540,1420,'Closing the switch...',32,EN,False)
    elif T_ON+1<=t<T_END:
        left=int(T_END-t)+1
        fit(d,540,1350,'Düşünme süresi',40,WH);fit(d,540,1392,'Time to think',28,EN,False)
        fit(d,540,1480,str(left),120,C)
    elif t>=T_END:
        fit(d,540,1370,'Cevaplarını yorumlara yaz!',48,C);fit(d,540,1425,'Write your answers in the comments!',32,EN,False)
        fit(d,540,1520,'Takip et',40,Y);fit(d,540,1562,'Follow for more',28,EN,False)
    d.rectangle([0,0,int(1080*t/DUR),10],fill=Y)
    return im

# ---------- ses ----------
def sound(path):
    sr=44100;a=np.zeros(sr*DUR);rng=np.random.default_rng(1)
    def add(at,sig):
        i=int(at*sr);a[i:i+len(sig)]+=sig
    def tone(at,f,dur,vol,decay):
        t=np.arange(int(sr*dur))/sr;add(at,vol*np.sin(2*np.pi*f*t)*np.exp(-decay*t))
    def tick(at,vol):                              # mekanik "klik"
        t=np.arange(int(sr*.02))/sr
        n=np.diff(rng.uniform(-1,1,len(t)+1))/2
        add(at,vol*(n*np.exp(-500*t)+.6*np.sin(2*np.pi*2100*t)*np.exp(-350*t)+.5*np.sin(2*np.pi*240*t)*np.exp(-160*t)))
    tick(T_ON,.95);tick(T_ON+.055,.45)
    tone(T_ON+.1,110,4,.035,.5)                    # akım uğultusu
    for k in (3,2,1):tone(T_END-k,880,.16,.3,18)   # geri sayım
    for f in (1046,1318,1568):tone(T_END,f,1.1,.18,3.5)
    with wave.open(path,'wb') as o:
        o.setnchannels(1);o.setsampwidth(2);o.setframerate(sr)
        o.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())

def render(e):
    out=f"docs/videos/devre_{e['n']:03}.mp4";wav=os.path.join(tempfile.mkdtemp(),'s.wav');sound(wav)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',wav,
      '-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for i in range(DUR*FPS):p.stdin.write(frame(e,i/FPS).tobytes())
    p.stdin.close()
    if p.wait():raise SystemExit('ffmpeg hatası')

PAGE='''<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>Devre Reels Paneli</title>
<meta name="claude:search" content="Elektrik devresi Reels videolarını izleme ve indirme paneli.">
<style>:root{--b:#f4f6fb;--c:#fff;--t:#10182b;color-scheme:light}@media(prefers-color-scheme:dark){:root{--b:#0a101e;--c:#141d33;--t:#eef2ff;color-scheme:dark}}
body{margin:0;background:var(--b);color:var(--t);font-family:system-ui,sans-serif;padding:16px}main{display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(200px,1fr))}
article{background:var(--c);border-radius:14px;padding:10px}video{width:100%;aspect-ratio:9/16;border-radius:8px}button{width:100%;padding:12px;border:0;border-radius:8px;background:#ffcd3c;color:#10182b;font-weight:700}</style></head>
<body><h1>Devre Reels Paneli</h1><main id="m"></main><script>
const L=__DATA__;
for(const v of L){const a=document.createElement('article');a.innerHTML=`<video controls playsinline preload="metadata" src="${v.f}#t=10"></video><p>#${v.n} · ${v.name} · Seviye ${v.lv}</p><button>İndir</button>`;
a.querySelector('button').onclick=async()=>{const name=v.f.split('/').pop();try{const d=window.claude?.use?await window.claude.use('downloads'):null;
if(d){await d.save({filename:name,data:await(await fetch(v.f)).blob()})}else{const x=document.createElement('a');x.href=v.f;x.download=name;x.click()}}catch(e){a.querySelector('button').textContent='İndirilemedi, tekrar dene'}};
m.prepend(a)}</script></body></html>'''

if __name__=='__main__':
    os.makedirs('docs/videos',exist_ok=True)
    L_=json.load(open('docs/videos.json')) if os.path.exists('docs/videos.json') else []
    # paylaşılmamış eski tasarımlı videolar yeniden üretilir (paylaşılanlara dokunulmaz)
    posted=max(json.load(open('durum.json')).values()) if os.path.exists('durum.json') else 0
    keep=[v for v in L_ if v['n']<=posted or v.get('r')==4];old=len(L_)-len(keep);L_=keep
    def save():
        json.dump(L_,open('docs/videos.json','w'),ensure_ascii=False)
        items=[{k:v[k] for k in ('n','lv','name','f')} for v in L_ if os.path.exists('docs/'+v['f'])]
        open('docs/index.html','w').write(PAGE.replace('__DATA__',json.dumps(items,ensure_ascii=False).replace('<','\\u003c')))
    # yalnızca yenilenmesi gereken eski soru videoları üretilir; yeni soru videosu üretilmez
    for _ in range(old):
        e=make(len(L_)+1,{v['key'] for v in L_});render(e)
        L_.append(dict(n=e['n'],lv=e['lv'],name=e['name'][0],key=e['key'],f=f"videos/devre_{e['n']:03}.mp4",v=2,r=4,cap=caption(e)))
        save()
    # ardından dersler sıraya eklenir (her ders bir kez)
    import dersler
    for k in sorted(dersler.LESSONS):
        if any(v['key']==f'ders-{k}' for v in L_):continue
        f=f'videos/ders_{k}.mp4';dersler.render(k,'docs/'+f)
        L_.append(dict(n=len(L_)+1,lv=k,name=dersler.LESSONS[k]['tr'],key=f'ders-{k}',f=f,v=2,r=4,cap=dersler.caption(k)))
        save()
