"""Offline unit tests. No network connections, forum pages, or private content."""
from pathlib import Path
import csv
import pytest
import scraper
import scraper_incremental

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
URL = "https://example.test/threads/test-topic.101/"


def cfg():
    return scraper.ScraperConfig(
        subforum_url="https://example.test/forums/example.2/",
        allowed_domain="example.test",
        robots_url="https://example.test/robots.txt",
        id_salt="synthetic-test-salt-not-for-collection",
        user_agent="SyntheticTest/1.0",
        max_threads=2,
        max_listing_pages=3,
        max_thread_pages_per_thread=3,
    )


class FakeRobots:
    def is_allowed_by_robots(self, url):
        return True


def get_fixture(filename):
    return (FIXTURES / filename).read_text(encoding="utf-8")


def test_clean_text_preserves_subsequent_content():
    src = "First sentence. Reactions: a word in the post. DISCLAIMER: A discussion topic. The ending."
    assert scraper.clean_text(src).endswith("The ending.")
    assert "Reactions:" in scraper.clean_text(src)


def test_repeated_distinct_replies_are_preserved(monkeypatch):
    monkeypatch.setattr(scraper, "detect_english", lambda txt: True)
    pages = {"https://example.test/threads/test-topic.101/page-2": get_fixture("thread_101_page2.html")}
    def fake_fetch(url, *_args, **_kw):
        if url not in pages:
            raise AssertionError(f"Unexpected network request: {url}")
        return pages[url]
    monkeypatch.setattr(scraper, "fetch_page", fake_fetch)
    record = scraper.extract_thread_content(get_fixture("thread_101_page1.html"), URL, cfg(), FakeRobots(), scraper.build_initial_summary(cfg()))
    assert record["number_of_comments"] == 2
    assert record["comment_texts"] == ["Same synthetic reply.", "Same synthetic reply."]
    assert "A final sentence must remain" in record["opening_post_text"]
    assert record["anonymized_thread_id"].startswith("thread_")
    assert "Test profile not in extraction" not in record["full_thread_text"]


def test_listing_scope_avoids_path_prefix_leak():
    current = "https://example.test/forums/example.2/"
    assert scraper.is_safe_listing_url(current, current, cfg())
    assert scraper.is_safe_listing_url(current + "page-2", current, cfg())
    assert not scraper.is_safe_listing_url("https://example.test/forums/example.2evil/", current, cfg())
    assert not scraper.is_safe_listing_url("https://example.test/forums/other.2/", current, cfg())


def test_out_of_domain_never_fetches(monkeypatch):
    def no_network(*a, **k):
        raise AssertionError("Network must not be used in tests")
    monkeypatch.setattr(scraper.requests, "get", no_network)
    summary = scraper.build_initial_summary(cfg())
    assert scraper.fetch_page("https://foreign.example/threads/a.5/", cfg(), FakeRobots(), summary) is None
    assert summary["skip_reasons"][0]["reason"] == "outside_allowed_domain"


def test_redirect_never_followed(monkeypatch):
    class Response:
        url = "https://example.test/threads/test-topic.101/"
        status_code = 302
        headers = {"Location":"https://foreign.example/private"}
    def fake_get(url, **kw):
        assert kw["allow_redirects"] is False
        return Response()
    monkeypatch.setattr(scraper.requests, "get", fake_get)
    monkeypatch.setattr(scraper, "polite_sleep", lambda cfg: None)
    summary = scraper.build_initial_summary(cfg())
    assert scraper.fetch_page(URL, cfg(), FakeRobots(), summary) is None
    assert summary["skip_reasons"][0]["reason"] == "redirect_blocked_requires_explicit_review"


def test_language_detection_does_not_silently_assume_english(monkeypatch):
    monkeypatch.setattr(scraper, "LANGDETECT_AVAILABLE", False)
    with pytest.raises(RuntimeError, match="langdetect is required"):
        scraper.detect_english("This is long synthetic text. " * 20)


def test_explicit_incremental_index_does_not_scan_unrelated_files(tmp_path, monkeypatch):
    monkeypatch.setattr(scraper_incremental.config, "ALLOWED_DOMAIN", "example.test")
    with (tmp_path / "existing.csv").open("w", encoding="utf-8", newline="") as fh:
        w=csv.writer(fh);w.writerow(["thread_url"]);w.writerow(["https://example.test/threads/test-legacy.101/"])
    with (tmp_path / "other.csv").open("w", encoding="utf-8", newline="") as fh:
        w=csv.writer(fh);w.writerow(["thread_url"]);w.writerow(["https://example.test/threads/not-in-index.102/"])
    urls=scraper_incremental.load_existing_thread_urls(tmp_path / "existing.csv")
    assert len(urls)==1
    assert all("not-in-index" not in u for u in urls)


