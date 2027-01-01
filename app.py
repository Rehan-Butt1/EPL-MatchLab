import streamlit as st
import pandas as pd
import html,os
from branding import brand,club_heading,favicon_path,fixture_cards
from open_data import fetch,train,table,form,result_text,simulate,CURRENT,YEARS,LABELS
st.set_page_config(page_title='EPL MatchLab | Open Data',page_icon=favicon_path(),layout='wide')
st.markdown("""<style>
.stApp{background:#f7f4f9;color:#25132d}[data-testid="stSidebar"]{background:linear-gradient(155deg,#260b35,#390b52 72%,#611875)}[data-testid="stSidebar"] *{color:white!important}.block-container{padding-top:2rem;max-width:1460px}
.mast{background:linear-gradient(112deg,#2b073e 0%,#54147a 74%,#db007b 74%);border-radius:12px;color:white;padding:20px;margin-bottom:20px}.mast h1{color:white;margin:0;font-size:26px}.mast small{letter-spacing:1.5px;color:#f2d9fa}.compact{padding:.4rem .65rem;border-radius:8px;background:#f0e9f5;color:#310b3e;font-weight:bold}
[data-testid="stMetric"]{background:white;border:1px solid #e1dbe5;border-top:3px solid #df0079;padding:10px;border-radius:12px}[data-testid="stMetricValue"]{font-size:24px;font-weight:800}
[data-testid="stVerticalBlockBorderWrapper"]{background:#fff;border-radius:12px}h1,h2,h3{color:#310b3e}
</style>""",unsafe_allow_html=True)
import hashlib

def configured_token():
    token=os.environ.get('FOOTBALL_DATA_API_KEY')
    if not token:
        try: token=st.secrets.get('FOOTBALL_DATA_API_KEY')
        except Exception: token=None
    return str(token).strip() if token else ''

@st.cache_resource
def last_good_primary():
    return {}

@st.cache_data(ttl=120,show_spinner=False)
def cached_feed(key_fingerprint, _token):
    from sportscore_data import enrich
    base=fetch(_token)
    memory=last_good_primary()
    if base.get('provider')=='football-data.org':
        memory.clear();memory[key_fingerprint]=base
    elif _token and key_fingerprint in memory:
        base={**memory[key_fingerprint],'mode':memory[key_fingerprint]['mode']+' | retained last verified snapshot while refresh is unavailable'}
    return enrich(base)

def feed():
    token=configured_token()
    return cached_feed(hashlib.sha256(token.encode()).hexdigest() if token else 'unconfigured', token)

@st.cache_data(ttl=1800,show_spinner='Training chronological open-data models…')
def model(revision,_data):return train(_data)
data=feed();fit=model(data['revision'],data)
rows=[r for r in data['rows'] if r['season']==CURRENT];clubs=sorted({r[k] for r in rows for k in ('home','away')});counts={s:sum(r['status']==s for r in rows) for s in ['Completed','Upcoming','Score not yet reported']}
pages=['Match prediction','Live centre','Pre-match analysis','Fixtures & results','Match details','Club Hub','Team comparison','League table','Season dashboard','Season awards','Players & lineups','Injuries & availability','Season simulator','Model evaluation','Source coverage']
def go(page,match=None,club=None):
    st.session_state['public_page']=page
    if match is not None:
        st.session_state['match_selection']=match
        if page=='Pre-match analysis':st.session_state['prematch_selection']=match
        if page=='Match details':
            st.session_state['detail_selection']=match
            selected=next((r for r in rows if r['id']==match),None)
            if selected:st.session_state['detail_filter']=selected['status']
    if club is not None:
        st.session_state['club_selection']=club
        if page=='Team comparison':st.session_state['compare_a']=club
with st.sidebar:
    st.markdown(brand(),unsafe_allow_html=True)
    st.caption('Project by Rehan')
    st.caption('FREE DATA EDITION • Independent football analytics')
    query=st.query_params
    if query.get('view')=='club' and query.get('club') in clubs:
        wanted=query.get('club')
        if st.session_state.get('_query_club')!=wanted:
            st.session_state['public_page']='Club Hub';st.session_state['club_selection']=wanted;st.session_state['_query_club']=wanted
    page=st.radio('Workspace',pages,key='public_page')
    if st.button('Refresh open data'):
        cached_feed.clear();model.clear();st.rerun()
    @st.fragment(run_every='120s')
    def pulse():
        latest=feed()
        if latest['revision']!=data['revision'] or latest.get('provider')!=data.get('provider'):st.rerun(scope='app')
        st.caption('Checks current fixture feeds every 120 seconds while the dashboard is active.')
        st.caption('Checked: '+latest['stamp'][:19]+' UTC')
        st.caption(latest['mode'])
        st.caption('API token configured' if configured_token() else 'API token not detected in app secrets')
    pulse()
    from background_ui import background_status
    background_status()
