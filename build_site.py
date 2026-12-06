"""Render the home page, journey and bibliography from curated public data."""
import json
import re
from collections import Counter
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / 'data/publications.json').read_text(encoding='utf-8'))
REVIEWS = json.loads((ROOT / 'data/peer-review.json').read_text(encoding='utf-8'))
WORKS = sorted(DATA['works'], key=lambda w: (w['year'], w['sort_date'], w['doi']), reverse=True)
YEAR = int(DATA['updated'][:4])
COUNTS = Counter(w['year'] for w in WORKS)
FIRST = sum(w['first_author'] for w in WORKS)
SOLE = sum(w['sole_author'] for w in WORKS)
KINDS = {'journal_article': 'Article', 'letter': 'Letter', 'perspective': 'Perspective',
         'opinion': 'Opinion', 'review': 'Review', 'case_report': 'Case report'}


def e(value):
    return escape(str(value), quote=True)


def page(title, description, body, active):
    prefix = '' if active == 'Home' else '../'
    path = {'Home': '', 'Publications': 'publications/', 'Journey': 'journey/'}[active]
    navigation = ''.join(
        f'<a href="{prefix}{target}"' + (' aria-current="page"' if label == active else '') + f'>{label}</a>'
        for label, target in [('Home', './'), ('Publications', 'publications/'), ('Software', 'software/'), ('Journey', 'journey/'), ('About', 'about/')])
    script = {
        'Home': '<link rel="stylesheet" href="assets/home.css?v=20261206"><link rel="stylesheet" href="assets/knowledge-cloud.css?v=20261206"><script src="assets/knowledge-cloud.js?v=20261112-r5" defer></script>',
        'Publications': '<link rel="stylesheet" href="../assets/catalogue.css?v=20261206"><script src="../assets/publications.js?v=20261112-r5" defer></script>',
        'Journey': '<link rel="stylesheet" href="../assets/journey.css?v=20261112-r5"><script src="../assets/journey.js?v=20261112-r5" defer></script>',
    }[active]
    body_class = f' class="{active.lower()}-page"'
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{e(description)}">
  <title>{e(title)} · Clemente García-Hidalgo</title>
  <link rel="canonical" href="https://torkitor.github.io/{path}">
  <meta property="og:title" content="{e(title)} · Clemente García-Hidalgo">
  <meta property="og:description" content="{e(description)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://torkitor.github.io/{path}">
  <meta property="og:image" content="https://torkitor.github.io/assets/portrait.jpg?v=20261112-r5">
  <link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
  <link rel="preload" href="{prefix}assets/fonts/instrument-serif-regular.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{prefix}assets/style.css?v=20261206">
{script}
</head>
<body{body_class}>
  <a class="skip-link" href="#main">Skip to content</a>
  <div class="page">
    <header class="site-header"><a class="wordmark" href="{prefix}./" aria-label="Clemente García-Hidalgo, home">CGH<span aria-hidden="true">.</span></a><nav aria-label="Main navigation">{navigation}</nav></header>
    <main id="main">{body}</main>
    <footer class="site-footer"><span>© {YEAR} Clemente García-Hidalgo</span><a href="https://github.com/torkitor">GitHub ↗</a></footer>
  </div>
