"""Builds the contribution city and pull request list from public GitHub data."""
import re,json,os,html,urllib.request
CSS=".an{animation:an .9s ease-out backwards}@keyframes an{from{opacity:0;transform:translateY(18px)}}@media(prefers-reduced-motion:reduce){.an{animation:none}}"
def animate(s):
    s=re.sub(r'<metadata>.*?</metadata>','',s,flags=re.S)
    if "class='an'" in s: return s
    texts=list(re.finditer(r'<text ([^>]*)>([^<]*)</text>',s))
    size=lambda m:int(re.search(r"font-size='(\d+)",m[1])[1])
    skip=lambda m:'opacity=' in m[1]
    big=max(size(m) for m in texts if not skip(m))
    out='';last=0;n=0
    for m in texts:
        t=m[0]
        if size(m)==big and not skip(m):  # looping light sweep over the titles
            t+=re.sub(r"fill='[^']*'","fill='url(#sw)'",m[0])
        out+=s[last:m.start()]+f"<g class='an' style='animation-delay:{min(n*.08,2):.2f}s'>{t}</g>";last=m.end();n+=1
    s=out+s[last:]
    w=int(re.search(r"viewBox='0 0 (\d+)",s)[1])
    grad=(f"<defs><linearGradient id='sw' gradientUnits='userSpaceOnUse' x1='-300' y1='0' x2='0' y2='0'><stop stop-color='#777' stop-opacity='0'/><stop offset='.5' stop-color='#777'/><stop offset='1' stop-color='#777' stop-opacity='0'/>"
          f"<animate attributeName='x1' values='-300;{w};{w}' dur='4s' repeatCount='indefinite'/><animate attributeName='x2' values='0;{w+300};{w+300}' dur='4s' repeatCount='indefinite'/></linearGradient></defs>")
    i=s.index('>')+1
    return s[:i]+f"<style>{CSS}</style>"+grad+s[i:]
U='IshanWankhede'
def get(url,api=False):
    h={'User-Agent':U,'X-Requested-With':'XMLHttpRequest'}
    if api and os.getenv('GITHUB_TOKEN'): h['Authorization']='Bearer '+os.environ['GITHUB_TOKEN']
    return urllib.request.urlopen(urllib.request.Request(url,headers=h),timeout=30).read().decode()
page=get(f'https://github.com/users/{U}/contributions')
ids={}
for tag in re.findall(r'<td[^>]*data-date[^>]*>',page):
    ids[re.search(r'id="([^"]+)"',tag)[1]]=re.search(r'data-date="([^"]+)"',tag)[1]
days={}
for i,t in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]*)',page):
    if i in ids:
        m=re.match(r'\s*([\d,]+) contribution',t);days[ids[i]]=int(m[1].replace(',','')) if m else 0
assert len(days)>300,'could not read the contribution calendar'
seq=[days[d] for d in sorted(days)]
import datetime
pad=(datetime.date.fromisoformat(min(days)).weekday()+1)%7
top=max(seq) or 1
def poly(pts,c): return f"<polygon points='{' '.join(f'{x:.1f},{y:.1f}' for x,y in pts)}' fill='{c}'/>"
cells=sorted(((( i+pad)//7,(i+pad)%7,n) for i,n in enumerate(seq)),key=lambda c:c[0]+c[1])
b=''
for w,d,n in cells:
    x=130+(w-d)*17;y=150+(w+d)*8.5;h=0 if not n else 8+110*(n/top)**.6
    tc,lc,rc=('#1b1b1b','#101010','#141414') if not n else ('#f4efe8','#6f6b66','#a8a29b')
    T=(x,y-h);R=(x+15,y+7.5-h);B=(x,y+15-h);L=(x-15,y+7.5-h)
    s=poly([L,B,(x,y+15),(x-15,y+7.5)],lc)+poly([B,R,(x+15,y+7.5),(x,y+15)],rc)+poly([T,R,B,L],tc)
    if n: s=f"<g class='u' style='animation-delay:{w*.03:.2f}s'>{s}</g>"
    b+=s
def q(kind): return json.loads(get(f'https://api.github.com/search/issues?q=author:{U}+type:pr{kind}&per_page=100&sort=created',True))
allp=q('');merged=q('+is:merged')['total_count'];opened=q('+is:open')['total_count']
stats=[(sum(seq),'CONTRIBUTIONS (1 YEAR)'),(sum(1 for n in seq if n),'ACTIVE DAYS'),(allp['total_count'],'PULL REQUESTS'),(merged,'MERGED'),(opened,'OPEN')]
t="font-family='Impact,Arial Narrow,sans-serif'"
s=''.join(f"<text x='{150+k*240}' y='740' text-anchor='middle' {t} font-size='62' fill='#f4efe8'>{v}</text><text x='{150+k*240}' y='772' text-anchor='middle' font-family='Arial' font-size='15' letter-spacing='2' fill='#888'>{l}</text>" for k,(v,l) in enumerate(stats))
# fit the isometric block inside the canvas
open('assets/city.svg','w').write("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1260 800' width='1260' height='800'><style>.u{animation:u .8s ease-out backwards}@keyframes u{from{opacity:0;transform:translateY(30px)}}</style><rect width='1260' height='800' rx='18' fill='#070707'/>"
 f"<text x='1220' y='70' text-anchor='end' {t} font-size='44' fill='#f4efe8'>CONTRIBUTION CITY</text><g transform='translate(90 10) scale(.98 .98)'>{b}</g>{s}</svg>")
_c=open('assets/city.svg').read()
open('assets/city.svg','w').write(animate(_c))
items=[]
for p in allp['items']:
    repo=p['repository_url'].split('repos/')[1]
    state='Merged' if p['pull_request'].get('merged_at') else p['state'].title()
    items.append(f'- <a href="{p["html_url"]}">{html.escape(p["title"])}</a><br><sub>{repo} #{p["number"]} · {state} · {p["created_at"][:10]}</sub>')
block=f'<!--PR:START-->\n<details>\n<summary><b>All pull requests ({allp["total_count"]})</b></summary>\n<br>\n\n'+'\n'.join(items)+'\n\n</details>\n<!--PR:END-->'
r=open('README.md').read()
r=re.sub(r'<!--PR:START-->.*?<!--PR:END-->',lambda m:block,r,flags=re.S)
open('README.md','w').write(r)
print(stats)
