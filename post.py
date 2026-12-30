"""Sıradaki videoyu YouTube Shorts ve Instagram Reels'e yükler. Her çalışmada en fazla 1'er video."""
import os, sys, json, time, subprocess, requests
E=os.environ.get
L=lambda:json.load(open('docs/videos.json')) if os.path.exists('docs/videos.json') else []
S=json.load(open('durum.json')) if os.path.exists('durum.json') else {'yt':0,'ig':0}
def save():json.dump(S,open('durum.json','w'))
def ok(r):
    if not r.ok:raise RuntimeError(f'{r.status_code} {r.text[:300]}')
    return r
def text(v):
    title=f"Devre #{v['n']}: {v['name']} ⚡ Cevabın kaç?"
    return title,v.get('cap') or title+' #elektronik #elektrik #devre #fizik'

def youtube(v):
    t=ok(requests.post('https://oauth2.googleapis.com/token',data=dict(client_id=E('YT_CLIENT_ID'),client_secret=E('YT_CLIENT_SECRET'),
        refresh_token=E('YT_REFRESH_TOKEN'),grant_type='refresh_token'),timeout=60)).json()['access_token']
    title,cap=text(v)
    meta={'snippet':{'title':title+' #Shorts','description':cap,'categoryId':'27','defaultLanguage':'tr'},
          'status':{'privacyStatus':E('YT_PRIVACY') or 'public','selfDeclaredMadeForKids':False}}
    u=ok(requests.post('https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',
        headers={'Authorization':'Bearer '+t,'X-Upload-Content-Type':'video/mp4'},json=meta,timeout=60)).headers['Location']
    ok(requests.put(u,headers={'Content-Type':'video/mp4'},data=open('docs/'+v['f'],'rb').read(),timeout=300))

def instagram(v):
    g='https://graph.facebook.com/v26.0';tok=E('IG_TOKEN');url=E('PAGE_URL').rstrip('/')+'/'+v['f']
    for _ in range(30):                       # Pages yayını hazır olana kadar bekle
        if requests.head(url,timeout=30).ok:break
        time.sleep(20)
    me='17841474967307852'
    c=ok(requests.post(f'{g}/{me}/media',data={'media_type':'REELS','video_url':url,'caption':text(v)[1],'access_token':tok},timeout=60)).json()['id']
    for _ in range(30):
        s=ok(requests.get(f'{g}/{c}',params={'fields':'status_code','access_token':tok},timeout=60)).json()['status_code']
        if s=='FINISHED':break
        if s=='ERROR':raise RuntimeError('Instagram videoyu işleyemedi')
        time.sleep(10)
    ok(requests.post(f'{g}/{me}/media_publish',data={'creation_id':c,'access_token':tok},timeout=60))

if sys.argv[1]=='hazirla':                    # sırada 4 video olsun; eski tasarımlı bekleyenler yenilenir
    keep=[v for v in L() if v['n']<=max(S.values()) or v.get('v')==2]
    if len(keep)!=len(L()):json.dump(keep,open('docs/videos.json','w'),ensure_ascii=False)
    need=4-(len(keep)-max(S.values()))
    if need>0:subprocess.run([sys.executable,'gen.py',str(need)],check=True)
    for v in L():
        if v['n']<=min(S.values())-240 and os.path.exists('docs/'+v['f']):os.remove('docs/'+v['f'])
else:
    failed=False
    for k,fn,need in (('yt',youtube,'YT_REFRESH_TOKEN'),('ig',instagram,'IG_TOKEN')):
        v=next((v for v in L() if v['n']>S[k]),None)
        if not E(need) or not v:continue
        try:fn(v);S[k]=v['n'];save();print(k,'paylaşıldı',v['n'])
        except Exception as e:failed=True;print(k,'HATA',str(e).replace(tok,'***') if (tok:=E('IG_TOKEN')) else e)
    sys.exit(failed)
