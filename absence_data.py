"""Source-attributed player absences. Credential remains server-side."""
import os, hashlib
from datetime import datetime, timezone, timedelta
import requests
import streamlit as st
from sportscore_data import key

def token():
    for name in ('BBS_DATA_API_KEY','BBS_API_DATA_KEY','BBS_API_KEY'):
        value=os.environ.get(name)
        if not value:
            try: value=st.secrets.get(name)
            except Exception: pass
        if value: return str(value).strip()
    return ''

def display(v):
    if isinstance(v,dict): v=v.get('name') or v.get('full_name') or v.get('display_name') or v.get('short_name')
    return str(v).strip()[:180] if isinstance(v,(str,int)) else ''

def pick(row,*names):
    for name in names:
        v=display(row.get(name))
        if v: return v
    return ''

def normalise(payload,clubs):
    if isinstance(payload,list):payload={'data':payload}
    if not isinstance(payload,dict): raise ValueError('unexpected response')
    data=payload.get('data',payload)
    records=data if isinstance(data,list) else next((data[k] for k in ('injuries','absences','items','results') if isinstance(data,dict) and isinstance(data.get(k),list)),None)
    if records is None:
        def describe(x,depth=0):
            if depth>3:return type(x).__name__
            if isinstance(x,dict):return {str(k)[:60]:describe(v,depth+1) for k,v in list(x.items())[:20]}
            if isinstance(x,list):return {'count':len(x),'first':describe(x[0],depth+1) if x else None}
            return type(x).__name__
        return {'error':'Provider responded, but the data format was not recognized.', 'response_shape':str(describe(payload))[:900]}
    known={key(c):c for c in clubs}
    meta=payload.get('meta') or {};meta=meta if isinstance(meta,dict) else {}
    now=datetime.now(timezone.utc).date()
    output=[];seen=set()
    for row in records:
        if not isinstance(row,dict):continue
        p=row.get('player') if isinstance(row.get('player'),dict) else {}
        fixture=row.get('match') or row.get('fixture') or {};fixture=fixture if isinstance(fixture,dict) else {}
        club=pick(row,'team','team_name','club','club_name') or pick(p,'team','team_name','club','club_name')
        if key(club) not in known:continue
        name=pick(row,'player_name','player') or pick(p,'name','full_name','display_name')
        if not name:continue
        date=pick(row,'match_date','fixture_date','date','kickoff_utc') or pick(fixture,'date','kickoff_utc','kickoff','start_time')
        try:
            day=datetime.fromisoformat(date.replace('Z','+00:00')).date()
            if day<now-timedelta(days=30) or day>now+timedelta(days=7):continue
            date=day.isoformat()
        except (ValueError,TypeError): date='Not supplied'
        reason=pick(row,'injury_type','reason','absence_reason','type') or 'Not supplied'
        status=pick(row,'status','availability') or 'Reported absence'
        record={'Player':name,'Club':known[key(club)],'Reported reason':reason,'Source status':status,'Fixture date':date}
        ident=tuple(record.values())
        if ident not in seen:seen.add(ident);output.append(record)
    return {'records':sorted(output,key=lambda x:x['Fixture date'],reverse=True),'source_count':len(records),'as_of':display(meta.get('as_of')),'stale':meta.get('stale') is True,'schema':','.join(sorted(records[0].keys()))[:400] if records and isinstance(records[0],dict) else ''}

@st.cache_data(ttl=900,show_spinner=False)
def fetch(fingerprint,clubs,_token):
    try:
        r=requests.get('https://api.bigballsdata.com/v1/injuries',params={'sport':'football','league':'epl'},headers={'Authorization':'Bearer '+_token,'Accept':'application/json'},timeout=18)
        if r.status_code!=200:
            return {'error':{401:'API credential rejected (401).',403:'Endpoint not enabled for this account (403).',429:'Free API rate limit reached (429); retry later.'}.get(r.status_code,'Source returned HTTP '+str(r.status_code)+'.')}
        def describe(x,depth=0):
            if depth>3:return type(x).__name__
            if isinstance(x,dict):return {str(k)[:60]:describe(v,depth+1) for k,v in list(x.items())[:20]}
            if isinstance(x,list):return {'count':len(x),'first':describe(x[0],depth+1) if x else None}
            return type(x).__name__
        try: payload=r.json()
        except ValueError:return {'error':'Authenticated endpoint returned non-JSON content.', 'response_shape':str(r.headers.get('Content-Type','unknown'))[:100]}
        try:return normalise(payload,clubs)
        except (ValueError,TypeError,AttributeError,KeyError):return {'error':'Authenticated response could not be parsed.', 'response_shape':str(describe(payload))[:900]}
    except requests.RequestException:return {'error':'Provider temporarily unavailable.'}

@st.fragment(run_every='900s')
def panel(clubs):
    from branding import club_heading
    st.subheader('Reported player absences')
    st.caption('Source-reported match absences, injuries and other reasons; not a comprehensive live medical or fitness report. No inference from omitted players.')
    st.markdown('[Data by Big Balls Sports Data](https://bigballsdata.com/premier-league-injury-api)')
    secret=token()
    if not secret:
        st.info('Absence API key not configured in server secrets.');return
    result=fetch(hashlib.sha256(secret.encode()).hexdigest(),tuple(clubs),secret)
    if result.get('error'):
        st.warning(result['error'])
        if result.get('response_shape'):st.caption('Response field structure (no values): '+result['response_shape'])
        return
    st.success('Absence API connected successfully.')
    if result['as_of']:st.caption('Provider as of: '+result['as_of'])
    if result['stale']:st.warning('Provider marks its data as stale.')
    records=result['records']
    st.caption(f"{len(records)} recent matched Premier League records from {result['source_count']} source records. Updates every 15 minutes while this page is open.")
    if not records:
        st.info('No identifiable current-season club records in the recent window. This does not mean there are no injuries.')
        if result['source_count']:st.caption('Provider record fields: '+result['schema'])
        return
    club=st.selectbox('Filter reported absences',['All clubs']+list(clubs),key='absence_club')
    if club!='All clubs':st.markdown(club_heading(club),unsafe_allow_html=True)
    filtered=[r for r in records if club=='All clubs' or r['Club']==club]
    if not filtered:st.info('No recent records supplied for this club.');return
    st.table(filtered[:30])
    if len(filtered)>30:st.caption('Showing latest 30 records. Select a club to narrow.')
