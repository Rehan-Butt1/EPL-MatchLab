"""Additional team-level MatchLab analysis using only OpenFootball public-domain records."""
import html
from branding import badge,club_heading,fixture_cards,team_frame
from urllib.parse import urlencode
from math import exp,factorial
import numpy as np
import pandas as pd
import streamlit as st
from open_data import CURRENT,YEARS,LABELS,table,form,result_text
def df_matches(rs):
    return pd.DataFrame([{'Date':r['date'],'Round':r['round'],'Home':r['home'],'Away':r['away'],'Score / status':result_text(r)} for r in rs])
def summary(rows,club):
    rec=[r for r in rows if r['status']=='Completed' and club in (r['home'],r['away'])]
    pairs=[(r['hg'],r['ag']) if r['home']==club else (r['ag'],r['hg']) for r in rec]
    n=len(pairs);gf=sum(g for g,a in pairs);ga=sum(a for g,a in pairs)
    w=sum(g>a for g,a in pairs);d=sum(g==a for g,a in pairs)
    played=sum(r['status']!='Upcoming' and club in (r['home'],r['away']) for r in rows)
    return {'Club':club,'Reported played':n,'Past scheduled':played,'Coverage %':round(n/max(1,played)*100,1),'Wins':w,'Draws':d,'Losses':n-w-d,'Goals for':gf,'Goals against':ga,'Goal difference':gf-ga,'Points':3*w+d,'PPG':round((3*w+d)/n,2) if n else None,'GF per match':round(gf/n,2) if n else None,'GA per match':round(ga/n,2) if n else None,'Clean sheets':sum(a==0 for g,a in pairs),'Clean sheet %':round(sum(a==0 for g,a in pairs)/n*100,1) if n else None,'Recent form':' '.join(form(rows,club))}
def known(rows,club=None):
    return sorted([r for r in rows if r['status']=='Completed' and (club is None or club in (r['home'],r['away']))],key=lambda r:r['date'] or '',reverse=True)
def head_to_head(rows,a,b):
    return [r for r in known(rows) if {r['home'],r['away']}=={a,b}]
def scoreline(rows,match,prob,limit=14):
    """Poisson shape conditioned on the fitted classifier H/D/A probabilities."""
    rec=[r for r in known(rows) if r['date']<match['date']]
    if not rec:raise ValueError('No prior results')
    n=len(rec);lh=sum(r['hg'] for r in rec)/n;la=sum(r['ag'] for r in rec)/n
    h=[r for r in rec if r['home']==match['home']][:10]
    a=[r for r in rec if r['away']==match['away']][:10]
    def shrink(rs,key,base):return (sum(r[key] for r in rs)+4*base)/(len(rs)+4)
    mh=max(.15,min(5,shrink(h,'hg',lh)*shrink(a,'hg',lh)/max(lh,.1)))
    ma=max(.15,min(5,shrink(a,'ag',la)*shrink(h,'ag',la)/max(la,.1)))
    raw=np.outer([exp(-mh)*mh**k/factorial(k) for k in range(limit+1)],[exp(-ma)*ma**k/factorial(k) for k in range(limit+1)])
    i,j=np.indices(raw.shape);p=np.array(prob,dtype=float)
    if len(p)!=3 or not np.isclose(p.sum(),1):raise ValueError('Invalid probabilities')
    grid=np.zeros_like(raw)
    for mask,v in zip([i>j,i==j,i<j],p):grid[mask]=raw[mask]/raw[mask].sum()*v
    assert np.isclose(grid.sum(),1)
    best=sorted(((float(grid[x,y]),x,y) for x in range(limit+1) for y in range(limit+1)),reverse=True)[:8]
    return {'top':[{'Scoreline':f'{x}-{y}','Probability':v} for v,x,y in best],'mean_h':float((grid*i).sum()),'mean_a':float((grid*j).sum()),'lambda_h':mh,'lambda_a':ma,'sample_h':len(h),'sample_a':len(a),'outcomes':[float(grid[i>j].sum()),float(grid[i==j].sum()),float(grid[i<j].sum())]}
def label(r):return f"{r['round']} | {r['date']} | {r['home']} vs {r['away']}"
def outcome_strip(m,prob):
    c=st.columns(3)
    for col,l,p in zip(c,[m['home']+' win','Draw',m['away']+' win'],prob):col.metric(l,f'{p:.1%}')
