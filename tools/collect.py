#!/usr/bin/env python3
"""Ask CompSniper once per product for used eBay US sales and keep only the summary in used.json.
usage: collect.py [END_DATE] [slug ...]    key: COMPSNIPER_API_KEY
One request per product, plus up to four second pages for thin samples. Titles, links and sellers are never stored."""
import os, sys, re, json, time, statistics as st, datetime as D, urllib.request, urllib.parse, urllib.error
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,'used.json')
BASE=os.environ.get('COMPSNIPER_BASE','https://api.compsniper.com')
DAYS, MIN = 14, 10   # window length, and the fewest sales worth showing
BAD=r'\b(case|cover|box only|empty box|for parts|parts only|not working|broken|cracked|crack|damaged|read|lot of|bundle of|screen protector|replacement|housing|logic board|motherboard|icloud|locked to|demo|dummy|charger only|keyboard only|as[- ]is|bad esn|blacklisted)\b'
def ph(rel,must,label,no=()): return dict(q=must+' unlocked',must=must.split(),no=['pro','max','plus','mini','air','duo'] if not no else list(no),any=['unlocked'],rel=rel,label=label+', unlocked')
P={
'iphone-13':ph('2021-09-24','iPhone 13 128GB','128GB'),'iphone-14':ph('2022-09-16','iPhone 14 128GB','128GB'),
'iphone-15':ph('2023-09-22','iPhone 15 128GB','128GB'),'iphone-16':ph('2024-09-20','iPhone 16 128GB','128GB'),
'iphone-17':ph('2025-09-19','iPhone 17 256GB','256GB'),'iphone-17e':ph('2026-03-11','iPhone 17e 256GB','256GB'),
'iphone-air':ph('2025-09-19','iPhone Air 256GB','256GB',('pro','max','plus','mini','duo')),
'iphone-18-pro':ph('2026-09-18','iPhone 18 Pro 256GB','256GB',('max','plus','mini','air','duo')),
'iphone-18-pro-max':ph('2026-09-18','iPhone 18 Pro Max 256GB','256GB',('plus','mini','air','duo')),
'iphone-duo':ph('2026-10-23','iPhone Duo 256GB','256GB',('pro','max','plus','mini','air')),
}
def dev(slug,rel,q,must,label,no=(),any_=()): P[slug]=dict(q=q,must=must.split(),no=list(no),any=list(any_),rel=rel,label=label)
IN=lambda n:[f'{n}"',f'{n}-inch',f'{n} inch',f'{n}in',f'{n}”',f'{n}″',f'{n}\'\'',f'{n}.']
dev('ipad-mini','2026-11-06','iPad mini A20 Pro 128GB','iPad mini A20 128GB','128GB')
dev('ipad-11-inch','2025-03-12','iPad A16 128GB','iPad A16 128GB','128GB',('mini','air','pro'))
for n in('11','13'):
    dev(f'ipad-air-{n}-inch','2026-03-11',f'iPad Air {n} M4 128GB','iPad Air M4 128GB','128GB',('pro','mini'),IN(n))
    dev(f'ipad-pro-{n}-inch','2025-10-22',f'iPad Pro {n} M5 256GB','iPad Pro M5 256GB','256GB',('air','mini'),IN(n))
for n in('13','15'): dev(f'macbook-air-{n}-inch','2026-03-11',f'MacBook Air {n} M5','MacBook Air M5','M5, all configurations',('pro','neo'),IN(n))
dev('macbook-neo-13-inch','2026-03-11','MacBook Neo 256GB','MacBook Neo 256GB','256GB')
dev('macbook-pro-14-inch','2026-11-06','MacBook Pro 14 M6','MacBook Pro M6','M6, all configurations',('air','proled','oled'),IN('14'))
for n in('14','16'):
    dev(f'macbook-pro-{n}-inch-mini-led','2026-03-11',f'MacBook Pro {n} M5 Pro','MacBook Pro M5','M5 Pro, all configurations',('air','proled','oled','m5 max'),IN(n)); P[f'macbook-pro-{n}-inch-mini-led']['phrase']='m5 pro'
    dev(f'macbook-pro-proled-xdr-{n}-inch','2026-11-06',f'MacBook Pro PROLED {n}','MacBook Pro PROLED','all configurations',(),IN(n))
dev('imac-24-inch','2026-11-06','iMac M6 24','iMac M6','M6, all configurations')
dev('mac-mini','2026-09-22','Mac mini M6','Mac mini M6','M6, all configurations',('studio',))
dev('mac-studio','2026-09-22','Mac Studio M5 Max','Mac Studio M5 Max','M5 Max, all configurations',('mini','ultra'))

def ok(title,c):
    t=' '+title.lower()+' '; w=set(re.findall(r'[a-z0-9]+',re.sub(r'(\d)\s*(gb|tb)\b',r'\1\2',t)))
    return (all(m.lower() in w for m in c['must']) and not any((n in t) if ' ' in n else (n in w) for n in c['no'])
        and (not c['any'] or any(a in t for a in c['any'])) and c.get('phrase','') in t and not re.search(BAD,t))
