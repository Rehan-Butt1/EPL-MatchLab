"""Curated, source-confirmed Wikimedia portraits; no downloaded or provider-owned imagery."""
from urllib.parse import quote
import unicodedata,re
import streamlit as st
# Identity verified against exact Wikidata P18 footballer item and Commons file/licensing pages.
# The hash directories and preview sizes are the actual preview links checked on those pages.
CC4='https://creativecommons.org/licenses/by-sa/4.0/'
CC3='https://creativecommons.org/licenses/by/3.0/'
BERLIN='Bryan Berlin / WikiPortraits'
# name, current club, Wikidata item, exact Commons file, actual host/hash prefix, author, licence, licence URL, approved original-size link
ROWS=[
('Erling Haaland','Manchester City','Q28967995','Erling Haaland France v Norway 26 June 26-008.jpg','b/ba',BERLIN,'CC BY-SA 4.0',CC4,False),
('Dominic Calvert-Lewin','Leeds United','Q19956709','Dominic Calvert-Lewin 2017.png','9/96','Everton Football Club','CC BY 3.0',CC3,False),
('Harvey Barnes','Newcastle United','Q27974879','Harvey Barnes 2022 (cropped).jpg','5/5c','Pottercomuneo','CC BY-SA 4.0',CC4,False),
('Nicolas Jackson','Aston Villa','Q100144350','Nicolas Jackson France v Senegal 16 June 2026-369 (cropped).jpg','3/35',BERLIN,'CC BY-SA 4.0',CC4,False),
('Jo\u00e3o Pedro','Chelsea','Q64005114','Jo\u00e3o Pedro, 2025 FIFA Club World Cup final (54654843615).jpg','1/1d','DHSgov / Mikaela McGee','Public domain (U.S. federal work)','https://commons.wikimedia.org/wiki/Template:PD-USGov-DHS',True),
('Bruno Fernandes','Manchester United','Q4979316','Bruno Fernandes USMNT v Portugal Mar 31 2026-27 (cropped).jpg','c/c7',BERLIN,'CC BY-SA 4.0',CC4,False),
('Kai Havertz','Arsenal','Q27310755','Kai Havertz Ecuador v Germany 25 June 2026-118.jpg','7/76',BERLIN,'CC BY-SA 4.0',CC4,False),
('Oliver McBurnie','Hull City','Q16239659','McBurnie and PSG superstar (cropped).jpg','6/63','Jimmybib','CC BY-SA 4.0',CC4,True),
('Florian Wirtz','Liverpool','Q94699949','Florian Wirtz Ecuador v Germany 25 June 2026-181 (cropped).jpg','7/70',BERLIN,'CC BY-SA 4.0',CC4,False),
('Maxim De Cuyper','Brighton Hove Albion','Q85928265','Maxim De Cuyper USMNT v Belgium Mar 28 2026-79 (cropped).jpg','d/dc',BERLIN,'CC BY-SA 4.0',CC4,False),
('Josko Gvardiol','Manchester City','Q73400656','Josko Gvardiol Croatia v Portugal 2 July 2026-262.jpg','5/58',BERLIN,'CC BY-SA 4.0',CC4,False),
('Declan Rice','Arsenal','Q30007142','Declan Rice England v Ghana 23 June 2026-150 (cropped).jpg','a/a0',BERLIN,'CC BY-SA 4.0',CC4,False),
('Pascal Gro\u00df','Brighton Hove Albion','Q509489','Pascal Gross Ecuador v Germany 25 June 2026-065.jpg','5/51',BERLIN,'CC BY-SA 4.0',CC4,False),
('Francisco Evanilson','Bournemouth AFC','Q69975567','Evanilson 2024.jpg','e/e2','AFC Bournemouth','CC BY 3.0',CC3,False),
('John McGinn','Aston Villa','Q10547335','John McGinn Scotland v Bolivia 6 June 2026-3.jpg','b/b6',BERLIN,'CC BY-SA 4.0',CC4,False),
('Pedro Neto','Chelsea','Q30036972','Pedro Neto Croatia v Portugal 2 July 2026-113.jpg','6/68',BERLIN,'CC BY-SA 4.0',CC4,False),
]

