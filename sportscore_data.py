"""Free SportScore API: normalized in-memory derived dashboard data (never raw dumps)."""
from datetime import datetime,timezone,timedelta,date
from zoneinfo import ZoneInfo
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor
import re,json,hashlib
import requests
import streamlit as st
from open_data import CURRENT
BASE='https://sportscore.com/api/v1/'
LEAGUE='english-premier-league'
UK=ZoneInfo('Europe/London')
HEADERS={'User-Agent':'EPL-MatchLab educational dashboard/1.0'}
def key(name):
    s=re.sub(r'\b(?:FC|AFC)\b','',str(name),flags=re.I)
    s=re.sub('[^a-z0-9]','',s.lower())
    return {'manutd':'manchesterunited','mancity':'manchestercity','wolves':'wolverhamptonwanderers','brighton':'brightonhovealbion','nottingham':'nottinghamforest','nottmforest':'nottinghamforest','newcastle':'newcastleunited','tottenham':'tottenhamhotspur','spurs':'tottenhamhotspur','hull':'hullcity','ipswich':'ipswichtown'}.get(s,s)
def num(v):
    if isinstance(v,int) and not isinstance(v,bool) and v>=0:return v
    if isinstance(v,str) and re.fullmatch(r'\d+',v):return int(v)
    return None
def text(v,limit=150):return str(v or '').strip()[:limit]
def safe_id(v):
    return str(v) if re.fullmatch(r'[a-zA-Z0-9_-]{4,64}',str(v or '')) else None
def dt(v):
    x=datetime.fromisoformat(str(v).replace('Z','+00:00'))
    if x.tzinfo is None:raise ValueError('Missing timezone')
    return x.astimezone(UK)
def query(path,params):
    r=requests.get(BASE+path+'/',params=params,headers=HEADERS,timeout=12)
    r.raise_for_status();return r.json()
def fixture_core(m):
    if m.get('competition_slug')!=LEAGUE:return None
    mid=safe_id(urlparse(str(m.get('url') or '')).path.strip('/').split('/')[-1])
    if not mid:return None
    kickoff=dt(m.get('time'))
    return {'id':mid,'home':text(m.get('home')),'away':text(m.get('away')),'home_slug':safe_id(m.get('home_slug')),'away_slug':safe_id(m.get('away_slug')),'date':kickoff.strftime('%Y-%m-%d'),'time':kickoff.strftime('%H:%M'),'utc':kickoff.astimezone(timezone.utc).isoformat(),'status':text(m.get('status'),40),'status_text':text(m.get('status_text'),40),'minute':text(m.get('live_minute'),20),'hg':num(m.get('home_score')),'ag':num(m.get('away_score'))}
@st.cache_data(ttl=120,show_spinner=False)
def fixtures_day(date):
    # Public endpoint edge cache is 60s; application cache never shorter.
    raw=query('fixtures',{'sport':'football','date':date,'competition':LEAGUE})
    out=[]
    for m in raw.get('matches',[]):
        try:x=fixture_core(m)
        except (ValueError,TypeError):continue
        if x:out.append(x)
    return out
@st.cache_data(ttl=86400,show_spinner=False)
def historical_fixtures_day(date):
    return fixtures_day(date)

@st.cache_data(ttl=120,show_spinner=False)
def standings():
    raw=query('standings',{'sport':'football','slug':LEAGUE})
    rows=raw.get('tables',[{}])[0].get('rows',[])
    if len(rows)!=20 or len({r.get('pos') for r in rows})!=20:raise ValueError('Incomplete league table')
    out=[]
    for r in rows:
        v={'Club':text(r.get('team')),'Rank':num(r.get('pos')),'P':num(r.get('p')),'W':num(r.get('w')),'D':num(r.get('d')),'L':num(r.get('l')),'GF':num(r.get('gf')),'GA':num(r.get('ga')),'GD':r.get('gd'),'Pts':r.get('pts'),'provider_form':text(r.get('form'),12),'team_slug':safe_id(r.get('team_slug'))}
        if any(v[k] is None for k in ['Rank','P','W','D','L','GF','GA']) or not isinstance(v['Pts'],int) or not isinstance(v['GD'],int) or v['P']!=v['W']+v['D']+v['L'] or v['GD']!=v['GF']-v['GA']:raise ValueError('Invalid table row')
        out.append(v)
    return sorted(out,key=lambda r:r['Rank'])
