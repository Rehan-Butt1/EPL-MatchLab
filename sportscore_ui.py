"""Source-attributed match, squad and player-leader views. No images or raw provider payloads."""
import html
from branding import club_heading, badge, team_frame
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
        st.info('Awaiting confirmed starting lineups. The current published squads are shown below, not predicted starting elevens.')
        squad_preview(d['home'],d['away'])
        return
    st.caption('Provider-confirmed starting XIs; role bands are a visual summary, not measured tactical coordinates.')
    x,y=st.columns(2)
    for col,side in [(x,'home'),(y,'away')]:
        with col:
            st.markdown(club_heading(labels(d,side),32),unsafe_allow_html=True)
            st.caption(l[side+'_formation'] or 'Formation not supplied')
            from photos import lookup_photo,render_credit
            rows=l[side+'_xi'];pitch=[];credits=[]
            def player_tile(p):
                rec=lookup_photo(p['Player'],labels(d,side));name=html.escape(p['Player']);initials=''.join(n[0] for n in p['Player'].split() if n)[:2].upper()
                if rec:
                    credits.append(rec);visual=f'<img src="{html.escape(rec["url"],quote=True)}" alt="{name}" style="display:block;width:38px;height:38px;object-fit:contain;border-radius:6px;margin:0 auto 3px;background:white"/>'
                else:visual=f'<span style="display:block;width:35px;height:35px;border-radius:50%;margin:0 auto 3px;background:#d4e9d4;color:#345b3b;font-size:13px;font-weight:bold;line-height:35px" title="No verified reusable photo">{html.escape(initials)}</span>'
                events=player_row(p,d,side).get('Events','')
                return '<div style="background:#eaf7ec;color:#16351b;border-radius:8px;padding:5px;font-size:10px;min-width:43px;text-align:center;max-width:102px">'+visual+'<b>'+html.escape(str(p['No.'] or ''))+'</b><br>'+name+('<br><small>'+html.escape(events)+'</small>' if events else '')+'</div>'
            for role in ('F','M','D','G'):
                r=[p for p in rows if p['Position']==role]
                if not r:continue
                pitch.append('<div style="display:flex;justify-content:center;gap:4px;margin:5px 0">'+''.join(player_tile(p) for p in r)+'</div>')
            if pitch:st.markdown('<div style="background:#177045;padding:8px;border-radius:9px;border:2px solid #bad8c4">'+''.join(pitch)+'</div>',unsafe_allow_html=True)
            st.caption('Photographs only where independently verified reusable; initials otherwise.')
            for rec in credits:render_credit(rec)
            team_frame(pd.DataFrame([player_row(p,d,side) for p in rows]),hide_index=True,width='stretch')
            st.markdown('**Bench ('+str(len(l[side+'_subs']))+')**')
            bench=l[side+'_subs']
            if bench:
                team_frame(pd.DataFrame([player_row(p,d,side) for p in bench]),hide_index=True,width='stretch')
                from photos import render_photo
                for i in range(0,len(bench),3):
                    for bcol,player in zip(st.columns(3),bench[i:i+3]):
                        with bcol:
                            rec=render_photo(player['Player'],labels(d,side),width=42)
                            st.caption(player['Player']);render_credit(rec)
            else:st.caption('Bench not supplied.')
@st.fragment(run_every="120s")
def detail_panel(row):
    attribution()
    try:d=for_fixture(row)
    except Exception:
        st.info('Confirmed match details are not available from the source yet. Current published squads below are not confirmed lineups.')
        if row.get('status')=='Upcoming':squad_preview(row['home'],row['away'])
        return None
    st.subheader('SportScore match intelligence')
    if d['status']=='finished' and d['hg'] is not None and d['ag'] is not None:
        a,b,c=st.columns(3);a.metric(d['home'],d['hg']);b.metric('Full time',f"{d['hg']}-{d['ag']}");c.metric(d['away'],d['ag'])
        if row['status']=='Completed' and (row['hg'],row['ag'])!=(d['hg'],d['ag']):st.warning('SportScore final score differs from the existing results feed; the two sources are not silently reconciled.')
    elif d.get('minute'):
        a,b,c=st.columns(3);a.metric(d['home'],d['hg'] if d['hg'] is not None else '-');b.metric('Live minute',d['minute']);c.metric(d['away'],d['ag'] if d['ag'] is not None else '-')
        st.caption('Provider live clock and score; refreshes every 120 seconds.')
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
            team_frame(pd.DataFrame(r),hide_index=True,width='stretch')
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
    st.markdown(club_heading(club,34),unsafe_allow_html=True)
    st.subheader('Published squad')
    st.caption(f'{len(r)} source-listed players; roster, not a confirmed starting XI.')
    team_frame(pd.DataFrame(r),hide_index=True,width='stretch')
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
@st.fragment(run_every="120s")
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
                            st.markdown(club_heading(player['Club'],25),unsafe_allow_html=True)
                            render_credit(photo)
                        c1='Goals' if stat=='goals' else 'Assists'
                        d.metric(c1,player[c1])
                        e.caption('Matches: '+str(player['Matches'])+' | Min: '+str(player['Minutes']))
                st.caption('Licensed editorial reference photos show the same verified footballer, sometimes in a previous kit; not current club endorsement. Missing portraits are intentionally not guessed.')
            else:st.info('The provider has not supplied this leaderboard.')
    with t[2]:
        goalkeeper_panel(rows)
    st.caption('Goals and assists refresh every two minutes while this panel is active; goalkeeper totals update after newly completed results are verified.')
    st.caption('Current-season provider leaders, not official award selections. Match-by-match credited-assist detail, individual match ratings and a complete position-based Team of the Season XI are not guaranteed by this source; none are fabricated.')
