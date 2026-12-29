#!/usr/bin/env python3
"""Rebuild the product pages and the home page pictures of the price-lab repo.
usage: build.py REPO   (pictures must already be in REPO/assets/products)"""
import sys, os, re, json, html, datetime as D
R=sys.argv[1]; HERE=os.path.dirname(os.path.abspath(__file__))
P=json.load(open(os.path.join(HERE,'data.json')))
U=json.load(open(os.path.join(HERE,'used.json'))) if os.path.exists(os.path.join(HERE,'used.json')) else {}
SRC=P['sources']; e=html.escape
usd=lambda n:'$'+format(n,',')
day=lambda s:D.date.fromisoformat(s)
full=lambda s:day(s).strftime('%b ')+str(day(s).day)+day(s).strftime(', %Y')

def chart(rows,W,label,cls):
    """step chart: a price holds until the next dated price, so the line never slopes"""
    H=250; L,Rm,T,B=54,14,30,36
    ds=[day(r[0]).toordinal() for r in rows]; ps=[r[1] for r in rows]
    span=max(ps)-min(ps); step=next(s for s in (20,25,50,100,200,250,500,1000) if s*4>=max(span,40)+s*.6)
    lo=(min(ps)-step//3)//step*step; hi=lo
    while hi<max(ps)+step*.25: hi+=step
    x=lambda d:L+14+(d-ds[0])/max(1,ds[-1]-ds[0])*(W-L-Rm-28); y=lambda p:T+(hi-p)/(hi-lo)*(H-T-B)
    s=''
    for p in range(lo,hi+1,step): s+=f'<line class="g" x1="{L}" x2="{W-Rm}" y1="{y(p):.1f}" y2="{y(p):.1f}"/><text x="{L-8}" y="{y(p)+4:.1f}" text-anchor="end">{usd(p)}</text>'
    a,b=day(rows[0][0]),day(rows[-1][0]); m=[]; c=D.date(a.year+(a.month==12),a.month%12+1,1)
    while c<=b: m.append(c); c=D.date(c.year+(c.month==12),c.month%12+1,1)
    k=max(1,-(-len(m)//max(1,int((W-L)/80))))
    last=-99
    for c in m[::k]:
        X=x(c.toordinal())
        if X<L+20 or X>W-26 or X-last<56: continue
        last=X; s+=f'<line class="g" x1="{X:.1f}" x2="{X:.1f}" y1="{H-B}" y2="{H-B+5}"/><text x="{X:.1f}" y="{H-B+20}" text-anchor="middle">{c.strftime("%b")} ’{c.strftime("%y")}</text>'
    d=f'M{x(ds[0]):.1f} {y(ps[0]):.1f}'+''.join(f'H{x(q):.1f}V{y(p):.1f}' for q,p in zip(ds[1:],ps[1:]))
    s+=f'<path class="l" d="{d}"/>'; used=[]
    for i,(q,p) in enumerate(zip(ds,ps)):
        X,Y=x(q),y(p); down=i and p<ps[i-1]
        s+=f'<circle class="d" cx="{X:.1f}" cy="{Y:.1f}" r="4.5"><title>{full(rows[i][0])}: {usd(p)}</title></circle>'
        if i and p==ps[i-1]: continue
        if i+1<len(ds) and x(ds[i+1])-X<8: continue  # the next change follows at once; its label is enough
        ly=Y+(20 if down else -11); w=8.2*len(usd(p)); cx=min(max(X,L+w/2+2),W-w/2-2)
        if any(abs(cx-u)<w+2 and abs(ly-v)<15 for u,v in used): continue
        used.append((cx,ly)); s+=f'<text class="v" x="{cx:.1f}" y="{ly:.1f}" text-anchor="middle">{usd(p)}</text>'
    alt=e(label+': '+'; '.join(f'{full(r[0])} {usd(r[1])}' for r in rows))
    return f'<svg class="ch {cls}" viewBox="0 0 {W} {H}" role="img" aria-label="{alt}">{s}</svg>'
def link(k): return f'<a href="{e(SRC[k][1])}" rel="nofollow">{e(SRC[k][0])}</a>'
def table(rows,head):
    t=''.join(f'<tr><td>{full(r[0])}</td><td>{usd(r[1])}</td><td>{e(r[3])+". " if len(r)>3 and r[3] else ""}{link(r[2])}</td></tr>' for r in rows)
    return f'<details><summary>Dates and sources</summary><div class="tw"><table><tr><th>Date</th><th>{head}</th><th>Source</th></tr>{t}</table></div></details>'
def block(rows,label,head,cls):
    return f'<div class="{cls}">{chart(rows,700,label,"wide")}{chart(rows,340,label,"slim")}</div>{table(rows,head)}'

CSS="""*{box-sizing:border-box}
body{font-family:-apple-system,'Segoe UI',Roboto,sans-serif;background:#f5f5f7;color:#1d1d1f;margin:0;line-height:1.55}
nav{background:#fff;border-bottom:1px solid #e5e5ea}.navin{max-width:900px;margin:auto;padding:13px 18px;display:flex;gap:14px;align-items:center;min-height:64px;color:inherit;text-decoration:none}
main{max-width:900px;margin:auto;padding:20px 18px 60px}a{color:#0063c7}.back{display:inline-block;padding:10px 0;text-decoration:none}
.pic{background:#fff;border-radius:28px;padding:20px;margin-top:6px}.pic img{display:block;width:100%;height:auto;max-width:760px;margin:auto}
h1{font-size:40px;line-height:1.15;margin:24px 0 4px}h2{font-size:24px;margin:0 0 4px}.now{font-size:20px;margin:0 0 4px}.now b{font-size:26px}
.box{background:#fff;border-radius:22px;padding:24px;margin-top:18px}.big{font-size:30px;font-weight:700;margin:6px 0 0}.sub{color:#5c5c66;margin:0 0 10px;font-size:15px}.note{color:#5c5c66;font-size:14px;margin:12px 0 0}
.ch{display:block;width:100%;height:auto}.slim{display:none}.ch text{font-size:13px;fill:#5c5c66}.ch .v{font-weight:700;fill:#1d1d1f;font-size:14px}.g{stroke:#e3e3e8}.l{fill:none;stroke-width:2.5;stroke-linejoin:round}.d{stroke:#fff;stroke-width:2}
.new .l{stroke:#2a78d6}.new .d{fill:#2a78d6}.used .l{stroke:#0b7d4b}.used .d{fill:#0b7d4b}
details{margin-top:10px;font-size:14px}summary{cursor:pointer;padding:8px 0;color:#0063c7}.tw{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{text-align:left;padding:8px 12px 8px 0;border-top:1px solid #ececf0;vertical-align:top}
.vid{display:flex;gap:16px;align-items:center;border:1px solid #e3e3e8;border-radius:16px;padding:14px 16px;margin-top:12px;text-decoration:none;color:inherit}.vid:hover,.vid:focus-visible{border-color:#c4302b}.play{flex:none;width:52px;height:36px;border-radius:10px;background:#c4302b;display:grid;place-items:center}.vid b{display:block}.vid small{color:#5c5c66;font-size:14px}
footer{color:#5c5c66;font-size:14px;margin-top:22px}
@media(max-width:600px){h1{font-size:30px}.wide{display:none}.slim{display:block}.box{padding:20px 16px}.pic{padding:12px 6px;border-radius:22px}}"""
FONT='<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M3 1.5v13l11-6.5z" fill="#fff"/></svg>'
def used(slug,p):
    u=U.get(slug)
    if not u: return '<section class="box"><h2>Used price</h2><p class="sub">Not enough used sales to show a price yet. We need at least 10 matching sales on eBay US within two weeks.</p></section>'
    r=u['rows']; z=r[-1]; label=f'{p["name"]} median used price, {u["label"]}'; pts=[[x['to'],x['median']] for x in r]
    o=f'<section class="box"><h2>Used price</h2><p class="sub">{e(u["label"])}. Used condition, eBay US.</p><p class="big">{usd(z["median"])}</p><p class="sub">Median of {z["sales"]} sales, {full(z["from"])} to {full(z["to"])}. Half sold for {usd(z["low"])} to {usd(z["high"])}.</p>'
    if len(r)>1: o+=f'<div class="used">{chart(pts,700,label,"wide")}{chart(pts,340,label,"slim")}</div>'
    t=''.join(f'<tr><td>{full(x["from"])} to {full(x["to"])}</td><td>{usd(x["median"])}</td><td>{usd(x["low"])} to {usd(x["high"])}</td><td>{x["sales"]}</td></tr>' for x in reversed(r))
    return o+f'<details><summary>Every sample</summary><div class="tw"><table><tr><th>Dates</th><th>Median</th><th>Middle half</th><th>Sales</th></tr>{t}</table></div></details><p class="note">A sample of completed eBay sales collected through CompSniper, updated every two weeks. Not an offer or an appraisal. Not affiliated with eBay.</p></section>'
def page(slug,p):
    n=e(p['name']); new=p.get('new'); tr=p.get('trade')
    o=f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{n} price{' and trade-in value' if tr else ''} — TYPP Price Lab</title><meta name="description" content="{n}: official US price{', Apple Trade In value over time' if tr else ''} and video reviews. Independent, not affiliated with Apple Inc."><style>{CSS}</style></head><body><nav><a class="navin" href="/"><img src="/assets/company-logo.png" width="38" height="38" alt=""><b>TYPP Price Lab</b></a></nav><main><a class="back" href="/">← All products</a>'
    o+=f'<div class="pic"><img src="/assets/products/{slug}.webp" width="1200" height="750" alt="Cartoon drawing of {n}"></div><h1>{n}</h1>'
    if new: o+=f'<p class="now"><b>{usd(new[-1][1])}</b> new from Apple, US, before tax</p>'
    else: o+='<p class="now">No longer sold new by Apple</p>'
    if new:
        o+=f'<section class="box"><h2>New price</h2><p class="sub">{e(p["cfg"].rstrip("."))}. Official US price, before tax.</p>'
        first,last=new[0][1],new[-1][1]
        if len(new)>1 and len(set(r[1] for r in new))==1: o+=f'<p class="note">Same price since it went on sale on {full(new[0][0])}.</p>'
        o+=block(new,f'{p["name"]} official US price','Price','new') if len(new)>1 else f'<p class="big">{usd(last)}</p><p class="sub">{e(new[0][3])}, {full(new[0][0])}. Source: {link(new[0][2])}</p>'
        o+='</section>'
    o+=used(slug,p)
    o+='<section class="box"><h2>Trade-in value</h2>'
    if tr:
        o+=f'<p class="sub">{e(p["tradeLabel"])}</p><p class="big">Up to {usd(tr[-1][1])}</p><p class="sub">as of {full(tr[-1][0])}</p>'+block(tr,p['tradeLabel'],'Up to','used')
        o+='<p class="note">This is the most Apple offers toward a trade-in for a device in good condition. It is not a private-sale price, and your quote may be lower.</p>'
    else: o+=f'<p class="sub">{e(p["tradeNone"])}</p>'
    o+='</section>'
    if p.get('videos'):
        o+='<section class="box"><h2>Video reviews</h2>'
        for i,t,c in p['videos']: o+=f'<a class="vid" href="https://www.youtube.com/watch?v={i}" target="_blank" rel="noopener"><span class="play">{FONT}</span><span><b>{e(t)}</b><small>{e(c)} · opens on YouTube</small></span></a>'
        o+='<p class="note">Independent videos. TYPP Price Lab has no connection with their makers.</p></section>'
    o+='<footer>Pictures are cartoon drawings made for this site, not Apple photos. Independent price tracker, not affiliated with or endorsed by Apple Inc. Apple product names are trademarks of Apple Inc.</footer></main></body></html>\n'
    os.makedirs(f'{R}/product/{slug}',exist_ok=True); open(f'{R}/product/{slug}/index.html','w').write(o)
for s,p in P['products'].items(): page(s,p)

# home page: only the pictures change
f=f'{R}/index.html'; t=open(f).read()
def pic(m):
    s=m[2]; big='hero' in m[1]
    img=f'<img class="shot" src="/assets/products/{s}.webp" width="1200" height="750" alt=""'+('' if big else ' loading="lazy"')+'>'
    b=re.sub(r'<svg.*?</svg>|<img class="shot"[^>]*>',lambda _:img,m[3],count=1,flags=re.S)
    return m[1]+s+'/">'+b+'</a>'
t,n=re.subn(r'(<a class="(?:card|hero)" href="/product/)([^/]+)/">(.*?)</a>',pic,t,flags=re.S)
if '.shot{' not in t: t=t.replace('.tag{font-size:11px','.shot{display:block;width:100%;height:auto}.hero .hero-illus{width:480px;background:#fff;border-radius:22px;padding:14px;box-sizing:border-box}\n.tag{font-size:11px',1)
open(f,'w').write(t); print('pages',len(P['products']),'home pictures',n)
