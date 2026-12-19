#!/usr/bin/env python3
"""Validate reader routes, citations, assets and publish exclusions."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from collections import Counter
from xml.etree import ElementTree
import argparse,re,sys
from editions import available_editions
from seo import Page, publication_catalog
import json,struct
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--directory',default='_site');p.add_argument('--base-url',required=True);a=p.parse_args()
root=ROOT/a.directory;base=urlsplit(a.base_url);prefix=base.path.rstrip('/')
class Doc(HTMLParser):
 def __init__(self,text):super().__init__();self.ids=[];self.refs=[];self.images=[];self.covers=[];self.links=[];self.alternates={};self.alternate_counts=Counter();self.canonical=None;self.canonical_count=0;self.meta={};self.lang=None;self.h1=0;self.feed(text)
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='html':self.lang=d.get('lang')
  if tag=='link' and 'canonical' in d.get('rel','').split():self.canonical=d.get('href');self.canonical_count+=1
  if tag=='link' and 'alternate' in d.get('rel','').split() and d.get('hreflang'):self.alternates[d['hreflang']]=d.get('href');self.alternate_counts[d['hreflang']]+=1
  if tag=='meta':
   name=d.get('property',d.get('name','')).lower();self.meta[name]=d.get('content','')
   if name=='og:image' and d.get('content'):self.refs.append(d['content'])
  if tag=='a' and d.get('href'):self.links.append(d['href'])
  if 'id' in d:self.ids.append(d['id'])
  for k in ('src','href'):
   if d.get(k):self.refs.append(d[k])
  if tag=='h1':self.h1+=1
  if tag=='img':self.images.append(d)
  if tag=='a' and 'archive-cover' in d.get('class','').split():self.covers.append(d.get('href'))
docs={p:Doc(p.read_text()) for p in root.rglob('*.html')};errors=[];count=0
for p,d in docs.items():
 if len(d.ids)!=len(set(d.ids)):errors.append(f'{p}: duplicate ids')
 if 'issue-00' not in p.parts and d.h1!=1:errors.append(f'{p}: expected one h1')
 if 'issue-00' not in p.parts and p.name!='404.html' and not d.canonical:errors.append(f'{p}: missing canonical URL')
 for u in d.refs:
  q=urlsplit(u)
  if q.scheme and (q.scheme not in ('http','https') or q.netloc!=base.netloc):continue
  if u.startswith('//'):continue
  path=unquote(q.path)
  if path.startswith('/'):
   if prefix and not (path==prefix or path.startswith(prefix+'/')):errors.append(f'{p}: escapes project prefix: {u}');continue
   path=path[len(prefix):] if prefix else path;target=root/path.lstrip('/')
  elif path:target=p.parent/path
  else:target=p
  if target.is_dir():target/='index.html'
  if not target.exists():errors.append(f'{p}: missing {u}');continue
  if q.fragment and target.suffix=='.html' and q.fragment not in docs[target].ids:errors.append(f'{p}: missing fragment {u}')
  count+=1
 for img in d.images:
  if not all(k in img for k in ('alt','width','height')):errors.append(f'{p}: incomplete image attributes')
for p in root.rglob('*'):
 if p.is_file() and p.suffix.lower() == '.webp':
  b=p.read_bytes()
  if len(b)<12 or b[:4]!=b'RIFF' or b[8:12]!=b'WEBP' or int.from_bytes(b[4:8], 'little')+8!=len(b):errors.append(f'{p}: invalid WebP asset')
 if p.suffix.lower() in ('.pdf','.epub','.env') or 'editorial' in p.relative_to(root).parts:errors.append(f'Excluded content: {p}')
 if base.netloc!='bornot-b2b-concept-2026.wry-calf-7403.chatgpt.site' and p.is_file() and p.suffix in ('.html','.js','.css') and 'bornot-b2b-concept-2026.wry-calf-7403.chatgpt.site' in p.read_text():errors.append(f'{p}: old origin')
editions = available_editions(root)
latest = editions[-1]
try:
 sitemap_entries=[node.text for node in ElementTree.parse(root/'sitemap.xml').iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
 sitemap_urls=set(sitemap_entries)
 if len(sitemap_entries)!=len(sitemap_urls):errors.append('Sitemap contains duplicate URLs')
except (OSError,ElementTree.ParseError) as exc:
 errors.append(f'Sitemap could not be read: {exc}');sitemap_urls=set()
for locale in ('', 'ru/'):
 locale_root = root / locale
 homepage=docs[locale_root/'index.html']
 homepage_url=a.base_url.rstrip('/')+'/'+locale
 if homepage.canonical!=homepage_url:errors.append(f'{locale} homepage must have self-canonical {homepage_url}')
 if homepage_url not in sitemap_urls:errors.append(f'{locale} homepage missing from sitemap')
 latest_path=f'{prefix}/{locale}{latest}/'
 if not any(urlsplit(u).path==latest_path and (not urlsplit(u).netloc or urlsplit(u).netloc==base.netloc) for u in homepage.links):errors.append(f'{locale} homepage must link directly to {latest_path}')
 if (locale_root/'index.html').read_bytes()==(locale_root/latest/'index.html').read_bytes():errors.append(f'{locale} homepage must be independent of {latest}')
 for language,path in (('en',''),('ru','ru/')):
  expected=a.base_url.rstrip('/')+'/'+path
  if homepage.alternates.get(language)!=expected:errors.append(f'{locale} homepage must use reciprocal {language} alternate {expected}')
 archive = docs[locale_root / 'archive/index.html']
 assert Counter(archive.covers) == Counter(f'{prefix}/{locale}{issue}/' for issue in editions), f'{locale} archive must have one cover per issue'
english_readers = {p.parent.name for p in root.glob('read/*/index.html')}
russian_readers = {p.parent.name for p in root.glob('ru/read/*/index.html')}
assert english_readers == russian_readers, 'Missing counterpart for a reader page'
assert {'deal-system', 'jolt-effect', 'partnership-economy', 'warehouse-contract'} <= english_readers, 'Issue 01 reader pages must be preserved'
for p,d in docs.items():
 if 'issue-00' in p.parts or p.name=='404.html':continue
 relative=p.relative_to(root).as_posix()
 route='/'+(relative.removesuffix('index.html') if relative.endswith('index.html') else relative)
 is_ru=route.startswith('/ru/');english_route=route[3:] if is_ru else route
 expected_canonical=a.base_url.rstrip('/')+route
 expected_alternates={'en':a.base_url.rstrip('/')+english_route,
                      'ru':a.base_url.rstrip('/')+'/ru'+english_route,
                      'x-default':a.base_url.rstrip('/')+english_route}
 if d.canonical_count!=1 or d.canonical!=expected_canonical:errors.append(f'{p}: expected one self-canonical {expected_canonical}')
 for language,url in expected_alternates.items():
  if d.alternates.get(language)!=url or d.alternate_counts[language]!=1:errors.append(f'{p}: incorrect or duplicate {language} alternate; expected {url}')
 for name in ('robots','googlebot'):
  if {'noindex','none'} & set(re.split(r'[\s,]+',d.meta.get(name,'').lower())):errors.append(f'{p}: published reader is blocked by {name} noindex')
 if d.meta.get('og:url')!=expected_canonical:errors.append(f'{p}: og:url must match the canonical URL')
 if d.meta.get('og:locale')!=('ru_RU' if is_ru else 'en_US'):errors.append(f'{p}: incorrect Open Graph locale')
 if d.meta.get('og:locale:alternate')!=('en_US' if is_ru else 'ru_RU'):errors.append(f'{p}: incorrect alternate Open Graph locale')
 if not all(d.meta.get(name) for name in ('description','og:title','og:description','og:type')):errors.append(f'{p}: incomplete search/share metadata')
 text=p.read_text()
 if d.lang!=('ru' if is_ru else 'en'):errors.append(f'{p}: incorrect document language')
 if not is_ru and re.search('[А-Яа-яЁё]',re.sub('<[^>]*>',' ',text)):errors.append(f'{p}: untranslated Cyrillic reader text')
 for language in ('en','ru'):
  if f'hreflang="{language}"' not in text:errors.append(f'{p}: missing {language} alternate')
expected_sitemap={d.canonical for p,d in docs.items() if 'issue-00' not in p.parts and p.name!='404.html'}
if sitemap_urls!=expected_sitemap:errors.append('Sitemap must contain every published canonical once, without redirect or non-reader URLs')
try:
 robots=(root/'robots.txt').read_text()
 if not re.search(r'^Sitemap:\s*'+re.escape(a.base_url.rstrip('/')+'/sitemap.xml')+r'\s*$',robots,re.M):errors.append('robots.txt must advertise the current absolute sitemap URL')
 if re.search(r'^Disallow:\s*/\s*$',robots,re.M|re.I):errors.append('robots.txt blocks crawling of the site root')
except OSError as exc:errors.append(f'robots.txt could not be read: {exc}')
for slug,total in [('partnership-economy',6),('jolt-effect',7)]:
 text=(root/'read'/slug/'index.html').read_text()
 if text.count('class="book-idea"')!=total:errors.append(f'{slug}: expected {total} book ideas')

# Search/share/subscription checks are part of every subsequent issue build.
issues,articles=publication_catalog(root,prefix)
publisher=a.base_url.rstrip('/')+'/#publisher'
website=a.base_url.rstrip('/')+'/#website'
titles=[]
def local_asset(url):
 path=urlsplit(url).path
 if prefix and path.startswith(prefix+'/'):path=path[len(prefix):]
 return root/path.lstrip('/')
for path,doc in docs.items():
 if 'issue-00' in path.parts:continue
 page=Page(path.read_text());relative=path.relative_to(root).as_posix()
 if path.name=='404.html':
  if 'noindex' not in page.meta.get('robots',''):errors.append('Custom 404 must be noindex')
  continue
 titles.append(page.title.strip())
 route='/'+relative.removesuffix('index.html');en_route=route[3:] if route.startswith('/ru/') else route
 locale='/ru' if route.startswith('/ru/') else ''
 icon_pattern=r'<link\b(?=[^>]*\brel="icon")(?=[^>]*\bhref="'+re.escape(prefix+'/favicon.png')+r'")[^>]*>'
 if not re.search(icon_pattern,path.read_text()):errors.append(f'{path}: missing stable PNG favicon')
 if 'type="application/rss+xml"' not in path.read_text():errors.append(f'{path}: missing RSS discovery')
 if not page.meta.get('twitter:title') or page.meta.get('twitter:description')!=page.meta.get('description'):errors.append(f'{path}: incomplete Twitter metadata')
 image=page.meta.get('og:image')
 if image:
  if page.meta.get('twitter:image')!=image or not page.meta.get('og:image:alt'):errors.append(f'{path}: incomplete image sharing metadata')
  if not local_asset(image).is_file():errors.append(f'{path}: sharing image does not exist')
 graph=[node for item in page.structured for node in item.get('@graph',[item])]
 if len(page.structured)!=1:errors.append(f'{path}: expected one structured-data graph')
 website_nodes=[node for node in graph if node.get('@type')=='WebSite']
 if len(website_nodes)!=(1 if route=='/' else 0):errors.append(f'{path}: WebSite definition belongs only on the root homepage')
 for node in website_nodes:
  if node.get('@id')!=website or node.get('url')!=a.base_url.rstrip('/')+'/':errors.append(f'{path}: incorrect website identity')
 nodes=[node for node in graph if node.get('@type')=='Article']
 if en_route in articles:
  if len(nodes)!=1:errors.append(f'{path}: expected exactly one Article')
  else:
   node=nodes[0]
   if node.get('headline')!=' '.join(page.headline.split()):errors.append(f'{path}: headline differs from the visible article')
   if node.get('datePublished')!=articles[en_route]['date']:errors.append(f'{path}: article date differs from its first issue')
   if f'datetime="{node.get("datePublished")}"' not in path.read_text():errors.append(f'{path}: publication date is not visible')
   if node.get('author',{}).get('@id')!=publisher:errors.append(f'{path}: missing editorial author identity')
   if node.get('inLanguage')!=('ru' if locale else 'en'):errors.append(f'{path}: structured-data language mismatch')
   if sum(n.get('@type')=='BreadcrumbList' for n in graph)!=1:errors.append(f'{path}: missing article breadcrumbs')
 elif nodes:errors.append(f'{path}: non-article page marked Article')
for title,n in Counter(titles).items():
 if n>1:errors.append(f'Duplicate page title: {title}')
for rel,size in [('favicon.png',96),('assets/brand/apple-touch-icon.png',180),('assets/brand/icon-192.png',192),('assets/brand/icon-512.png',512)]:
 try:
  data=(root/rel).read_bytes()
  if data[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',data[16:24])!=(size,size):errors.append(f'{rel}: incorrect PNG dimensions')
 except (OSError,struct.error):errors.append(f'{rel}: invalid icon')
try:
 ico=(root/'favicon.ico').read_bytes()
 ico_header=struct.unpack('<HHH',ico[:6])
 if ico_header!=(0,1,3) or {ico[6+i*16] for i in range(3)}!={16,32,48}:errors.append('favicon.ico must contain 16/32/48 icons')
 manifest=json.loads((root/'site.webmanifest').read_text())
 for icon in manifest['icons']:
  if not (root/icon['src']).exists():errors.append('Manifest icon missing')
except (OSError,ValueError,KeyError,struct.error):errors.append('Invalid favicon or web manifest')
for locale in ('','/ru'):
 try:
  channel=ElementTree.parse(root/locale.lstrip('/')/'feed.xml').getroot().find('channel')
  items=channel.findall('item');links=[item.findtext('link') for item in items]
  expected={a.base_url.rstrip('/')+locale+route for route,data in sorted(articles.items(),key=lambda pair:(pair[1]['date'],pair[0]),reverse=True)[:50]}
  if set(links)!=expected or len(links)!=len(set(links)):errors.append(f'{locale} feed: missing or duplicate articles')
  for item in items:
   if item.findtext('guid')!=item.findtext('link') or not item.findtext('title') or not item.findtext('description'):errors.append(f'{locale} feed: incomplete item')
 except (OSError,ElementTree.ParseError,AttributeError):errors.append(f'{locale}: invalid RSS feed')
# Every canonical page must remain discoverable through actual HTML links.
reachable={root/'index.html'};queue=list(reachable)
while queue:
 current=queue.pop()
 for href in docs[current].links:
  parsed=urlsplit(href)
  if parsed.netloc and parsed.netloc!=base.netloc:continue
  if parsed.scheme and parsed.scheme not in ('http','https'):continue
  target=local_asset(href) if parsed.path.startswith('/') else current.parent/parsed.path
  if target.is_dir():target/='index.html'
  target=target.resolve()
  if target in docs and target not in reachable:reachable.add(target);queue.append(target)
for path,doc in docs.items():
 if 'issue-00' not in path.parts and doc.canonical in sitemap_urls and path not in reachable:errors.append(f'{path}: orphan canonical page')
from illustration_review import review_errors
errors.extend(review_errors(root,ROOT))
if errors:print('\n'.join(errors));sys.exit(1)
print(f'PASS: {len(docs)} reader pages, {count} local references, no raw books or internal editorial content.')
