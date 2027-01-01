'''Read public scheduler heartbeat; no personal information or access token.'''
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import json
import re
import streamlit as st

URL='https://raw.githubusercontent.com/Rehan-Butt1/EPL-MatchLab/matchlab-live/status.json'
@st.cache_data(ttl=120,show_spinner=False)
def latest_background():
    try:
        req=Request(URL+'?check='+str(int(datetime.now(timezone.utc).timestamp()//120)),headers={'User-Agent':'MatchLab background status/1.0','Cache-Control':'no-cache'})
        with urlopen(req,timeout=4) as response:
            data=json.loads(response.read(100_000))
        stamp=datetime.fromisoformat(data['checked_at'])
        if data.get('schema')!=1 or data.get('source')!='SportScore' or stamp.tzinfo is None or stamp>datetime.now(timezone.utc) or not re.fullmatch(r'[0-9a-f]{64}',data['fingerprint']) or data.get('clubs')!=20:
            return None
        return data
    except Exception:
        return None

def background_status():
    data=latest_background()
    if data is None:
        st.caption('Background scheduler: awaiting its first verified publication, or temporarily unavailable.')
        return
    stamp=datetime.fromisoformat(data['checked_at']).astimezone(timezone.utc)
    age=(datetime.now(timezone.utc)-stamp).total_seconds()/60
    state='Verified' if age<=45 else 'Stale / delayed'
    st.caption(f'Independent background check: {state} | {stamp:%Y-%m-%d %H:%M} UTC')
    st.caption(f"League table completed matches: {data.get('table_completed_matches','unknown')}")
    st.markdown('Powered by [SportScore](https://sportscore.com/) | [Background status](https://github.com/Rehan-Butt1/EPL-MatchLab/actions/workflows/matchlab-background.yml)')
    st.caption('Scheduled every 5 minutes, but GitHub may delay runs; unchanged data publishes a heartbeat every 30 minutes. This does not keep the dashboard itself running.')
