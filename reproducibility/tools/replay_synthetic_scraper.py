#!/usr/bin/env python3
"""Deterministic offline demonstration. NEVER makes network requests.

Uses fully synthetic listing pages and thread contents. The same parsing and
CSV-writing functions are invoked as in prospective_scraper, with the network
function replaced by an in-memory fixture mapping.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import hashlib
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'prospective_scraper'))
import scraper  # noqa: E402

F=ROOT/'tests'/'fixtures'
BASE='https://example.test/'
URLS={
    BASE+'forums/example.2/': F/'listing_page1.html',
    BASE+'forums/example.2/page-2': F/'listing_page2.html',
    BASE+'threads/test-topic.101/': F/'thread_101_page1.html',
    BASE+'threads/test-topic.101/page-2': F/'thread_101_page2.html',
}

class FakeRobots:
    def is_allowed_by_robots(self,url): return url in URLS


def main():
    cfg=scraper.ScraperConfig(
        subforum_url=BASE+'forums/example.2/',
        max_threads=1,max_listing_pages=3,max_thread_pages_per_thread=3,
        allowed_domain='example.test',robots_url=BASE+'robots.txt',
        id_salt='synthetic-test-salt-not-for-collection',user_agent='SyntheticOfflineReplay/1.0'
    )
    summary=scraper.build_initial_summary(cfg)
    old_fetch=scraper.fetch_page;old_language=scraper.detect_english
    try:
        def fake_fetch(url,*args):
            if url not in URLS:
                raise AssertionError('Network access forbidden by offline replay: '+url)
            return URLS[url].read_text(encoding='utf-8')
        scraper.fetch_page=fake_fetch
        scraper.detect_english=lambda s: True  # fixture is known synthetic English
        urls=scraper.collect_thread_urls_from_listings(cfg,FakeRobots(),summary)
        assert len(urls)==1
        records=[]
        for url in urls:
            record=scraper.extract_thread_content(fake_fetch(url),url,cfg,FakeRobots(),summary)
            assert record is not None
            record['scrape_timestamp']='2020-01-01T00:00:00+00:00'  # synthetic fixed value
            records.append(record)
        with TemporaryDirectory() as temp:
            path=Path(temp)/'synthetic.csv'
            scraper.save_csv(records,path)
            with path.open(newline='',encoding='utf-8') as fh:
                items=list(csv.DictReader(fh))
            assert len(items)==1 and items[0]['number_of_comments']=='2'
            # Avoid reporting the synthetic HMAC id or any text; hash only the fixture fields.
            content_hash=hashlib.sha256(items[0]['full_thread_text'].encode('utf-8')).hexdigest()
        print('OFFLINE REPLAY PASSED: 1 synthetic thread, 2 synthetic replies, deterministic content SHA-256:',content_hash)
    finally:
        scraper.fetch_page=old_fetch
        scraper.detect_english=old_language

if __name__=='__main__':main()
