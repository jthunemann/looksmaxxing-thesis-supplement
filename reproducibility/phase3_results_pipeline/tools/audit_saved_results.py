"""Read-only aggregate-only BERTmaxxing Phase 3 results reproducibility audit.

Reconstructed from archived historical notebook BERTmaxxing_Phase3_Eight_Topic_Results_v2.ipynb.
No forum requests, model inference, file writes, figure regeneration, ID/text/URL printing.
"""
from pathlib import Path
import hashlib, json, math, sys, ast, os
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency
from sklearn.metrics import adjusted_rand_score, adjusted_mutual_info_score

ROOT = Path(os.environ.get('BERTMAXXING_PROJECT_ROOT', '/home/jovyan/Looksmaxxing_scraper'))
PHASE2 = ROOT / 'results/bertopic_phase2_master_v2/run_20261114_153658_464244'
PHASE3 = ROOT / 'results/bertopic_phase3_results_v2/run_20261115_144131_562321'
TOPIC_RUN = ROOT / 'results/bertopic_sensitivity_full_thread/run_20261103_111630_544888'
MASTER = PHASE2 / 'master_analysis_v2.csv'
REGISTRY = PHASE2 / 'topic_label_registry_v2.csv'
INTEGRITY = PHASE2 / 'integrity_report_v2.json'
TOPIC_INFO = TOPIC_RUN / 'sensitivity_topic_info.csv'
T = PHASE3 / 'tables'
F = PHASE3 / 'figures'
MANIFEST = PHASE3 / 'phase3_reproducibility_manifest.json'
ID = 'anonymized_thread_id'
TOPICS = list(range(8))
SENTS = ['negative', 'neutral', 'positive']
EMOTIONS = ['anger','anticipation','disgust','fear','joy','love','optimism','pessimism','sadness','surprise','trust']
COUNTS = {-1:285, 0:284, 1:215, 2:159, 3:122, 4:105, 5:100, 6:52, 7:39}
EXPECTED_FILES = [
    'Table1_eight_topics.csv', 'sentiment_by_new_topic_COUNTS.csv',
    'sentiment_by_new_topic_PERCENT.csv','outlier_sentiment_supplement.csv',
    'overall_sentiment_corpus.csv','overall_emotion_mean_scores_corpus.csv',
    'chi_square_expected_cells.csv','chi_square_exploratory_residuals.csv',
    'emotion_mean_scores_by_new_topic.csv','emotion_means_long_by_new_topic.csv',
    'top_two_emotion_signals_by_new_topic.csv','primary_vs_historical_topic_models.csv',
    'old_to_new_topic_transition_COUNTS.csv']

PASS = FAIL = SKIP = 0

def check(message, condition):
    global PASS, FAIL
    if bool(condition):
        PASS += 1
        print('PASS:', message)
    else:
        FAIL += 1
        print('FAIL:', message)

def note(message):
    global SKIP
    SKIP += 1
    print('NOT VERIFIED:', message)