</body>
</html>
'''


def authors(work):
    return ', '.join(f'<strong>{e(a["name"])}</strong>' if a['self'] else e(a['name']) for a in work['authors'])


def citation_details(work):
    value = str(work.get('citation_year', work['year']))
    if work.get('volume'):
        value += '; ' + str(work['volume'])
    if work.get('issue'):
        value += '(' + str(work['issue']) + ')'
    if work.get('pages'):
        value += ': ' + str(work['pages'])
    return value


def publication(work, number):
    badge = 'Sole author' if work['sole_author'] else 'First author' if work['first_author'] else ''
    badge_html = f'<span class="badge">{badge}</span>' if badge else ''
    pmid = f'<a href="https://pubmed.ncbi.nlm.nih.gov/{e(work["pmid"])}/">PubMed ↗</a>' if work.get('pmid') else ''
    translations = ''.join(f'<a href="https://doi.org/{e(doi)}">Spanish edition ↗</a>' for doi in work['doi_aliases'])
    topics = ''.join(f'<span class="topic">{e(topic)}</span>' for topic in work['topics'])
    note = f'<p class="source-note">{e(work["note"])}</p>' if work.get('note') else ''
    return f'''<article class="publication" data-publication data-year="{work['year']}" data-doi="{e(work['doi'])}" data-topics="{e('|'.join(work['topics']))}" data-first="{str(work['first_author']).lower()}" id="paper-{number}">
      <span class="pub-number" aria-hidden="true">{number:02d}</span>
      <div><div class="pub-topline"><span class="venue">{e(work['journal'])}</span>{badge_html}<span class="pub-kind">{KINDS[work['category']]}</span></div>
        <h3><a href="https://doi.org/{e(work['doi'])}">{e(work['title'].rstrip('.'))}</a></h3>
        <p class="authors">{authors(work)}</p>
        <div class="pub-details"><span>{e(citation_details(work))}</span>{topics}</div>
        <div class="links-row"><a href="https://doi.org/{e(work['doi'])}">DOI ↗</a>{pmid}{translations}</div>{note}
      </div>
    </article>'''


def catalogue():
    years = ''.join(f'<option value="{year}">{year} ({COUNTS[year]})</option>' for year in sorted(COUNTS, reverse=True))
    topics = ''.join(f'<option value="{e(topic)}">{e(topic)}</option>' for topic in sorted({t for w in WORKS for t in w['topics']}))
    groups = []
    for year in sorted(COUNTS, reverse=True):
        items = '\n'.join(publication(w, len(WORKS) - i) for i, w in enumerate(WORKS) if w['year'] == year)
        label = 'publication' if COUNTS[year] == 1 else 'publications'
        groups.append(f'<section class="year-group" id="year-{year}" aria-labelledby="heading-{year}"><h2 id="heading-{year}">{year} <span>{COUNTS[year]} {label}</span></h2>{items}</section>')
    return f'''
      <div class="publication-heading"><div><p class="eyebrow">Research record / {min(COUNTS)}–{max(COUNTS)}</p><h1>Publications</h1><p class="subtitle">Neuroimaging, rigorous methods and medical AI.</p></div><div class="publication-total"><span class="total-mark">{len(WORKS)}</span><span class="total-caption">journal publications</span></div></div>
      <p class="catalogue-summary"><strong>{FIRST} first-author publications</strong>, including <strong>{SOLE} sole-author works</strong>. {COUNTS[YEAR]} publications in {YEAR}, across research articles, methodological contributions, perspectives and correspondence.</p>
      <div class="links-row"><a href="publications.bib" download>Download BibTeX ↓</a><a href="https://orcid.org/0009-0001-6672-2714">ORCID ↗</a><a href="https://pubmed.ncbi.nlm.nih.gov/?term=Garcia-Hidalgo+C%5BAuthor%5D">PubMed ↗</a></div>
      <form id="publication-filters" class="filter-panel" aria-label="Filter publications" hidden>
        <div class="filter-grid">
          <div class="filter-field"><label for="publication-search">SEARCH THE BIBLIOGRAPHY</label><input id="publication-search" name="search" type="search" placeholder="Title, author, journal or DOI" autocomplete="off"></div>
          <div class="filter-field"><label for="publication-year">YEAR</label><select id="publication-year" name="year"><option value="">All years</option>{years}</select></div>
          <div class="filter-field"><label for="publication-topic">RESEARCH AREA</label><select id="publication-topic" name="topic"><option value="">All areas</option>{topics}</select></div>
        </div>
        <div class="filter-bottom"><label class="check-label" for="first-author"><input type="checkbox" id="first-author" name="first">First author, including sole author</label><button class="reset" id="reset-filters" type="button">Reset filters</button></div>
      </form>
      <div class="results-row"><span id="result-count" role="status" aria-live="polite" aria-atomic="true">{len(WORKS)} publications</span><span>Newest first · name in bold</span></div>
      <p class="no-results" id="no-results" hidden>No publications match these filters. Try a broader search or reset the filters.</p>
      {''.join(groups)}
    '''


def home():
    selected = [('10.1016/j.ejrad.2026.113218', 'Quantitative neuroimaging'),
                ('10.1007/s00330-026-12932-7', 'Radiomics & analytical validity'),
                ('10.1007/s10278-026-02421-0', 'Synthetic data & privacy'),
                ('10.2196/106199', 'Medical AI & psychometrics')]
    entries = []
    for doi, label in selected:
        work = next(w for w in WORKS if w['doi'] == doi)
        entries.append(f'<article class="entry"><p class="eyebrow">{e(label)} · {work["year"]}</p><h3><a href="https://doi.org/{e(doi)}">{e(work["title"].rstrip("."))}</a></h3><p class="meta">{e(work["journal"])} · {"Sole author" if work["sole_author"] else "First author"}</p></article>')
    metrics = ''.join(f'<div class="metric" data-metric="{key}"><strong>{value}</strong><span>{label}</span></div>' for key, value, label in [
        ('publications', len(WORKS), 'Journal publications'),
        ('first', FIRST, 'First-author works'),
        ('sole', SOLE, 'Sole-author works')])
    latest = WORKS[0]
    return f'''
      <div class="hero">
        <div class="hero-identity">
          <p class="eyebrow">MD, MSc · PhD candidate</p>
          <h1>Clemente <em>García-Hidalgo</em></h1>
          <p class="subtitle">Radiology, Medical Imaging and AI</p>
        </div>
        <figure class="hero-photo"><img class="portrait" src="assets/portrait.jpg?v=20261112-r5" width="1280" height="853" fetchpriority="high" alt="Clemente García-Hidalgo in his white coat"></figure>
        <div class="hero-notes">
          <p class="affiliation">Radiology resident at Hospital Morales Meseguer, Murcia. PhD candidate at the Translational Imaging Biomarkers Group of Bellvitge–IDIBELL, Barcelona. Albert Pons-Escoda’s lab.</p>
          <div class="hero-actions"><a class="button" href="publications/">Publications <span aria-hidden="true">→</span></a><a href="journey/">My journey <span aria-hidden="true">→</span></a><a href="#awards-news">Awards <span aria-hidden="true">↓</span></a></div>
        </div>
      </div>

      <div class="record-strip"><div class="metrics" aria-label="Publication record">{metrics}</div>
        <article class="latest-work"><p class="eyebrow">Latest publication · {e(latest['journal'])}</p><h2><a href="https://doi.org/{e(latest['doi'])}">{e(latest['title'].rstrip('.'))} <span aria-hidden="true">↗</span></a></h2></article>
      </div>
      {highlights()}
      <section class="journey-preview" aria-labelledby="journey-preview-heading">
        <figure><img src="assets/journey/tribio-phd-2026.jpg" width="1280" height="719" loading="lazy" alt="Clemente with colleagues from the Bellvitge research team"><figcaption>With the Bellvitge research team.</figcaption></figure>
        <div><p class="eyebrow">2017 — now</p><h2 id="journey-preview-heading">The journey<br>behind the work.</h2><p>From medical school in Murcia to doctoral research at Bellvitge: the people, places and shared milestones along the way.</p><a class="text-link" href="journey/">Explore my journey →</a></div>
      </section>
      {peer_review(compact=True)}
      <section id="knowledge-map" aria-labelledby="knowledge-heading">
        <div class="section-heading"><h2 id="knowledge-heading">Research fields</h2></div>
        <div class="knowledge-stage" hidden><canvas id="knowledge-canvas" tabindex="0" role="img" aria-label="Interactive three-dimensional map of six research fields" aria-describedby="knowledge-help"></canvas><div class="knowledge-toolbar"><p id="knowledge-help">Drag horizontally to rotate. Arrow keys also move the view.</p><button id="knowledge-pause" type="button">Pause rotation</button></div></div>
        <div class="knowledge-fields" role="group" aria-label="Choose a research field" hidden><button type="button" data-field="mri">Quantitative MRI</button><button type="button" data-field="oncology">Neuro-oncology</button><button type="button" data-field="radiomics">Radiomics</button><button type="button" data-field="ai">Medical AI</button><button type="button" data-field="statistics">Biostatistics</button><button type="button" data-field="software">Research software</button></div>
        <div class="knowledge-selection" hidden><div id="knowledge-detail" aria-live="polite" aria-atomic="true"><h3>Quantitative MRI</h3><p>Perfusion imaging and the interpretation of vascular and metabolic biomarkers in brain tumours.</p></div><a id="knowledge-link" href="publications/?topic=Neuroimaging">Explore related publications</a></div>
        <div class="knowledge-fallback"><p>My work connects quantitative MRI and neuro-oncology with radiomics, medical AI, biostatistics and research software.</p><div class="links-row"><a href="publications/?topic=Neuroimaging">MRI &amp; neuro-oncology</a><a href="publications/?topic=Radiomics%20%26%20methods">Radiomics &amp; biostatistics</a><a href="publications/?topic=Medical%20AI">Medical AI</a><a href="software/">Research software</a></div></div>
      </section>
      <section aria-labelledby="selected-heading"><div class="section-heading"><h2 id="selected-heading">Selected publications</h2><a href="publications/">All {len(WORKS)} publications →</a></div>{''.join(entries)}</section>
      <section class="contact" aria-labelledby="contact-heading"><h2 id="contact-heading">Contact</h2><p><a href="mailto:clemente292@gmail.com">clemente292@gmail.com</a></p><p>For research collaborations and scientific correspondence.</p><div class="links-row" aria-label="Professional profiles"><a href="https://orcid.org/0009-0001-6672-2714">ORCID ↗</a><a href="https://github.com/torkitor">GitHub ↗</a><a href="https://www.linkedin.com/in/clementegarciahidalgo/">LinkedIn ↗</a></div></section>
    '''


def highlights():
    data = json.loads((ROOT / 'data/highlights.json').read_text(encoding='utf-8'))
    features = []
    for index, item in enumerate(data['features']):
        photo = f'<img src="{e(item["image"])}" width="{item["width"]}" height="{item["height"]}" loading="lazy" alt="{e(item["alt"])}">' if item.get('image') else ''
        credit = f'<a href="{e(item["image_source"])}">{e(item["credit"])}</a>' if item.get('credit') else ''
        title = f'<p class="eyebrow">{e(item["label"])}</p><h3><a href="{e(item["url"])}">{e(item["title"])}</a></h3>'
        if index == 0:
            figure = f'<figure>{photo}<figcaption>{credit}</figcaption></figure>' if photo else ''
            secondary = f'<a href="{e(item["secondary_url"])}">{e(item["secondary_label"])} ↗</a>' if item.get('secondary_url') else ''
            sources = f'<div class="press-links"><a href="{e(item["url"])}">{e(item["source"])} ↗</a>{secondary}</div>'
            features.append(f'<article class="lead-story">{figure}{title}<p>{e(item["text"])}</p>{sources}</article>')
        else:
            credit_line = f'<p class="photo-credit">{credit}</p>' if credit else ''
            features.append(f'<article class="brief-story">{photo}<div>{title}<p>{e(item["text"])}</p>{credit_line}</div></article>')
    awards = ''.join(f'<li><h3><a href="{e(item["url"])}">{e(item["title"])}</a></h3><p>{e(item["detail"])}</p></li>' for item in data['recognition'])
    stories = f'<div class="press-grid">{features[0]}<div class="press-briefs">{"".join(features[1:])}</div></div>' if features else ''
    return f'''<section id="awards-news" aria-labelledby="awards-news-heading"><div class="section-heading"><h2 id="awards-news-heading">Awards &amp; in the news</h2><a href="about/#recognition">Full recognition history →</a></div>{stories}<ul class="award-list">{awards}</ul></section>'''


def journey():
    data = json.loads((ROOT / 'data/journey.json').read_text(encoding='utf-8'))

    def photos(ids, hero=False):
        figures = []
        for index, image_id in enumerate(ids):
            item = data['images'][image_id]
            loading = 'fetchpriority="high"' if hero and index == 0 else 'loading="lazy"'
            figures.append(f'<figure><img src="../{e(item["src"])}" width="{item["width"]}" height="{item["height"]}" {loading} alt="{e(item["alt"])}"><figcaption>{e(item["caption"])} <a href="{e(item["source_url"])}">{e(item["credit"])}</a></figcaption></figure>')
        return ''.join(figures)

    chapters = []
    for item in data['chapters']:
        paragraphs = ''.join(f'<p>{e(text)}</p>' for text in item['paragraphs'])
        links = ''.join(f'<a href="{e(link["url"])}">{e(link["label"])} ↗</a>' for link in item['links'])
        honors = ''.join(f'<li>{e(text)}</li>' for text in item['honors'])
        if honors:
            honors = f'<ul class="journey-honors">{honors}</ul>'
        media = f'<div class="journey-media">{photos(item["images"])}</div>' if item['images'] else ''
        no_media = '' if item['images'] else ' without-media'
        chapters.append(f'''<article class="journey-chapter{no_media}" id="{e(item['id'])}" data-milestone="{e(item['id'])}" data-year="{e(item['year'])}" tabindex="-1">
          <div class="journey-marker" aria-hidden="true"></div><div class="journey-copy">
            <p class="eyebrow">{e(item['date'])} / {e(item['category'])}</p><h2>{e(item['title'])}</h2>
            <p class="journey-subtitle">{e(item['subtitle'])}</p>{paragraphs}
            <div class="journey-links">{links}</div>{honors}
          </div>{media}</article>''')
    index = ''.join(f'<a href="#{e(item["id"])}" data-chapter-link="{e(item["id"])}">{e(item["index_label"])}</a>' for item in data['chapters'])
    return f'''<div class="journey-intro"><p class="eyebrow">A personal timeline</p><h1>{e(data['title'])}</h1><p class="lead">{e(data['intro'])}</p><p class="journey-years">{e(data['years'])}</p></div>
      <div class="journey-hero-media">{photos(data['hero_images'], hero=True)}</div>
      <nav class="journey-index" aria-label="Journey chapters">{index}</nav>
      <section class="journey-timeline" id="journey-timeline" aria-label="Career timeline"><div class="journey-track" aria-hidden="true"><div class="journey-progress"></div></div>{''.join(chapters)}</section>
      <section class="contact"><h2>The work continues.</h2><p>Explore the research, or get in touch about a collaboration.</p><div class="links-row"><a href="../publications/">Publications →</a><a href="../about/#recognition">Full recognition history →</a><a href="mailto:clemente292@gmail.com">Get in touch ↗</a></div></section>'''


def peer_review(compact=False):
    entries = []
    for journal in REVIEWS['journals']:
        if journal['featured']:
            name = f'<a href="{e(journal["url"])}">{e(journal["name"])}</a>' if journal.get('url') else e(journal['name'])
            entries.append(f'<article data-review-journal="{e(journal["name"])}"><h3>{name}</h3><p class="journal-role">{e(journal["role"])}</p></article>')
    others = '<a class="text-link" href="about/#peer-review">More editorial and reviewing service ↗</a>' if compact else ''
    if not compact:
        names = ''.join(f'<li data-review-journal="{e(j["name"])}">{e(j["name"])}</li>' for j in REVIEWS['journals'] if not j['featured'])
        others = f'<details class="archive"><summary>Other journals reviewed</summary><ul class="journal-list">{names}</ul></details>'
    section_class = 'editorial-feature' if compact else 'editorial-profile'
    content = f'''<section class="{section_class}" id="peer-review" aria-labelledby="peer-review-heading"><h2 id="peer-review-heading">Editorial work &amp; peer review</h2><div class="journal-grid">{''.join(entries)}</div>{others}</section>'''
    return content if compact else '<!-- PEER REVIEW START -->\n      ' + content + '\n      <!-- PEER REVIEW END -->'


def bibtex_value(value):
    return str(value).replace('\\', r'\textbackslash{}').replace('&', r'\&').replace('%', r'\%').replace('_', r'\_').replace('#', r'\#')


def bibliography():
    entries = []
    for w in WORKS:
        fields = {'author': ' and '.join(a['family'] + ', ' + a['given'] for a in w['authors']),
                  'title': '{' + w['title'].rstrip('.') + '}', 'journal': w['journal'], 'year': w.get('citation_year', w['year']),
                  'volume': w.get('volume'), 'number': w.get('issue'), 'pages': w.get('pages'),
                  'doi': w['doi'], 'url': 'https://doi.org/' + w['doi']}
        if w.get('note'):
            fields['note'] = w['note']
        key = 'cgh' + str(w['year']) + '_' + re.sub(r'[^a-z0-9]+', '_', w['doi'].lower())
        content = ',\n'.join(f'  {k} = {{{bibtex_value(v)}}}' for k, v in fields.items() if v)
        entries.append(f'@article{{{key},\n{content}\n}}')
    return '% UTF-8 bibliography; translated editions grouped as one work.\n\n' + '\n\n'.join(entries) + '\n'


if __name__ == '__main__':
    about_path = ROOT / 'about/index.html'
    about = about_path.read_text(encoding='utf-8')
    start, end = '<!-- PEER REVIEW START -->', '<!-- PEER REVIEW END -->'
    assert about.count(start) == about.count(end) == 1, 'Expected one peer-review section in About'
    before, remaining = about.split(start, 1)
    _, after = remaining.split(end, 1)
    about_path.write_text(before + peer_review() + after, encoding='utf-8')
    (ROOT / 'index.html').write_text(page('Radiology, Medical Imaging and AI',
        f'Clemente García-Hidalgo, MD, MSc. Radiology, medical imaging and AI. {len(WORKS)} journal publications; {FIRST} first-author works.', home(), 'Home'), encoding='utf-8')
    (ROOT / 'publications/index.html').write_text(page('Publications',
        f'{len(WORKS)} journal publications by Clemente García-Hidalgo, including {FIRST} first-author and {SOLE} sole-author works. Search the complete bibliography and download BibTeX.', catalogue(), 'Publications'), encoding='utf-8')
    (ROOT / 'publications/publications.bib').write_text(bibliography(), encoding='utf-8')
    (ROOT / 'journey').mkdir(exist_ok=True)
    (ROOT / 'journey/index.html').write_text(page('My journey',
        'The training, people and collaborations behind Clemente García-Hidalgo’s work in radiology, medical imaging and AI.', journey(), 'Journey'), encoding='utf-8')
    print(f'Built home, journey, {len(WORKS)}-work catalogue and BibTeX bibliography.')
