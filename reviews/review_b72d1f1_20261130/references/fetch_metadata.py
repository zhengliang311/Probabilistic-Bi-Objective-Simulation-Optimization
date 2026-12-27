"""Retrieve public Crossref candidates for manual bibliography verification."""
import json
import urllib.parse
import urllib.request
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

base = Path(__file__).parent
items = json.loads((base / 'reference_requests.json').read_text(encoding='utf-8'))

def fetch(item):
    dest = base / (item['key'] + '.json')
    if dest.exists():
        return item['key'], 'already retrieved'
    time.sleep(2)
    url = 'https://api.crossref.org/works?' + urllib.parse.urlencode({'query.title': item['title'], 'rows': 2})
    req = urllib.request.Request(url, headers={'User-Agent': 'ManuscriptBibliographyReview/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=35) as response:
            candidates = json.load(response)['message']['items']
        fields = ['title','author','container-title','volume','issue','page','article-number','published','published-print','published-online','DOI','URL','abstract','link','type']
        payload = {'key':item['key'],'query_url':url,'candidates':[{k:c.get(k) for k in fields if k in c} for c in candidates]}
        dest.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
        return item['key'], 'retrieved'
    except Exception as exc:
        return item['key'], str(exc)

with ThreadPoolExecutor(max_workers=1) as pool:
    results = [f.result() for f in as_completed([pool.submit(fetch, i) for i in items])]
(base / 'retrieval_status.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'retrieved':sum(v in ('retrieved','already retrieved') for _,v in results),'total':len(results),'errors':[(k,v) for k,v in results if v not in ('retrieved','already retrieved')]}))
