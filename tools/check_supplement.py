#!/usr/bin/env python3
"""Static, dependency-free consistency check for the BERTmaxxing supplement."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import csv
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
failures = []

def check(test, description):
    if test:
        print('PASS:', description)
    else:
        print('FAIL:', description)
        failures.append(description)

def csv_rows(name):
    with (ROOT / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

class PageLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
    def handle_starttag(self, tag, attrs):
        props=dict(attrs)
        for attr in ('src', 'href'):
            if attr in props and props[attr]:
                self.links.append(props[attr])

paths=['index.html','glossary.html'] + [str(p.relative_to(ROOT)) for p in (ROOT/'figures').glob('s*.html')]
for rel in paths:
    page=ROOT/rel
    check(page.is_file(), f'HTML file {rel}')
    if not page.is_file(): continue
    parser=PageLinks()
    parser.feed(page.read_text(encoding='utf-8'))
    for link in parser.links:
        val=urlsplit(link)
        if val.scheme or val.netloc or not val.path: continue
        target=(page.parent / unquote(val.path)).resolve()
        check(target.is_relative_to(ROOT) and target.is_file(), f'{rel} -> {link}')

counts=csv_rows('tables/topic_summary.csv')
check(len(counts)==8, 'eight topics')
check([int(r['Topic']) for r in counts]==list(range(8)), 'topic IDs 0–7')
check(sum(int(r['Threads (n)']) for r in counts)==1076, '1,076 assigned threads')
overall=csv_rows('tables/overall_sentiment.csv')
check(sum(int(r['n']) for r in overall)==1361, '1,361 threads in corpus sentiment')
sentiment=csv_rows('tables/sentiment_counts_by_topic.csv')
check(len(sentiment)==8 and sum(sum(int(r[c]) for c in ('negative','neutral','positive')) for r in sentiment)==1076,
      'topic-sentiment count table total')
gloss=csv_rows('tables/glossary_selected_terms.csv')
check(len(gloss)==25, '25 selective glossary entries')
terms=csv_rows('tables/representative_terms_ranked.csv')
check(len(terms)==64, '64 ranked terms')
check(all((r['term_as_in_table_1'],r['topic']) in {(t['representative_term'], t['topic_id']) for t in terms} for r in gloss), 'glossary terms match ranked terms')
seeds=csv_rows('stability/full_thread_seed_runs.csv')
pairs=csv_rows('stability/full_thread_pairwise_ari_ami.csv')
check(len(seeds)==7 and len(pairs)==21, 'seven seeds and 21 pairwise comparisons')
chi=json.loads((ROOT/'tables/chi_square_statistics.json').read_text(encoding='utf-8'))
check(chi['df']==14 and abs(chi['cramers_v']-0.168618)<0.00001 and chi['n_assigned']==1076,
      'chi-square, V, and N')
check(len(list((ROOT/'figures').glob('s*.html')))==5, 'five interactive charts')
for p in (ROOT/'tables').glob('*.csv'):
    headers=csv_rows(str(p.relative_to(ROOT)))
    with p.open(encoding='utf-8-sig',newline='') as f:
        fields=next(csv.reader(f),[])
    check(not any(x.lower().replace(' ','_') in ('username','thread_url','raw_text','post_text','thread_id','user_id','forum_url') for x in fields),
          f'privacy columns: {p.name}')
print('\nResult:', 'NEEDS REVIEW' if failures else 'ALL CHECKS PASSED')
sys.exit(1 if failures else 0)
