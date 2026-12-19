"""Require a current visual-review record for illustrations in new issues."""
from pathlib import Path
import hashlib,json,re,base64
from xml.etree import ElementTree as ET

CHECKS={'hands','limbs','props','text_orientation','bee','edges','layout'}

def review_errors(site_root,source_root):
    errors=[]
    for folder in (Path(site_root)/'assets').glob('issue-*'):
        match=re.fullmatch(r'issue-(\d+)',folder.name)
        if not match or int(match[1])<8:continue
        illustrations=sorted(folder.glob('*.webp'))
        if not illustrations:continue
        record=Path(source_root)/'docs/image-reviews'/f'{folder.name}.json'
        try:
            data=json.loads(record.read_text())
            indexed={x['file']:x for x in data['images']}
        except (OSError,ValueError,KeyError,TypeError):
            errors.append(f'{folder.name}: missing or invalid illustration review');continue
        expected={f'assets/{folder.name}/{p.name}' for p in illustrations}
        if set(indexed)!=expected:errors.append(f'{folder.name}: illustration review coverage differs from source images')
        for path in illustrations:
            rel=f'assets/{folder.name}/{path.name}';item=indexed.get(rel,{})
            if item.get('status')!='accepted' or not all(item.get('checks',{}).get(k) is True for k in CHECKS):
                errors.append(f'{rel}: visual review incomplete')
            if item.get('sha256')!=hashlib.sha256(path.read_bytes()).hexdigest():
                errors.append(f'{rel}: reviewed image hash mismatch')
        for item in data.get('derived_covers',[]):
            path=Path(site_root)/item['file'];source=Path(site_root)/item['source']
            try:
                raw=path.read_bytes()
                svg=ET.fromstring(raw);node=svg.find('{http://www.w3.org/2000/svg}image')
                embedded=base64.b64decode(node.attrib['href'].split(',',1)[1])
                if embedded!=source.read_bytes():errors.append(f'{item["file"]}: cover embeds stale artwork')
                if item.get('sha256')!=hashlib.sha256(raw).hexdigest():errors.append(f'{item["file"]}: reviewed cover hash mismatch')
                if item.get('status')!='accepted':errors.append(f'{item["file"]}: cover review incomplete')
            except (OSError,ValueError,KeyError,AttributeError,ET.ParseError):
                errors.append(f'{item["file"]}: invalid derived cover')
    return errors
