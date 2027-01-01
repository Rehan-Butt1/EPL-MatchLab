"""Original MatchLab identity. No external crests, images or marks."""
import html, hashlib

ABBR={'Arsenal':'ARS','Aston Villa':'AVL','Bournemouth':'BOU','Brentford':'BRE','Brighton & Hove Albion':'BHA','Chelsea':'CHE','Coventry City':'COV','Crystal Palace':'CRY','Everton':'EVE','Fulham':'FUL','Hull City':'HUL','Ipswich Town':'IPS','Leeds United':'LEE','Liverpool':'LIV','Manchester City':'MCI','Manchester United':'MUN','Newcastle United':'NEW','Nottingham Forest':'NFO','Sunderland':'SUN','Tottenham Hotspur':'TOT','West Ham United':'WHU','Wolverhampton Wanderers':'WOL'}
PALETTE=['#44245e','#285c74','#38736d','#70465e','#545c83','#8a4f3d','#57567e']

def badge(club, size=30):
    label=ABBR.get(club, ''.join(v[0] for v in club.split() if v)[:3].upper())
    colour=PALETTE[int(hashlib.sha256(club.encode()).hexdigest()[:4],16)%len(PALETTE)]
    return f'<span title="Original text monogram for {html.escape(club,quote=True)}" style="display:inline-flex;align-items:center;justify-content:center;flex-shrink:0;width:{size}px;height:{size}px;background:{colour};color:#fff!important;font:800 {max(9,size//3)}px/1 sans-serif;letter-spacing:-.3px;border-radius:8px;box-shadow:0 2px 5px #190b3822;vertical-align:middle;margin-right:7px">{html.escape(label)}</span>'

def club_heading(club, size=44):
    return f'<div style="display:flex;align-items:center;gap:6px;margin:8px 0;color:#310b3e;font-weight:750;font-size:20px">{badge(club,size)}<span>{html.escape(club)}</span></div>'

def brand():
    return '<div style="display:flex;align-items:center;gap:12px;margin:4px 0 13px"><span style="width:48px;height:48px;border-radius:14px;background:#1c102b;border:2px solid #d6ff66;display:flex;align-items:center;justify-content:center;color:#d6ff66!important;font-size:27px;font-weight:900">&#9917;</span><div><b style="font-size:23px;line-height:1.1">MATCHLAB</b><br><small style="font-size:10px;letter-spacing:1.6px">FOOTBALL INTELLIGENCE</small></div></div>'