def matching(row,candidates,exact_time=True):
    hits=[r for r in candidates if r['date']==row['date'] and key(r['home'])==key(row['home']) and key(r['away'])==key(row['away']) and (not exact_time or (row.get('time') and row['time']==r['time']))]
    return hits[0] if len(hits)==1 else None
def enrich(base,now=None):
    """Fill exact unresolved finals for the current season; never overwrite existing scores."""
    now=now or datetime.now(timezone.utc)
    today=now.astimezone(UK).date();earliest=today-timedelta(days=6)
    cur=[r for r in base['rows'] if r['season']==CURRENT]
    unresolved=[r for r in cur if r['status']=='Score not yet reported' and r.get('date') and r['date']<=today.isoformat()]
    # Completed round dates from the fixture calendar include rescheduled dates.
    days=sorted({r['date'] for r in cur if r.get('date') and r['date']<=today.isoformat()}) if len(unresolved)>1 else sorted({r['date'] for r in unresolved})
    def fetch_date(day):
        try:return day,(fixtures_day(day) if day>=earliest.isoformat() else historical_fixtures_day(day))
        except Exception:return day,[]
    def get_dates(ds):
        with ThreadPoolExecutor(max_workers=3) as pool:
            return dict(pool.map(fetch_date,ds))
    bydate=get_dates(days)
    def matches_index():
        index={}
        for group in bydate.values():
            for hit in group:
                if hit['status']=='finished' and hit['hg'] is not None and hit['ag'] is not None and datetime.fromisoformat(hit['utc'])<=now:
                    index.setdefault((key(hit['home']),key(hit['away'])),{})[hit['id']]=hit
        return index
    index=matches_index()
    pair_counts={}
    for r in cur:
        pair=(key(r['home']),key(r['away']));pair_counts[pair]=pair_counts.get(pair,0)+1
    missing=[r for r in unresolved if len(index.get((key(r['home']),key(r['away'])),{}))!=1]
    # Search only nearby dates for reschedules of a still missing unique seasonal pairing.
    extra=sorted({(date.fromisoformat(r['date'])+timedelta(days=shift)).isoformat() for r in missing for shift in (-2,-1,1,2)}-set(bydate))
    bydate.update(get_dates([d for d in extra if d<=today.isoformat()]))
    index=matches_index();fills={}
    for r in unresolved:
        pair=(key(r['home']),key(r['away']));candidates=index.get(pair,{})
        if pair_counts.get(pair)==1 and len(candidates)==1:
            hit=next(iter(candidates.values()))
            if abs((date.fromisoformat(hit['date'])-date.fromisoformat(r['date'])).days)<=2:
                fills[r['id']]={**r,'date':hit['date'],'time':hit['time'],'hg':hit['hg'],'ag':hit['ag'],'status':'Completed','source':'SportScore verified unique current-season fixture','sportscore_id':hit['id']}
    out={**base,'rows':[fills.get(r['id'],r) for r in base['rows']],'sportscore_filled':len(fills),'primary_status':base.get('mode','')}
    # Use the SportScore provider table if no authorized Football-Data.org table;
    # if the latter exists, do not silently override it.
    if not base.get('provider_table') or fills:
        try:
            lookup={key(c):c for r in cur for c in [r['home'],r['away']]}
            t=standings()
            if {key(r['Club']) for r in t}!=set(lookup):raise ValueError('Standings club identities differ')
            candidate=[{**r,'Club':lookup[key(r['Club'])]} for r in t]
            old_table=base.get('provider_table') or []
            finished=sum(r['status']=='Completed' and r['season']==CURRENT for r in out['rows'])
            n=sum(r['P'] for r in candidate)//2;old_n=sum(r['P'] for r in old_table)//2
            if not old_table or (n>old_n and n<=finished):
                out['provider_table']=candidate;out['table_provider']='SportScore'
                if not old_table:
                    out['provider']='sportscore'
                    out['mode']='SportScore league table and exact-matched verified scores; OpenFootball remaining archive'
        except Exception:pass
    if fills or out.get('provider')=='sportscore' or out.get('table_provider')=='SportScore':
        out['sportscore_used']=True
        out['revision']=hashlib.sha256(json.dumps([out['rows'],out.get('provider_table')],ensure_ascii=False,sort_keys=True).encode()).hexdigest()[:16]
    return out
