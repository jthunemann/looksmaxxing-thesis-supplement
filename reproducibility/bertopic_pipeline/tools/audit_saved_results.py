#!/usr/bin/env python3
"""BERTmaxxing: single-run, offline, read-only BERTopic provenance audit.

Audits the exact saved eight-topic model and paired seven-seed stability files.
- Does NOT fit models, scrape, change any historical files, or export private rows.
- Prints only aggregate outcomes; optional JSON report contains no individual IDs/text.
- Topic IDs across separate runs are arbitrary: compares partition ARI/AMI, not labels.

Historical source: BERTmaxxing_full_thread_sensitivity_JupyterLab_128token_fixed.ipynb
and BERTmaxxing_paired_seed_stability_REISSUED.ipynb, with saved Nov 3 2026 manifests.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from itertools import combinations
from pathlib import Path
import sys
import traceback

import numpy as np
import pandas as pd
try:
    from sklearn.metrics import adjusted_rand_score, adjusted_mutual_info_score
except ImportError as e:
    raise SystemExit("scikit-learn missing in this Jupyter environment; cannot verify seed similarity.") from e

EXPECTED_CORPUS = "62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6"
RUN = "run_20261103_111630_544888"
SEED_RUN = "run_20261103_141221_626560_02abb3"
EXPECTED_COUNTS = {-1:285, 0:284, 1:215, 2:159, 3:122, 4:105, 5:100, 6:52, 7:39}
EXPECTED_SEEDS = [7,21,42,73,101,123,2026]
ID = "anonymized_thread_id"

class Collector:
    def __init__(self):
        self.checks = []
        self.details = {}
    def check(self, label, passed, details=None, severity="critical"):
        val = bool(passed)
        self.checks.append({"check":label, "passed":val, "severity":severity})
        print(f"{'PASS' if val else 'FAIL'}: {label}" + (f" — {details}" if details else ""))
        return val
    def note(self, label, value):
        self.details[label] = value
        print(f"  {label}: {value}")
    @property
    def failed(self):
        return sum(not c['passed'] and c['severity']=='critical' for c in self.checks)

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def require_file(path):
    p=Path(path)
    if not p.is_file():
        raise FileNotFoundError(f"Required saved file missing: {p.name} (under {p.parent.name}). No substitute will be assumed.")
    return p

def require_columns(df, columns, label):
    missing=set(columns)-set(df.columns)
    if missing:
        raise ValueError(f"{label}: required columns missing: {sorted(missing)}")

def assert_idset(left,right,name,c):
    c.check(name, left[ID].notna().all() and left[ID].is_unique and right[ID].notna().all() and right[ID].is_unique and set(left[ID])==set(right[ID]))

def close(a,b,tol=1e-10):
    try:
        return bool(np.isclose(float(a),float(b),rtol=tol,atol=tol))
    except (TypeError,ValueError):
        return False

def audit(root,report_path=None):
    c=Collector()
    root=Path(root).expanduser().resolve()
    print("\nBERTmaxxing — ONE-PASS BERTopic recovery audit")
    print("OFFLINE · read-only historical files · aggregate-only outputs · no model retraining")
    print("Project root:",root)
    corpus=require_file(root/'data'/'processed'/'analysis_ready_threads_filtered_20260616_1706.csv')
    source_run=root/'results'/'bertopic_sensitivity_full_thread'/RUN
    stability_run=root/'results'/'bertopic_paired_seed_stability'/SEED_RUN
    if not source_run.is_dir():
        raise FileNotFoundError(f"Adopted run not found: {source_run}. This script does not silently select a different model run.")
    if not stability_run.is_dir():
        raise FileNotFoundError(f"Stability run not found: {stability_run}. This script does not silently substitute another seed run.")

    print("\n[1/5] Saved model configuration and source provenance")
    manifest=json.loads(require_file(source_run/'analysis_manifest.json').read_text(encoding='utf-8'))
    settings=json.loads(require_file(stability_run/'settings_and_sources.json').read_text(encoding='utf-8'))
    c.check('Corpus SHA-256 matches historical BERTopic manifest and recorded final source',
        sha256(corpus)==manifest.get('input_data_sha256')==EXPECTED_CORPUS)
    c.check('Transformer and chunking settings match saved run',
        manifest.get('embedding_model')=='all-MiniLM-L12-v2' and
        manifest.get('model_max_seq_length')==128 and
        manifest.get('content_tokens_per_chunk')==112 and
        manifest.get('chunking')=='nonoverlapping token-window chunks, token-count weighted average of L2-normalized chunk embeddings')
    c.check('Saved UMAP/HDBSCAN/CountVectorizer configuration matches historical code',
        manifest.get('umap')=={'n_neighbors':15,'n_components':5,'min_dist':0.0,'metric':'cosine','random_state':42} and
        manifest.get('hdbscan')=={'min_cluster_size':35,'min_samples':2,'metric':'euclidean','cluster_selection_method':'eom','prediction_data':True} and
        manifest.get('vectorizer')=={'stop_words':'english','ngram_range':[1,2],'min_df':5,'max_df':0.8})
    c.check('Stability configuration contains seven expected UMAP seeds',sorted(settings.get('seeds',[]))==EXPECTED_SEEDS)
    sources=settings.get('source_files',{})
    c.check('Stability manifest uses the adopted BERTopic source corpus',sources.get('final_dataset',{}).get('sha256')==EXPECTED_CORPUS)
    c.note('Embedding model',manifest.get('embedding_model'))
    c.note('Chunk settings','128 max tokens; 112 content-token windows')
    c.note('BERTopic model seed',manifest.get('umap',{}).get('random_state'))

    print("\n[2/5] Topic assignments, topic info and chunking diagnostics")
    df=pd.read_csv(corpus,usecols=[ID],dtype={ID:'string'},keep_default_na=False)
    assign=pd.read_csv(require_file(source_run/'sensitivity_document_assignments.csv'),dtype={ID:'string'})
    info=pd.read_csv(require_file(source_run/'sensitivity_topic_info.csv'))
    chunks=pd.read_csv(require_file(source_run/'chunking_diagnostics.csv'),dtype={ID:'string'})
    require_columns(assign,[ID,'original_topic','sensitivity_topic','original_token_length','n_chunks'],'topic assignments')
    require_columns(chunks,[ID,'original_token_length','n_chunks'],'chunking diagnostics')
    require_columns(info,['Topic','Count'],'topic information')
    c.check('1361 unique original corpus IDs and saved assignments',len(df)==len(assign)==1361 and df[ID].is_unique and assign[ID].is_unique and set(df[ID])==set(assign[ID]))
    c.check('Assignments in corpus row order',df[ID].tolist()==assign[ID].tolist())
    observed={int(k):int(v) for k,v in assign['sensitivity_topic'].value_counts().items()}
    c.check('Eight topics and 285 outliers match the saved adopted model', observed==EXPECTED_COUNTS)
    actual_info={int(row['Topic']):int(row['Count']) for _,row in info.iterrows()}
    c.check('BERTopic topic-info counts match per-document assignments',len(info)==9 and actual_info==observed)
    c.check('Original baseline assignment count matches saved comparison',int((assign['original_topic']==-1).sum())==206 and assign.loc[assign.original_topic!=-1,'original_topic'].nunique()==14)
    original_file=require_file(root/'results'/'bertopic'/'final_document_topic_assignments_filtered_20260616_1706.csv')
    c.check('Original baseline CSV SHA-256 matches BERTopic source manifest',sha256(original_file)==manifest.get('original_assignments_sha256'))
    baseline=pd.read_csv(original_file,usecols=[ID,'topic'],dtype={ID:'string'})
    c.check('Saved baseline assignment IDs and topics match adopted model comparison',
        len(baseline)==1361 and baseline[ID].is_unique and set(baseline[ID])==set(assign[ID]) and
        bool((baseline.set_index(ID).loc[assign[ID],'topic'].astype(int).to_numpy()==assign['original_topic'].astype(int).to_numpy()).all()))
    comparison=json.loads(require_file(source_run/'comparison_summary.json').read_text(encoding='utf-8'))
    old_temp=assign['original_topic'].astype(int).to_numpy()
    new_temp=assign['sensitivity_topic'].astype(int).to_numpy()
    c.check('Saved baseline-versus-full-thread comparison metrics reproduce',
        close(adjusted_rand_score(old_temp,new_temp), comparison['adjusted_rand_index']) and
        close(adjusted_mutual_info_score(old_temp,new_temp),comparison['adjusted_mutual_information']) and
        int(((old_temp==-1)&(new_temp!=-1)).sum())==int(comparison['old_outliers_now_clustered']) and
        int(((old_temp!=-1)&(new_temp==-1)).sum())==int(comparison['old_clustered_now_outliers']))
    c.check('Saved chunking table matches document-level assignments',
        chunks[ID].tolist()==assign[ID].tolist() and
        np.array_equal(chunks['n_chunks'].to_numpy(),assign['n_chunks'].to_numpy()) and
        np.array_equal(chunks['original_token_length'].to_numpy(),assign['original_token_length'].to_numpy()))
    chunk_count=int(assign['n_chunks'].sum());split_count=int((assign['n_chunks']>1).sum())
    c.check('Chunk counts agree with the historical source manifest',
        chunk_count==manifest.get('n_chunks')==6450 and split_count==manifest.get('n_split_threads')==943 and
        int((assign['original_token_length']>128).sum())==943)
    c.note('Topic distribution (outliers, topics 0–7)',[observed.get(k,0) for k in sorted(EXPECTED_COUNTS)])
    c.note('Chunks / split threads',f'{chunk_count} / {split_count}')
    c.note('Historical unchunked token coverage',f"{manifest.get('corpus_token_coverage_pct')}%")

    print("\n[3/5] Saved 384-dimensional full-thread embedding matrix")
    embedding_file=require_file(source_run/'full_thread_chunk_averaged_embeddings.npy')
    arr=np.load(embedding_file,mmap_mode='r',allow_pickle=False)
    c.check('Embedding matrix shape = (1361, 384)',arr.shape==(1361,384))
    c.check('Embedding matrix finite and nonzero',np.isfinite(arr).all() and np.all(np.linalg.norm(arr,axis=1)>0))
    c.check('Saved thread embeddings are L2-normalized',bool(np.allclose(np.linalg.norm(arr,axis=1),1.0,rtol=1e-5,atol=1e-5)))
    embedding_hash=sha256(embedding_file)
    c.check('Seed experiment references identical saved full-thread embedding file',embedding_hash==sources.get('full_embeddings',{}).get('sha256'))
    assignment_hash=sha256(source_run/'sensitivity_document_assignments.csv')
    c.check('Seed experiment references identical topic-assignment source',assignment_hash==sources.get('full_assignments',{}).get('sha256'))
    original_embed=Path(sources.get('original_embeddings',{}).get('path',''))
    if not original_embed.is_file():
        original_embed=root/'models'/original_embed.name
    if original_embed.is_file():
        c.check('Original first-window embedding SHA-256 matches seed manifest',sha256(original_embed)==sources['original_embeddings']['sha256'])
        oldarr=np.load(original_embed,mmap_mode='r',allow_pickle=False)
        c.check('Original embeddings have 384 columns and finite values',oldarr.ndim==2 and oldarr.shape[1]==384 and np.isfinite(oldarr).all())
        c.note('Original pre-filter embedding rows',int(oldarr.shape[0]))
    else:
        c.check('Original first-window embedding file located',False,'Source path not present')
    c.note('Full-thread embedding shape',list(arr.shape))

    print("\n[4/5] Seven-seed cluster stability, independent ARI/AMI verification")
    per_seed=[]; labels={}
    for seed in EXPECTED_SEEDS:
        path=require_file(stability_run/f'paired_seed_{seed}_assignments.csv')
        sub=pd.read_csv(path,dtype={ID:'string'})
        require_columns(sub,[ID,'old_embedding_topic','full_thread_topic'],'paired seed')
        if len(sub)!=1361 or sub[ID].isna().any() or not sub[ID].is_unique or set(sub[ID])!=set(assign[ID]):
            c.check(f'Seed {seed} has correct, unique thread IDs',False)
            raise ValueError('Unsafe to calculate stability with nonmatching thread IDs.')
        sub=sub.set_index(ID).loc[assign[ID]].reset_index()
        labels[seed]={'old':sub['old_embedding_topic'].astype(int).to_numpy(),
                      'full':sub['full_thread_topic'].astype(int).to_numpy()}
        old=labels[seed]['old'];full=labels[seed]['full']
        per_seed.append({'seed':seed,'old_topics':len(set(old)-{-1}), 'full_topics':len(set(full)-{-1}),
                         'old_outliers':int((old==-1).sum()),'full_outliers':int((full==-1).sum()),
                         'old_vs_full_ARI':float(adjusted_rand_score(old,full)),
                         'old_vs_full_AMI':float(adjusted_mutual_info_score(old,full))})
    summary=pd.read_csv(require_file(stability_run/'paired_seed_run_summary.csv'))
    expected_rows={int(row['seed']):row for _,row in summary.iterrows()}
    c.check('Seven-seed summary contains all expected seeds',set(expected_rows)==set(EXPECTED_SEEDS))
    row_match=True
    for row in per_seed:
        ref=expected_rows.get(row['seed'])
        if ref is None or any(not close(v,ref[k]) for k,v in row.items() if k!='seed'):
            row_match=False
    c.check('All seven across-method ARI/AMI values and topic counts independently reproduced',row_match)
    # BERTopic numerically relabels HDBSCAN groups. The correct comparison is partition equality.
    old_ass=assign['original_topic'].astype(int).to_numpy()
    full_ass=assign['sensitivity_topic'].astype(int).to_numpy()
    seed42_ari_full=float(adjusted_rand_score(full_ass,labels[42]['full']))
    seed42_ari_old=float(adjusted_rand_score(old_ass,labels[42]['old']))
    c.check('Seed-42 reproduces full BERTopic partition (label permutation allowed)',close(seed42_ari_full,1.0))
    c.check('Seed-42 reproduces historical baseline partition (label permutation allowed)',close(seed42_ari_old,1.0))
    c.note('Seed-42 raw matching label counts (full/old)',
           f"{int(np.sum(full_ass==labels[42]['full']))}/{int(np.sum(old_ass==labels[42]['old']))} of 1361; differing numeric IDs are expected")
    c.note('Seed-42 partition ARI (full/old)',f'{seed42_ari_full:.6f} / {seed42_ari_old:.6f}')
    pair_summary=pd.read_csv(require_file(stability_run/'within_method_seed_pairs.csv'))
    require_columns(pair_summary,['method','seed_a','seed_b','ARI','AMI'],'pairwise seed summary')
    pair_keys={(str(row['method']),min(int(row['seed_a']),int(row['seed_b'])),max(int(row['seed_a']),int(row['seed_b']))):row
              for _,row in pair_summary.iterrows()}
    c.check('Exactly 42 within-method pairs documented',len(pair_summary)==42 and len(pair_keys)==42)
    recalculated={'old':[],'full':[]}; mismatch=0
    for method in ('old','full'):
        for x,y in combinations(EXPECTED_SEEDS,2):
            ari=float(adjusted_rand_score(labels[x][method],labels[y][method]));ami=float(adjusted_mutual_info_score(labels[x][method],labels[y][method]))
            recalculated[method].append((ari,ami))
            rec=pair_keys.get((method,x,y))
            if rec is None or not close(ari,rec['ARI']) or not close(ami,rec['AMI']):
                mismatch+=1
    c.check('All 42 within-method pairwise ARI/AMI scores independently reproduce',mismatch==0)
    method_summary=pd.read_csv(require_file(stability_run/'method_stability_summary.csv'))
    method_rows={str(r['method']):r for _,r in method_summary.iterrows()}
    med_ok=True
    for method in ('old','full'):
        results=np.asarray(recalculated[method])
        mr=method_rows.get(method)
        if mr is None:med_ok=False;continue
        for key,col,func in [
          ('median_pairwise_ARI',0,np.median),('min_pairwise_ARI',0,np.min),('max_pairwise_ARI',0,np.max),
          ('median_pairwise_AMI',1,np.median),('min_pairwise_AMI',1,np.min),('max_pairwise_AMI',1,np.max)]:
            if not close(func(results[:,col]),mr[key]):med_ok=False
        c.note(f'{method} median ARI / AMI',f'{np.median(results[:,0]):.3f} / {np.median(results[:,1]):.3f}')
    c.check('Within-method aggregate stability metrics reproduce',med_ok)
    c.note('Full-thread clusters across seven seeds',[x['full_topics'] for x in per_seed])

    print("\n[5/5] Scope, provenance limits, and report")
    c.note('Historical model output','verified saved results only; NO transformer re-encoding or BERTopic model refit')
    c.note('Seed study','verified saved partitions and scores only; NO UMAP/HDBSCAN reruns')
    c.note('Private source materials','never written or included in report')
    c.note('Caution','Source file hash + saved assignments verify identity, not live-scrape history or current model bitwise determinism')
    report={
      'title':'BERTmaxxing BERTopic one-pass audit',
      'status':'PASS' if not c.failed else 'REVIEW_REQUIRED',
      'checks_passed':sum(x['passed'] for x in c.checks),
      'checks_failed':c.failed,
      'checks':c.checks,
      'aggregate':{'documents':1361,'topic_distribution':{str(k):observed.get(k,0) for k in sorted(EXPECTED_COUNTS)},
       'saved_chunks':chunk_count,'split_threads':split_count,'embedding_shape':list(arr.shape),
       'seed42_partition_ari_full':seed42_ari_full,'seed42_partition_ari_old':seed42_ari_old,
       'full_median_pairwise_ari':float(np.median(np.asarray(recalculated['full'])[:,0])),
       'full_median_pairwise_ami':float(np.median(np.asarray(recalculated['full'])[:,1]))},
      'limits':['No live scraping','No embedding computation','No fresh BERTopic/UMAP/HDBSCAN fitting',
                'No independent validation of researcher-assigned topic labels',
                'No source collection-date/ethics verification'],
      'source_filenames_only':{'corpus':corpus.name,'sensitivity_run':source_run.name,'seed_run':stability_run.name},
    }
    if report_path:
        path=Path(report_path).expanduser().resolve()
        if root in path.parents:
            print('Report will be written inside local project; keep it private and do not commit it without review.')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        print('Aggregate-only JSON report saved:',path)
    print(f"\nFINAL RESULT: {report['status']} — {report['checks_passed']} passed, {report['checks_failed']} critical failures")
    print('Share ONLY this printed summary/aggregate JSON; do not upload source CSVs, assignments or notebook outputs.')
    return 0 if c.failed==0 else 1

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',default='/home/jovyan/Looksmaxxing_scraper')
    parser.add_argument('--report',default=None,help='Optional aggregate-only JSON report path; default no files written')
    args=parser.parse_args(argv)
    try:
        return audit(args.root,args.report)
    except Exception as exc:
        print('\nREQUIRES REVIEW:',type(exc).__name__,str(exc))
        print('This audit does not automatically substitute another input or change files.')
        return 2

if __name__=='__main__':
    raise SystemExit(main())
