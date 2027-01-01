"""OpenFootball public-domain fixtures/results only; date-safe model training."""
from pathlib import Path
import json,re,hashlib
from collections import defaultdict,deque,Counter
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import requests
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score,log_loss
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
YEARS=['2024-25','2025-26','2026-27']
CURRENT=YEARS[-1]
BASE='https://raw.githubusercontent.com/openfootball/football.json/master/'
ENG='https://raw.githubusercontent.com/openfootball/england/master/'
URLS={y+'.json':BASE+y+'/en.1.json' for y in YEARS}
URLS.update({y+'.txt':ENG+y+'/1-premierleague.txt' for y in YEARS[1:]})
UK=ZoneInfo('Europe/London')
LABELS=['Home win','Draw','Away win']
def canon(name):
    s=re.sub(r'\b(?:FC|AFC)\b','',name,flags=re.I)
    return ' '.join(s.split())
def scores_text(year,text):
    out={}
    if year=='2025-26':
        pattern=r'^\s*(?:\d\d:\d\d\s+)?(.+?)\s+(\d+)-(\d+)\s*\(\d+-\d+\)\s+(.+?)\s*$'
        parsed=[(h,a,int(hg),int(ag)) for h,hg,ag,a in re.findall(pattern,text,re.M)]
    else:
        pattern=r'^\s*(?:\d\d:\d\d\s+)?(.+?)\s+v\s+(.+?)\s+(\d+)-(\d+)\s*\(\d+-\d+\)\s*$'
        parsed=[(h,a,int(hg),int(ag)) for h,a,hg,ag in re.findall(pattern,text,re.M)]
    for h,a,hg,ag in parsed:
        k=(canon(h),canon(a))
        if k in out and out[k]!=(hg,ag):raise ValueError('Conflicting public-domain text scores')
        out[k]=(hg,ag)
    return out
def scheduled(row):
    # Source supplies local fixture date/time; no minute-by-minute clock.
    date=row.get('date');time=row.get('time')
    if not date:return None
    try:return datetime.fromisoformat(date+'T'+(time or '00:00')).replace(tzinfo=UK)
    except ValueError:return None
def parse(payload,now=None):
    now=now or datetime.now(timezone.utc)
    rows=[]
    for y in YEARS:
        j=json.loads(payload[y+'.json']);matches=j['matches']
        if len(matches)!=380 or len({m[k] for m in matches for k in ('team1','team2')})!=20:raise ValueError('Incomplete fixture schedule')
        text=scores_text(y,payload.get(y+'.txt','')) if y!='2024-25' else {}
        known_pairs={(canon(m['team1']),canon(m['team2'])) for m in matches}
        if not set(text)<=known_pairs:raise ValueError('Text score did not match JSON fixture clubs')
        if len(known_pairs)!=380:raise ValueError('Duplicate fixture clubs in season')
        for m in matches:
            h,a=canon(m['team1']),canon(m['team2']);k=(h,a);kick=scheduled(m)
            sr=m.get('score');ft=sr.get('ft') if isinstance(sr,dict) else None
            ht=sr.get('ht') if isinstance(sr,dict) else None
            ft=tuple(ft) if isinstance(ft,list) and len(ft)==2 and all(isinstance(v,int) and v>=0 for v in ft) else None
            if ft is not None and k in text and ft!=text[k]:raise ValueError('OpenFootball sources disagree on a final score')
            origin='JSON' if ft else None
            if ft is None and k in text:ft=text[k];origin='CC0 text archive'
            if ft is not None and kick and kick>now:raise ValueError('Source reports a future result')
            status='Completed' if ft is not None else 'Upcoming' if kick and kick>now and (m.get('time') or kick.date()>now.astimezone(UK).date()) else 'Score not yet reported'
            rows.append({'id':y+'|'+h+'|'+a,'season':y,'round':m['round'],'date':m.get('date'),'time':m.get('time'),'home':h,'away':a,'hg':ft[0] if ft else None,'ag':ft[1] if ft else None,'ht_home':ht[0] if isinstance(ht,list) and len(ht)==2 else None,'ht_away':ht[1] if isinstance(ht,list) and len(ht)==2 else None,'status':status,'source':origin or 'OpenFootball schedule'})
    return rows