@st.cache_data(ttl=120,show_spinner=False)
def match_detail(mid):
    if not safe_id(mid):raise ValueError('Invalid match ID')
    m=query('match',{'sport':'football','id':mid}).get('match',{})
    core=fixture_core(m)
    if not core or core['id']!=mid or str(m.get('id'))!=mid:raise ValueError('Match identity did not verify')
    line=m.get('lineups') or {};lineup={}
    for side in ('home','away'):
        for kind in ('xi','subs'):
            roster=[]
            for p in line.get(side+'_'+kind,[]) or []:
                if not p.get('name'):continue
                roster.append({'Player':text(p.get('name')),'No.':num(p.get('number')),'Position':text(p.get('position'),20),'Captain':bool(p.get('captain'))})
            lineup[side+'_'+kind]=roster
        lineup[side+'_formation']=text(line.get(side+'_formation'),20)
    lineup['confirmed']=line.get('confirmed') is True and all(len(lineup[s+'_xi'])==11 and len({p['Player'] for p in lineup[s+'_xi']})==11 for s in ('home','away'))
    incidents=[]
    for e in m.get('incidents',[]) or []:
        if e.get('side') not in ('home','away'):continue
        minute=num(e.get('time'))
        if minute is None:continue
        incidents.append({'minute':minute,'type':text(e.get('type'),50),'side':e['side'],'player':text(e.get('player')),'player_in':text(e.get('player_in')),'player_out':text(e.get('player_out')),'goal':e.get('is_goal') is True,'card':e.get('is_card') is True,'sub':e.get('is_sub') is True,'hg':num(e.get('home_score')),'ag':num(e.get('away_score'))})
    stats=[]
    for s in m.get('stats',[]) or []:
        a,b=num(s.get('home')),num(s.get('away'))
        if a is not None and b is not None:
            stats.append({'label':text(s.get('label'),50),'home':a,'away':b,'suffix':'%' if s.get('suffix')=='%' else ''})
    return {**core,'venue':text(m.get('venue')),'referee':text(m.get('referee')),'round':text(m.get('round')),'ht_home':num(m.get('home_ht_score')),'ht_away':num(m.get('away_ht_score')),'lineups':lineup,'events':incidents,'stats':stats}
def for_fixture(row):
    hit=matching(row,fixtures_day(row['date']),False)
    if not hit:raise ValueError('Exact date and club pair not found')
    detail=match_detail(hit['id'])
    if detail['date']!=row['date'] or key(detail['home'])!=key(row['home']) or key(detail['away'])!=key(row['away']):raise ValueError('Detail matchup mismatch')
    return detail
def team_slug(club):
    for r in standings():
        if key(r['Club'])==key(club) and r['team_slug']:return r['team_slug']
    raise ValueError('No club identity match')
@st.cache_data(ttl=1800,show_spinner=False)
def squad(club):
    slug=team_slug(club);raw=query('team',{'sport':'football','slug':slug,'limit':5})
    if key(raw.get('team',{}).get('name'))!=key(club):raise ValueError('Squad club identity mismatch')
    result=[]
    for p in raw.get('squad',[]) or []:
        if p.get('name'):result.append({'Player':text(p['name']),'Position':text(p.get('position'),30),'Nationality':text(p.get('country'),40),'Age':num(p.get('age'))})
    return result