def prematch(data,fit,rows,go):
    st.subheader('Pre-match intelligence')
    upcoming={r['id']:r for r in rows if r['status']=='Upcoming'}
    if not upcoming:st.info('No upcoming fixtures listed.');return
    if st.session_state.get('prematch_selection') not in upcoming:st.session_state['prematch_selection']=next(iter(upcoming))
    fid=st.selectbox('Choose upcoming fixture',list(upcoming),format_func=lambda i:label(upcoming[i]),key='prematch_selection')
    m=upcoming[fid];p=fit['forecasts'][fid]
    h,a=m['home'],m['away']
    x,y=st.columns(2)
    x.markdown(club_heading(h),unsafe_allow_html=True);y.markdown(club_heading(a),unsafe_allow_html=True)
    x.button('Open '+h+' club',on_click=go,args=('Club Hub',None,h),key='prematch_home')
    y.button('Open '+a+' club',on_click=go,args=('Club Hub',None,a),key='prematch_away')
    outcome_strip(m,p)
    score=scoreline(data['rows'],m,p)
    c1,c2,c3=st.columns(3)
    c1.metric('Most likely exact score',score['top'][0]['Scoreline'])
    c2.metric(h+' model goals',f"{score['mean_h']:.2f}")
    c3.metric(a+' model goals',f"{score['mean_a']:.2f}")
    q=pd.DataFrame(score['top']);q['Probability']=q.Probability.map(lambda x:f'{x:.1%}')
    team_frame(q,hide_index=True,width='stretch')
    st.caption(f"Exact-score probabilities use smoothed prior home/away scoring rates ({score['sample_h']} home and {score['sample_a']} away known matches), then normalize each win/draw/loss region to match the classifier. These are model-derived goals, not provider-measured xG.")
    st.subheader('Team form and matchup')
    sm=[summary(rows,c) for c in (h,a)]
    team_frame(pd.DataFrame(sm)[['Club','Reported played','Coverage %','PPG','GF per match','GA per match','Recent form']],hide_index=True,width='stretch')
    last=head_to_head(data['rows'],h,a)
    st.subheader('Recent available head-to-head')
    if last:st.markdown(fixture_cards(last[:8]),unsafe_allow_html=True)
    else:st.info('No prior head-to-head results available in the source.')
    st.caption('Unreported games are not treated as wins, losses or draws. Form and model inputs are based on known data only.')
def match_details(rows,go):
    st.subheader('Fixture and result centre')
    filtered=st.radio('Match state',['Upcoming','Completed','All','Score not yet reported'],horizontal=True,key='detail_filter')
    opts={r['id']:r for r in sorted(rows,key=lambda r:(r['date'] or '',r['time'] or ''),reverse=filtered=='Completed')}
    opts={k:v for k,v in opts.items() if filtered=='All' or v['status']==filtered}
    if not opts:st.info('No fixtures in this selection.');return
    st.caption(f'{len(opts)} fixtures available in this selection. Select any match; confirmed XIs appear when officially supplied.')
    if st.session_state.get('detail_selection') not in opts:st.session_state['detail_selection']=next(iter(opts))
    mid=st.selectbox('Select fixture',list(opts),format_func=lambda i:label(opts[i]),key='detail_selection')
    m=opts[mid];h,a=m['home'],m['away']
    x,y,z=st.columns([2,1,2]);x.markdown(club_heading(h),unsafe_allow_html=True);z.markdown(club_heading(a),unsafe_allow_html=True);y.markdown('### '+(result_text(m) if m['status']=='Completed' else 'VS'))
    x.button('Club: '+h,on_click=go,args=('Club Hub',None,h),key='detail_home');z.button('Club: '+a,on_click=go,args=('Club Hub',None,a),key='detail_away')
    st.caption(f"{m['round']} | {m['date']} {m.get('time') or 'TBC'} local listed kickoff | {m['status']}")
    if m['status']=='Upcoming':
        st.button('Open pre-match analysis',on_click=go,args=('Pre-match analysis',mid,None),type='primary')
    elif m['status']=='Completed':
        x,y=st.columns(2);x.metric('Full-time goals',f"{m['hg']} - {m['ag']}");y.metric('Total match goals',m['hg']+m['ag'])
        ht=(m.get('ht_home'),m.get('ht_away'))
        if all(v is not None for v in ht) and ht[0]<=m['hg'] and ht[1]<=m['ag']:
            r=pd.DataFrame([{'Period':'First half',h:ht[0],a:ht[1]},{'Period':'Second half',h:m['hg']-ht[0],a:m['ag']-ht[1]}]).set_index('Period')
            st.bar_chart(r,height=240)
            st.caption(f"Half-time: {ht[0]}-{ht[1]}. Second-half goals are calculated from reported HT/FT scores.")
        else:st.info('Half-time score is not available in this source for this fixture.')
        known_rs=known(rows)
        avg=sum(r['hg']+r['ag'] for r in known_rs)/max(1,len(known_rs))
        st.metric('Known season average total goals',f'{avg:.2f}',delta=f"{m['hg']+m['ag']-avg:+.2f} match vs known average")
    else:st.info('This fixture date has passed, but the open-data source has not reported a final score. No score or match clock is fabricated.')
    from sportscore_ui import detail_panel
    detail_panel(m)