def fetch_open():
    """Fetch independently licensed sources; use all-or-nothing validated seed on failure."""
    try:
        payload={}
        for name,url in URLS.items():
            r=requests.get(url,timeout=15,headers={'User-Agent':'EPL MatchLab open-data educational app'});r.raise_for_status();payload[name]=r.text
        rows=parse(payload)
        stamp=datetime.now(timezone.utc).isoformat()
        return {'rows':rows,'stamp':stamp,'mode':'OpenFootball fetched','revision':hashlib.sha256((''.join(payload.values())+'|'+''.join(r['status'] for r in rows)).encode()).hexdigest()[:12]}
    except Exception:
        manifest=json.loads((DATA/'seed_manifest.json').read_text(encoding='utf-8'))
        payload={name:(DATA/name).read_text(encoding='utf-8') for name in URLS}
        rows=parse(payload)
        return {'rows':rows,'stamp':manifest['fetched_utc'],'mode':'Bundled open-data snapshot; refresh unavailable','revision':hashlib.sha256((''.join(payload.values())+'|'+''.join(r['status'] for r in rows)).encode()).hexdigest()[:12]}
def fetch(api_key=None):
    base=fetch_open()
    if not api_key:return base
    from football_data_adapter import authorized
    return authorized(base,api_key)
def outcome(hg,ag):return 0 if hg>ag else 1 if hg==ag else 2
class TeamState:
    def __init__(self):self.elo=defaultdict(lambda:1500.0);self.games=defaultdict(lambda:deque(maxlen=10));self.home=defaultdict(lambda:deque(maxlen=5));self.away=defaultdict(lambda:deque(maxlen=5))
    @staticmethod
    def summaries(g):
        if not g:return (1.35,1.35,1.35,0.4)
        return tuple(float(sum(row[i] for row in g))/len(g) for i in range(4))
    def features(self,h,a):
        return [(self.elo[h]-self.elo[a])/400,*self.summaries(list(self.games[h])[-5:]),*self.summaries(list(self.games[a])[-5:]),*self.summaries(list(self.home[h])),*self.summaries(list(self.away[a]))]
    def update(self,h,a,hg,ag):
        y=1 if hg>ag else .5 if hg==ag else 0
        exp=1/(1+10**((self.elo[a]-self.elo[h]-65)/400))
        self.elo[h]+=22*(y-exp);self.elo[a]-=22*(y-exp)
        hp=3 if y==1 else 1 if y==.5 else 0;ap=3 if y==0 else 1 if y==.5 else 0
        rh=(hg,ag,hp,int(y==1));ra=(ag,hg,ap,int(y==0))
        self.games[h].append(rh);self.games[a].append(ra);self.home[h].append(rh);self.away[a].append(ra)
def design(rows):
    completed=sorted([r for r in rows if r['status']=='Completed'],key=lambda r:(r['date'] or '',r['id']))
    state=TeamState();X=[];y=[];dates=[]
    from itertools import groupby
    # Whole date group is scored before any results from that date update team state.
    for date,group in groupby(completed,key=lambda r:r['date']):
        match=list(group)
        for r in match:
            X.append(state.features(r['home'],r['away']));y.append(outcome(r['hg'],r['ag']));dates.append(date)
        for r in match:state.update(r['home'],r['away'],r['hg'],r['ag'])
    return np.array(X),np.array(y),np.array(dates),state
def new_model(name):
    if name=='Logistic regression':return make_pipeline(StandardScaler(),LogisticRegression(max_iter=700,C=.55,random_state=17))
    return make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(24,12),alpha=.04,max_iter=600,random_state=17,solver='lbfgs',tol=.001))