@st.cache_data(ttl=120,show_spinner=False)
def leaders(stat):
    if stat not in ('goals','assists'):raise ValueError('Invalid leader metric')
    raw=query('topscorers',{'sport':'football','slug':LEAGUE,'stat':stat})
    if raw.get('stat_type')!=stat:raise ValueError('Leader metric mismatch')
    out=[]
    for p in raw.get('scorers',[])[:10]:
        if not p.get('player') or num(p.get(stat)) is None:continue
        out.append({'Rank':num(p.get('rank')),'Player':text(p.get('player')),'Club':text(p.get('team')),'Goals':num(p.get('goals')),'Assists':num(p.get('assists')),'Matches':num(p.get('matches')),'Minutes':num(p.get('minutes'))})
    return out
@st.cache_data(ttl=90,show_spinner=False)
def live():
    raw=query('football/live',{})
    # Public live endpoint reports all competitions; show EPL only.
    out=[]
    for m in raw.get('matches',[]) or []:
        try:x=fixture_core(m)
        except (ValueError,TypeError):continue
        if x:out.append(x)
    return out


@st.cache_data(ttl=86400,show_spinner=False)
def historical_match_detail(mid):
    return match_detail(mid)

@st.cache_data(ttl=3600,show_spinner=False)
def keeper_ranking(rows):
    from collections import Counter,defaultdict
    final=[r for r in rows if r['season']==CURRENT and r['status']=='Completed']
    clean=[r for r in final if min(r['hg'],r['ag'])==0]
    today=datetime.now(timezone.utc).astimezone(UK).date()
    def detail(r):
        try:
            hit=matching(r,historical_fixtures_day(r['date']) if r['date']<(today-timedelta(days=6)).isoformat() else fixtures_day(r['date']),False)
            mid=r.get('sportscore_id') or (hit['id'] if hit else None)
            if not mid:return r,None
            d=historical_match_detail(mid) if r['date']<(today-timedelta(days=6)).isoformat() else match_detail(mid)
            if key(d['home'])!=key(r['home']) or key(d['away'])!=key(r['away']):return r,None
            return r,d
        except Exception:return r,None
    counts=Counter();clubs=defaultdict(set);eligible=covered=changed=unknown=0
    with ThreadPoolExecutor(max_workers=3) as pool:
        for r,d in pool.map(detail,clean):
            for side,score in [('home',r['ag']),('away',r['hg'])]:
                if score!=0:continue
                eligible+=1
                if not d or d['status']!='finished' or not d['lineups']['confirmed'] or (d['hg'],d['ag'])!=(r['hg'],r['ag']):unknown+=1;continue
                g=[p for p in d['lineups'][side+'_xi'] if p['Position']=='G']
                if len(g)!=1:unknown+=1;continue
                name=g[0]['Player'];events=[e for e in d['events'] if e['side']==side and ((e['sub'] and e['player_out']==name) or (e['card'] and 'red' in e['type'].lower() and e['player']==name))]
                if events:changed+=1;continue
                counts[name]+=1;clubs[name].add(r[side]);covered+=1
    ranking=[{'Player':p,'Club':', '.join(sorted(clubs[p])),'Full-match clean sheets':n} for p,n in sorted(counts.items(),key=lambda it:(-it[1],it[0]))[:10]]
    return {'season':CURRENT,'as_of':datetime.now(timezone.utc).isoformat(),'completed_matches':len(final),'eligible_team_clean_sheets':eligible,'verified_full_match':covered,'keeper_changed_or_sent_off':changed,'unverified':unknown,'ranking':ranking,'method':'MatchLab-derived full-match clean sheets: verified final score, confirmed XI, one starting keeper, no keeper substitution or red card in supplied incidents. Excludes missing evidence; not official Golden Glove.','source':'SportScore free public match data','attribution_url':'https://sportscore.com/'}
