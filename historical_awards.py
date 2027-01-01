"""Small factual award-winner archive with primary-source links."""
import streamlit as st
from branding import club_heading
from photos import render_photo, render_credit
WINNERS={
 '2025-26':[
  ('Golden Boot','Erling Haaland','Manchester City',27,'goals','https://www.premierleague.com/en/news/4591856'),
  ('Golden Playmaker','Bruno Fernandes','Manchester United',21,'assists','https://www.premierleague.com/en/news/4591818'),
  ('Golden Glove','David Raya','Arsenal',19,'clean sheets','https://www.premierleague.com/en/news/4604681')],
 '2024-25':[
  ('Golden Boot','Mohamed Salah','Liverpool',29,'goals','https://www.premierleague.com/en/news/4314803'),
  ('Golden Playmaker','Mohamed Salah','Liverpool',18,'assists','https://www.premierleague.com/en/news/4314803'),
  ('Golden Glove (joint)','David Raya','Arsenal',13,'clean sheets','https://www.premierleague.com/en/news/4316253'),
  ('Golden Glove (joint)','Matz Sels','Nottingham Forest',13,'clean sheets','https://www.premierleague.com/en/news/4316253')]
}
def render(season):
    rows=WINNERS.get(season,[])
    if not rows:return
    st.subheader('Official player award winners | '+season)
    cols=st.columns(3)
    for award,name,club,number,metric,url in rows:
        idx=0 if award=='Golden Boot' else 1 if award=='Golden Playmaker' else 2
        with cols[idx]:
            with st.container(border=True):
                st.caption(award)
                st.markdown(club_heading(club,30),unsafe_allow_html=True)
                photo=render_photo(name,club,width=64)
                st.markdown('**'+name+'**')
                st.metric(metric.title(),number)
                render_credit(photo)
                st.markdown('[Official award confirmation]('+url+')')
    st.caption('Historical official winners and totals, rather than a current-season leaderboard. Complete historical top-ten lists are not supplied by the active free player feed.')
