"""Offline synthetic tests only: contains no original user/forum data."""
import unittest
import pandas as pd
from analysis.historical_preprocessing import (
    clean_analysis_text, make_analysis_ready, apply_explicit_exclusions
)


class HistoricalPreprocessingTests(unittest.TestCase):
    def test_strip_urls_and_whitespace(self):
        self.assertEqual(clean_analysis_text('  alpha  https://example.invalid/a?b=1\n beta  '), 'alpha beta')

    def test_historical_url_regex_is_preserved(self):
        self.assertEqual(clean_analysis_text('Start www.example.invalid/path end'), 'Start end')

    def test_does_not_remove_slang_punctuation(self):
        self.assertEqual(clean_analysis_text('bruh!!!  ;)  hi'), 'bruh!!! ;) hi')

    def test_nan_converts_to_empty(self):
        self.assertEqual(clean_analysis_text(float('nan')), '')

    def test_historical_text_columns_are_cleaned(self):
        master = pd.DataFrame([{'anonymized_thread_id':'fake-A', 'thread_title':'A\n  B', 'opening_post_text':'hello www.test.invalid', 'comment_texts':'reply', 'full_thread_text':'hello  reply'}])
        got = make_analysis_ready(master)
        self.assertEqual(got['thread_title'][0],'A B')
        self.assertEqual(got['opening_post_text'][0],'hello')
        self.assertEqual(got['document'][0],'hello reply')
        self.assertEqual(got['full_thread_text_length_clean'][0],len('hello reply'))

    def test_historical_first_duplicate_kept(self):
        m = pd.DataFrame([{'anonymized_thread_id':'fake-A','full_thread_text':'first'}, {'anonymized_thread_id':'fake-A','full_thread_text':'second'}])
        self.assertEqual(make_analysis_ready(m)['document'].tolist(),['first'])

    def test_short_documents_not_discarded(self):
        m = pd.DataFrame([{'anonymized_thread_id':'fake-A','full_thread_text':'x'}])
        self.assertEqual(len(make_analysis_ready(m)),1)

    def test_explicit_exclusions(self):
        m = pd.DataFrame([{'anonymized_thread_id':'fake-A','full_thread_text':'first'}, {'anonymized_thread_id':'fake-B','full_thread_text':'second'}])
        ready = make_analysis_ready(m)
        out = apply_explicit_exclusions(ready, ['fake-A'])
        self.assertEqual(out['anonymized_thread_id'].tolist(),['fake-B'])

    def test_empty_exclusion_not_accepted(self):
        m = pd.DataFrame([{'anonymized_thread_id':'fake-A','full_thread_text':'first'}])
        with self.assertRaises(ValueError):
            apply_explicit_exclusions(make_analysis_ready(m), [])

    def test_unknown_exclusion_not_accepted(self):
        m = pd.DataFrame([{'anonymized_thread_id':'fake-A','full_thread_text':'first'}])
        with self.assertRaises(ValueError):
            apply_explicit_exclusions(make_analysis_ready(m), ['fake-UNKNOWN'])


    def test_csv_index_normalization_does_not_hide_value_changes(self):
        # Synthetic rows 0,1,2,3: dropping a row preserves labels 0,2,3,
        # while read_csv() on index=False output recreates RangeIndex 0,1,2.
        from private_checks.verify_preprocessing_in_memory import same_table
        source = pd.DataFrame({
            'anonymized_thread_id': ['fake-A', 'fake-B', 'fake-C', 'fake-D'],
            'full_thread_text': ['alpha', 'beta', 'gamma', 'delta'],
        })
        replay = source.loc[source['anonymized_thread_id'] != 'fake-B'].copy()
        saved = replay.reset_index(drop=True).copy()
        self.assertNotEqual(list(replay.index), list(saved.index))
        self.assertEqual(same_table(replay, saved), (True, True))
        wrong = saved.copy()
        wrong.loc[1, 'full_thread_text'] = 'changed'
        self.assertEqual(same_table(replay, wrong), (True, False))


if __name__ == '__main__':
    unittest.main()
