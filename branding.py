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
    # Original football crest: gold edged shield, stylized M and a field/analytics baseline.
    import base64
    svg="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 72"><path d="M32 2 58 12 55 42C52 55 42 64 32 70 22 64 12 55 9 42L6 12Z" fill="#140e26" stroke="#dfc283" stroke-width="2.2"/><path d="M32 7 53 15 50 41C48 52 39 61 32 65 24 61 16 52 14 41L11 15Z" fill="#32204e" stroke="#87729c" stroke-width=".9"/><path d="M17 43V22L32 35 47 22V43M32 35V45" fill="none" stroke="#f9f5ed" stroke-width="4.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M20 49h24M25 54h14" stroke="#dfc283" stroke-width="1.7" stroke-linecap="round"/><path d="M18 16l6-3 8 4 8-4 6 3" stroke="#dfc283" stroke-width="1.5" fill="none" stroke-linecap="round"/><circle cx="32" cy="58" r="2" fill="#dfc283"/></svg>"""
    img='data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
    return f'<div style="display:flex;align-items:center;gap:12px;margin:4px 0 13px"><img src="{img}" alt="MatchLab original shield crest" width="54" height="61" style="flex-shrink:0"/><div><b style="font-size:23px;line-height:1.1;letter-spacing:-.8px">MATCHLAB<span style="color:#dfc283!important">.</span></b><br><small style="font-size:10px;letter-spacing:1.6px">FOOTBALL INTELLIGENCE</small></div></div>'

def favicon_path():
    from pathlib import Path
    return str(Path(__file__).with_name("matchlab_icon.png"))
