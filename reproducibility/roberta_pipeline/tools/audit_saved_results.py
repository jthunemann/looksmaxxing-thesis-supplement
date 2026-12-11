#!/usr/bin/env python3
"""BERTmaxxing: read-only RoBERTa saved-results recovery audit (Dec 2026).

Historical source evidence: archived setup_and_run_scraper.ipynb cells 218, 220,
221, 246, 247, 251, 264, 266; Phase2_Master_Analysis_v2 cells 9, 11, 13,
15; Phase3_Eight_Topic_Results_v2 cells 4, 10, 12, 16; RoBERTa_Validation_
Setup_Fix cells 5 and 14. No model inference, network access or file writes.

Prints aggregate values only; avoids printing thread text, IDs, and URLs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
import traceback

import numpy as np
import pandas as pd

ID = "anonymized_thread_id"
SENTS = ["negative", "neutral", "positive"]
EMOTIONS = ["anger", "anticipation", "disgust", "fear", "joy", "love",
            "optimism", "pessimism", "sadness", "surprise", "trust"]
EXPECTED_TOPICS = {-1:285, 0:284, 1:215, 2:159, 3:122,
                   4:105, 5:100, 6:52, 7:39}
EXPECTED_SENTIMENT = {"negative":542, "neutral":668, "positive":151}
EXPECTED_CORPUS_SHA = "62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6"
EXPECTED_ROBERTA_SHA = "b22eec843edfdcfae1fbf1744cfcb1bac75e6f3d5eeb149212a917687fbd5365"
EXPECTED_PHASE2_SHA = "3ef9da2843a1941febb0b8678ef8a4dafa282dedee7dee143b22840f9fb95c9d"
HISTORICAL_SCORE_REL = "results/emotion/topic_sentiment_emotion_thread_level_20260903_1449.csv"
PHASE2_RUN_REL = "results/bertopic_phase2_master_v2/run_20261114_153658_464244"
PHASE3_RUN_REL = "results/bertopic_phase3_results_v2/run_20261115_144131_562321"
TOPIC_RUN_REL = "results/bertopic_sensitivity_full_thread/run_20261103_111630_544888"
CORPUS_REL = "data/processed/analysis_ready_threads_filtered_20260616_1706.csv"

class Checks:
    def __init__(self): self.good=0; self.bad=0; self.skipped=0
    def check(self, condition, message):
        if bool(condition): self.good+=1; print("PASS:", message)
        else: self.bad+=1; print("FAIL:", message)
        return bool(condition)
    def skip(self, message): self.skipped+=1; print("NOT VERIFIED:", message)

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def numeric(frame, cols):
    out=frame.copy()
    for c in cols: out[c]=pd.to_numeric(out[c],errors="coerce")
    return out

def same_ids(a,b):
    return (len(a)==len(b) and a[ID].notna().all() and b[ID].notna().all()
            and a[ID].is_unique and b[ID].is_unique
            and set(a[ID])==set(b[ID]))

def check_score_values(frame, sent_cols, emo_cols, checks, label):
    allcols=sent_cols+emo_cols
    if not checks.check(all(c in frame.columns for c in allcols),f"{label}: all 3 sentiment + 11 emotion score columns exist"):
        return False
    x=numeric(frame,allcols)
    arr=x[allcols].to_numpy(dtype=float)
    if not checks.check(bool(np.isfinite(arr).all() and ((arr>=-1e-7)&(arr<=1+1e-7)).all()),
                        f"{label}: all scores finite and in [0,1]"):
        return False
    sums=x[sent_cols].sum(axis=1).to_numpy(dtype=float)
    checks.check(bool(np.allclose(sums,1,rtol=0,atol=.02)),
                 f"{label}: sentiment probability rows sum to approximately one")
    return x

def pick(frame,kind,label):
    if kind=='sent':
        choices=[f'sent_{label}',f'mean_sent_{label}',f'sentiment_{label}',
                 f'prob_{label}',f'p_{label}',f'probability_{label}',
                 f'{label}_probability',f'{label}_prob']
    else:
        choices=[f'emo_{label}',f'mean_emo_{label}',f'emotion_{label}',
                 f'emotion_prob_{label}',f'prob_{label}',f'p_{label}',f'{label}_probability']
    canon={str(c).lower().strip():c for c in frame.columns}
    for name in choices:
        if name in canon: return canon[name]
    raise KeyError(f"Missing model score category {kind}/{label}")

def standardize_thread_scores(frame):
    key=next((x for x in [ID,'thread_id','document_id','threadid'] if x in frame.columns),None)
    if not key: raise KeyError("Missing anonymised thread ID column")
    out=pd.DataFrame({ID:frame[key].astype('string').str.strip()})
    for s in SENTS: out['sent_'+s]=pd.to_numeric(frame[pick(frame,'sent',s)],errors='coerce')
    for e in EMOTIONS: out['emo_'+e]=pd.to_numeric(frame[pick(frame,'emo',e)],errors='coerce')
    return out

def close_columns(left,right,columns,atol=1e-9):
    if not same_ids(left,right): return False
    a=left.set_index(ID).sort_index()[columns].apply(pd.to_numeric,errors='coerce').to_numpy(dtype=float)
    b=right.set_index(ID).sort_index()[columns].apply(pd.to_numeric,errors='coerce').to_numpy(dtype=float)
    return bool(np.allclose(a,b,rtol=1e-8,atol=atol,equal_nan=False))

def read_table(path):
    if path.suffix=='.csv': return pd.read_csv(path,dtype={ID:'string'},low_memory=False)
    if path.suffix=='.parquet': return pd.read_parquet(path)
    raise ValueError('Expected .csv or .parquet')

def validate_chunk_file(path,thread_scores,checks):
    print("\n[5/5] OPTIONAL paired chunk-level source verification")
    print('User-specified chunk table:',path.name)
    if not path.is_file():
        checks.check(False,"Explicit chunk file exists");return
    if path.suffix not in ('.csv','.parquet'):
        checks.check(False,'Explicit chunk file is CSV or parquet');return
    try: raw=read_table(path)
    except Exception:
        checks.check(False,'Explicit chunk file loaded');return
    if not checks.check(ID in raw.columns,'Explicit chunk source has anonymised ID key'):return
    indexcol=next((c for c in ['chunk_index','chunk_idx','chunk_number','chunk_id','chunk_no','chunk'] if c in raw.columns),None)
    if not checks.check(bool(indexcol),'Explicit chunk file has stable chunk index (no implicit row-order matching)'):return
    if not checks.check(not raw[[ID,indexcol]].duplicated().any(),'Chunk keys are unique per thread'):return
    if not checks.check(raw[ID].notna().all() and set(raw[ID])==set(thread_scores[ID]),
                        'Paired chunk predictions cover same 1,361 thread IDs'):return
    try: std=standardize_thread_scores(raw)
    except (KeyError,ValueError):
        checks.check(False,'All chunk sentiment/emotion score columns mapped');return
    x=check_score_values(std,['sent_'+s for s in SENTS],['emo_'+e for e in EMOTIONS],checks,'Chunk table')
    if x is False:return
    vals=['sent_'+s for s in SENTS]+['emo_'+e for e in EMOTIONS]
    mean=x.groupby(ID,sort=False)[vals].mean().reset_index()
    checks.check(close_columns(mean,thread_scores,vals,atol=5e-6),
                 'Unweighted chunk mean reproduces historical thread probabilities')
    if 'n_sentiment_chunks' in raw.columns or 'n_emotion_chunks' in raw.columns:
        # Chunk-row tables may repeat the number of chunks; do not make unsupported assertions.
        pass
    print('NOTE: Even a numerical match would not authenticate the chunk file as the historically executed source.')

def compare_phase3_tables(master,phase3,checks):
    tables=phase3/'tables'
    required=['overall_sentiment_corpus.csv','overall_emotion_mean_scores_corpus.csv',
              'sentiment_by_new_topic_COUNTS.csv','emotion_mean_scores_by_new_topic.csv']
    if not all((tables/n).is_file() for n in required):
        checks.skip('Saved Phase 3 output tables unavailable locally; independent aggregate recheck omitted')
        return
    overall_sent=master.sentiment_label.value_counts().reindex(SENTS,fill_value=0)
    saved=pd.read_csv(tables/'overall_sentiment_corpus.csv')
    saved_map=dict(zip(saved.sentiment.astype(str),saved.n.astype(int)))
    checks.check(overall_sent.to_dict()==saved_map,'Recomputed corpus sentiment counts match saved Phase 3 table')
    assigned=master.loc[master.new_topic!=-1]
    counts=pd.crosstab(assigned.new_topic,assigned.sentiment_label).reindex(index=list(range(8)),columns=SENTS,fill_value=0)
    saved=pd.read_csv(tables/'sentiment_by_new_topic_COUNTS.csv').set_index('new_topic')
    ok=list(saved.index)==list(range(8)) and set(SENTS).issubset(saved.columns) and np.array_equal(counts[SENTS].to_numpy(),saved[SENTS].to_numpy())
    checks.check(ok,'Recomputed eight-topic sentiment counts match saved Phase 3 table')
    emo_cols=['emo_'+e for e in EMOTIONS]
    mean_by_topic=assigned.groupby('new_topic')[emo_cols].mean().reindex(range(8))
    mean_by_topic.columns=EMOTIONS
    saved=pd.read_csv(tables/'emotion_mean_scores_by_new_topic.csv').set_index('new_topic')
    checks.check(list(saved.index)==list(range(8)) and all(e in saved for e in EMOTIONS)
                 and np.allclose(mean_by_topic[EMOTIONS].to_numpy(),saved[EMOTIONS].to_numpy(),atol=1e-10,rtol=1e-8),
                 'Recomputed eight-topic emotion means match saved Phase 3 table')
    overall=master[emo_cols].mean().rename(index={('emo_'+e):e for e in EMOTIONS})
    saved=pd.read_csv(tables/'overall_emotion_mean_scores_corpus.csv').set_index('emotion')['mean_score']
    checks.check(set(overall.index)==set(saved.index) and np.allclose(overall.sort_index().to_numpy(),
                 saved.sort_index().to_numpy(),atol=1e-10,rtol=1e-8),
                 'Recomputed corpus emotion means match saved Phase 3 table')

def manual_sample_info(root,checks):
    # Existence/columns only, no individual manual coding, labels, or text printed.
    candidates=sorted((root/'results'/'emotion').glob('manual_emotion_validation_sample_*.csv')) if (root/'results'/'emotion').is_dir() else []
    if candidates:
        checks.check(True,'At least one saved manual-validation SAMPLE file exists (not completed annotations)')
        print('  Validation sample files found:',len(candidates),'— does NOT establish human review')
    else: checks.skip('No matching historical manual-validation sample found in results/emotion')
    print('  Human agreement NOT VERIFIED by this audit; a generated sample is not a completed review.')

def main(root,chunk_source=None,phase3_override=None):
    C=Checks()
    print('BERTmaxxing — ONE-PASS RoBERTa reproducibility audit')
    print('OFFLINE · read-only · aggregate-only outputs · NO transformer re-inference')
    print('Project root:',root)
    print('\n[1/5] Historical method and source-file provenance')
    print('  Historical sentiment: cardiffnlp/twitter-roberta-base-sentiment-latest')
    print('  Historical emotion: cardiffnlp/twitter-roberta-base-emotion-multilabel-latest')
    print('  480-token spans; mean of chunk probabilities; softmax for 3-class sentiment; sigmoid for 11 emotion dimensions')
    print('  NOTE: These settings are from recovered notebook code, not proven by a new model execution.')
    corpus_path=root/CORPUS_REL
    score_path=root/HISTORICAL_SCORE_REL
    run=root/PHASE2_RUN_REL
    topic_run=root/TOPIC_RUN_REL
    p2_path=run/'master_analysis_v2.csv'
    integrity_path=run/'integrity_report_v2.json'
    p3_path=Path(phase3_override).expanduser() if phase3_override else root/PHASE3_RUN_REL
    p3_manifest=p3_path/'phase3_reproducibility_manifest.json'
    req=[('Final corpus',corpus_path),('Historical thread predictions',score_path),('Phase 2 master',p2_path),
         ('Phase 2 integrity report',integrity_path),('Topic assignments',topic_run/'sensitivity_document_assignments.csv')]
    missing=[]
    for label,path in req:
        if not C.check(path.is_file(),f'{label} source file exists'): missing.append(label)
    if missing:
        print('REQUIRES REVIEW: Missing required sources. Checked only within the historical project.')
        print('FINAL RESULT: INCOMPLETE —',C.good,'passed,',C.bad,'critical failures')
        return 2
    corpus_hash=sha256(corpus_path)
    score_hash=sha256(score_path)
    p2_hash=sha256(p2_path)
    C.check(corpus_hash==EXPECTED_CORPUS_SHA,'Final corpus SHA-256 matches adopted BERTopic source')
    C.check(score_hash==EXPECTED_ROBERTA_SHA,'Sep 3 RoBERTa combined thread table matches Phase 2 input SHA-256')
    C.check(p2_hash==EXPECTED_PHASE2_SHA,'Phase 2 master SHA-256 matches Phase 3 source manifest')
    report=json.loads(integrity_path.read_text(encoding='utf-8'))
    files={Path(x['path']).name:x['sha256'] for x in report.get('source_files',[]) if 'path' in x and 'sha256' in x}
    C.check(files.get(score_path.name)==score_hash,'Phase 2 integrity report anchors exact historical RoBERTa source file')
    C.check(report.get('source_roberta_input_mode')=='combined_thread',
            'Phase 2 recorded combined THREAD-level predictions (not per-chunk source)')
    C.check(report.get('source_roberta_provenance')=='historical',
            'Phase 2 labels its RoBERTa source historical (documentary label, not independent proof)')
    if p3_manifest.is_file():
        p3=json.loads(p3_manifest.read_text(encoding='utf-8'))
        C.check(p3.get('phase2_master_sha256')==p2_hash,
                'Phase 3 manifest anchors the exact Phase 2 master file')
    else:
        C.skip('Phase 3 manifest unavailable; cannot verify its hash linkage')

    print('\n[2/5] Historical thread-level probabilities and labels')
    corpus=pd.read_csv(corpus_path,usecols=[ID],dtype={ID:'string'})
    historical=read_table(score_path)
    master=read_table(p2_path)
    topics=pd.read_csv(topic_run/'sensitivity_document_assignments.csv',dtype={ID:'string'})
    for label,table in [('Original corpus',corpus),('Historical RoBERTa predictions',historical),
                        ('Phase 2 master',master),('Eight-topic assignments',topics)]:
        C.check(ID in table.columns and len(table)==1361 and table[ID].notna().all() and table[ID].is_unique,
                f'{label}: 1,361 unique, nonblank identifiers')
    if ID not in historical.columns or ID not in master.columns or ID not in topics.columns:
        print('FINAL RESULT: FAIL — missing primary identifier columns');return 2
    C.check(same_ids(historical,corpus) and same_ids(historical,master) and same_ids(historical,topics),
            'All four sources contain exactly the same 1,361 thread IDs')
    std=standardize_thread_scores(historical)
    sent=['sent_'+s for s in SENTS]; emo=['emo_'+e for e in EMOTIONS]
    valid=check_score_values(std,sent,emo,C,'Historical combined table')
    if valid is False:print('FINAL RESULT: FAIL — score validation');return 2
    std=valid
    computed=std[sent].idxmax(axis=1).str.removeprefix('sent_')
    observed_counts=computed.value_counts().to_dict()
    C.check(observed_counts==EXPECTED_SENTIMENT,'Historical thread-level sentiment counts = 542 / 668 / 151')
    if 'sentiment_label' in historical.columns:
        C.check((computed==historical.sentiment_label.astype('string').str.lower().str.strip()).all(),
                'Historical saved sentiment labels agree with softmax argmax')
    else: C.skip('Historical score file has no pre-saved sentiment_label column')
    if 'sentiment_score' in historical.columns:
        ss=pd.to_numeric(historical.sentiment_score,errors='coerce').to_numpy(dtype=float)
        C.check(np.allclose(ss,std[sent].max(axis=1).to_numpy(dtype=float),atol=2e-6,rtol=1e-6),
                'Historical dominant sentiment score matches maximum mean probability')
    if all('emotion_'+e in historical.columns for e in EMOTIONS):
        eidx=historical[['emotion_'+e for e in EMOTIONS]].apply(pd.to_numeric,errors='coerce').to_numpy()
        tops=np.array(EMOTIONS)[np.argmax(eidx,axis=1)]
        if 'dominant_emotion' in historical.columns:
            C.check(np.array_equal(tops,historical.dominant_emotion.astype(str).str.strip().str.lower().to_numpy()),
                    'Historical dominant emotion agrees with maximum 11 mean scores')
    for tag in ['n_sentiment_chunks','n_emotion_chunks']:
        if tag in historical.columns:
            v=pd.to_numeric(historical[tag],errors='coerce').to_numpy(dtype=float)
            C.check(bool(np.isfinite(v).all() and (v>=1).all() and (v==np.floor(v)).all()),
                    f'Historical {tag}: all positive integers')
            print('  ',tag,': min=',int(np.nanmin(v)),'max=',int(np.nanmax(v)),'total=',int(np.nansum(v)))
        else:C.skip(f'{tag} not saved in historical combined table')
    print('  Sentiment counts (negative/neutral/positive):',*[int(observed_counts.get(k,0)) for k in SENTS])
    print('  Historical score-file hash match:',score_hash==EXPECTED_ROBERTA_SHA)

    print('\n[3/5] Phase 2 join, topic alignment, and saved results')
    if 'sensitivity_topic' not in topics.columns or 'new_topic' not in master.columns:
        C.check(False,'Topic assignment and master contain required topic number fields')
    else:
        aligned=topics[[ID,'sensitivity_topic']].merge(master[[ID,'new_topic']],on=ID,validate='one_to_one')
        a=pd.to_numeric(aligned.sensitivity_topic,errors='coerce')
        b=pd.to_numeric(aligned.new_topic,errors='coerce')
        C.check(bool(np.array_equal(a,b)),'Phase 2 topics reproduce adopted eight-topic assignments')
        observed={int(k):int(v) for k,v in b.value_counts().items()}
        C.check(observed==EXPECTED_TOPICS,'Phase 2 assignments reproduce eight-topic counts and 285 outliers')
    standard_master=standardize_thread_scores(master)
    goodm=check_score_values(standard_master,sent,emo,C,'Phase 2 master')
    if goodm is False:print('FINAL RESULT: FAIL — Phase 2 scores');return 2
    std_cols=sent+emo
    C.check(close_columns(std,goodm,std_cols,atol=5e-7),
            'All 14 historical RoBERTa probabilities match Phase 2 master after ID join')
    if 'sentiment_label' in master.columns:
        phase2labels=master[[ID,'sentiment_label']].merge(std[[ID]],on=ID,validate='one_to_one')
        phase2labels=phase2labels.merge(std.assign(calculated=std[sent].idxmax(axis=1).str.removeprefix('sent_'))[[ID,'calculated']],on=ID,validate='one_to_one')
        C.check((phase2labels.sentiment_label.astype(str)==phase2labels.calculated.astype(str)).all(),
                'Phase 2 sentiment labels equal historical sentiment argmax')
    if 'n_emotion_chunks' in historical.columns and 'n_sentiment_chunks' in historical.columns:
        a=pd.to_numeric(historical.n_emotion_chunks,errors='coerce')
        b=pd.to_numeric(historical.n_sentiment_chunks,errors='coerce')
        C.check((a==b).all(),'Historical sentiment and emotion chunk counts agree per thread')
    for f in ['sentiment_counts','required_emotion_labels']:
        if f in report:
            if f=='sentiment_counts':
                C.check(report[f]==observed_counts,'Phase 2 integrity sentiment counts match source predictions')
            else:
                C.check(set(report[f])==set(EMOTIONS),'Phase 2 integrity lists precisely 11 emotions')
    print('  Stored Phase 2 provenance:',report.get('source_roberta_provenance','unknown'))

    print('\n[4/5] Independent verification against Phase 3 aggregate tables')
    if 'new_topic' in master and 'sentiment_label' in master:
        master=numeric(master,['new_topic']+std_cols)
        compare_phase3_tables(master,p3_path,C)
    else:C.skip('Phase 2 master lacks required topic / sentiment labels for aggregate verification')
    manual_sample_info(root,C)

    if chunk_source:
        validate_chunk_file(Path(chunk_source).expanduser(),std,C)
    else:
        print('\n[5/5] Chunk-level reproduction and source discovery')
        C.skip('No historical per-chunk predictions supplied: cannot independently replay 480-token chunk mean')
        cand_dirs=[root/'results'/'roberta',root/'results'/'emotion',root/'results'/'sentiment']
        files=[]
        for directory in cand_dirs:
            if not directory.is_dir(): continue
            for pattern in ('*chunk*.csv','*chunk*.parquet'):
                files.extend(p for p in directory.glob(pattern) if p.is_file())
        print('  Candidate chunk files (not automatically trusted):',len(set(files)))
        for p in sorted(set(files))[:15]:
            print('   -',p.relative_to(root))
        print('  NOTE: NEW_model_chunk_predictions_PRIVATE.csv, if found, is potential NEW re-inference,')
        print('        not automatically the historical per-chunk source; supply explicit source only after review.')
    print('\nMETHOD LIMITS')
    print('  No 2026 live scrape repeated, no transformer inference, no RoBERTa model refit.')
    print('  Saved thread-level probabilities can be validated without historical chunk-level logits.')
    print('  Model-derived emotion scores are NOT direct measurements of participant emotions.')
    print('  Human annotation samples alone do NOT establish annotation completion or model validity.')
    print('\nFINAL RESULT:',('PASS — saved-results audit' if C.bad==0 else 'REQUIRES REVIEW'),
          f'— {C.good} passed, {C.bad} critical failures, {C.skipped} not verified')
    print('Share ONLY this printed aggregate report. Never upload original forum tables or thread-level predictions.')
    return 0 if C.bad==0 else 2

def self_test():
    # Purely synthetic unit tests with no real thread records.
    s=pd.DataFrame({ID:['fictional-a','fictional-b'],
        'sentiment_negative':[.1,.8],'sentiment_neutral':[.2,.1],
        'sentiment_positive':[.7,.1],
        **{'emotion_'+e:[.1,.2] for e in EMOTIONS}})
    t=standardize_thread_scores(s)
    assert np.allclose(t[[f'sent_{x}' for x in SENTS]].sum(axis=1),1)
    assert same_ids(t,t.iloc[::-1].reset_index(drop=True))
    assert close_columns(t,t.iloc[::-1].reset_index(drop=True),[f'sent_{x}' for x in SENTS])
    assert t[[f'sent_{x}' for x in SENTS]].idxmax(axis=1).to_list()==['sent_positive','sent_negative']
    assert pick(s,'emo','anger')=='emotion_anger'
    print('PASS: offline synthetic helper tests (no historical files used)')
    return 0

if __name__=='__main__':
    ap=argparse.ArgumentParser(description='Read-only historical RoBERTa outputs audit')
    ap.add_argument('--root',default='/home/jovyan/Looksmaxxing_scraper')
    ap.add_argument('--chunk-file',default=None,help='Optional explicitly verified paired chunk table (does not prove historical provenance)')
    ap.add_argument('--phase3',default=None,help='Optional saved Phase 3 run folder')
    ap.add_argument('--self-test',action='store_true')
    args=ap.parse_args()
    try:
        sys.exit(self_test() if args.self_test else main(Path(args.root).expanduser(),args.chunk_file,args.phase3))
    except Exception as exc:
        # No raw dataframe content, URL, ID, or path-dependent exception traceback.
        print('REQUIRES REVIEW: audit could not complete. Error type:',type(exc).__name__)
        print('  Check file layouts, required column names, or package dependencies privately.')
        sys.exit(2)