def train(data):
    X,y,dates,state=design(data['rows'])
    unique=sorted(set(dates));a=unique[int(len(unique)*.70)];b=unique[int(len(unique)*.85)]
    tr=dates<a;va=(dates>=a)&(dates<b);te=dates>=b
    if min(tr.sum(),va.sum(),te.sum())<10:raise ValueError('Insufficient dated completed matches')
    scores=[]
    for name in ['Logistic regression','ANN MLP (24/12)']:
        m=new_model(name);m.fit(X[tr],y[tr])
        vp=m.predict_proba(X[va]);tp=m.predict_proba(X[te])
        scores.append({'Model':name,'Validation accuracy':float(accuracy_score(y[va],vp.argmax(axis=1))),'Validation log loss':float(log_loss(y[va],vp,labels=[0,1,2])),'Test accuracy':float(accuracy_score(y[te],tp.argmax(axis=1))),'Test log loss':float(log_loss(y[te],tp,labels=[0,1,2]))})
    selected=min(scores,key=lambda x:x['Validation log loss'])['Model']
    model=new_model(selected);model.fit(X,y)
    forecasts={}
    for r in data['rows']:
        if r['season']==CURRENT and r['status']!='Completed':
            p=model.predict_proba([state.features(r['home'],r['away'])])[0]
            forecasts[r['id']]=p.tolist()
    return {'forecasts':forecasts,'scores':scores,'selected':selected,'train':int(tr.sum()),'validation':int(va.sum()),'test':int(te.sum()),'fit':len(y),'cutoff':max(dates)}
def table(rows):
    clubs=sorted({x[k] for x in rows for k in ['home','away']})
    t={c:{'Club':c,'P':0,'W':0,'D':0,'L':0,'GF':0,'GA':0,'GD':0,'Pts':0} for c in clubs}
    for r in rows:
        if r['status']!='Completed':continue
        h,a=r['home'],r['away'];hg,ag=r['hg'],r['ag']
        for c,g,ga in [(h,hg,ag),(a,ag,hg)]:
            v=t[c];v['P']+=1;v['GF']+=g;v['GA']+=ga;v['GD']=v['GF']-v['GA']
            v['W']+=int(g>ga);v['D']+=int(g==ga);v['L']+=int(g<ga);v['Pts']+=3*int(g>ga)+int(g==ga)
    return sorted(t.values(),key=lambda v:(-v['Pts'],-v['GD'],-v['GF'],v['Club']))
def result_text(r):
    return f"{r['hg']} - {r['ag']}" if r['status']=='Completed' else r['status']
def form(rows,club,n=5):
    rec=sorted([r for r in rows if r['status']=='Completed' and club in (r['home'],r['away'])],key=lambda r:r['date'] or '',reverse=True)[:n]
    return ['D' if r['hg']==r['ag'] else 'W' if (r['hg']>r['ag'])==(r['home']==club) else 'L' for r in rec]
def simulate(rows,forecast,trials=5000,seed=17):
    """Conditional points-only outcomes, including unreported past games only by explicit user request."""
    ranking=table(rows);clubs=[r['Club'] for r in ranking];ix={c:i for i,c in enumerate(clubs)}
    rng=np.random.default_rng(seed);points=np.tile([r['Pts'] for r in ranking],(trials,1))
    for r in rows:
        if r['status']=='Completed':continue
        p=forecast[r['id']];out=rng.choice(3,trials,p=p)
        points[:,ix[r['home']]]+=np.where(out==0,3,np.where(out==1,1,0))
        points[:,ix[r['away']]]+=np.where(out==2,3,np.where(out==1,1,0))
    # Independent random tie-break when equal on points, not the official GD algorithm.
    order=np.argsort(-(points+rng.random(points.shape)*.1),axis=1);rank=np.empty_like(order)
    rank[np.arange(trials)[:,None],order]=np.arange(1,len(clubs)+1)
    out=[{'Club':c,'Expected points':float(points[:,i].mean()),'Title %':float((rank[:,i]==1).mean()*100),'Top four %':float((rank[:,i]<=4).mean()*100),'Bottom three %':float((rank[:,i]>=18).mean()*100)} for i,c in enumerate(clubs)]
    return sorted(out,key=lambda d:-d['Expected points'])
