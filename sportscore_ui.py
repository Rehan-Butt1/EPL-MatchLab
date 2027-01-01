"""Source-attributed match, squad and player-leader views. No images or raw provider payloads."""
import html
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
from sportscore_data import for_fixture,fixtures_day,squad,leaders,live,key
def attribution():
    st.markdown('[Powered by SportScore](https://sportscore.com/) - free public API; data is source-reported and can change.')
def sources():
    st.caption('This app uses provider-attributed derived views only; no raw data feed, bulk export, image/crest URLs or betting data.')
def labels(d,side):return d['home'] if side=='home' else d['away']
def player_row(p,d,side):
    name=p['Player'];badges=[]
    for e in d['events']:
        if e['side']!=side:continue
        if e['goal'] and e['player']==name:badges.append('GOAL '+str(e['minute'])+"'")
        if e['card'] and e['player']==name:badges.append(('RED' if 'red' in e['type'].lower() else 'YC')+' '+str(e['minute'])+"'")
        if e['sub'] and e['player_in']==name:badges.append('IN '+str(e['minute'])+"'")
        if e['sub'] and e['player_out']==name:badges.append('OUT '+str(e['minute'])+"'")
    return {**p,'Events':' | '.join(badges)}
def lineup_view(d):
    l=d['lineups']
    if not l['confirmed']:
        st.info('Both confirmed starting XIs are not yet available from this source. No lineup is guessed.')
        return
    st.caption('Provider-confirmed starting XIs; role bands are a visual summary, not measured tactical coordinates.')
    x,y=st.columns(2)
    for col,side in [(x,'home'),(y,'away')]:
        with col:
            st.markdown('**'+labels(d,side)+' / '+(l[side+'_formation'] or 'formation not supplied')+'**')
            rows=l[side+'_xi'];pitch=[]
            for role in ('F','M','D','G'):
                r=[p for p in rows if p['Position']==role]
                if not r:continue
                pitch.append('<div style="display:flex;justify-content:center;gap:5px;margin:5px 0">'+''.join('<div style="background:#eaf7ec;color:#16351b;border-radius:8px;padding:6px;font-size:11px;min-width:42px;text-align:center"><b>'+html.escape(str(p['No.'] or ''))+'</b><br>'+html.escape(p['Player'])+'</div>' for p in r)+'</div>')
            if pitch:st.markdown('<div style="background:#177045;padding:8px;border-radius:9px;border:2px solid #bad8c4">'+''.join(pitch)+'</div>',unsafe_allow_html=True)
            st.dataframe(pd.DataFrame([player_row(p,d,side) for p in rows]),hide_index=True,width='stretch')
            st.markdown('**Bench ('+str(len(l[side+'_subs']))+')**')
            bench=l[side+'_subs']
            if bench:st.dataframe(pd.DataFrame([player_row(p,d,side) for p in bench]),hide_index=True,width='stretch')
            else:st.caption('Bench not supplied.')
