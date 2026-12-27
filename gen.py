"""Kullanım: python gen.py [adet]  -> sıradaki videoları üretir, paneli günceller."""
import os, sys, json, math, random, wave, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
F=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
BG,WIRE,Y,C,RED,WH=(10,16,30),(150,170,200),(255,205,60),(70,210,255),(255,75,75),(240,245,255)
FPS,DUR=30,16
R=[100,120,150,180,220,270,330,390,470,560,680,820,1000,1200,1500,1800,2200]
tr=lambda x:f'{x:.3g}'.replace('.',',')

def make(n,used):
    lv=min((n+1)//2,6) if n<=12 else 3+(n%4)
    g=random.Random(n)
    for _ in range(500):
        V=g.choice([5,6,9,12,15,18,24]);a,b,c=g.sample(R,3)
        if lv==1:
            bl=[[('R',a)],[('L',2)]];i=(V-2)/a*1000
            q=('LED’den kaç mA geçer?',f'I = ({V} − 2) / {a}',f'{tr(i)} mA','Tek LED')
        elif lv==2:
            V=max(V,9);bl=[[('R',a)],[('L',2)],[('L',2)]];i=(V-4)/a*1000
            q=('Devre akımı kaç mA?',f'I = ({V} − 2 − 2) / {a}',f'{tr(i)} mA','Seri LED’ler')
        elif lv==3:
            bl=[[('R',a)],[('R',b)]];i=V/(a+b)*1000
            q=('Devre akımı kaç mA?',f'I = {V} / ({a} + {b})',f'{tr(i)} mA','Seri direnç')
        elif lv==4:
            bl=[[('R',a)],[('R',b)]]
            q=('Alttaki dirençte kaç volt?',f'V = {V} × {b} / ({a} + {b})',f'{tr(V*b/(a+b))} V','Gerilim bölücü')
        elif lv==5:
            bl=[[('R',a),('R',b)]];i=(V/a+V/b)*1000
            q=('Toplam akım kaç mA?',f'I = {V}/{a} + {V}/{b}',f'{tr(i)} mA','Paralel direnç')
        else:
            bl=[[('R',a)],[('R',b),('R',c)]];i=V/(a+b*c/(b+c))*1000
            q=('Toplam akım kaç mA?',f'I = {V} / ({a} + {b}∥{c})',f'{tr(i)} mA','Karışık devre')
        key=f'{lv}-{V}-{bl}'
        if key not in used and (lv>2 or 5<=i<=25): return dict(n=n,lv=lv,V=V,bl=bl,q=q,key=key)
    raise SystemExit('Yeni kombinasyon kalmadı')

def part(d,x,y,k,v,on):
    col=Y if on else WIRE
    if k=='R':
        d.line([(x,y-80)]+[(x+(34 if j%2 else -34),y-65+j*26) for j in range(6)]+[(x,y+80)],fill=col,width=9)
        d.text((x-48,y),f'{v} Ω',font=F(40),fill=WH,anchor='rm')
    else:
        col=RED if on else (90,45,55)
        d.line([x,y-80,x,y+80],fill=Y if on else WIRE,width=9)
        if on: d.ellipse([x-80,y-80,x+80,y+80],fill=(120,25,35))
        d.polygon([(x-50,y-40),(x+50,y-40),(x,y+40)],fill=col);d.line([x-52,y+44,x+52,y+44],fill=col,width=12)
        d.text((x-70,y),'LED',font=F(40),fill=WH,anchor='rm')

def frame(e,t):
    on=t>=5
    im=Image.new('RGB',(1080,1920),BG);d=ImageDraw.Draw(im)
    wc=Y if on else WIRE
    def w(*p):d.line(p,fill=wc,width=9)
    T,B,X,L=600,1200,800,150
    w((L,860),(L,T),(340,T));w((480,T),(X,T));w((X,B),(L,B),(L,940))
    d.line([L-65,860,L+65,860],fill=RED,width=14);d.line([L-35,940,L+35,940],fill=C,width=26)
    d.text((L+85,900),f"{e['V']} V",font=F(48),fill=WH,anchor='lm')
    a=0 if on else math.radians(35)
    d.line([340,T,340+140*math.cos(a),T-140*math.sin(a)],fill=WH,width=12)
    n=len(e['bl']);h=(B-T)/n;paths=[[(L,900),(L,T),(X,T)]]
    for j,bl in enumerate(e['bl']):
        y0=T+j*h;mid=y0+h/2
        if len(bl)==1:
            w((X,y0),(X,mid-80));w((X,mid+80),(X,y0+h));part(d,X,mid,*bl[0],on);paths.append([(X,y0),(X,y0+h)])
        else:
            for x,p in zip((X-200,X+170),bl):
                w((X,y0),(x,y0),(x,mid-80));w((x,mid+80),(x,y0+h),(X,y0+h))
                part(d,x,mid,*p,on);paths.append([(X,y0),(x,y0),(x,y0+h),(X,y0+h)])
    paths.append([(X,B),(L,B),(L,900)])
    if on:
        for p in paths:
            seg=[(p[k],p[k+1],math.dist(p[k],p[k+1])) for k in range(len(p)-1)]
            total=sum(s[2] for s in seg);s=((t-5)*220)%90
            while s<total:
                r=s
                for u,v,l in seg:
                    if r<=l:
                        x=u[0]+(v[0]-u[0])*r/l;yy=u[1]+(v[1]-u[1])*r/l
                        d.ellipse([x-10,yy-10,x+10,yy+10],fill=C);break
                    r-=l
                s+=90
    def T_(y,s,z,c=WH):d.text((540,y),s,font=F(z),fill=c,anchor='mm')
    d.rounded_rectangle([250,210,830,290],40,fill=Y);T_(250,f"DEVRE #{e['n']} • SEVİYE {e['lv']}",34,BG)
    q,formula,ans,name=e['q'];T_(370,name,66,Y);T_(450,q,48)
    if 1.5<=t<4.5:T_(1340,str(3-int(t-1.5)),130,C)
    if t>=8:T_(1310,formula,52)
    if t>=9.5:T_(1415,ans,96,Y)
    if t>=12:T_(1530,'Sen bildin mi? Takip et!',44,C)
    d.rectangle([0,0,int(1080*t/DUR),10],fill=Y)
    return im

def sound(path):
    sr=44100;a=np.zeros(sr*DUR)
    def tone(at,f,dur,vol,decay):
        t=np.arange(int(sr*dur))/sr;i=int(at*sr)
        a[i:i+len(t)]+=vol*np.sin(2*np.pi*f*t)*np.exp(-decay*t)
    for k in (1.5,2.5,3.5):tone(k,880,.18,.4,18)        # geri sayım
    tone(4.95,180,.08,.9,60);tone(4.95,2400,.03,.5,120) # anahtar
    for j,f in enumerate((220,330,440,660)):tone(5.05+j*.09,f,.35,.25,8)  # enerji
    tone(5.3,110,2.6,.08,.6)                            # uğultu
    for f in (1046,1318,1568):tone(9.5,f,1.4,.22,3)     # cevap
    with wave.open(path,'wb') as o:
        o.setnchannels(1);o.setsampwidth(2);o.setframerate(sr)
        o.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())

def render(e):
    out=f"docs/videos/devre_{e['n']:03}.mp4";wav=f"/tmp/s{e['n']}.wav";sound(wav)
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r',str(FPS),'-i','-','-i',wav,
      '-c:v','libx264','-pix_fmt','yuv420p','-crf','23','-c:a','aac','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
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
    L=json.load(open('docs/videos.json')) if os.path.exists('docs/videos.json') else []
    for _ in range(int(sys.argv[1]) if len(sys.argv)>1 else 1):
        e=make(len(L)+1,{v['key'] for v in L});render(e)
        L.append(dict(n=e['n'],lv=e['lv'],name=e['q'][3],key=e['key'],f=f"videos/devre_{e['n']:03}.mp4"))
        json.dump(L,open('docs/videos.json','w'),ensure_ascii=False)
        open('docs/index.html','w').write(PAGE.replace('__DATA__',json.dumps([v for v in L if os.path.exists('docs/'+v['f'])],ensure_ascii=False).replace('<','\\u003c')))
