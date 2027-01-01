"""Original MatchLab identity. No external crests, images or marks."""
import html, hashlib

ABBR={'Arsenal':'ARS','Aston Villa':'AVL','Bournemouth':'BOU','Brentford':'BRE','Brighton & Hove Albion':'BHA','Chelsea':'CHE','Coventry City':'COV','Crystal Palace':'CRY','Everton':'EVE','Fulham':'FUL','Hull City':'HUL','Ipswich Town':'IPS','Leeds United':'LEE','Liverpool':'LIV','Manchester City':'MCI','Manchester United':'MUN','Newcastle United':'NEW','Nottingham Forest':'NFO','Sunderland':'SUN','Tottenham Hotspur':'TOT','West Ham United':'WHU','Wolverhampton Wanderers':'WOL'}
PALETTE=['#44245e','#285c74','#38736d','#70465e','#545c83','#8a4f3d','#57567e']

# Newly created text shields, not official club crests; colors are generic visual identity cues.
CLUB_COLORS={'Arsenal':('#b52335','#f6f4ef'),'Aston Villa':('#692d4a','#aad5e9'),'Bournemouth':('#a92438','#f7f4ef'),'Brentford':('#b72b3c','#f4d16e'),'Brighton & Hove Albion':('#245bb2','#fff'),'Chelsea':('#17438d','#fff'),'Coventry City':('#287aa3','#fff'),'Crystal Palace':('#234e9b','#f0a8aa'),'Everton':('#214caa','#fff'),'Fulham':('#27272d','#fff'),'Hull City':('#ad6c11','#151515'),'Ipswich Town':('#24559e','#fff'),'Leeds United':('#e5cb44','#1b2c57'),'Liverpool':('#a42438','#f5e6cc'),'Manchester City':('#83c8e8','#19334c'),'Manchester United':('#b3243d','#fff'),'Newcastle United':('#27292c','#fff'),'Nottingham Forest':('#ac263d','#fff'),'Sunderland':('#b52c43','#fff'),'Tottenham Hotspur':('#202a51','#fff'),'West Ham United':('#6a3454','#b5e2f1'),'Wolverhampton Wanderers':('#dbab28','#17242d')}

def badge(club, size=30):
    label=ABBR.get(club, ''.join(v[0] for v in club.split() if v)[:3].upper())
    colour,ink=CLUB_COLORS.get(club,(PALETTE[int(hashlib.sha256(club.encode()).hexdigest()[:4],16)%len(PALETTE)],'#fff'))
    return f'<span title="Original text shield for {html.escape(club,quote=True)}; not an official crest" style="display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;width:{size}px;height:{size+3}px;background:{colour};color:{ink}!important;font:850 {max(9,size//3)}px/1 sans-serif;letter-spacing:-.4px;clip-path:polygon(50% 0%,97% 12%,91% 72%,50% 100%,9% 72%,3% 12%);box-shadow:inset 0 0 0 1px #ffffff88;vertical-align:middle;margin-right:7px;padding-bottom:2px">{html.escape(label)}</span>'

def fixture_cards(matches):
    from open_data import result_text
    items=[]
    for r in matches:
        home,away=html.escape(r['home']),html.escape(r['away'])
        items.append(f'<div style="display:grid;grid-template-columns:1fr minmax(80px,auto) 1fr;align-items:center;gap:6px;padding:8px 10px;border:1px solid #e6dfe9;border-radius:9px;background:white;margin:5px 0;font-size:13px"><div style="display:flex;align-items:center;gap:3px">{badge(r["home"],26)}<b>{home}</b></div><div style="text-align:center"><b>{html.escape(result_text(r))}</b><br><small>{html.escape(r["date"] or "")}</small></div><div style="display:flex;justify-content:flex-end;align-items:center;gap:3px"><b>{away}</b>{badge(r["away"],26)}</div></div>')
    return ''.join(items)

def club_heading(club, size=44):
    return f'<div style="display:flex;align-items:center;gap:6px;margin:8px 0;color:#310b3e;font-weight:750;font-size:20px">{badge(club,size)}<span>{html.escape(club)}</span></div>'

def brand():
    # Original football crest: gold edged shield, stylized M and a field/analytics baseline.
    import base64
    svg="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 72"><path d="M32 2 58 12 55 42C52 55 42 64 32 70 22 64 12 55 9 42L6 12Z" fill="#140e26" stroke="#dfc283" stroke-width="2.2"/><path d="M32 7 53 15 50 41C48 52 39 61 32 65 24 61 16 52 14 41L11 15Z" fill="#32204e" stroke="#87729c" stroke-width=".9"/><path d="M17 43V22L32 35 47 22V43M32 35V45" fill="none" stroke="#f9f5ed" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 49h24M25 54h14" stroke="#dfc283" stroke-width="1.7" stroke-linecap="round"/><path d="M18 16l6-3 8 4 8-4 6 3" stroke="#dfc283" stroke-width="1.5" fill="none" stroke-linecap="round"/><circle cx="32" cy="58" r="2" fill="#dfc283"/></svg>"""
    img='data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
    return f'<div style="display:flex;align-items:center;gap:12px;margin:4px 0 13px"><img src="{img}" alt="MatchLab original shield crest" width="54" height="61" style="flex-shrink:0"/><div><b style="font-size:23px;line-height:1.1;letter-spacing:-.8px">MATCHLAB<span style="color:#dfc283!important">.</span></b><br><small style="font-size:10px;letter-spacing:1.6px">FOOTBALL INTELLIGENCE</small></div></div>'

def favicon_path():
    from pathlib import Path
    return str(Path(__file__).with_name("matchlab_icon.png"))
