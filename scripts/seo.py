"""Search, sharing and subscription metadata for the static magazine.

Dates come from the numbered issue's explicit publication-date metadata, never
from an event in an article, the build clock, or a book's publication year.
Only public reader content is used here. No tracking or third-party scripts.
"""

from datetime import date
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.meta = {}
        self.title = ""
        self.headline = ""
        self.images = []
        self.links = []
        self.structured = []
        self._title = False
        self._h1 = False
        self._json = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self._title = True
        if tag == "h1":
            self._h1 = True
        if tag == "br" and self._h1:
            self.headline += " "
        if tag == "meta":
            self.meta[attrs.get("property", attrs.get("name", "")).lower()] = attrs.get("content", "")
        if tag == "img" and attrs.get("src"):
            self.images.append(attrs)
        if tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self._json = ""

    def handle_endtag(self, tag):
        if tag == "title":
            self._title = False
        if tag == "h1":
            self._h1 = False
        if tag == "script" and self._json is not None:
            self.structured.append(json.loads(self._json))
            self._json = None

    def handle_data(self, data):
        if self._title:
            self.title += data
        if self._h1:
            self.headline += data
        if self._json is not None:
            self._json += data


def route_for(path, root):
    relative = path.relative_to(root).as_posix()
    return "/" + relative.removesuffix("index.html")


def catalog(root, prefix=""):
    """Use each reader's first appearance in a numbered issue."""
    issues, articles = {}, {}
    for path in sorted(root.glob("issue-*/index.html")):
        if path.parent.name == "issue-00":
            continue
        page = Page(path.read_text())
        published = page.meta.get("publication-date")
        if not published:
            raise SystemExit(f"Missing explicit publication-date: {path}")
        date.fromisoformat(published)
        route = route_for(path, root)
        issues[route] = {"date": published, "headline": page.headline.strip()}
        for href in page.links:
            href = urlsplit(href).path
            if prefix and href.startswith(prefix + "/"):
                href = href[len(prefix):]
            if re.fullmatch(r"/read/[^/]+/", href):
                articles.setdefault(href, {"issue": route, "date": published})
    for path in root.glob("read/*/index.html"):
        if route_for(path, root) not in articles:
            raise SystemExit(f"Reader is not linked from an issue: {path}")
    return issues, articles


def publication_catalog(root, prefix=""):
    """Public helper for validation without running a build."""
    return catalog(root, prefix)


def _remove_metadata(head):
    names = {"robots", "twitter:card", "twitter:title", "twitter:description", "twitter:image", "twitter:image:alt"}

    def keep(match):
        tag = match[0]
        parser = Page(tag)
        if parser.meta:
            key = next(iter(parser.meta))
            if key.startswith("og:") or key in names:
                return ""
        if re.search(r"\brel\s*=\s*[\"'](?:icon|shortcut icon|apple-touch-icon|manifest)[\"']", tag, re.I):
            return ""
        if re.search(r"\btype\s*=\s*[\"']application/rss\+xml[\"']", tag, re.I):
            return ""
        return tag

    head = re.sub(r"<(?:meta|link)\b[^>]*>", keep, head, flags=re.I)
    # Existing Article objects are replaced, so every page has one source of truth.
    return re.sub(r"<script\b[^>]*type=[\"']application/ld\+json[\"'][^>]*>.*?</script>", "", head, flags=re.S | re.I)


