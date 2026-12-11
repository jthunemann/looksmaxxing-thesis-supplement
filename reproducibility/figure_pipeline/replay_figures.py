"""One-pass Phase 3 figure replay based on historical notebook plot cells, aggregate-only.

Source: BERTmaxxing_Phase3_Eight_Topic_Results_v2.ipynb (cells 12,16,20,22).
No scraping, no private corpus access, no model inference, no writes to original files.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageChops

TOPICS=list(range(8))
SENTS=['negative','neutral','positive']
EMOTIONS=['anger','anticipation','disgust','fear','joy','love','optimism','pessimism','sadness','surprise','trust']
EXPECTED_COUNTS={0:284,1:215,2:159,3:122,4:105,5:100,6:52,7:39}
COLOR_SENT={'negative':'#b65d57','neutral':'#929da6','positive':'#518c78'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,
                     'axes.spines.top':False,'axes.spines.right':False,
                     'savefig.bbox':'tight','pdf.fonttype':42,'svg.fonttype':'none'})
FIGURE_STEMS = [
    'Figure1_complete_text_mining_workflow',
    'Figure2_primary_bertopic_full_thread_pipeline',
    'Figure3_sentiment_eight_topics',
    'Figure4_emotion_heatmap_eight_topics',
]

def sha256(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()

def resolve_historical(root:Path, explicit:str|None):
    if explicit:
        run=Path(explicit).expanduser().resolve()
    else:
        # The verified adopted eight-topic Phase 3 output, not the latest unspecific run.
        run=root/'results/bertopic_phase3_results_v2/run_20261115_144131_562321'
    for sub in ('tables','figures'):
        if not (run/sub).is_dir():
            raise FileNotFoundError(f'Missing original {sub} directory: {run/sub}')
    return run

def load_aggregates(run:Path):
    tabs=run/'tables'
    table1=pd.read_csv(tabs/'Table1_eight_topics.csv')
    sent=pd.read_csv(tabs/'sentiment_by_new_topic_PERCENT.csv')
    emo=pd.read_csv(tabs/'emotion_mean_scores_by_new_topic.csv')
    expected_table1={'Topic','Topic label','Threads (n)'}
    if not expected_table1.issubset(table1.columns):
        raise ValueError('Table 1 does not have its historical columns')
    if set(sent.columns)!={'new_topic',*SENTS}:
        raise ValueError('Sentiment source table columns inconsistent with historical Figure 3')
    if set(emo.columns)!={'new_topic',*EMOTIONS}:
        raise ValueError('Emotion source table columns inconsistent with historical Figure 4')
    for tab,key in [(table1,'Topic'),(sent,'new_topic'),(emo,'new_topic')]:
        if len(tab)!=8 or tab[key].isna().any() or tab[key].duplicated().any():
            raise ValueError(f'Wrong topic keys in source column {key}')
        if set(tab[key].astype(int))!=set(TOPICS):
            raise ValueError(f'Unexpected topic labels in {key}')
    table1=table1.set_index('Topic').loc[TOPICS]
    sent=sent.set_index('new_topic').loc[TOPICS]
    emo=emo.set_index('new_topic').loc[TOPICS]
    counts={int(k):int(v) for k,v in table1['Threads (n)'].items()}
    if counts!=EXPECTED_COUNTS or sum(counts.values())!=1076:
        raise ValueError('Historical topic counts differ from the eight-topic registry')
    vals=sent[SENTS].to_numpy(dtype=float)
    if not np.isfinite(vals).all() or (vals < 0).any() or (vals > 100).any() or not np.allclose(vals.sum(axis=1),100,atol=.01):
        raise ValueError('Invalid sentiment percentage table')
    scores=emo[EMOTIONS].to_numpy(dtype=float)
    if not np.isfinite(scores).all() or (scores<0).any() or (scores>1).any():
        raise ValueError('Invalid emotion score table')
    labels={int(k):str(v) for k,v in table1['Topic label'].items()}
    return sent,emo,labels,counts

def make_figures(sent_pct,emo_means,labels,counts,outdir:Path):
    outs=[]
    def save_fig(fig,stem):
        files=[]
        for suffix in ('png','pdf','svg'):
            p=outdir/f'{stem}.{suffix}'
            fig.savefig(p,dpi=300,facecolor='white',bbox_inches='tight')
            files.append(p)
        plt.close(fig)
        outs.extend(files)
    # Figure 3; plotting layout retained from historical Phase 3 notebook cell 12.
    fig,ax=plt.subplots(figsize=(11,6.2))
    y=np.arange(len(TOPICS))
    left=np.zeros(len(TOPICS))
    for s in SENTS:
        vals=sent_pct[s].to_numpy()
        ax.barh(y,vals,left=left,height=.67,color=COLOR_SENT[s],label=s.capitalize(),edgecolor='white',linewidth=.7)
        for i,v in enumerate(vals):
            if v>=9:
                ax.text(left[i]+v/2,y[i],f'{v:.1f}%',ha='center',va='center',color='white',fontsize=9,fontweight='bold')
        left+=vals
    ax.set_yticks(y,labels=[f'{t}  ·  {labels[t]}  (n={counts[t]})' for t in TOPICS],fontsize=8.6)
    ax.invert_yaxis()
    ax.set_xlim(0,100);ax.set_xlabel('Percentage of threads within topic')
    ax.legend(ncol=3,loc='lower center',bbox_to_anchor=(.5,1.015),frameon=False)
    ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
    fig.tight_layout()
    save_fig(fig,'Figure3_sentiment_eight_topics')
    # Figure 4; plot from notebook cell 16.
    fig,ax=plt.subplots(figsize=(12.2,5.8))
    arr=emo_means[EMOTIONS].to_numpy(dtype=float)
    im=ax.imshow(arr,aspect='auto',cmap='viridis',vmin=0,vmax=1,interpolation='nearest')
    ax.set_xticks(range(11),labels=[x.capitalize() for x in EMOTIONS],rotation=45,ha='right')
    ax.set_yticks(range(8),labels=[f'{t} · {labels[t]}  (n={counts[t]})' for t in TOPICS],fontsize=8.2)
    for i in range(8):
        for j in range(11):
            v=arr[i,j]
            ax.text(j,i,f'{v:.2f}',ha='center',va='center',fontsize=8,
                    color='white' if v<.24 or v>.70 else '#16202a')
    cbar=fig.colorbar(im,ax=ax,fraction=.026,pad=.016)
    cbar.set_label('Mean model-derived emotion score (0–1)',fontsize=9)
    fig.tight_layout();save_fig(fig,'Figure4_emotion_heatmap_eight_topics')
    # Figure 1: original branched workflow (not an invented linear chain).
    fig,ax=plt.subplots(figsize=(13.8,4.6))
    ax.set_xlim(0,14);ax.set_ylim(0,5.2);ax.axis('off')
    def stage(cx,cy,w,h,title,detail,fill='#e9eff2'):
        box=FancyBboxPatch((cx-w/2,cy-h/2),w,h,boxstyle='round,pad=0.04,rounding_size=.12',
                           facecolor=fill,edgecolor='#627581',linewidth=1.2)
        ax.add_patch(box)
        ax.text(cx,cy+.19,title,ha='center',va='center',weight='bold',fontsize=10)
        ax.text(cx,cy-.15,detail,ha='center',va='center',fontsize=8.8)
    def arrow(x1,y1,x2,y2):
        ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle='-|>',
                    color='#647783',mutation_scale=12,lw=1.6))
    stage(1.0,2.6,1.8,1.0,'Collection','1,361 threads')
    stage(3.3,2.6,1.8,1.0,'Preparation','cleaned text')
    stage(6.5,4.2,2.6,1.0,'BERTopic','112-token chunks')
    stage(6.5,2.6,2.6,1.0,'Sentiment','RoBERTa · 480 tokens')
    stage(6.5,1.0,2.6,1.0,'Emotion','RoBERTa · 480 tokens')
    stage(10.0,2.6,2.1,1.0,'Integration','join by thread ID')
    stage(12.7,2.6,2.1,1.0,'Results','8 topics + affect',fill='#e4efea')
    arrow(1.95,2.6,2.35,2.6)
    for yy in (4.2,2.6,1.0):arrow(4.25,2.6,5.15,yy)
    for yy in (4.2,2.6,1.0):arrow(7.85,yy,8.9,2.6)
    arrow(11.1,2.6,11.6,2.6)
    ax.text(6.5,4.89,'Three independent analyses',ha='center',fontsize=10,color='#405764')
    fig.tight_layout();save_fig(fig,'Figure1_complete_text_mining_workflow')
    # Figure 2 from original workflow helper and nodes; notebook cells 20/22.
    def draw_workflow(nodes,filename,subtitle=None,figsize=(13,3.5)):
        fig,ax=plt.subplots(figsize=figsize);ax.set_xlim(-.5,len(nodes)-.5);ax.set_ylim(-.9,1)
        ax.axis('off')
        for i,(name,detail) in enumerate(nodes):
            rect=FancyBboxPatch((i-.44,-.34),.88,.75,
                  boxstyle='round,pad=0.02,rounding_size=.075',
                  linewidth=1.1,facecolor='#e9eff2',edgecolor='#61717c')
            ax.add_patch(rect)
            ax.text(i,.14,name,ha='center',va='center',fontsize=10,weight='bold')
            ax.text(i,-.12,detail,ha='center',va='center',fontsize=8)
            if i<len(nodes)-1:
                ax.annotate('',xy=(i+.52,.02),xytext=(i+.45,.02),
                            arrowprops={'arrowstyle':'->','color':'#61717c','linewidth':1.5})
        if subtitle:ax.text((len(nodes)-1)/2,-.7,subtitle,ha='center',va='center',fontsize=9)
        fig.tight_layout();save_fig(fig,filename)
    draw_workflow([
      ('Thread texts','1,361 documents'),('Split','≤112 tokens'),
      ('Embed chunks','MiniLM-L12-v2'),('Aggregate','weighted average'),
      ('UMAP + HDBSCAN','seed 42'),('c-TF-IDF','full texts'),
      ('Output','8 topics / 285 outliers')],
      'Figure2_primary_bertopic_full_thread_pipeline',
      subtitle='The original 128-token opening-focused model is now a sensitivity comparison, not the primary analysis.',
      figsize=(16.5,3.2))
    return outs

def assess(historical:Path,regenerated:Path):
    result={'historical_size':None,'regenerated_size':None,
            'exact_image_dimensions':False,'pixel_identical':False,
            'mean_abs_rgb_pixel_difference':None,'different_pixel_fraction':None}
    with Image.open(historical) as a, Image.open(regenerated) as b:
        a=a.convert('RGB');b=b.convert('RGB')
        result['historical_size']=list(a.size)
        result['regenerated_size']=list(b.size)
        if a.size==b.size:
            x=np.asarray(a,dtype=np.int16);y=np.asarray(b,dtype=np.int16)
            result['exact_image_dimensions']=True
            result['mean_abs_rgb_pixel_difference']=round(float(np.mean(np.abs(x-y))),4)
            result['different_pixel_fraction']=round(float(np.mean(np.any(x!=y,axis=2))),6)
            result['pixel_identical']=bool(np.array_equal(x,y))
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',default='/home/jovyan/Looksmaxxing_scraper')
    parser.add_argument('--phase3-run',help='Optional historical output directory, defaults to verified Nov-15 run')
    parser.add_argument('--output-root',help='Optional output parent; default project #')
    args=parser.parse_args(argv)
    root=Path(args.root).expanduser().resolve()
    phase3=resolve_historical(root,args.phase3_run)
    output_parent=Path(args.output_root).expanduser().resolve() if args.output_root else root/'project #'
    if not output_parent.is_dir():
        raise FileNotFoundError(f'Output parent not found: {output_parent}')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')
    outdir=output_parent/f'BERTmaxxing_Figure_Replay_{stamp}'
    outdir.mkdir(parents=False,exist_ok=False)
    print('BERTmaxxing — ONE-PASS HISTORICAL FIGURE REPLAY')
    print('Aggregate tables only; original files unchanged; new figures written to an isolated directory.')
    print('Source Phase 3:',phase3)
    sent,emo,labels,counts=load_aggregates(phase3)
    print('PASS: All three source aggregate tables match expected eight-topic format and counts')
    exports=make_figures(sent,emo,labels,counts,outdir)
    if len(exports)!=12:
        raise AssertionError('Expected exactly 12 regenerated files (4 figures × 3 formats).')
    for p in exports:
        b=p.read_bytes()[:8]
        if p.suffix=='.png' and b!=bytes.fromhex('89504e470d0a1a0a'):
            raise AssertionError('Invalid PNG signature')
        if p.suffix=='.pdf' and not b.startswith(b'%PDF-'):
            raise AssertionError('Invalid PDF signature')
        if p.suffix=='.svg' and '<svg' not in p.read_text(encoding='utf-8')[:3000]:
            raise AssertionError('Invalid SVG document')
    print('PASS: Figure 1–4 regenerated successfully in PNG, PDF, SVG (12 valid exports)')
    visuals={}
    for stem in FIGURE_STEMS:
        ref=phase3/'figures'/f'{stem}.png'
        fig=outdir/f'{stem}.png'
        if not ref.is_file():
            print('NOT VERIFIED: saved original PNG missing for',stem)
            visuals[stem]={'historical_png_found':False}
        else:
            stats=assess(ref,fig)
            visuals[stem]=stats
            print(f"  {stem}: old={tuple(stats['historical_size'])}, new={tuple(stats['regenerated_size'])}, exact-size={stats['exact_image_dimensions']}, pixel-identical={stats['pixel_identical']}")
            if stats['mean_abs_rgb_pixel_difference'] is not None:
                print(f"    mean absolute RGB difference (0-255): {stats['mean_abs_rgb_pixel_difference']}")
    report={'scope':'Regenerated four historical Phase 3 figure designs from saved aggregate tables',
            'historical_phase3_directory':str(phase3),
            'historical_figure_source':'BERTmaxxing_Phase3_Eight_Topic_Results_v2.ipynb, plotting cells 12 16 20 22',
            'figure_png_diagnostics':visuals,
            'matplotlib_version':matplotlib.__version__,
            'files':{p.name:sha256(p) for p in exports},
            'limitations':['Only aggregate tables and fixed schematic descriptions; no model refit',
                           'Image pixel identity may differ because software/fonts/backends change',
                           'Numerical table integrity was separately verified in the prior 74-check audit',
                           'Human visual review of each regenerated figure is required before replacing thesis assets']}
    report_path=outdir/'figure_replay_report.json'
    report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print('PASS: Aggregate-only report written to isolated replay directory')
    print('Output directory:',outdir)
    print('FINAL RESULT: PASS — 4 figures regenerated, 12 exports valid; compare visuals before replacing thesis figures.')
    return 0

if __name__=='__main__':
    sys.exit(main())
