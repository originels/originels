import base64, io, json, os, re, sys, urllib.request

# A project shows its stars once it has at least this many.
STAR_MIN = 10
# And its total downloads once it has at least this many.
DOWNLOAD_MIN = 100
from fontTools import subset
from fontTools.ttLib import TTFont
HERE=os.path.dirname(os.path.abspath(__file__)); F=HERE+'/fonts/'; I=HERE+'/icons/'
HEAD=("originels","native apps · macOS · Windows · Linux",
 ["I make small, fast apps that feel at home on your computer.","Free and open source."])
ROWS=[("nook","Nook","Your Mac's notch, turned into a workspace.","macOS","Swift",I+"nook.svg","originels/nook"),
 ("tumble","Tumble","3D previews right in Finder and Explorer.","macOS · Windows","Swift · Rust",I+"tumble.svg","originels/tumble"),
 ("hush","Hush","Your projects, sealed in one encrypted file.","macOS · Windows · Linux","Rust · Swift",I+"hush.svg","originels/hush"),
 ("uwuhq","UwUhq","A Discord bot for moderation and anti-raid.","Discord","JavaScript",I+"uwuhq.svg","UwUhq/Discord-Bot")]

import urllib.error

def api(path):
    req=urllib.request.Request("https://api.github.com/repos/"+path,headers={"Accept":"application/vnd.github+json","User-Agent":"readme-build"})
    tok=os.environ.get("GITHUB_TOKEN")
    if tok: req.add_header("Authorization","Bearer "+tok)
    with urllib.request.urlopen(req,timeout=20) as r: return json.load(r)

def stars(key,repo):
    test=os.environ.get("STARS_TEST")  # e.g. "nook=12,hush=3" to preview without the API
    if test:
        return int(dict(kv.split("=") for kv in test.split(",")).get(key,0))
    try: return api(repo)["stargazers_count"]
    except Exception as e:
        print("stars unavailable for",repo,e); return None

def version(repo):
    """The latest release's tag, "" when the project has no release yet."""
    try: return api(repo+"/releases/latest")["tag_name"]
    except urllib.error.HTTPError as e:
        if e.code==404: return ""
        print("release unavailable for",repo,e); return None
    except Exception as e:
        print("release unavailable for",repo,e); return None

# Only installers count as downloads, not update manifests, signatures or data files.
INSTALLER=re.compile(r"\.(dmg|pkg|zip|exe|msi|msix|AppImage|deb|rpm|tar\.gz)$")

def downloads(key,repo):
    """Every installer downloaded from the project's version releases, all versions together."""
    test=os.environ.get("DOWNLOADS_TEST")  # e.g. "nook=1200" to preview without the API
    if test:
        return int(dict(kv.split("=") for kv in test.split(",")).get(key,0))
    total=0; page=1
    try:
        while True:
            rel=api(f"{repo}/releases?per_page=100&page={page}")
            for r in rel:
                if r["tag_name"].startswith("v"):
                    total+=sum(a["download_count"] for a in r["assets"] if INSTALLER.search(a["name"]))
            if len(rel)<100: return total
            page+=1
    except Exception as e:
        print("downloads unavailable for",repo,e); return None

STARS={r[6]:stars(r[0],r[6]) for r in ROWS}
DOWNLOADS={r[6]:downloads(r[0],r[6]) for r in ROWS}
VERSIONS={r[6]:version(r[6]) for r in ROWS}
if None in STARS.values() or None in VERSIONS.values() or None in DOWNLOADS.values():
    sys.exit("could not read every project; leaving the images as they are")
def fmt(n): return f"{n/1000:.1f}k".replace(".0k","k") if n>=1000 else str(n)
LANGS="Swift · Rust · C++ · TypeScript · JavaScript · Python"
allt=" ".join([HEAD[0],HEAD[1],*HEAD[2],LANGS,"0123456789.kv-abcdefghijklmnopqrstuvwxyz"]+[" ".join(r[1:5]) for r in ROWS])
fonts={}
def sub(name,fam,w):
    o=subset.Options(); o.flavor='woff2'; o.layout_features=['*']
    f=TTFont(F+name); s=subset.Subsetter(o); s.populate(text=allt); s.subset(f)
    b=io.BytesIO(); f.flavor='woff2'; f.save(b)
    fonts[name]=TTFont(F+name)
    return "@font-face{font-family:%s;font-weight:%d;src:url(data:font/woff2;base64,%s)}"%(fam,w,base64.b64encode(b.getvalue()).decode())
CSS=sub('Geist-Regular.woff2','G',400)+sub('Geist-SemiBold.woff2','G',600)+sub('GeistMono-Regular.woff2','M',400)
def width(name,txt,size):
    f=fonts[name]; cmap=f.getBestCmap(); hm=f['hmtx']; u=f['head'].unitsPerEm
    return sum(hm[cmap[ord(c)]][0] for c in txt)*size/u