st.markdown(f'<div class="mast"><small>EPL MATCHLAB / FREE DATA EDITION</small><h1>{html.escape(page)}</h1></div>',unsafe_allow_html=True)
a,b,c,d=st.columns(4)
a.metric('Clubs',len(clubs));b.metric('Reported finals',counts['Completed']);c.metric('Upcoming fixtures',counts['Upcoming']);d.metric('Unreported past scores',counts['Score not yet reported'])
from sportscore_ui import attribution
attribution()
if data.get('sportscore_filled'):st.success(f"{data['sportscore_filled']} previously unreported result(s) verified by verified current-season SportScore fixture matching.")
if data.get('provider')=='football-data.org':
    st.markdown('Football data provided by the [Football-Data.org API](https://www.football-data.org/) - free **delayed** scores, schedules and standings. Historical seasons: OpenFootball CC0. Not minute-level live data.')
elif data.get('provider')=='sportscore':
    st.caption('SportScore league standings and verified scores; remaining historical fixtures are OpenFootball. Live scores and detailed lineups appear in dedicated workspaces.')
    st.caption('Primary feed status: '+data.get('primary_status','unavailable'))
else:
    st.caption('Community-maintained OpenFootball results; not an official or minute-level live feed. Source timestamps and incomplete scores are shown rather than guessed.')
    if data.get('provider')=='fallback':st.warning('Authorized delayed-data feed is unavailable; displaying the partial public-domain source.')

if counts['Score not yet reported']:st.warning(f"{counts['Score not yet reported']} scheduled games are in the past with no final score in the source. Table and club form are partial; predictions use known results only.")
def label(r):return f"{r['round']} | {r['date']} {r.get('time') or 'TBC'} | {r['home']} – {r['away']}"
def frame(rs):
    return pd.DataFrame([{'Date':r['date'],'Local kickoff':r.get('time') or 'TBC','Round':r['round'],'Home':r['home'],'Away':r['away'],'Score / status':result_text(r)} for r in rs])
def match_prob(r):
    p=fit['forecasts'][r['id']]
    st.markdown(f"### {r['home']}  vs  {r['away']}")
    cols=st.columns(3)
    for col,tag,val in zip(cols,LABELS,p):col.metric(tag,f'{val:.1%}')
    st.bar_chart(pd.DataFrame({'Outcome':LABELS,'Probability':[v*100 for v in p]}).set_index('Outcome'),height=220)
    st.caption(f"Model: {fit['selected']} selected using validation log loss; last reported training result {fit['cutoff']}. These are conditional educational probabilities, not guaranteed outcomes.")
if page=='Match prediction':
    upcoming=sorted([r for r in rows if r['status']=='Upcoming'],key=lambda r:(r['date'] or '',r['time'] or ''))
    if not upcoming:st.info('No future fixtures currently listed.');st.stop()
    by={r['id']:r for r in upcoming}
    if st.session_state.get('match_selection') not in by:st.session_state['match_selection']=upcoming[0]['id']
    fid=st.selectbox('Select upcoming match',list(by),format_func=lambda i:label(by[i]),key='match_selection')
    r=by[fid]
    a,b=st.columns(2)
    for col,club in zip((a,b),(r['home'],r['away'])):
        col.markdown(club_heading(club),unsafe_allow_html=True)
        col.caption('Known recent results: '+' '.join(form(rows,club) or ['Unavailable']))
        col.button('Open '+club+' club hub',on_click=go,args=('Club Hub',None,club),key='club_'+club)
    if st.button('Run prediction',type='primary'):st.session_state['prediction_requested']=fid
    if st.session_state.get('prediction_requested')==fid:match_prob(r)
    st.button('Detailed pre-match analysis',on_click=go,args=('Pre-match analysis',fid,None))
    st.subheader('Recent head-to-head results')
    h2h=sorted([m for m in data['rows'] if m['status']=='Completed' and {m['home'],m['away']}=={r['home'],r['away']}],key=lambda m:m['date'],reverse=True)
    if h2h:st.dataframe(frame(h2h[:6]),hide_index=True,width='stretch')
    else:st.caption('No matching completed results in the open-data archive.')
elif page=='Live centre':
    from sportscore_ui import live_panel
    live_panel()
elif page=='Pre-match analysis':
    from analytics_ui import prematch
    prematch(data,fit,rows,go)
elif page=='Match details':
    from analytics_ui import match_details
    match_details(rows,go)
elif page=='Team comparison':
    from analytics_ui import compare
    compare(data,rows,clubs,go)
elif page=='Season dashboard':
    from analytics_ui import season_dashboard
    season_dashboard(data,rows)
