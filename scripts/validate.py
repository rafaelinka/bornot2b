#!/usr/bin/env python3
"""Validate reader routes, citations, assets and publish exclusions."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit,unquote
from collections import Counter
from xml.etree import ElementTree
import argparse,re,sys
from editions import available_editions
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
 if 'issue-00' not in p.parts and not d.canonical:errors.append(f'{p}: missing canonical URL')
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
 if 'issue-00' in p.parts:continue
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
expected_sitemap={d.canonical for p,d in docs.items() if 'issue-00' not in p.parts}
if sitemap_urls!=expected_sitemap:errors.append('Sitemap must contain every published canonical once, without redirect or non-reader URLs')
try:
 robots=(root/'robots.txt').read_text()
 if not re.search(r'^Sitemap:\s*'+re.escape(a.base_url.rstrip('/')+'/sitemap.xml')+r'\s*$',robots,re.M):errors.append('robots.txt must advertise the current absolute sitemap URL')
 if re.search(r'^Disallow:\s*/\s*$',robots,re.M|re.I):errors.append('robots.txt blocks crawling of the site root')
except OSError as exc:errors.append(f'robots.txt could not be read: {exc}')
for slug,total in [('partnership-economy',6),('jolt-effect',7)]:
 text=(root/'read'/slug/'index.html').read_text()
 if text.count('class="book-idea"')!=total:errors.append(f'{slug}: expected {total} book ideas')
if errors:print('\n'.join(errors));sys.exit(1)
print(f'PASS: {len(docs)} reader pages, {count} local references, no raw books or internal editorial content.')
