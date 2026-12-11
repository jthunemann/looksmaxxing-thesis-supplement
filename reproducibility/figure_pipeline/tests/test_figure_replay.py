"""Synthetic, offline tests of figure generation: no private data imported."""
from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd

SCRIPT=Path(__file__).resolve().parents[1]/'replay_figures.py'
spec=importlib.util.spec_from_file_location('bertmaxxing_figure_replay',SCRIPT)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def _build_fake_tables(root):
    tables=root/'tables'
    tables.mkdir(parents=True,exist_ok=True)
    pd.DataFrame({'Topic':list(range(8)),
        'Topic label':[f'Fictional group {i}' for i in range(8)],
        'Threads (n)':[284,215,159,122,105,100,52,39]
        }).to_csv(tables/'Table1_eight_topics.csv',index=False)
    pd.DataFrame({'new_topic':list(range(8)),
        'negative':[40.0]*8,'neutral':[50.0]*8,'positive':[10.0]*8
        }).to_csv(tables/'sentiment_by_new_topic_PERCENT.csv',index=False)
    pd.DataFrame({'new_topic':list(range(8)),
        **{emotion:[0.2+0.03*i+0.01*j for i in range(8)]
           for j,emotion in enumerate(module.EMOTIONS)}}
        ).to_csv(tables/'emotion_mean_scores_by_new_topic.csv',index=False)
    return root


def test_figure_source_validation(tmp_path):
    directory=_build_fake_tables(tmp_path)
    sent,emo,labels,counts=module.load_aggregates(directory)
    assert len(sent)==8 and len(emo)==8
    assert sum(counts.values())==1076
    assert labels[0]=='Fictional group 0'


def test_rejects_bad_topic_count(tmp_path):
    directory=_build_fake_tables(tmp_path)
    table=directory/'tables'/'Table1_eight_topics.csv'
    pd.read_csv(table).iloc[:-1].to_csv(table,index=False)
    import pytest
    with pytest.raises(ValueError):
        module.load_aggregates(directory)


def test_all_twelve_synthetic_figure_exports_and_pixel_comparison(tmp_path):
    directory=_build_fake_tables(tmp_path)
    sent,emo,labels,counts=module.load_aggregates(directory)
    out=tmp_path/'generated'
    out.mkdir()
    generated=module.make_figures(sent,emo,labels,counts,out)
    assert len(generated)==12
    assert set(p.suffix for p in generated)=={'.png','.pdf','.svg'}
    assert all(p.stat().st_size>100 for p in generated)
    for stem in module.FIGURE_STEMS:
        png=out/(stem+'.png')
        check=module.assess(png,png)
        assert check['pixel_identical']
        assert check['mean_abs_rgb_pixel_difference']==0.0