def detail_panel(row):
    attribution()
    try:d=for_fixture(row)
    except Exception:st.info('Additional match data is temporarily unavailable or the exact fixture is not matched. Existing reported result remains visible.');return None
    st.subheader('SportScore match intelligence')
    if d['status']=='finished' and d['hg'] is not None and d['ag'] is not None:
        a,b,c=st.columns(3);a.metric(d['home'],d['hg']);b.metric('Full time',f"{d['hg']}-{d['ag']}");c.metric(d['away'],d['ag'])
        if row['status']=='Completed' and (row['hg'],row['ag'])!=(d['hg'],d['ag']):st.warning('SportScore final score differs from the existing results feed; the two sources are not silently reconciled.')
    elif d.get('minute'):
        st.caption('Provider live minute: '+d['minute'])
    st.caption(' | '.join(x for x in (d['round'],d['venue'],'Referee: '+d['referee'] if d['referee'] else '',d['status_text']) if x))
    if d['ht_home'] is not None and d['ht_away'] is not None:st.caption(f"Provider half-time score: {d['ht_home']}-{d['ht_away']}")
    tabs=st.tabs(['Starting XI & bench','Match events','Match statistics'])
    with tabs[0]:lineup_view(d)
    with tabs[1]:
        ev=d['events']
        if ev:
            c1,c2=st.columns(2)
            for side,col in [('home',c1),('away',c2)]:
                col.metric(labels(d,side)+' substitutions',sum(e['sub'] and e['side']==side for e in ev))
            r=[]
            for e in ev:
                icon='\u26bd' if e['goal'] else '\U0001f7e5' if 'red' in e['type'].lower() else '\U0001f7e8' if e['card'] else '\u21c4' if e['sub'] else '\u2022'
                player=e['player_in']+' IN / '+e['player_out']+' OUT' if e['sub'] else e['player']
                r.append({'Minute':str(e['minute'])+"'",'Club':labels(d,e['side']),'Event':icon+' '+e['type'],'Player / details':player,'Score':f"{e['hg']}-{e['ag']}" if e['hg'] is not None and e['ag'] is not None else ''})
            st.dataframe(pd.DataFrame(r),hide_index=True,width='stretch')
        else:st.info('No match incidents supplied.')
    with tabs[2]:
        if d['stats']:
            for s in d['stats']:
                a,b,c=st.columns([1,2,1]);a.markdown('**'+str(s['home'])+s['suffix']+'**');b.caption(s['label']);c.markdown('**'+str(s['away'])+s['suffix']+'**')
                total=s['home']+s['away']
                if total:st.progress(min(1,max(0,s['home']/total)))
            st.caption('Statistics are provided by SportScore; absence is not zero. The bars show relative share of the reported measure.')
        else:st.info('Possession, shots and other match statistics are not supplied by the source.')
    sources();return d
def squad_panel(club):
    attribution()
    try:r=squad(club)
    except Exception:st.info('Club squad is temporarily unavailable.');return
    if not r:st.info('No squad published for this club.');return
    st.subheader(club+' published squad')
    st.caption(f'{len(r)} source-listed players; roster, not a confirmed starting XI.')
    st.dataframe(pd.DataFrame(r),hide_index=True,width='stretch')
    from photos import render_photo,render_credit,lookup_photo
    featured=[p for p in r if lookup_photo(p['Player'],club)]
    if featured:
        with st.expander('Available licensed player portraits'):
            for p in featured:
                a,b=st.columns([1,5],vertical_alignment='center')
                with a:photo=render_photo(p['Player'],club,width=56)
                with b:
                    st.markdown('**'+p['Player']+'**')
                    render_credit(photo)
def player_leaders(rows=None):
    attribution()
    t=st.tabs(['Golden Boot','Top assists','Golden Glove'])
    for col,stat in zip(t[:2],('goals','assists')):
        with col:
            try:r=leaders(stat)
            except Exception:r=[]
            if r:
                from photos import render_photo,render_credit
                for player in r:
                    with st.container(border=True):
                        a,b,c,d,e=st.columns([.55,.8,3.2,1.1,1.1],vertical_alignment='center')
                        a.markdown('**#'+str(player['Rank'])+'**')
                        with b:photo=render_photo(player['Player'],player['Club'],width=54)
                        with c:
                            st.markdown('**'+player['Player']+'**')
                            st.caption(player['Club'])
                            render_credit(photo)
                        c1='Goals' if stat=='goals' else 'Assists'
                        d.metric(c1,player[c1])
                        e.caption('Matches: '+str(player['Matches'])+' | Min: '+str(player['Minutes']))
                st.caption('Licensed editorial reference photos show the same verified footballer, sometimes in a previous kit; not current club endorsement. Missing portraits are intentionally not guessed.')
            else:st.info('The provider has not supplied this leaderboard.')
    with t[2]:
        goalkeeper_panel(rows)
    st.caption('Current-season provider leaders, not official award selections. Match-by-match credited-assist detail, individual match ratings and a complete position-based Team of the Season XI are not guaranteed by this source; none are fabricated.')