def live_panel():
    attribution()
    @st.fragment(run_every='90s')
    def pulse():
        try:r=live()
        except Exception:st.warning('Live provider is temporarily unavailable.');return
        if r:
            for m in r:
                st.markdown(club_heading(m['home'],28)+club_heading(m['away'],28),unsafe_allow_html=True)
                st.write(f"{m['hg']}-{m['ag']}" if m['hg'] is not None and m['ag'] is not None else m['status_text'])
                if m['minute']:st.caption(m['minute']+' | provider live clock')
        else:st.info('No Premier League matches currently reported live.')
        day=datetime.now(ZoneInfo('Europe/London')).strftime('%Y-%m-%d')
        try:today=fixtures_day(day)
        except Exception:today=[]
        if today:
            st.subheader("Today's reported fixtures")
            team_frame(pd.DataFrame([{'Home':m['home'],'Away':m['away'],'Kickoff':m['time'],'Status':m['status_text'],'Score':f"{m['hg']}-{m['ag']}" if m['hg'] is not None and m['ag'] is not None else ''} for m in today]),hide_index=True,width='stretch')
        st.caption('Refreshes every 90 seconds while the page is active; provider updates can lag. Open Match details for a selected fixture to see updated events and lineups.')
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
                st.markdown('**'+p['Player']+'**');st.markdown(club_heading(p['Club'],25),unsafe_allow_html=True);render_credit(photo)
            d.metric('Full-match clean sheets',p['Full-match clean sheets'])
    st.caption(snap['method'])


@st.fragment(run_every='90s')
def provisional_live_table(rows,base_table=None):
    from open_data import table
    try:active=live()
    except Exception:st.caption('Live provisional standings source unavailable.');return
    if not active:return
    if any(r['status']=='Score not yet reported' and all(not (key(r['home'])==key(m['home']) and key(r['away'])==key(m['away'])) for m in active) for r in rows):
        st.caption('Provisional standings are not calculated while unrelated past scores are missing.');return
    finals=[r for r in rows if r['status']=='Completed'];base=base_table or table(rows)
    if sum(r['P'] for r in base)!=2*len(finals):
        st.caption('Provisional standings wait for a confirmed final-results table cutoff.');return
    import copy
    indexed={key(r['Club']):copy.deepcopy(r) for r in base};used=0
    for m in active:
        if m['hg'] is None or m['ag'] is None:continue
        matches=[r for r in rows if key(r['home'])==key(m['home']) and key(r['away'])==key(m['away']) and r['date']==m['date']]
        if len(matches)!=1 or matches[0]['status']=='Completed':continue
        h=indexed.get(key(m['home']));a=indexed.get(key(m['away']))
        if not h or not a:continue
        hg,ag=m['hg'],m['ag']
        for row,gf,ga in ((h,hg,ag),(a,ag,hg)):
            row['P']+=1;row['GF']+=gf;row['GA']+=ga;row['GD']=row['GF']-row['GA']
            if gf>ga:row['W']+=1;row['Pts']+=3
            elif gf==ga:row['D']+=1;row['Pts']+=1
            else:row['L']+=1
        used+=1
    if not used:return
    source=sorted(indexed.values(),key=lambda x:(-x['Pts'],-x['GD'],-x['GF'],x['Club']))
    st.subheader('Provisional live table - if current scores hold')
    st.caption('Independent as-if standings for '+str(used)+' verified in-play fixtures. Not official final points; auto-refresh every 90 seconds.')
    team_frame(pd.DataFrame([{'Rank':i,'Club':r['Club'],'P':r['P'],'W':r['W'],'D':r['D'],'L':r['L'],'GF':r['GF'],'GA':r['GA'],'GD':r['GD'],'Pts':r['Pts']} for i,r in enumerate(source,1)]),hide_index=True,width='stretch')
    attribution()

def squad_preview(home,away):
    from photos import render_photo,render_credit
    for col,club in zip(st.columns(2),(home,away)):
        with col:
            st.markdown(club_heading(club,34),unsafe_allow_html=True)
            try: players=squad(club)
            except Exception:players=[]
            if not players:st.info('Published squad unavailable');continue
            st.caption(f'{len(players)} roster players; not confirmed XI.')
            for i in range(0,len(players),3):
                for cell,player in zip(st.columns(3),players[i:i+3]):
                    with cell:
                        rec=render_photo(player['Player'],club,width=42)
                        st.caption(player['Player']);render_credit(rec)