# Keeper leaders: same verified identity and exact club pair as current derived goalkeeper leaderboard.
ROWS.extend([
('Bart Verbruggen','Brighton & Hove Albion','Q98682558','Bart Verbruggen.png','c/cd','AFC Bournemouth','CC BY 4.0','https://creativecommons.org/licenses/by/4.0/',True),
('Antonin Kinsky','Tottenham Hotspur','Q124647398','Anton\u00edn Kinsk\u00fd 31.10.26.jpg','3/3f','Ecco4k','CC BY 4.0','https://creativecommons.org/licenses/by/4.0/',False),
('David Raya','Arsenal','Q19665907','David Raya Argentina v Spain 19 July 2026-003 (cropped).jpg','8/8a',BERLIN,'CC BY-SA 4.0',CC4,False),
('James Trafford','Leeds United','Q107985608','James Trafford England v Ghana 23 June 2026-027.jpg','1/1d',BERLIN,'CC BY-SA 4.0',CC4,False),
('Caoimhin Kelleher','Brentford','Q64627435','Caoimh\u00edn Kelleher 02082025 (1).jpg','9/91','Timmy96','CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/',False),
('Djordje Petrovi\u0107','Bournemouth','Q98431212','\u0110or\u0111e Petrovi\u0107 27122025 (8).jpg','3/39','Timmy96','CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/',False),
('Konstantinos Tzolakis','Hull City','Q67228775','Konstantinos Tzolakis (cropped), 2023\u201324 UEFA Europa Conference League Quarter-Final game Fenerbah\u00e7e - Olympiacos FC penalty shootout (cropped).jpg','f/f1','Bjelica','CC BY-SA 4.0',CC4,False),
('Robin Roefs','Sunderland','Q122789696','Robin Roefs 05092026 (1).jpg','a/ac','Timmy96','CC0 1.0','https://creativecommons.org/publicdomain/zero/1.0/',False),
('Zion Suzuki','Aston Villa','Q67498669','ZION SUZUKI - JPN vs THA - Friendly Match - 2024.01.01.jpg','7/7b','RuinDig/Yuki Uchida','CC BY 4.0','https://creativecommons.org/licenses/by/4.0/',False),
('Alisson Becker','Liverpool','Q18237361','Alisson Becker Brazil V Morocco 13 June 2026-117 (cropped).jpg','4/4f',BERLIN,'CC BY-SA 4.0',CC4,False),
])

ALIASES={'olimcburnie':'olivermcburnie','evanilson':'franciscoevanilson'}
def normalize(value):
    text=unicodedata.normalize('NFKD',str(value).casefold().replace('đ','dj')).encode('ascii','ignore').decode()
    return re.sub('[^a-z0-9]','',text)
def clubkey(v):
    return normalize(re.sub(r'\b(?:FC|AFC)\b','',str(v),flags=re.I))
def photo_record(row):
    name,club,qid,file,hashpath,author,lic,licurl,original=row
    fn=quote(file.replace(' ','_'),safe='')
    src='https://commons.wikimedia.org/wiki/File:'+fn
    if original:url='https://upload.wikimedia.org/wikipedia/commons/'+hashpath+'/'+fn
    else:url='https://thumb.wikimedia.org/wikipedia/commons/thumb/'+hashpath+'/'+fn+'/250px-'+fn
    return {'player':name,'club':club,'wikidata':'https://www.wikidata.org/wiki/'+qid,'file':file,'source':src,'url':url,'author':author,'license':lic,'license_url':licurl}
def lookup_photo(name,club):
    p=ALIASES.get(normalize(name),normalize(name));c=clubkey(club)
    for row in ROWS:
        if normalize(row[0])==p and clubkey(row[1])==c:return photo_record(row)
    return None
def render_photo(name,club,width=58):
    record=lookup_photo(name,club)
    if record is None:
        st.caption('Photo unavailable');return None
    st.image(record['url'],width=width)
    return record
def render_credit(p):
    if not p:return
    # Keep visible author, license and exact file page alongside the unmodified thumbnail.
    st.caption('Photo: '+p['author']+' | ['+p['license']+']('+p['license_url']+') | [Commons file]('+p['source']+') | [Identity]('+p['wikidata']+')')
