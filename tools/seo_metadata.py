"""Offline, product-agnostic final SEO pass. Never changes body claims or robots.

Call after writing all page/support files and before validation/publication.
Only metadata, misplaced document titles and internal legal URL paths are edited.
"""
from pathlib import Path
from html import escape, unescape
import json
import re
import xml.etree.ElementTree as ET

LOCALES = {
    'en': ('Product Details, Price and FAQs', 'Read product information about {name}, including the format, offer details and frequently asked questions. Confirm current terms with the seller.'),
    'es': ('Detalles, precio y preguntas frecuentes', 'Consulta información sobre {name}, su formato, los detalles de la oferta y las preguntas frecuentes. Confirma las condiciones actuales con el vendedor.'),
    'pt': ('Detalhes, preço e perguntas frequentes', 'Consulte informações sobre {name}, seu formato, os detalhes da oferta e as perguntas frequentes. Confirme as condições atuais com o vendedor.'),
    'fr': ('Détails, prix et questions fréquentes', 'Consultez les informations sur {name}, son format, les détails de l’offre et les questions fréquentes. Vérifiez les conditions auprès du vendeur.'),
    'de': ('Details, Preis und häufige Fragen', 'Informieren Sie sich über {name}, das Format, die Angebotsdetails und häufige Fragen. Prüfen Sie die aktuellen Bedingungen direkt beim Verkäufer.'),
    'hi': ('विवरण, कीमत और अक्सर पूछे गए सवाल', '{name} के प्रारूप, ऑफ़र के विवरण और अक्सर पूछे गए सवालों की जानकारी पढ़ें। वर्तमान शर्तों की पुष्टि खरीदने से पहले सीधे विक्रेता से करें।'),
}
LEGAL = {
    'about': ('About', 'This Site and Its Disclosures', 'Learn about this independent {name} affiliate site, its stated content standards, editorial information and commission disclosures.'),
    'disclaimer': ('', 'Disclaimer: Affiliate and Advice Terms', 'Read the {name} site disclaimers covering affiliate commissions, informational content, individual results, pricing and third-party trademarks.'),
    'privacy-policy': ('', 'Privacy Policy: Data and Third Parties', 'Read this site’s privacy policy covering analytics, affiliate links, third-party cookies, session storage, stated data practices and visitor rights.'),
}

def bounded_title(name, prefix, suffix):
    lead = (prefix + ' ') if prefix else ''
    budget = 60-len(lead)-len(suffix)-2
    topic = name[:max(1,budget)].rstrip()
    title = f'{lead}{topic}: {suffix}'
    if len(title)<30: title += ' - Site Information'
    return title[:60].rstrip()

def metadata(name, route, locale='en'):
    slug = route.strip('/')
    if slug in LEGAL:
        prefix,suffix,description = LEGAL[slug]
    else:
        prefix = ''
        suffix,description = LOCALES.get(locale,LOCALES['en'])
        if locale not in LOCALES: suffix += f' ({locale})'
    title = bounded_title(name,prefix,suffix)
    description = description.format(name=name)
    if len(description)>160:
        description = description[:157].rsplit(' ',1)[0].rstrip(' ,;:') + '…'
    if len(description)<80:
        description += ' Review the seller’s current information before deciding.'
    return title,description

def _put_meta(head, attribute, key, value):
    pattern = rf'<meta\b(?=[^>]*\b{attribute}=["\']{re.escape(key)}["\'])[^>]*>'
    tag = f'<meta {attribute}="{key}" content="{escape(value,quote=True)}">'
    if re.search(pattern,head,re.I): return re.sub(pattern,lambda _:tag,head,flags=re.I)
    return head+'\n'+tag