def sha256(path):
    h = hashlib.sha256()
    with open(path,'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def nclose(a,b, tol=1e-10):
    aa = np.asarray(a,dtype='float64')
    bb = np.asarray(b,dtype='float64')
    return aa.shape == bb.shape and np.allclose(aa,bb,rtol=tol,atol=tol, equal_nan=True)

def compare_table(df, file, keys, numeric, tol=1e-10, string=None):
    """Independent comparison with explicit join keys, robust to row ordering."""
    string = string or []
    path = T/file
    if not path.is_file():
        check(f'{file}: saved table exists',False)
        return
    actual = pd.read_csv(path)
    required = list(dict.fromkeys(keys+numeric+string))
    if not (set(required)<=set(df.columns) and set(required)<=set(actual.columns)):
        check(f'{file}: expected fields exist',False)
        return
    lhs = df[required].copy()
    rhs = actual[required].copy()
    for key in keys:
        if lhs[key].dtype != rhs[key].dtype:
            # Numeric keys as numeric, string keys as string
            if pd.api.types.is_numeric_dtype(lhs[key]):
                lhs[key] = pd.to_numeric(lhs[key],errors='coerce')
                rhs[key] = pd.to_numeric(rhs[key],errors='coerce')
            else:
                lhs[key] = lhs[key].astype('string')
                rhs[key] = rhs[key].astype('string')
    check(f'{file}: unique comparison keys', not lhs.duplicated(keys).any() and not rhs.duplicated(keys).any())
    lhs = lhs.sort_values(keys).reset_index(drop=True)
    rhs = rhs.sort_values(keys).reset_index(drop=True)
    key_equal = len(lhs)==len(rhs) and lhs[keys].equals(rhs[keys])
    check(f'{file}: category/topic keys match',key_equal)
    if key_equal:
        if numeric:
            check(f'{file}: numeric values independently reproduce',nclose(lhs[numeric],rhs[numeric],tol))
        if string:
            equal = lhs[string].astype('string').fillna('<MISSING>').equals(rhs[string].astype('string').fillna('<MISSING>'))
            check(f'{file}: labels/terms reproduce',equal)

def parse_terms(x):
    if isinstance(x,list): seq=x
    elif pd.isna(x) or str(x).strip()=='': seq=[]
    elif isinstance(x,str):
        try: seq=ast.literal_eval(x)
        except (ValueError,SyntaxError): seq=[s.strip() for s in x.split(',')]
    else: seq=[]
    if not isinstance(seq,(list,tuple)): seq=[seq]
    return [str(t).strip() for t in seq if str(t).strip()]

def core_permutation(obs, draws=20000, seed=20261114):
    """Historical fixed-margin shuffling (including add-one correction)."""
    obs=np.asarray(obs,dtype=np.int64)
    r,c=obs.shape
    _,_,_,expected=chi2_contingency(obs,correction=False)
    chi2=((obs-expected)**2/expected).sum()
    row_index=np.repeat(np.arange(r,dtype=np.int16),obs.sum(axis=1))
    col_index=np.concatenate([np.full(int(obs[:,j].sum()),j,dtype=np.int16) for j in range(c)])
    rng=np.random.default_rng(seed)
    exceed=0
    for _ in range(draws):
        perm=rng.permutation(col_index)
        tab=np.bincount(row_index*c+perm,minlength=r*c).reshape(r,c)
        stat=((tab-expected)**2/expected).sum()
        if stat >= chi2-1e-12: exceed += 1
    return (exceed+1)/(draws+1),exceed

def main():
    print('BERTmaxxing — ONE-PASS Phase 3 results and figures audit')
    print('OFFLINE · read-only · aggregate-only outputs · NO new figures or files')
    print('Project root:',ROOT)
    print('\n[1/5] Source identity, historical scope, and saved outputs')
    paths=[MASTER,REGISTRY,INTEGRITY,TOPIC_INFO,MANIFEST]
    check('All five historical input/manifest files available', all(p.is_file() for p in paths))
    check('All 13 saved Phase 3 CSV summary tables available',all((T/x).is_file() for x in EXPECTED_FILES))
    check('All statistical/model-sensitivity JSON summaries available',all((T/x).is_file() for x in ['chi_square_statistics.json','model_sensitivity_summary.json']))
    if not all(p.is_file() for p in paths) or not all((T/x).is_file() for x in EXPECTED_FILES):
        print('CRITICAL: required files unavailable; no private data exported.')
        return 2
    manifest=json.loads(MANIFEST.read_text(encoding='utf-8'))
    report=json.loads(INTEGRITY.read_text(encoding='utf-8'))
    check('Saved Phase 3 manifest anchors exact Phase 2 master SHA-256',sha256(MASTER)==manifest.get('phase2_master_sha256'))
    check('Saved Phase 3 manifest anchors exact topic registry SHA-256',sha256(REGISTRY)==manifest.get('phase2_registry_sha256'))
    check('Saved Phase 3 manifest anchors exact Phase 2 integrity report SHA-256',sha256(INTEGRITY)==manifest.get('phase2_integrity_sha256'))
    check('Saved Phase 3 manifest anchors adopted BERTopic topic-info SHA-256',sha256(TOPIC_INFO)==manifest.get('bertopic_topic_info_sha256'))
    check('Model-manifest scope is eight topics and 1,361 threads',int(manifest.get('n_threads',0))==1361 and int(manifest.get('n_assigned',0))==1076 and int(manifest.get('n_outliers',0))==285)
    check('Saved Phase 3 manifest anchors historical topic counts', {int(k):int(v) for k,v in manifest.get('topic_counts',{}).items()} == COUNTS)
    print('\n[2/5] Corpus checks and Tables 1, sentiment and emotions')
    failures_before_numeric_tables = FAIL
    master=pd.read_csv(MASTER,dtype={ID:'string'},low_memory=False)
    reg=pd.read_csv(REGISTRY)
    required={ID,'new_topic','original_topic','new_topic_label','sentiment_label'}|{'sent_'+s for s in SENTS}|{'emo_'+e for e in EMOTIONS}
    check('Master has all minimum modelling/affect columns',required.issubset(master.columns))
    check('Master has 1,361 unique, nonblank identifiers',len(master)==1361 and master[ID].notna().all() and master[ID].str.strip().ne('').all() and not master[ID].duplicated().any())
    if not required.issubset(master.columns): return 2
    for k in ['new_topic','original_topic']:
        master[k]=pd.to_numeric(master[k],errors='raise').astype(int)
    check('Topic distribution 1,076 assigned plus 285 outliers',master.new_topic.value_counts().to_dict()==COUNTS)
    check('Original model contains 206 outliers', int((master.original_topic==-1).sum())==206)
    score_cols=['sent_'+s for s in SENTS]+['emo_'+e for e in EMOTIONS]
    for c in score_cols: master[c]=pd.to_numeric(master[c],errors='raise')
    check('All 14 historical RoBERTa scores are finite within [0,1]',np.isfinite(master[score_cols].to_numpy(dtype=float)).all() and ((master[score_cols]>=0)&(master[score_cols]<=1)).all().all())
    check('Three sentiment class probabilities sum to approximately one',nclose(master[['sent_'+s for s in SENTS]].sum(axis=1),np.ones(len(master)),tol=.02))
    check('Dominant sentiment labels match argmax',master.sentiment_label.astype(str).equals(master[['sent_'+s for s in SENTS]].idxmax(axis=1).str.removeprefix('sent_').astype(str)))
    assigned=master.loc[master.new_topic.isin(TOPICS)]
    outliers=master.loc[master.new_topic==-1]
    counts=master.new_topic.value_counts().to_dict()
    labels={int(row.new_topic):str(row.topic_label) for row in reg.itertuples()}
    check('Topic registry has all nine topic/outlier categories',len(labels)==9 and set(labels)==set(COUNTS))
    check('Saved per-thread labels match registry',master.new_topic_label.astype('string').equals(master.new_topic.map(labels).astype('string')))
    keyword_table=pd.read_csv(TOPIC_INFO)
    check('Adopted BERTopic keyword source matches topic counts',{int(r.Topic):int(r.Count) for r in keyword_table.itertuples()}==COUNTS)
    if 'Representation' in keyword_table.columns:
        keywords={t:parse_terms(keyword_table.loc[keyword_table.Topic.astype(int)==t,'Representation'].iloc[0])[:8] for t in TOPICS}
        t1=pd.DataFrame([{'Topic':t,'Topic label':labels[t],'Threads (n)':int(counts[t]),'% of assigned':round(100*counts[t]/len(assigned),1), 'Representative terms (c-TF-IDF)':', '.join(keywords[t]),'Keywords available':bool(keywords[t])} for t in TOPICS])
        compare_table(t1,'Table1_eight_topics.csv',['Topic'],['Threads (n)','% of assigned'],string=['Topic label','Representative terms (c-TF-IDF)','Keywords available'])
    else: note('Topic keyword comparison unavailable: historical topic_info has no Representation column')
    overall_sent_counts=master.sentiment_label.value_counts().reindex(SENTS,fill_value=0)
    overall_sent=pd.DataFrame({'sentiment':SENTS,'n':overall_sent_counts.values,'percentage':(overall_sent_counts.values/len(master)*100).round(2)})
    compare_table(overall_sent,'overall_sentiment_corpus.csv',['sentiment'],['n','percentage'])
    check('Corpus-wide sentiment counts remain historical 542/668/151',overall_sent_counts.to_dict()=={'negative':542,'neutral':668,'positive':151})
    overall_emo=pd.DataFrame({'emotion':EMOTIONS,'mean_score':[float(master['emo_'+e].mean()) for e in EMOTIONS]})
    compare_table(overall_emo,'overall_emotion_mean_scores_corpus.csv',['emotion'],['mean_score'])
    obs_df=pd.crosstab(assigned.new_topic,assigned.sentiment_label).reindex(index=TOPICS,columns=SENTS,fill_value=0)
    obs_df.index.name='new_topic'
    compare_table(obs_df.reset_index(),'sentiment_by_new_topic_COUNTS.csv',['new_topic'],SENTS)
    sent_pct=obs_df.div(obs_df.sum(axis=1),axis=0)*100
    compare_table(sent_pct.round(3).reset_index(),'sentiment_by_new_topic_PERCENT.csv',['new_topic'],SENTS,tol=1e-9)
    out_counts=outliers.sentiment_label.value_counts().reindex(SENTS,fill_value=0)
    out_sent=pd.DataFrame({'sentiment':SENTS,'outlier_n':out_counts.values,'outlier_percent':(100*out_counts.values/len(outliers)).round(2)})
    compare_table(out_sent,'outlier_sentiment_supplement.csv',['sentiment'],['outlier_n','outlier_percent'])
    emo_cols=['emo_'+e for e in EMOTIONS]
    emo_means=assigned.groupby('new_topic')[emo_cols].mean().reindex(TOPICS)
    emo_means.columns=EMOTIONS
    emo_means.index.name='new_topic'
    compare_table(emo_means.reset_index(),'emotion_mean_scores_by_new_topic.csv',['new_topic'],EMOTIONS)
    emo_long=emo_means.stack().rename('mean_model_score').reset_index()
    emo_long.columns=['new_topic','emotion','mean_model_score']
    emo_long['n_threads']=emo_long.new_topic.map(counts)
    compare_table(emo_long,'emotion_means_long_by_new_topic.csv',['new_topic','emotion'],['mean_model_score','n_threads'])
    top_emo=pd.DataFrame([{'new_topic':t,'topic_label':labels[t],
        'top_emotion_1':emo_means.loc[t].idxmax(),
        'top_emotion_1_mean':float(emo_means.loc[t].max()),
        'top_emotion_2':emo_means.loc[t].nlargest(2).index[-1],
        'top_emotion_2_mean':float(emo_means.loc[t].nlargest(2).iloc[-1])} for t in TOPICS])
    compare_table(top_emo,'top_two_emotion_signals_by_new_topic.csv',['new_topic'],['top_emotion_1_mean','top_emotion_2_mean'],string=['topic_label','top_emotion_1','top_emotion_2'])
    print('  Sentiment counts (negative / neutral / positive):',*(int(overall_sent_counts[s]) for s in SENTS))
    print('  Topic sizes:',[int(counts[t]) for t in TOPICS])
    print('\n[3/5] Chi-square, assumption diagnostics, residuals and fixed-margin permutation')
    observed=obs_df.to_numpy(dtype=np.int64)
    chi2,p_asym,df,expected=chi2_contingency(observed,correction=False)
    n=int(observed.sum())
    v=math.sqrt(chi2/(n*min(observed.shape[0]-1,observed.shape[1]-1)))
    row_p=observed.sum(axis=1)/n
    col_p=observed.sum(axis=0)/n
    adj=(observed-expected)/np.sqrt(expected*(1-row_p[:,None])*(1-col_p[None,:]))
    stat_file=json.loads((T/'chi_square_statistics.json').read_text(encoding='utf-8'))
    manstat=manifest.get('chi_square',{})
    for title,d in [('saved chi-square summary',stat_file),('Phase 3 manifest',manstat)]:
        check(f'{title}: statistic, df, asymptotic p and Cramér V reproduce',
             nclose([chi2,df,p_asym,v,n],[d.get('chi_square'),d.get('df'),d.get('asymptotic_p'),d.get('cramers_v'),d.get('n_assigned')]))
        check(f'{title}: assumption diagnostics reproduce',nclose([expected.min(),int((expected<5).sum()),int((expected<1).sum())],[d.get('min_expected_frequency'),d.get('cells_expected_below_5'),d.get('cells_expected_below_1')]))
    expected_df=pd.DataFrame(expected,columns=SENTS).assign(new_topic=TOPICS)[['new_topic']+SENTS]
    compare_table(expected_df,'chi_square_expected_cells.csv',['new_topic'],SENTS)
    resid_df=pd.DataFrame([{'new_topic':t,'sentiment':s,'adjusted_standardized_residual':float(adj[t,j]),'observed_count':int(observed[t,j]),'expected_count':float(expected[t,j])} for t in TOPICS for j,s in enumerate(SENTS)])
    compare_table(resid_df,'chi_square_exploratory_residuals.csv',['new_topic','sentiment'],['adjusted_standardized_residual','observed_count','expected_count'])
    perm_p,exceed=core_permutation(observed,draws=int(stat_file['permutations']),seed=int(stat_file['permutation_seed']))
    check('Original 20,000 fixed-margin shuffles reproduce exact saved p-value',nclose([perm_p],[stat_file['permutation_p_add_one']],tol=1e-15))
    check('Permutation p-value also matches Phase 3 manifest',nclose([perm_p],[manstat.get('permutation_p_add_one')],tol=1e-15))
    print(f'  χ²({df}, N={n})={chi2:.6f}; asymptotic p={p_asym:.10g}; Cramér V={v:.6f}')
    print(f'  Expected cells <5: {int((expected<5).sum())}/24; smallest={expected.min():.3f}')
    print(f'  Fixed-margin permutation p={perm_p:.10g} ({int(stat_file["permutations"]):,} draws; {exceed} exceedances)')
    print('\n[4/5] Historical-model sensitivity and saved figure assets')
    ari=float(adjusted_rand_score(master.original_topic,master.new_topic))
    ami=float(adjusted_mutual_info_score(master.original_topic,master.new_topic))
    comp=manifest
    ms=json.loads((T/'model_sensitivity_summary.json').read_text(encoding='utf-8'))
    check('Original vs adopted topic assignment ARI/AMI reproduce saved Phase 3 manifest',nclose([ari,ami],[comp.get('ari'),comp.get('ami')]))
    check('Original vs adopted ARI/AMI reproduce model sensitivity summary',nclose([ari,ami],[ms.get('ari_including_outliers'),ms.get('ami_including_outliers')]))
    old_out=int((master.original_topic==-1).sum())
    new_out=int((master.new_topic==-1).sum())
    old_to_new=int(((master.original_topic==-1)&(master.new_topic!=-1)).sum())
    new_to_out=int(((master.original_topic!=-1)&(master.new_topic==-1)).sum())
    check('Old/new outlier transition tallies reproduce saved summary',old_to_new==ms.get('old_outliers_new_assigned') and new_to_out==ms.get('old_assigned_new_outliers'))
    comparison=pd.DataFrame([
        {'model':'Original opening-focused','topics':int(master.loc[master.original_topic!=-1,'original_topic'].nunique()),'assigned':len(master)-old_out,'outliers':old_out,'outlier_percent':round(old_out/len(master)*100,2)},
        {'model':'Adopted full-thread chunk-averaged','topics':len(TOPICS),'assigned':len(master)-new_out,'outliers':new_out,'outlier_percent':round(new_out/len(master)*100,2)}])
    compare_table(comparison,'primary_vs_historical_topic_models.csv',['model'],['topics','assigned','outliers','outlier_percent'])
    cross=pd.crosstab(master.original_topic,master.new_topic).reindex(index=sorted(master.original_topic.unique()),columns=[-1]+TOPICS,fill_value=0)
    cross.index.name='original_topic'
    compare_table(cross.reset_index(),'old_to_new_topic_transition_COUNTS.csv',['original_topic'],[-1]+TOPICS) if False else None
    # CSV numeric topic headings load as strings; compare explicitly without emitting values.
    oldnew_saved=pd.read_csv(T/'old_to_new_topic_transition_COUNTS.csv').set_index('original_topic')
    check('Old/new cross-tab contains all expected original and new topics',set(oldnew_saved.columns)==set(str(t) for t in [-1]+TOPICS) and set(oldnew_saved.index)==set(cross.index))
    if set(oldnew_saved.columns)==set(str(t) for t in [-1]+TOPICS) and set(oldnew_saved.index)==set(cross.index):
        oldnew_saved=oldnew_saved.reindex(index=cross.index,columns=[str(t) for t in [-1]+TOPICS])
        check('Old/new transition matrix matches 1,361 historical assignments',nclose(oldnew_saved,cross))
    expected_fig={1:'Figure1_complete_text_mining_workflow',2:'Figure2_primary_bertopic_full_thread_pipeline',3:'Figure3_sentiment_eight_topics',4:'Figure4_emotion_heatmap_eight_topics'}
    figure_files_ok=all((F/(stem+'.'+ext)).is_file() and (F/(stem+'.'+ext)).stat().st_size>100 for stem in expected_fig.values() for ext in ['png','pdf','svg'])
    check('Figures 1–4 have all PNG, PDF, and SVG exports',figure_files_ok)
    # Lightweight valid-file signature checks, not pixel-equivalence checks.
    if figure_files_ok:
        check('Saved PNG/PDF/SVG assets have expected file signatures',all((F/(stem+'.png')).read_bytes()[:8]==b'\x89PNG\r\n\x1a\n' and (F/(stem+'.pdf')).read_bytes()[:4]==b'%PDF' and b'<svg' in (F/(stem+'.svg')).read_bytes()[:10000] for stem in expected_fig.values()))
    else:
        note('Figure file signatures not checked: one or more figure assets missing')
    check('Figures 3 and 4 have verified numerical source tables', FAIL == failures_before_numeric_tables)
    note('Exact figure pixel/typographic reproduction not attempted; schematic figures require visual review')
    print('  Original-vs-adopted assignment agreement (outliers included): ARI=%.6f; AMI=%.6f'%(ari,ami))
    print('\n[5/5] Export privacy and provenance limits')
    forbidden={'document','thread_title','thread_url','url','opening_post','replies','author','username','chunk_text',ID}
    unsafe=[]
    for path in sorted(T.glob('*.csv')):
        head=set(pd.read_csv(path,nrows=0).columns)
        if head & forbidden: unsafe.append(path.name)
    check('Saved Phase 3 aggregate CSVs have no forbidden raw-text/ID fields',not unsafe)
    check('Historical Phase 3 results notes and figure notes are present',all((PHASE3/x).is_file() for x in ['Results_calculated_summary.txt','Figure_and_Table_Notes_for_Word.txt']))
    note('The two thread exclusion decisions are not independently validated by Phase 3')
    note('Models/transformer inference/BERTopic refits are not rerun by this audit')
    note('Topic label interpretation and human model-validation status require independent evidence')
    print('\nFINAL RESULT:', 'PASS' if FAIL==0 else 'REQUIRES REVIEW', f'— {PASS} passed, {FAIL} failures, {SKIP} explicitly not verified')
    print('Do not share individual thread data, raw URLs, or model-prediction tables.')
    return 0 if FAIL==0 else 1

if __name__=='__main__':
    try: sys.exit(main())
    except Exception as exc:
        # Avoid accidentally disclosing thread identifiers or raw forum content in exception messages.
        print('AUDIT INTERRUPTED: unexpected input/schema/processing error. No source files modified.')
        print('Exception class:',type(exc).__name__)
        sys.exit(2)