def compare(data,rows,clubs,go):
    st.subheader('Club comparison')
    a,b=st.columns(2)
    h=a.selectbox('Club A',clubs,key='compare_a');away=b.selectbox('Club B',[c for c in clubs if c!=h],key='compare_b')
    a.markdown(club_heading(h,36),unsafe_allow_html=True);b.markdown(club_heading(away,36),unsafe_allow_html=True)
    sm=[summary(rows,c) for c in (h,away)]
    team_frame(pd.DataFrame(sm),hide_index=True,width='stretch')
    chart=pd.DataFrame(sm)[['Club','PPG','GF per match','GA per match']].set_index('Club')
    st.bar_chart(chart,height=240)
    a.button('Open '+h+' hub',on_click=go,args=('Club Hub',None,h),key='comp_h');b.button('Open '+away+' hub',on_click=go,args=('Club Hub',None,away),key='comp_a')
    last=head_to_head(data['rows'],h,away);st.subheader('Known head-to-head')
    if last:st.markdown(fixture_cards(last[:12]),unsafe_allow_html=True)
    else:st.info('No prior reported head-to-head results.')
    st.caption('Per-match rates help distinguish club performance from uneven match coverage. Current data comes from the active free source; historical results come from OpenFootball.')
def compact_table(rows,go,provider_table=None):
    t=provider_table or table(rows)
    counts={r['Club']:summary(rows,r['Club']) for r in t}
    out=['<div style="overflow-x:auto"><table style="border-collapse:collapse;width:100%;font-size:12px;background:white"><thead><tr style="background:#310b3e;color:white">']
    cols=['#','Club','P','W','D','L','GF','GA','GD','PTS','Known form','Coverage']
    out+=['<th style="padding:7px;text-align:left">'+c+'</th>' for c in cols];out.append('</tr></thead><tbody>')
    for i,r in enumerate(t,1):
        c=r['Club'];q=counts[c];name=html.escape(c);link='?'+urlencode({'view':'club','club':c})
        vals=[i,f'<a style="text-decoration:none;font-weight:bold;color:#54147a" target="_self" href="{html.escape(link)}">{badge(c,26)}{name}</a>',r['P'],r['W'],r['D'],r['L'],r['GF'],r['GA'],r['GD'],f"<b>{r['Pts']}</b>",html.escape(q['Recent form']),str(q['Coverage %'])+'%']
        style='background:#f7f1fb' if i%2==0 else 'background:white'
        separator={4:'#2876c8',5:'#d68124',6:'#289a70',17:'#d94852'}.get(i,'#ece3f1');thickness=2 if i in (4,5,6,17) else 1
        out.append(f'<tr style="{style};border-bottom:{thickness}px solid {separator}">')
        out.extend('<td style="padding:6px">'+str(v)+'</td>' for v in vals);out.append('</tr>')
    out.append('</tbody></table></div>')
    st.markdown(''.join(out),unsafe_allow_html=True)
    st.caption('Original club-name monograms. Blue: top four; orange/green: provisional European places; red: bottom three. Final European allocation depends on applicable rules and cup results.')
    club=st.selectbox('Open a club from the table',[r['Club'] for r in t],key='table_club')
    st.button('Open selected club',on_click=go,args=('Club Hub',None,club))