def repair_html(source, name, origin, route, locale, image):
    title,description = metadata(name,route,locale)
    source = re.sub(r'<title\b[^>]*>.*?</title>','',source,flags=re.I|re.S)
    match = re.search(r'(<head\b[^>]*>)(.*?)(</head>)(.*)',source,re.I|re.S)
    if not match: raise ValueError('Document must have an explicit head')
    before = source[:match.start()]
    before = re.sub(r'(<html\b[^>]*\blang=)["\'][^"\']*["\']',lambda m:m[1]+'"'+locale+'"',before,flags=re.I)
    head,body = match[2],match[4]
    head = head.replace('<script type="text/javascript">','<script>')
    body = body.replace('<div class="stars" aria-label=', '<div class="stars" role="img" aria-label=')
    canonical = origin+route
    head += f'\n<title>{escape(title)}</title>'
    head = _put_meta(head,'name','description',description)
    canonical_tag = f'<link rel="canonical" href="{escape(canonical,quote=True)}">'
    pattern = r'<link\b(?=[^>]*\brel=["\']canonical["\'])[^>]*>'
    if re.search(pattern,head,re.I): head = re.sub(pattern,lambda _:canonical_tag,head,flags=re.I)
    else: head += '\n'+canonical_tag
    for key,value in [('og:type','website'),('og:url',canonical),('og:title',title),('og:description',description),('og:image',origin+image)]:
        head = _put_meta(head,'property',key,value)
    head = _put_meta(head,'property','og:locale',{'en':'en_US','es':'es_ES','pt':'pt_BR','fr':'fr_FR','de':'de_DE','hi':'hi_IN'}.get(locale,locale))
    head = _put_meta(head,'name','twitter:card','summary_large_image')
    for key,value in [('twitter:title',title),('twitter:description',description),('twitter:image',origin+image)]:
        head = _put_meta(head,'name',key,value)
    found = False
    def page_schema(match):
        nonlocal found
        data = json.loads(match[1])
        if isinstance(data,dict) and data.get('@type') in ['WebPage','AboutPage']:
            found = True
            data.update({'@id':canonical+'#webpage','url':canonical,'name':title,'description':description,'inLanguage':locale})
            return '<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+'</script>'
        return match[0]
    head = re.sub(r'<script\s+type="application/ld\+json">(.*?)</script>',page_schema,head,flags=re.I|re.S)
    if not found:
        data = {'@context':'https://schema.org','@type':'AboutPage' if route=='/about' else 'WebPage','@id':canonical+'#webpage','url':canonical,'name':title,'description':description,'inLanguage':locale,'image':origin+image}
        head += '\n<script type="application/ld+json">'+json.dumps(data,ensure_ascii=False).replace('<','\\u003c')+'</script>'
    # Convert internal legal links only, not affiliate destinations or anchors.
    body = re.sub(r'(href=["\'])(/?(?:about|disclaimer|privacy-policy))\.html(["\'])',r'\1\2\3',body,flags=re.I)
    body = re.sub(r'(href=["\'])'+re.escape(origin)+r'/(about|disclaimer|privacy-policy)\.html(["\'])',lambda m:m[1]+origin+'/'+m[2]+m[3],body,flags=re.I)
    head = re.sub(r'[ \t]+\n','\n',head)
    return before+match[1]+head+match[3]+body

def finalize_site_metadata(folder, domain, name):
    folder = Path(folder)
    origin = 'https://'+domain.removeprefix('https://').rstrip('/')
    image = next((p for p in ['/images/product-box.png','/images/hero-image.png'] if (folder/p.lstrip('/')).is_file()),None)
    if not image:
        image = next(('/'+p.relative_to(folder).as_posix() for p in sorted((folder/'images').glob('*')) if p.suffix.lower() in ['.png','.jpg','.jpeg','.webp']),None)
    if not image: raise ValueError('A real local social image is required before publication')
    old_entries = {}
    if (folder/'sitemap.xml').exists():
        old_tree=ET.parse(folder/'sitemap.xml')
        for row in old_tree.getroot():
            loc=row.find('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')
            if loc is not None and loc.text:
                old_entries[loc.text.removesuffix('.html')]=[(item.tag.split('}')[-1],item.text) for item in row if item is not loc]
    pages = [p for p in folder.glob('*.html') if p.name not in ['404.html']]
    pages += [p for p in folder.glob('*/index.html') if p.parent.name in LOCALES]
    urls = []
    for path in sorted(pages):
        relative = path.relative_to(folder).as_posix()
        route = '/' if relative=='index.html' else '/'+relative.removesuffix('index.html') if relative.endswith('/index.html') else '/'+relative.removesuffix('.html')
        locale = path.parent.name if '/' in relative else 'en'
        source = path.read_text(encoding='utf-8')
        # Preserve noindex pages and exclude them from the public sitemap.
        noindex = re.search(r'<meta\b(?=[^>]*name=["\']robots["\'])(?=[^>]*content=["\'][^"\']*noindex)[^>]*>',source,re.I)
        fixed = repair_html(source,name,origin,route,locale,image)
        path.write_text(fixed,encoding='utf-8')
        if not noindex: urls.append(origin+route)
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('  <url><loc>'+escape(url)+'</loc>'+''.join('<'+key+'>'+escape(value or '')+'</'+key+'>' for key,value in old_entries.get(url,[]))+'</url>\n' for url in urls)+'</urlset>\n'
    (folder/'sitemap.xml').write_text(sitemap,encoding='utf-8')
    llms = folder/'llms.txt'
    if llms.exists():
        text = llms.read_text(encoding='utf-8')
        for slug in LEGAL: text = text.replace(origin+'/'+slug+'.html',origin+'/'+slug)
        text = re.sub(r'\n## Canonical Site Pages\n.*?(?=\n## |\Z)','',text,flags=re.S)
        text += '\n## Canonical Site Pages\n\n'+''.join('- '+url+'\n' for url in urls)
        llms.write_text(text,encoding='utf-8')
    titles,descriptions=set(),set()
    for path in pages:
        source=path.read_text(encoding='utf-8')
        head=re.search(r'<head\b[^>]*>(.*?)</head>',source,re.I|re.S)[1]
        page_titles=re.findall(r'<title>([^<]*)</title>',source,re.I)
        if len(page_titles)!=1 or '<title>' not in head: raise ValueError(f'{path}: title must appear once, inside head')
        title=unescape(page_titles[0])
        description=unescape(re.search(r'<meta name="description" content="([^"]*)"',head)[1])
        if not 30<=len(title)<=60 or title in titles: raise ValueError(f'{path}: invalid/duplicate title')
        if not 80<=len(description)<=160 or description in descriptions: raise ValueError(f'{path}: invalid/duplicate description')
        if len(re.findall(r'<h1\b',source,re.I))!=1: raise ValueError(f'{path}: exactly one H1 is required')
        titles.add(title);descriptions.add(description)
    return urls
