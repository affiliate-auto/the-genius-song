"""Validate a complete Pages artifact; --live also refuses body-content drift."""
from pathlib import Path
from html import unescape
import argparse
import json
import re
import xml.etree.ElementTree as ET
from urllib.request import Request, urlopen

ORIGIN = 'https://thegeniussong-usa.cc'

def body(source):
    value = re.search(r'<body\b[^>]*>(.*?)</body>', source, re.I | re.S)
    assert value, 'Missing body'
    value = re.sub(r'<title\b[^>]*>.*?</title>', '', value[1], flags=re.I | re.S)
    # Only known structural/link corrections; no text/claim/affiliate rewrites.
    value = re.sub(r'\s+role="img"', '', value)
    value = value.replace(' id="genius-song-faqs"', '')
    # Cloudflare's existing edge analytics injection is not source-content drift.
    value = re.sub(r'<script\b(?=[^>]*\bsrc=["\']https://static\.cloudflareinsights\.com/beacon\.min\.js/[^"\']+["\'])[^>]*>\s*</script>', '', value, flags=re.I)
    value = re.sub(r'(href="/?(?:about|disclaimer|privacy-policy))\.html"', r'\1"', value)
    return re.sub(r'\s+', ' ', value).strip()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--verify-published', action='store_true')
    args = parser.parse_args()
    root = args.directory.resolve()
    pages = [('index.html', '/', 'en')]
    pages += [(f'{lang}/index.html', f'/{lang}/', lang) for lang in ['es','pt','fr','de','hi'] if (root/lang/'index.html').is_file()]
    pages += [(f'{slug}.html', f'/{slug}', 'en') for slug in ['about','disclaimer','privacy-policy']]
    titles, descs, canonicals = set(), set(), set()
    for filename, route, lang in pages:
        source = (root/filename).read_text(encoding='utf-8')
        head = re.search(r'<head\b[^>]*>(.*?)</head>', source, re.I | re.S)
        assert head and source.lower().index('</head>') < source.lower().index('<body'), filename
        title = re.findall(r'<title>([^<]*)</title>', source, re.I)
        assert len(title)==1 and re.search(r'<title>', head[1], re.I), f'{filename}: title must be in head exactly once'
        title = unescape(title[0])
        description = re.findall(r'<meta\s+name="description"\s+content="([^"]*)"', head[1], re.I)
        canonical = re.findall(r'<link\s+rel="canonical"\s+href="([^"]*)"', head[1], re.I)
        assert len(description)==1 and 80<=len(unescape(description[0]))<=160, f'{filename}: description length/count'
        assert 30<=len(title)<=60 and title not in titles, f'{filename}: title length/duplicate'
        assert description[0] not in descs, f'{filename}: duplicate description'
        assert canonical==[ORIGIN+route], f'{filename}: incorrect canonical'
        assert len(re.findall(r'<h1\b', source, re.I))==1, f'{filename}: H1 count'
        assert re.search(r'<html\b[^>]*\blang="'+re.escape(lang)+r'(?:-[^"]+)?"',source,re.I), f'{filename}: language'
        for prop in ['og:title','og:description','og:image']:
            assert re.search(r'<meta\s+property="'+prop+r'"\s+content="[^"]+"',head[1],re.I), f'{filename}: {prop}'
        for image in re.findall(r'<meta\s+property="og:image"\s+content="([^"]+)"',head[1],re.I):
            assert image.startswith(ORIGIN+'/images/') and (root/image[len(ORIGIN)+1:]).is_file(), f'{filename}: social image'
        blocks = re.findall(r'<script\s+type="application/ld\+json">(.*?)</script>',head[1],re.I|re.S)
        assert blocks, f'{filename}: no JSON-LD'
        for block in blocks:
            json.loads(block)
        titles.add(title); descs.add(description[0]); canonicals.add(canonical[0])
        if args.live or args.verify_published:
            with urlopen(Request(ORIGIN+route,headers={'User-Agent':'Mozilla/5.0'}),timeout=30) as response:
                assert response.status==200 and response.url==ORIGIN+route, f'{filename}: live URL mismatch'
                live = response.read().decode('utf-8')
            assert body(source)==body(live), f'{filename}: STOP: body differs from live; reconcile current production source first'
            if args.verify_published:
                live_head=re.search(r'<head\b[^>]*>(.*?)</head>',live,re.I|re.S)
                assert live_head, f'{filename}: live head missing'
                assert re.findall(r'<title>([^<]*)</title>',live_head[1],re.I)==re.findall(r'<title>([^<]*)</title>',head[1],re.I), f'{filename}: live title has not updated'
                assert re.findall(r'<meta\s+name="description"\s+content="([^"]*)"',live_head[1],re.I)==description, f'{filename}: live description mismatch'
                assert re.findall(r'<link\s+rel="canonical"\s+href="([^"]*)"',live_head[1],re.I)==canonical, f'{filename}: live canonical mismatch'
        print(f'PASS {filename}')
    listed = [node.text for node in ET.parse(root/'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    assert len(listed)==len(set(listed)) and set(listed)==canonicals, 'Sitemap differs from canonical pages'
    for path in ['_headers','robots.txt','llms.txt','functions/go.js','functions/_middleware.js']:
        assert (root/path).is_file(), f'Incomplete production artifact: {path}'
    print('PASS release preflight' + (' including published metadata verification' if args.verify_published else ' including live body comparison' if args.live else ' (offline only)'))

if __name__=='__main__':
    main()
