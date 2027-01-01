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
    # Original geometric mark: a pitch outline, angular M and rising analysis trace.
    import base64
    svg="""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect x="2" y="2" width="60" height="60" rx="15" fill="#110b24" stroke="#b5ff78" stroke-width="1.5"/><rect x="11" y="10" width="42" height="44" rx="7" fill="none" stroke="#a9a5c4" stroke-opacity=".48" stroke-width="1.2"/><path d="M11 32h42M25 10v8h14v-8M25 54v-8h14v8" fill="none" stroke="#a9a5c4" stroke-opacity=".45" stroke-width="1.2"/><circle cx="32" cy="32" r="7" fill="none" stroke="#a9a5c4" stroke-opacity=".35" stroke-width="1.2"/><path d="M18 43V21L32 36 46 21V43" stroke="#b5ff78" stroke-width="4.8" stroke-linejoin="round" stroke-linecap="round" fill="none"/><path d="M38 16l6-3 5 1" stroke="#f76fbc" stroke-width="2" stroke-linecap="round" fill="none"/></svg>"""
    img='data:image/svg+xml;base64,'+base64.b64encode(svg.encode()).decode()
    return f'<div style="display:flex;align-items:center;gap:12px;margin:4px 0 13px"><img src="{img}" alt="MatchLab original pitch analytics monogram" width="54" height="54" style="flex-shrink:0;border-radius:12px"/><div><b style="font-size:23px;line-height:1.1;letter-spacing:-.8px">MATCHLAB<span style="color:#b5ff78!important">.</span></b><br><small style="font-size:10px;letter-spacing:1.6px">FOOTBALL INTELLIGENCE</small></div></div>'

def favicon_path():
    from pathlib import Path
    return str(Path(__file__).with_name("matchlab_icon.png"))
