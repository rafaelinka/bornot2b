# Search indexing and language URLs

English is the default edition at `https://bornot2b.com/`. Russian has its own homepage at `/ru/`. Each homepage is a permanent introduction to the journal, linking to the latest numbered issue; each numbered issue and full analysis keeps its own address. No language or IP redirect is required.

The build emits one self-canonical URL and reciprocal `en`, `ru` and `x-default` links for every published reader page. `x-default` points to the English version of the same page, rather than sending every article to the homepage. Russian pages retain their own canonical. Language and Open Graph metadata are normalized without changing page content or design.

`/sitemap.xml` contains the canonical reader URLs only. The legacy `/issue-00/` redirect is excluded. `/robots.txt` permits crawling and advertises the absolute sitemap address. Sitemap exclusion uses actual robots metadata, not the occurrence of the word `noindex` in article text.

No sitemap `lastmod` is emitted until a reliable per-page modification record is maintained. Rebuilding or deploying unchanged pages must not make them appear freshly edited. No invented publication dates, rankings, ratings or review results are added as structured data.

Validation checks all self-canonicals, reciprocal language pairs, English fallbacks, sitemap completeness and duplicates, robots exclusions, page language, sharing URLs and local references. Both the production domain and a GitHub Pages path prefix are supported.

## Google-side checks after publication

Submit `https://bornot2b.com/sitemap.xml` in the verified Search Console property. Inspect the English homepage, Russian homepage and one new full analysis. Request indexing for a small number of important URLs after live inspection confirms access and indexability; a sitemap or request does not guarantee inclusion or a time limit.

“Discovered — currently not indexed” is a crawl/indexing state, not by itself proof of a technical fault. “Page with redirect” is expected for URLs that intentionally lead to the canonical HTTPS/domain/path variant. Review the actual example URLs and Google-selected canonical before changing a redirect or excluding a page.

Official references:

- [Managing multilingual sites](https://developers.google.com/search/docs/specialty/international/managing-multi-regional-sites)
- [Localized versions and hreflang](https://developers.google.com/search/docs/specialty/international/localized-versions)
- [Canonical URLs](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls)
- [Build and submit a sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- [Page indexing report](https://support.google.com/webmasters/answer/7440203)