C={'dark':dict(t='#f0f6fc',m='#8d96a0',b='#c9d1d9',l='#4493f8',h='#30363d',r='#21262d'),
   'light':dict(t='#1f2328',m='#59636e',b='#1f2328',l='#0969da',h='#d1d9e0',r='#d8dee4')}
W=840
def svg(h,body,c,w=W):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><style>{CSS}
.g{{font-family:G,-apple-system,sans-serif}}.m{{font-family:M,ui-monospace,monospace}}</style>{body}</svg>'''
def esc(s): return s.replace('&','&amp;').replace("'","&#39;")
def uri(p):
    mt='image/svg+xml' if p.endswith('.svg') else 'image/png'
    return f'data:{mt};base64,'+base64.b64encode(open(p,'rb').read()).decode()
out=sys.argv[1] if len(sys.argv)>1 else os.path.join(HERE,'..','..','assets')
for mode,c in C.items():
    # The name alone, sized to fit, so the follower and view badges sit right after it.
    tw=width('Geist-SemiBold.woff2',HEAD[0],30)-0.6*8
    t=f'<text class="g" x="0" y="31" font-size="30" font-weight="600" letter-spacing="-0.6" fill="{c["t"]}">{HEAD[0]}</text>'
    open(f'{out}/name-{mode}.svg','w').write(svg(35,t,c,w=round(tw+8)))
    b=f'''<text class="m" x="0" y="18" font-size="13" fill="{c['m']}">{esc(HEAD[1])}</text>
<rect x="0" y="40" width="{W}" height="1" fill="{c['h']}"/>
<text class="g" x="0" y="76" font-size="16" fill="{c['b']}">{esc(HEAD[2][0])}</text>
<text class="g" x="0" y="102" font-size="16" fill="{c['b']}">{esc(HEAD[2][1])}</text>'''
    open(f'{out}/header-{mode}.svg','w').write(svg(120,b,c))
    for key,name,desc,plat,lang,icon,repo in ROWS:
        n=STARS[repo]; star=''
        x=66+width('Geist-SemiBold.woff2',name,17)+10
        v=VERSIONS[repo]
        if v:
            star+=f'<text class="m" x="{x:.1f}" y="36" font-size="12" fill="{c["m"]}">{esc(v)}</text>'
            x+=width('GeistMono-Regular.woff2',v,12)+14
        d=DOWNLOADS[repo]
        if d>=DOWNLOAD_MIN:
            star+=f'<g transform="translate({x:.1f},26.5)" fill="none" stroke="{c["m"]}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"><path d="M5 0.5v6.5M2.2 4.4 5 7.2l2.8-2.8M0.8 9.5h8.4"/></g><text class="m" x="{x+14:.1f}" y="36" font-size="12" fill="{c["m"]}">{fmt(d)}</text>'
            x+=14+width('GeistMono-Regular.woff2',fmt(d),12)+14
        if n>=STAR_MIN:
            star+=f'<g transform="translate({x:.1f},26.5) scale(0.6)" fill="{c["m"]}"><path d="M8 0l2.4 5 5.6.8-4 3.9.9 5.5L8 12.6 3.1 15.2 4 9.7 0 5.8 5.6 5z"/></g><text class="m" x="{x+13:.1f}" y="36" font-size="12" fill="{c["m"]}">{fmt(n)}</text>'
        b=f'''<defs><clipPath id="i"><rect x="2" y="18" width="46" height="46" rx="11"/></clipPath></defs>
<image href="{uri(icon)}" x="2" y="18" width="46" height="46" clip-path="url(#i)"/>
<text class="g" x="66" y="37" font-size="17" font-weight="600" fill="{c['l']}">{name}</text>
{star}
<text class="g" x="66" y="61" font-size="14.5" fill="{c['b']}">{esc(desc)}</text>
<text class="m" x="{W}" y="37" font-size="12" text-anchor="end" fill="{c['m']}">{esc(plat)}</text>
<text class="m" x="{W}" y="58" font-size="12" text-anchor="end" fill="{c['m']}">{esc(lang)}</text>
<rect x="0" y="81" width="{W}" height="1" fill="{c['r']}"/>'''
        open(f'{out}/{key}-{mode}.svg','w').write(svg(82,b,c))
    b=f'<text class="m" x="0" y="30" font-size="13" fill="{c["m"]}">{esc(LANGS)}</text>'
    open(f'{out}/footer-{mode}.svg','w').write(svg(44,b,c))
print('ok', STARS, VERSIONS, DOWNLOADS)