EXTRA=[4]  # second pages allowed in one run: 27+4 requests, at most 93 in a month with three runs
def ask(c,a,b,key,page=1):
    q=urllib.parse.urlencode(dict(keyword=c['q'],startDate=a,endDate=b,itemCondition='used',singleUnitOnly='true',relevance='true',sort='quantityAscending',limit=50,page=page))
    r=urllib.request.Request(f'{BASE}/v1/research/sold?{q}',headers={'Authorization':'Bearer '+key,'Accept':'application/json','User-Agent':'price-history-job/1.0'})
    for n in range(3):
        try: return json.load(urllib.request.urlopen(r,timeout=60))
        except urllib.error.HTTPError as e:
            body=e.read(400).decode('utf8','replace')
            if e.code in(429,502,503) and 'quota' not in body and n<2: time.sleep(min(60,int(e.headers.get('Retry-After') or 20))); continue
            raise SystemExit(f'CompSniper answered {e.code}: {body}') if e.code in(401,403) or 'quota' in body else RuntimeError(f'{e.code}: {body}')
def why(rows,c,d):
    """counts only: where rows were lost"""
    k=dict(rows=len(rows),total=d.get('sourceResultCount'),sold=(d.get('totals') or {}).get('totalSold'),noprice=0,must=0,no=0,any=0,bad=0)
    for r in rows:
        t=' '+(r.get('title') or '').lower()+' '; w=set(re.findall(r'[a-z0-9]+',re.sub(r'(\d)\s*(gb|tb)\b',r'\1\2',t)))
        k['noprice']+=not r.get('soldPrice'); k['must']+=not all(m.lower() in w for m in c['must'])
        k['no']+=any((n in t) if ' ' in n else (n in w) for n in c['no']); k['any']+=bool(c['any']) and not any(a in t for a in c['any']); k['bad']+=bool(re.search(BAD,t))
    return k,sorted({type(r.get('soldPrice')).__name__+'/'+str(r.get('recordType'))+'/'+str(r.get('condition')) for r in rows})[:6],(d.get('warnings') or [])[:2]
def summary(rows,c):
    v=[]
    for r in rows:
        p=r.get('soldPrice')
        if isinstance(p,dict): p=p.get('amount',p.get('value'))
        try: p=float(p)
        except (TypeError,ValueError): continue
        if p>0 and ok(r.get('title') or '',c): v.append(p)
    if len(v)<MIN: return len(v),None
    m=st.median(v); v=[p for p in v if m*.4<=p<=m*2]  # drop accessories and typing errors the filters missed
    if len(v)<MIN: return len(v),None
    q=st.quantiles(v,n=4,method='inclusive'); return len(v),[round(x) for x in (st.median(v),q[0],q[2])]
def main():
    key=os.environ.get('COMPSNIPER_API_KEY','').strip()
    if not key: sys.exit('::error::COMPSNIPER_API_KEY is not set')
    args=sys.argv[1:]; end=D.date.fromisoformat(args.pop(0)) if args and re.match(r'\d{4}-',args[0]) else D.datetime.now(D.timezone.utc).date()-D.timedelta(1)
    a=(end-D.timedelta(DAYS-1)).isoformat(); b=end.isoformat(); data=json.load(open(OUT)) if os.path.exists(OUT) else {}
    fail=0; got=0; new={s:(p.get('new') or [[0,0]])[-1][1] for s,p in json.load(open(os.path.join(HERE,'data.json')))['products'].items()}
    for s in args or P:
        c=P[s]
        if a<c['rel']: print(f'{s}: window starts before release, skipped'); continue
        try:
            d=ask(c,a,b,key); rows=d.get('results') or []; n,x=summary(rows,c)
            if not x and d.get('hasNextPage') and EXTRA[0]>0:
                EXTRA[0]-=1; time.sleep(3.2); rows=rows+(ask(c,a,b,key,2).get('results') or []); n,x=summary(rows,c)
        except RuntimeError as e: fail+=1; print(f'::warning::{s}: {e}'); continue
        if x and new.get(s) and 'configurations' not in c['label'] and x[0]>new[s]*1.05: print(f'::warning::{s}: median ${x[0]} is above the new price, not shown'); x=None
        got+=1; print(f'{s}: {n} sales'+(f', median ${x[0]}' if x else ', too few to show')); time.sleep(3.2)
        if not x: print('   ',*why(rows,c,d))
        if x:
            h=[r for r in data.get(s,{}).get('rows',[]) if r['to']!=b]+[{'from':a,'to':b,'median':x[0],'low':x[1],'high':x[2],'sales':n}]
            data[s]={'label':c['label'],'rows':sorted(h,key=lambda r:r['to'])}
    json.dump(data,open(OUT,'w'),indent=1,sort_keys=True); print(f'{got} answered, {fail} failed')
    if fail and not got: sys.exit(1)
if __name__=='__main__': main()