def awards(data,current_rows,go):
    st.subheader('Season awards and team leaderboards')
    season=st.selectbox('Choose season',list(reversed(YEARS)),key='awards_season')
    if season!=CURRENT:
        from historical_awards import render
        render(season)
    rows=[r for r in data['rows'] if r['season']==season];clubs=sorted({r[k] for r in rows for k in ('home','away')});s=[summary(rows,c) for c in clubs]
    past=[r for r in rows if r['status']=='Score not yet reported']
    st.caption(f"{sum(r['status']=='Completed' for r in rows)}/380 reported final scores. Awards below are calculated team-stat leaders from the known data, not league/player awards.")
    if past:st.warning('Incomplete season coverage: club rankings are provisional and may change when missing scores arrive.')
    c=st.columns(3)
    attack=max(s,key=lambda v:v['GF per match'] if v['GF per match'] is not None else -1)
    defence=min([v for v in s if v['GA per match'] is not None],key=lambda v:v['GA per match'])
    clean=max(s,key=lambda v:v['Clean sheet %'] if v['Clean sheet %'] is not None else -1)
    for col,team in zip(c,(attack,defence,clean)):col.markdown(club_heading(team['Club'],30),unsafe_allow_html=True)
    c[0].metric('Best scoring rate',attack['Club'],f"{attack['GF per match']} goals/match")
    c[1].metric('Lowest conceded rate',defence['Club'],f"{defence['GA per match']} goals/match")
    c[2].metric('Best clean-sheet rate',clean['Club'],f"{clean['Clean sheet %']}%")
    if season==CURRENT:
        for i,(col,x) in enumerate(zip(c,(attack,defence,clean))):col.button('Open club',on_click=go,args=('Club Hub',None,x['Club']),key='award_'+str(i))
    team_frame(pd.DataFrame(s).sort_values(['PPG','GF per match'],ascending=False)[['Club','Reported played','Coverage %','Points','PPG','GF per match','GA per match','Clean sheets','Clean sheet %']],hide_index=True,width='stretch')
    st.caption('Team-stat awards are independent calculated leaders. Player goals and assists appear below for the current season when available; position-based XI and match ratings are not guessed.')
def season_dashboard(data,rows):
    st.subheader('Season trends')
    season=st.selectbox('Explore season',list(reversed(YEARS)),key='dashboard_season')
    q=[r for r in data['rows'] if r['season']==season and r['status']=='Completed']
    if not q:st.info('No reported finals for this season.');return
    total=sum(r['hg']+r['ag'] for r in q);home=sum(r['hg']>r['ag'] for r in q);draw=sum(r['hg']==r['ag'] for r in q);away=len(q)-home-draw
    a,b,c,d=st.columns(4);a.metric('Reported finals',len(q));b.metric('Total goals',total);c.metric('Goals per game',f'{total/len(q):.2f}');d.metric('Home win frequency',f'{home/len(q):.1%}')
    result=pd.DataFrame({'Outcome':['Home wins','Draws','Away wins'],'Matches':[home,draw,away]}).set_index('Outcome');st.bar_chart(result,height=240)
    stats=pd.DataFrame([{'Matchday':int(r['round'].split()[-1]),'Goals':r['hg']+r['ag'],'Reported matches':1} for r in q]).groupby('Matchday').sum().sort_index()
    st.subheader('Reported goals by matchday');st.line_chart(stats,height=220)
    st.caption('Only actual reported results enter these trends. Missing matchdays appear absent; their goals are not assumed zero.')
def unavailable(kind):
    st.subheader(kind)
    st.info('No licensed structured injury/medical feed is currently connected. Do not infer injuries from absence in a lineup.')
    st.markdown('### Official current-season availability news')
    st.link_button('Premier League injury news - all 20 clubs','https://www.premierleague.com/en/latest-player-injuries')
    st.link_button('Official club-by-club updates and team news','https://www.premierleague.com/en/news/4450606/latest-premier-league-player-injuries-club-by-club-news/')
    st.caption('These links open the current source reports. MatchLab does not republish protected injury content or invent a return date.')
    st.markdown('### Optional free absence data feed')
    st.markdown('[Big Balls Sports Data: Premier League absences](https://bigballsdata.com/premier-league-injury-api) - possible zero-cost feed; it records missed matches and reasons, not a comprehensive current medical report. An operator API key and separate validation are required.')
    st.caption('No paid subscription, credential, or medical claim is added automatically.')