def apply_seo(root, base):
    base = base.rstrip("/")
    prefix = urlsplit(base).path.rstrip("/")
    issues, articles = catalog(root, prefix)
    social_file = root / "assets/social/images.json"
    social = json.loads(social_file.read_text()) if social_file.exists() else {}
    publisher = base + "/#publisher"
    website = base + "/#website"

    for path in root.rglob("*.html"):
        text = path.read_text()
        route = route_for(path, root)
        if route == "/issue-00/":
            continue
        ru = route.startswith("/ru/")
        en_route = route[3:] if ru else route
        locale = "/ru" if ru else ""
        canonical = base + route
        doc = Page(text)
        article = articles.get(en_route)
        headline = " ".join(doc.headline.split()) or doc.title.strip()
        description = doc.meta.get("description", "")
        image = doc.meta.get("og:image") or (doc.images[0]["src"] if doc.images else "")

        # A landscape story illustration is suitable for the journal/issue preview.
        # The approved cover remains unchanged on the actual journal page.
        if en_route == "/" or en_route == "/archive/" or en_route in issues:
            issue_route = en_route if en_route in issues else sorted(issues)[-1]
            issue_doc = Page((root / (locale.lstrip("/") + issue_route).lstrip("/") / "index.html").read_text())
            candidate = next((im for im in issue_doc.images if int(im.get("width", 0)) > int(im.get("height", 0))), None)
            if candidate:
                image = candidate["src"]

        image_url, image_info, image_alt = "", {}, headline
        if image:
            image_path = urlsplit(urljoin(canonical, image)).path
            if prefix and image_path.startswith(prefix + "/"):
                image_path = image_path[len(prefix):]
            image_info = social.get(image_path, {})
            image_url = base + image_info.get("path", image_path)
            match = next((im for im in doc.images if urlsplit(im["src"]).path.removeprefix(prefix) == image_path), None)
            if match:
                image_alt = match.get("alt") or headline

        metadata = {
            "og:type": "article" if article else "website",
            "og:title": doc.meta.get("og:title") or headline,
            "og:description": description,
            "og:url": canonical,
            "og:site_name": "B(ornot)2B",
            "og:locale": "ru_RU" if ru else "en_US",
            "og:locale:alternate": "en_US" if ru else "ru_RU",
            "twitter:card": "summary_large_image" if image_url else "summary",
            "twitter:title": doc.meta.get("og:title") or headline,
            "twitter:description": description,
        }
        if image_url:
            metadata.update({"og:image": image_url, "og:image:alt": image_alt,
                             "twitter:image": image_url, "twitter:image:alt": image_alt})
            if image_info:
                metadata.update({"og:image:width": str(image_info["width"]),
                                 "og:image:height": str(image_info["height"]), "og:image:type": "image/jpeg"})
        # No snippet length limit; permit large image previews without inventing keywords.
        metadata["robots"] = "noindex,follow" if route == "/404.html" else "index,follow,max-image-preview:large"
        declarations = "".join(
            f'<meta {"property" if key.startswith("og:") else "name"}="{key}" content="{escape(value, quote=True)}">'
            for key, value in metadata.items()
        )
        declarations += (
            f'<link rel="icon" href="{prefix}/favicon.ico" sizes="16x16 32x32 48x48">'
            f'<link rel="icon" type="image/svg+xml" href="{prefix}/favicon.svg" sizes="any">'
            f'<link rel="icon" type="image/png" href="{prefix}/favicon.png" sizes="96x96">'
            f'<link rel="apple-touch-icon" sizes="180x180" href="{prefix}/assets/brand/apple-touch-icon.png">'
            f'<link rel="manifest" href="{prefix}/site.webmanifest">'
            f'<link rel="stylesheet" href="{prefix}/assets/seo.css">'
            f'<link rel="alternate" type="application/rss+xml" title="B(ornot)2B — {"Русский" if ru else "English"}" href="{base}{locale}/feed.xml">'
        )
        graph = []
        if route == "/":
            graph.extend([
                {"@type": "WebSite", "@id": website, "url": base + "/", "name": "B(ornot)2B",
                 "alternateName": ["BORNOT2B", "B(or not)2B"], "inLanguage": ["en", "ru"], "publisher": {"@id": publisher}},
                {"@type": "Organization", "@id": publisher, "name": "B(ornot)2B", "url": base + "/about/",
                 "logo": {"@type": "ImageObject", "url": base + "/assets/brand/icon-512.png", "width": 512, "height": 512}},
            ])
        page_type = "AboutPage" if en_route == "/about/" else ("CollectionPage" if en_route in issues or en_route == "/archive/" else "WebPage")
        graph.append({"@type": page_type, "@id": canonical + "#webpage", "url": canonical,
                      "name": doc.title.strip(), "description": description,
                      "inLanguage": "ru" if ru else "en", "isPartOf": {"@id": website}})
        if article:
            existing = next((item for item in doc.structured if item.get("@type") == "Article"), {})
            published = existing.get("datePublished", article["date"])
            node = {"@type": "Article", "@id": canonical + "#article", "headline": headline,
                    "description": description, "mainEntityOfPage": {"@id": canonical + "#webpage"},
                    "inLanguage": "ru" if ru else "en", "datePublished": published,
                    "author": {"@type": "Organization", "@id": publisher, "name": "B(ornot)2B", "url": base + locale + "/about/"},
                    "publisher": {"@id": publisher}, "isPartOf": {"@id": base + locale + article["issue"] + "#webpage"}}
            if image_url:
                node["image"] = image_url
            # Metadata updates do not pretend that the reporting itself was revised.
            if existing.get("dateModified"):
                node["dateModified"] = existing["dateModified"]
            graph.append(node)
            issue_url = base + locale + article["issue"]
            breadcrumbs = [("Главная" if ru else "Home", base + locale + "/"),
                           (("Выпуск №" if ru else "Issue ") + article["issue"].split("-")[-1].strip("/"), issue_url),
                           (headline, canonical)]
            graph.append({"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": n, "name": name, "item": url}
                for n, (name, url) in enumerate(breadcrumbs, 1)]})
            published_day = date.fromisoformat(published)
            visible_date = published_day.strftime("%d.%m.%Y") if ru else f'{published_day.strftime("%B")} {published_day.day}, {published_day.year}'
            byline = (f'<p class="seo-meta"><a href="{prefix}{locale}/about/">B(ornot)2B</a> · '
                      f'{"Опубликовано" if ru else "Published"} <time datetime="{published}">{visible_date}</time> · '
                      f'<a href="{prefix}{locale}{article["issue"]}">{breadcrumbs[1][0]}</a></p>'
                      f'<p class="seo-share"><button type="button" data-share-url="{escape(canonical, quote=True)}">'
                      f'{"Скопировать ссылку" if ru else "Copy article link"}</button>'
                      f'<span role="status" aria-live="polite"></span></p>')
            text = re.sub(r"</h1\s*>", lambda match: match[0] + byline, text, count=1, flags=re.I)
            declarations += f'<script src="{prefix}/assets/share.js" defer></script>'
        declarations += '<script type="application/ld+json">' + json.dumps(
            {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":")
        ).replace("<", "\\u003c") + "</script>"
        head = re.search(r"<head\b[^>]*>.*?</head>", text, re.S | re.I)
        cleaned = _remove_metadata(head[0])
        text = text[:head.start()] + cleaned[:-7] + declarations + "</head>" + text[head.end():]
        footer_links = (f'<span class="seo-links"><a href="{prefix}{locale}/about/">{"О журнале" if ru else "About"}</a>'
                        f'<a href="{prefix}{locale}/feed.xml">RSS</a></span>')
        text = re.sub(r"</footer\s*>", lambda match: footer_links + match[0], text, count=1, flags=re.I)
        path.write_text(text)

    # RSS descriptions link readers back to the full article; no tracking or invented times.
    ET.register_namespace("dc", "http://purl.org/dc/elements/1.1/")
    ET.register_namespace("atom", "http://www.w3.org/2005/Atom")
    for locale, language in (("", "en"), ("/ru", "ru")):
        rss = ET.Element("rss", {"version": "2.0"})
        channel = ET.SubElement(rss, "channel")
        for tag, value in (("title", "B(ornot)2B"), ("link", base + locale + "/"), ("language", language),
                           ("description", "Аналитика бизнеса между компаниями" if locale else "Analysis of business between companies")):
            ET.SubElement(channel, tag).text = value
        ET.SubElement(channel, "{http://www.w3.org/2005/Atom}link", {"href": base + locale + "/feed.xml", "rel": "self", "type": "application/rss+xml"})
        for route, data in sorted(articles.items(), key=lambda pair: (pair[1]["date"], pair[0]), reverse=True)[:50]:
            doc = Page((root / (locale + route).lstrip("/") / "index.html").read_text())
            item = ET.SubElement(channel, "item")
            for tag, value in (("title", " ".join(doc.headline.split())), ("link", base + locale + route),
                               ("description", doc.meta["description"]), ("{http://purl.org/dc/elements/1.1/}date", data["date"]),
                               ("{http://purl.org/dc/elements/1.1/}creator", "B(ornot)2B")):
                ET.SubElement(item, tag).text = value
            ET.SubElement(item, "guid", {"isPermaLink": "true"}).text = base + locale + route
        (root / locale.lstrip("/") / "feed.xml").write_bytes(ET.tostring(rss, encoding="utf-8", xml_declaration=True))

    manifest = {"id": "./", "name": "B(ornot)2B", "short_name": "BORNOT2B", "start_url": "./", "scope": "./",
                "display": "browser", "lang": "en", "theme_color": "#ffca25", "background_color": "#ffca25",
                "icons": [{"src": "assets/brand/icon-192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "assets/brand/icon-512.png", "sizes": "512x512", "type": "image/png"}]}
    (root / "site.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