elif page=='Season awards':
    from analytics_ui import awards
    awards(data,rows,go)
    if st.session_state.get('awards_season')==CURRENT:
        from sportscore_ui import player_leaders
        st.subheader('Player goal and assist leaders')
        player_leaders(rows)
elif page=='Players & lineups':
    from sportscore_ui import squad_panel,player_leaders
    club=st.selectbox('Choose club squad',clubs,key='players_club')
    squad_panel(club)
    st.subheader('League player leaders')
    player_leaders(rows)
elif page=='Injuries & availability':
    from analytics_ui import unavailable
    unavailable(page)
    st.markdown('[Official Premier League club information](https://www.premierleague.com/en/clubs)')

elif page=='Fixtures & results':
    mode=st.radio('Filter status',['All','Upcoming','Completed','Score not yet reported'],horizontal=True)
    week=st.selectbox('Matchday',['All']+[f'Matchday {i}' for i in range(1,39)])
    club=st.selectbox('Filter club',['All']+clubs)
    rs=[r for r in rows if (mode=='All' or r['status']==mode) and (week=='All' or r['round']==week) and (club=='All' or club in (r['home'],r['away']))]
    rs=sorted(rs,key=lambda r:(r['date'] or '',r.get('time') or '',r['home']))
    if rs:
        preview=[r for r in rs if r['status']=='Upcoming'][:10] if mode=='All' and week=='All' else rs[:10]
        if preview:
            st.markdown('### Fixture cards')
            st.markdown(fixture_cards(preview),unsafe_allow_html=True)
            st.caption('Original club-name text shields, not official badges. Full fixture list below.')
        st.dataframe(frame(rs),hide_index=True,width='stretch')
        upcoming={r['id']:r for r in rs if r['status']=='Upcoming'}
        if upcoming:
            fid=st.selectbox('Open prediction for an upcoming fixture',list(upcoming),format_func=lambda i:label(upcoming[i]))
            st.button('Go to selected prediction',on_click=go,args=('Match prediction',fid,None))
        st.subheader('Match details from available source')
        by={r['id']:r for r in rs};fid2=st.selectbox('Select fixture detail',list(by),format_func=lambda i:label(by[i]))
        m=by[fid2];st.write(m['home']+'  •  '+result_text(m)+'  •  '+m['away'])
        if m['ht_home'] is not None:st.caption(f"Half-time: {m['ht_home']} – {m['ht_away']}")
        st.button('Open full match details',on_click=go,args=('Match details',fid2,None))
        st.caption('Open full match details for SportScore lineups, match incidents and statistics where supplied.')
    else:st.info('No fixtures match these filters.')
elif page=='Club Hub':
    if st.session_state.get('club_selection') not in clubs:st.session_state['club_selection']=clubs[0]
    club=st.selectbox('Select club',clubs,key='club_selection')
    record=next(r for r in (data.get('provider_table') or table(rows)) if r['Club']==club)
    st.markdown(club_heading(club,48),unsafe_allow_html=True)
    q=st.columns(5)
    for col,k in zip(q,['P','W','D','L','Pts']):col.metric(k,record[k])
    st.caption('Most recent known form: '+' '.join(form(rows,club) or ['Unavailable']))
    played=sorted([r for r in rows if r['status']=='Completed' and club in (r['home'],r['away'])],key=lambda r:r['date'],reverse=True)
    future=sorted([r for r in rows if r['status']=='Upcoming' and club in (r['home'],r['away'])],key=lambda r:r['date'])
    st.subheader('Recent known results')
    if played:st.dataframe(frame(played[:8]),hide_index=True,width='stretch')
    else:st.caption('No reported final scores for this club.')
    st.subheader('Next fixtures')
    if future:
        st.dataframe(frame(future[:8]),hide_index=True,width='stretch')
        r=future[0];st.button('Predict next fixture',on_click=go,args=('Match prediction',r['id'],None))
    from analytics_ui import summary
    v=summary(rows,club)
    c=st.columns(4);c[0].metric('Known PPG',v['PPG']);c[1].metric('Goals per match',v['GF per match']);c[2].metric('Conceded per match',v['GA per match']);c[3].metric('Result coverage',f"{v['Coverage %']}%")
    st.button('Compare clubs',on_click=go,args=('Team comparison',None,club))
    st.caption('Club monograms are original MatchLab graphics, not official crests. Player portraits, injuries and rosters require an authorized feed.')
