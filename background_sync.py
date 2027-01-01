'''Background-derived SportScore status, without retaining raw provider records.'''
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys

BASE = 'https://sportscore.com/api/v1/'
LEAGUE = 'english-premier-league'
UK = ZoneInfo('Europe/London')

def fetch(endpoint, params):
    url = BASE + endpoint + '/?' + urlencode(params)
    req = Request(url, headers={'User-Agent': 'EPL-MatchLab educational dashboard/1.0'})
    with urlopen(req, timeout=20) as response:
        data = json.loads(response.read(4_000_000))
    if not isinstance(data, dict):
        raise ValueError('Unexpected provider response')
    return data

def compact_hash(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(',', ':')).encode()).hexdigest()

def collect(now, get=fetch):
    day = now.astimezone(UK).date()
    fixture_signatures = []
    counts = {}
    seen = set()
    for d in (day-timedelta(days=1), day):
        data = get('fixtures', {'sport':'football', 'date':d.isoformat(), 'competition':LEAGUE})
        matches = data.get('matches')
        if not isinstance(matches, list):
            raise ValueError('Invalid fixture response')
        for m in matches:
            if m.get('competition_slug') != LEAGUE:
                continue
            identifier = m.get('url')
            if not identifier or identifier in seen:
                continue
            seen.add(identifier)
            status = str(m.get('status') or 'unknown')
            counts[status] = counts.get(status,0) + 1
            fixture_signatures.append((identifier,status,m.get('home_score'),m.get('away_score'),m.get('live_minute')))
    rows = get('standings', {'sport':'football', 'slug':LEAGUE}).get('tables',[{}])[0].get('rows',[])
    if len(rows)!=20 or len({r.get('pos') for r in rows})!=20:
        raise ValueError('Incomplete league table')
    games = 0
    table_signatures = []
    for r in rows:
        ints = [r.get(k) for k in ('p','w','d','l','gf','ga','gd','pts')]
        if any(not isinstance(x,int) or isinstance(x,bool) for x in ints) or ints[0]!=sum(ints[1:4]) or ints[6]!=ints[4]-ints[5]:
            raise ValueError('Invalid league table')
        games += ints[0]
        table_signatures.append((r.get('pos'),r.get('team_slug') or r.get('team'),*ints))
    if games%2:
        raise ValueError('Unpaired match total')
    leader_signatures = []
    for stat in ('goals','assists'):
        result = get('topscorers', {'sport':'football','slug':LEAGUE,'stat':stat})
        if result.get('stat_type')!=stat or not isinstance(result.get('scorers'),list) or not result['scorers']:
            raise ValueError('Missing leader snapshot')
        leader_signatures.append((stat, [(r.get('player'),r.get('team'),r.get(stat)) for r in result['scorers'][:10]]))
    fingerprint = compact_hash([sorted(fixture_signatures,key=lambda x:x[0]),sorted(table_signatures,key=lambda x:x[0]),leader_signatures])
    return {'schema':1,'source':'SportScore','source_url':'https://sportscore.com/','checked_at':now.astimezone(timezone.utc).isoformat(timespec='seconds'),
            'fixture_window_uk':[str(day-timedelta(days=1)),str(day)],'fixture_status_counts':counts,
            'table_completed_matches':games//2,'clubs':20,'leaderboards_verified':True,'fingerprint':fingerprint}

def publish(path, now=None, get=fetch):
    now = now or datetime.now(timezone.utc)
    data = collect(now,get)
    if path.exists():
        previous=json.loads(path.read_text(encoding='utf-8'))
        if previous.get('fingerprint')==data['fingerprint']:
            prev=datetime.fromisoformat(previous['checked_at'])
            if now-prev<timedelta(minutes=30):
                return False
    path.parent.mkdir(parents=True, exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    os.replace(temp,path)
    return True

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    try:
        changed=publish(args.output)
    except Exception as exc:
        # Never print provider payloads, URLs with credentials or local data.
        print('Background poll unsuccessful; previous verified summary preserved ('+type(exc).__name__+').',file=sys.stderr)
        raise SystemExit(1)
    print('Verified summary updated.' if changed else 'No material change; heartbeat not yet due.')