def test_missing_or_invalid_index_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        scraper_incremental.load_existing_thread_urls(tmp_path / "missing.csv")
    with (tmp_path / "other.csv").open("w", newline="") as fh:
        fh.write("content\ntest\n")
    with pytest.raises(ValueError, match="thread_url"):
        scraper_incremental.load_existing_thread_urls(tmp_path / "other.csv")


def test_known_urls_excluded_before_new_candidate_cap(monkeypatch):
    fixture_map = {
        "https://example.test/forums/example.2/": get_fixture("listing_page1.html"),
        "https://example.test/forums/example.2/page-2": get_fixture("listing_page2.html"),
    }
    def fake_fetch(url, *_args):
        if url not in fixture_map:
            raise AssertionError(f"Unexpected URL {url}")
        return fixture_map[url]
    monkeypatch.setattr(scraper, "fetch_page", fake_fetch)
    c=cfg();c.max_threads=1
    summary=scraper.build_initial_summary(c)
    urls=scraper.collect_thread_urls_from_listings(c,FakeRobots(),summary,excluded_thread_urls={URL})
    assert urls==["https://example.test/threads/other-topic.102/"]
    assert summary["listing_pages_visited"] == 2


def test_csv_roundtrip_uses_original_columns(tmp_path):
    record={
        "anonymized_thread_id":"thread_synthetic000000", "thread_url":URL,
        "thread_title":"Synthetic title", "opening_post_text":"Synthetic opening",
        "comment_texts":["First", "First"], "full_thread_text":"Synthetic opening First First",
        "thread_date":None, "number_of_comments":2,
        "scrape_timestamp":"2020-01-01T00:00:00Z", "source_subforum_url":"https://example.test/forums/example.2/",
    }
    scraper.save_csv([record],tmp_path / "test.csv")
    with (tmp_path / "test.csv").open(encoding="utf-8") as fh:
        rows=list(csv.DictReader(fh))
    assert len(rows)==1
    assert rows[0]["anonymized_thread_id"]==record["anonymized_thread_id"]
    assert rows[0]["comment_texts"]=='["First", "First"]'


def test_canonical_thread_id_is_deterministic():
    salt="synthetic-test-salt-not-for-collection"
    a=scraper.anonymize_thread_id(URL,salt)
    b=scraper.anonymize_thread_id("https://example.test/threads/test-topic.101/page-2",salt)
    assert a==b


def test_aggregate_log_export_excludes_source_urls():
    import sys
    sys.path.insert(0,str(BASE.parents[0]/'tools'))
    from export_aggregate_log import summarise
    log={
      'successful_threads_scraped':7,
      'failed_requests':2,
      'skip_reasons':[{'url':'https://sensitive.example/threads/private.123','reason':'excluded'}],
      'fail_reasons':[{'url':'https://sensitive.example/a','reason':'error'}],
      'subforum_url':'https://sensitive.example/path',
      'scraping_started_utc':'unverified',
      'private_salt':'do-not-publish',
    }
    out=summarise(log)
    import json
    st=json.dumps(out)
    assert 'sensitive.example' not in st and 'private_salt' not in st
    assert out['counts']=={'successful_threads_scraped':7,'failed_requests':2}

# Additional tests added after comparing the surviving historical scraper
# against the previous prospective reviewed draft. All inputs are fictional.

def test_alternate_xenforo_selector_is_supported():
    html = '<div class="messageText">Synthetic alternative-layout message.</div>'
    assert scraper.extract_message_texts_from_page(html) == ["Synthetic alternative-layout message."]


def test_mixed_message_layouts_and_document_order():
    html = (
        '<article class="message"><div class="message-body"><div class="bbWrapper">One.</div></div></article>'
        '<div class="messageText">Two.</div>'
        '<div class="postbody">Three.</div>'
    )
    assert scraper.extract_message_texts_from_page(html) == ['One.', 'Two.', 'Three.']


def test_nested_selectors_do_not_double_count_message():
    html = '<article class="message"><div class="message-body"><div class="bbWrapper">One message.</div></div></article>'
    assert scraper.extract_message_texts_from_page(html) == ["One message."]


def test_legitimate_metadata_keywords_not_used_to_suppress_post():
    html = (
        '<article class="message"><div class="message-body"><div class="bbWrapper">'
        'Joined Messages Location: names of three fictional app tabs.'
        '</div></div></article>'
    )
    assert len(scraper.extract_message_texts_from_page(html)) == 1


def test_quote_and_profile_fields_are_removed_without_losing_main_text():
    html = (
        '<article class="message">'
        '<div class="message-cell--user">SECRET FAKE PROFILE INFO</div>'
        '<div class="message-body"><div class="bbWrapper">'
        'Main text. <blockquote>Quoted text.</blockquote> Final text.'        '</div></div></article>'
    )
    messages = scraper.extract_message_texts_from_page(html)
    assert messages == ['Main text. Final text.']
