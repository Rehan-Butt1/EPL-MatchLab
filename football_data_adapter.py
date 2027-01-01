"""Optional authorized free delayed Football-Data.org feed. Server secret only."""
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import hashlib,json,re,requests
API='https://api.football-data.org/v4/competitions/PL'
UK=ZoneInfo('Europe/London')
def team_key(name):
    v=re.sub(r'\b(?:FC|AFC)\b','',str(name),flags=re.I)
    return re.sub(r'[^a-z0-9]','',v.lower())
def integer(v):
    return v if isinstance(v,int) and not isinstance(v,bool) and v>=0 else None
def merge(base,matches_payload,standings_payload,now=None):
    from open_data import CURRENT
    now=now or datetime.now(timezone.utc)
    current=[r for r in base['rows'] if r['season']==CURRENT]
    lookup={team_key(c):c for r in current for c in (r['home'],r['away'])}
    by_pair={(r['home'],r['away']):r for r in current}
    def club(team):
        key=team_key(team.get('name'))
        if key not in lookup:raise ValueError('Team identity not matched')
        return lookup[key]
    raw=matches_payload.get('matches')
    if not isinstance(raw,list) or len(raw)!=380 or len({r.get('id') for r in raw})!=380:raise ValueError('Expected 380 provider fixtures')
    updated=[]
    for m in raw:
        h,a=club(m['homeTeam']),club(m['awayTeam'])
        old=by_pair[(h,a)];dt=datetime.fromisoformat(m['utcDate'].replace('Z','+00:00'))
        if dt.tzinfo is None:raise ValueError('Missing timezone')
        local=dt.astimezone(UK)
        status=m.get('status');score=m.get('score') or {}
        ft=score.get('fullTime') or {};ht=score.get('halfTime') or {}
        hg,ag=integer(ft.get('home')),integer(ft.get('away'))
        if status=='FINISHED':
            if hg is None or ag is None or dt>now:raise ValueError('Invalid final score')
            state='Completed'
        elif dt>now and status in ('TIMED','SCHEDULED'):
            state='Upcoming';hg=ag=None
        else:
            state='Score not yet reported';hg=ag=None
        hh,ha=integer(ht.get('home')),integer(ht.get('away'))
        if state!='Completed' or hh is None or ha is None or hh>hg or ha>ag:hh=ha=None
        label=f"Matchday {m['matchday']}" if integer(m.get('matchday')) else old['round']
        updated.append({**old,'date':local.strftime('%Y-%m-%d'),'time':local.strftime('%H:%M'),'round':label,'hg':hg,'ag':ag,'ht_home':hh,'ht_away':ha,'status':state,'source':'Football-Data.org authorized API'})
    if len({r['id'] for r in updated})!=380:raise ValueError('Duplicate fixture identity')
    raw_table=next((s.get('table') for s in standings_payload.get('standings',[]) if s.get('type')=='TOTAL'),None)
    if not isinstance(raw_table,list) or len(raw_table)!=20:raise ValueError('Expected 20-team table')
    standings=[]
    for t in raw_table:
        c=club(t['team']);r={'Club':c,'Rank':integer(t.get('position')),'P':integer(t.get('playedGames')),'W':integer(t.get('won')),'D':integer(t.get('draw')),'L':integer(t.get('lost')),'GF':integer(t.get('goalsFor')),'GA':integer(t.get('goalsAgainst')),'Pts':t.get('points'),'GD':t.get('goalDifference')}
        if any(r[k] is None for k in ('Rank','P','W','D','L','GF','GA')) or not isinstance(r['Pts'],int) or not isinstance(r['GD'],int) or r['P']!=r['W']+r['D']+r['L'] or r['GD']!=r['GF']-r['GA']:raise ValueError('Invalid provider standings row')
        standings.append(r)
    if len({r['Club'] for r in standings})!=20 or set(r['Rank'] for r in standings)!=set(range(1,21)):raise ValueError('Standings identity mismatch')
    standings.sort(key=lambda x:x['Rank'])
    out={**base,'rows':[r for r in base['rows'] if r['season']!=CURRENT]+updated,'provider_table':standings,'provider':'football-data.org','provider_stamp':now.isoformat(),'mode':'Football-Data.org free delayed current-season feed + OpenFootball historical data','stamp':now.isoformat()}
    out['revision']=hashlib.sha256(json.dumps([out['rows'],standings],ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:12]
    return out
def authorized(base,token):
    if not token:return base
    try:
        from open_data import CURRENT
        headers={'X-Auth-Token':str(token),'User-Agent':'EPL MatchLab educational dashboard'}
        params={'season':CURRENT.split('-')[0]}
        r=requests.get(API+'/matches',headers=headers,params=params,timeout=15);r.raise_for_status()
        s=requests.get(API+'/standings',headers=headers,params=params,timeout=15);s.raise_for_status()
        return merge(base,r.json(),s.json())
    except Exception as e:
        # Safe classification only; never expose response, request or token.
        status=getattr(getattr(e,'response',None),'status_code',None)
        reason=('API rejected authorization' if status in (401,403) else 'API rate limit reached' if status==429 else 'API request unavailable' if isinstance(e,requests.RequestException) else 'Provider fixture or table validation failed')
        return {**base,'mode':base['mode']+' | '+reason+'; using partial public-domain results','provider':'fallback'}
