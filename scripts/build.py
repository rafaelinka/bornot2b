#!/usr/bin/env python3
"""Build a dependency-free static magazine for Pages or a future custom domain."""
from pathlib import Path
from html import escape as html_escape
from html.parser import HTMLParser
from urllib.parse import urlsplit,urljoin
from xml.sax.saxutils import escape
import argparse,re,shutil
from editions import available_editions
from seo import apply_seo
ROOT=Path(__file__).resolve().parents[1]
OLD_ORIGIN='https://bornot-b2b-concept-2026.wry-calf-7403.chatgpt.site'
p=argparse.ArgumentParser();p.add_argument('--base-url',required=True);p.add_argument('--output',default='_site');args=p.parse_args()
base=args.base_url.rstrip('/');parts=urlsplit(base)
if parts.scheme not in ('http','https') or not parts.netloc or parts.query or parts.fragment:raise SystemExit('base-url must be an absolute HTTP(S) URL without query/fragment')
prefix=parts.path.rstrip('/')
out=(ROOT/args.output).resolve()
if out==ROOT or ROOT not in out.parents or out==ROOT/'site':raise SystemExit('Output must be a separate directory within the repository')
if out.exists():shutil.rmtree(out)
shutil.copytree(ROOT/'site',out)
latest = available_editions(out)[-1]
def transform(url):
 if url.startswith(OLD_ORIGIN):return base+url[len(OLD_ORIGIN):]
 if url.startswith('/') and not url.startswith('//'):return prefix+url
 return url

class Metadata(HTMLParser):
 def __init__(self,text):
  super().__init__();self.canonical=None;self.meta={};self.image=None;self.title='';self.in_title=False;self.feed(text)
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='title':self.in_title=True
  if tag=='link' and 'canonical' in d.get('rel','').split():self.canonical=d.get('href')
  if tag=='meta':self.meta[d.get('property',d.get('name','')).lower()]=d.get('content','')
  if tag=='img' and self.image is None:self.image=d.get('src')
 def handle_endtag(self,tag):
  if tag=='title':self.in_title=False
 def handle_data(self,data):
  if self.in_title:self.title+=data
 @property
 def noindex(self):
  return any({'noindex','none'} & set(re.split(r'[\s,]+',self.meta.get(name,'').lower())) for name in ('robots','googlebot'))

class Tag(HTMLParser):
 def __init__(self,text):super().__init__();self.name=None;self.attrs={};self.feed(text)
 def handle_starttag(self,tag,attrs):self.name=tag;self.attrs=dict(attrs)

def reader_metadata(text,path):
 """Keep every translated pair self-canonical, including its English fallback."""
 relative=path.relative_to(out).as_posix()
 if relative in ('issue-00/index.html','404.html'):return text # Preserve the legacy redirect and real 404.
 route='/'+(relative.removesuffix('index.html') if relative.endswith('index.html') else relative)
 russian=route.startswith('/ru/')
 english_route=route[3:] if russian else route
 english=base+english_route;russian_url=base+'/ru'+english_route
 canonical=russian_url if russian else english
 doc=Metadata(text)
 properties={'og:type':doc.meta.get('og:type') or ('article' if english_route.startswith('/read/') else 'website'),
             'og:title':doc.meta.get('og:title') or doc.title.strip(),
             'og:description':doc.meta.get('og:description') or doc.meta.get('description',''),
             'og:url':canonical,'og:site_name':'B(ornot)2B',
             'og:locale':'ru_RU' if russian else 'en_US',
             'og:locale:alternate':'en_US' if russian else 'ru_RU'}
 image=doc.meta.get('og:image') or doc.image
 if image:properties['og:image']=urljoin(canonical,image)
 def keep_tag(match):
  tag=Tag(match[0]);attrs=tag.attrs
  if tag.name=='link' and ('canonical' in attrs.get('rel','').split() or ('alternate' in attrs.get('rel','').split() and attrs.get('hreflang'))):return ''
  if tag.name=='meta' and attrs.get('property','').lower() in properties:return ''
  return match[0]
 head=re.search(r'<head\b[^>]*>.*?</head>',text,re.S|re.I)
 if not head:raise SystemExit(f'Missing head: {relative}')
 cleaned=re.sub(r'<(?:link|meta)\b[^>]*>',keep_tag,head[0],flags=re.I)
 declarations='<link rel="canonical" href="'+html_escape(canonical,quote=True)+'">'
 declarations+=''.join('<link rel="alternate" hreflang="'+language+'" href="'+html_escape(url,quote=True)+'">' for language,url in [('en',english),('ru',russian_url),('x-default',english)])
 declarations+=''.join('<meta property="'+name+'" content="'+html_escape(value,quote=True)+'">' for name,value in properties.items())
 cleaned=cleaned[:-7]+declarations+'</head>'
 return text[:head.start()]+cleaned+text[head.end():]

for path in out.rglob('*.html'):
 text=path.read_text()
 text=re.sub(r'\b(href|src|content)=("|\')(.*?)\2',lambda m:m[1]+'='+m[2]+transform(m[3])+m[2],text)
 text=re.sub(r'(url=)(/[^"\']+)',lambda m:m[1]+prefix+m[2],text)
 # Legacy issue redirect uses a JavaScript URL, in addition to its meta refresh.
 text=text.replace("location.replace('/issue-01/'", "location.replace('"+prefix+"/issue-01/'")
 text=text.replace('location.replace("/issue-01/"', 'location.replace("'+prefix+'/issue-01/"')
 text=reader_metadata(text,path)
 path.write_text(text)
apply_seo(out, base)
# Homepages are independent journal pages; numbered editions keep their own URLs.
# Discover canonical reader URLs, regardless of attribute order or quote style.
urls=set()
for path in out.rglob('*.html'):
 text=path.read_text()
 metadata=Metadata(text)
 if metadata.noindex or path.parent.name=='issue-00':continue
 canonical=metadata.canonical
 if canonical:urls.add(canonical)
(out/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+escape(u)+'</loc></url>\n' for u in sorted(urls))+'</urlset>\n')
(out/'robots.txt').write_text('User-agent: *\nAllow: /\nSitemap: '+base+'/sitemap.xml\n')
(out/'.nojekyll').touch()
print('Built',out,'for',base,'with independent homepages and latest edition',latest)