def live_panel():
    attribution()
    @st.fragment(run_every='90s')
    def pulse():
        try:r=live()
        except Exception:st.warning('Live provider is temporarily unavailable.');return
        if r:
            for m in r:
                st.markdown('**'+m['home']+' - '+m['away']+'**')
                st.write(f"{m['hg']}-{m['ag']}" if m['hg'] is not None and m['ag'] is not None else m['status_text'])
                if m['minute']:st.caption(m['minute']+' | provider live clock')
        else:st.info('No Premier League matches currently reported live.')
        day=datetime.now(ZoneInfo('Europe/London')).strftime('%Y-%m-%d')
        try:today=fixtures_day(day)
        except Exception:today=[]
        if today:
            st.subheader("Today's reported fixtures")
            st.dataframe(pd.DataFrame([{'Home':m['home'],'Away':m['away'],'Kickoff':m['time'],'Status':m['status_text'],'Score':f"{m['hg']}-{m['ag']}" if m['hg'] is not None and m['ag'] is not None else ''} for m in today]),hide_index=True,width='stretch')
        st.caption('Refreshes every 90 seconds while the page is active; provider updates can lag.')
    pulse()


def goalkeeper_panel(rows):
    from pathlib import Path
    import json
    from photos import render_photo,render_credit
    from sportscore_data import keeper_ranking
    from open_data import CURRENT
    st.subheader('Golden Glove - MatchLab full-match clean-sheet calculation')
    st.markdown('[Official Premier League Golden Glove race](https://www.premierleague.com/en/news/4737165/who-has-kept-the-most-clean-sheets-this-season/)')
    try:snap=json.loads(Path(__file__).with_name('golden_glove_snapshot.json').read_text(encoding='utf-8'))
    except Exception:snap={}
    completed=sum(r['status']=='Completed' and r['season']==CURRENT for r in (rows or []))
    missing=sum(r['status']=='Score not yet reported' and r['season']==CURRENT for r in (rows or []))
    refresh=st.button('Refresh verified goalkeeper ranking',key='refresh_keepers')
    if rows and not missing and (refresh or completed>snap.get('completed_matches',0)):
        with st.spinner('Checking confirmed goalkeeper lineups and match results...'):
            try:
                fresh=keeper_ranking(rows)
                if fresh['verified_full_match']>=snap.get('verified_full_match',0) or fresh['completed_matches']>snap.get('completed_matches',0):snap=fresh
            except Exception:st.warning('Fresh goalkeeper calculation temporarily unavailable; showing last verified snapshot.')
    if not snap:st.info('No goalkeeper calculation available yet.');return
    st.caption('Derived from '+str(snap['completed_matches'])+' completed matches as of '+snap['as_of'][:16].replace('T',' ')+' UTC. Not the official award table.')
    a,b,c=st.columns(3);a.metric('Verified full-match clean sheets',snap['verified_full_match']);b.metric('Unknown lineup evidence',snap['unverified']);c.metric('Keeper changed / sent off',snap['keeper_changed_or_sent_off'])
    st.caption(str(snap['verified_full_match'])+' of '+str(snap['eligible_team_clean_sheets'])+' team clean-sheet cases verified. Counts can be lower than official totals; no unknown case assigned.')
    for i,p in enumerate(snap['ranking'],1):
        with st.container(border=True):
            a,b,c,d=st.columns([.55,.8,3.2,1.5],vertical_alignment='center');a.markdown('**#'+str(i)+'**')
            with b:photo=render_photo(p['Player'],p['Club'],width=54)
            with c:
                st.markdown('**'+p['Player']+'**');st.caption(p['Club']);render_credit(photo)
            d.metric('Full-match clean sheets',p['Full-match clean sheets'])
    st.caption(snap['method'])