elif page=='League table':
    st.subheader('League standings' if data.get('provider_table') else 'Calculated table from reported results only')
    from analytics_ui import compact_table
    compact_table(rows,go,data.get('provider_table'))
    if data.get('provider_table'):
        if sum(r['P'] for r in data['provider_table'])//2!=counts['Completed']:st.warning('Provider results and standings are at different update cutoffs; the displayed standings are the provider table.')
        st.caption('Football data provided by the Football-Data.org API, free delayed standings.' if data.get('provider')=='football-data.org' and data.get('table_provider')!='SportScore' else 'SportScore current provider standings. Source may update on a different cutoff than the reported match scores.')
    else:st.caption('Not an official Premier League ranking: 3/1/0 points, sorted by points, goal difference, goals scored and name. Official sanctions and special tie rules are not in this feed. Missing results remain excluded.')
    from sportscore_ui import provisional_live_table
    provisional_live_table(rows,data.get('provider_table'))
    with st.expander('Club logos - embedded SportScore standings',expanded=True):
        st.caption('Free provider-hosted widget shown as published, with its original credit. Club marks are not copied into MatchLab.')
        import streamlit.components.v1 as components
        components.iframe('https://sportscore.com/embed/standings/football/english-premier-league/?theme=light',height=650,scrolling=True)
        st.markdown('[Powered by SportScore](https://sportscore.com/) | [Widget terms](https://sportscore.com/embed/)')

elif page=='Season simulator':
    st.subheader('Conditional season simulation')
    st.caption('Monte Carlo simulations use frozen known-match probabilities and score-derived points; unknown matches are randomly sampled and equal points are randomly tie-broken, not official goal-difference ranking or sanctions.')
    agree=st.checkbox('I understand that unreported earlier games are hypothetically simulated, not actual results.') if counts['Score not yet reported'] else True
    trials=st.select_slider('Scenarios',options=[1000,3000,5000,10000],value=5000)
    if st.button('Run conditional season simulation',disabled=not agree,type='primary'):
        st.session_state['open_sim']=(data['revision'],trials,simulate(rows,fit['forecasts'],trials))
    sim=st.session_state.get('open_sim')
    if sim and sim[0]==data['revision'] and agree:
        st.dataframe(pd.DataFrame(sim[2]).round(2),hide_index=True,width='stretch')
        st.caption(f'{sim[1]:,} scenarios. These conditional model frequencies are not calibrated real-world title probabilities.')
elif page=='Model evaluation':
    st.subheader('Chronological evaluation')
    st.markdown('**Selected:** '+fit['selected'])
    x,y,z=st.columns(3)
    x.metric('Training rows',fit['train']);y.metric('Validation rows',fit['validation']);z.metric('Untouched test rows',fit['test'])
    m=pd.DataFrame(fit['scores'])
    for col in ['Validation accuracy','Test accuracy']:m[col]=m[col].map(lambda v:f'{v:.1%}')
    st.dataframe(m,hide_index=True,width='stretch')
    st.write('Features: prior Elo difference, latest five games and home/away venue form (goals for, against, points and win rate). Every date is evaluated before its results enter accumulated team history. Model selection uses validation log loss; the test segment is untouched. Final model refits all available completed rows.')
    st.caption('Missing results and roster/player quality are not imputed. Model accuracy is uncertain on future matches; no betting guidance is provided.')
else:
    st.subheader('Source and completeness')
    cover=[]
    for y in YEARS:
        q=[r for r in data['rows'] if r['season']==y]
        cover.append({'Season':y,'Fixtures':len(q),'Reported finals':sum(r['status']=='Completed' for r in q),'Unreported past scores':sum(r['status']=='Score not yet reported' for r in q),'Upcoming':sum(r['status']=='Upcoming' for r in q)})
    st.dataframe(pd.DataFrame(cover),hide_index=True)
    if data.get('provider')=='football-data.org':st.markdown('Football data provided by the [Football-Data.org API](https://www.football-data.org/). Current season results and standings supplied by the authorized free delayed service.')
    elif data.get('provider')=='sportscore':st.markdown('[Powered by SportScore](https://sportscore.com/). Free table and exact-matched results; source can lag.')
    else:st.info('No authorized delayed-data feed is active. Server operator may configure the free Football-Data.org API key; visitors are never asked for a secret.')
    st.markdown('[OpenFootball football.json — Public domain](https://github.com/openfootball/football.json) · [OpenFootball England CC0 text archive](https://github.com/openfootball/england) · [CC0 license](https://github.com/openfootball/england/blob/master/LICENSE.md)')
    st.write('Public-domain JSON fixtures and results are checked against CC0 text archives. When an authorized Football-Data.org key is configured, all 380 current fixtures and 20 table entries are validated by club identity. Both free sources may lag real games.')
    st.warning('SportScore adds live score/clock, source-confirmed lineups, match events, team squads and player leaderboards where available. Player injuries, individual match ratings, full position-based player XI selection, protected images and video uploads are not included; none are fabricated.')
    st.caption('Project by Rehan. Independent educational app, not endorsed by Premier League or member clubs.')
