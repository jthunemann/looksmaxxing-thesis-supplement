"""Offline BERTmaxxing local release-candidate runner. No network or raw text printing.

Default: test synthetic fixtures and replay four already-verified historical
saved-data audits against the user's private JupyterLab project.

Use --tests-only to skip all private checks. Individual subprocess return
codes propagate; SystemExit(0) is normal for direct script invocation.
"""
from pathlib import Path
import argparse,subprocess,sys,os

BASE=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',default='/home/jovyan/Looksmaxxing_scraper')
    parser.add_argument('--tests-only',action='store_true')
    parser.add_argument('--include-figures',action='store_true',help='Render four figures to an isolated directory and report PNG comparisons')
    args=parser.parse_args()
    root=Path(args.root)
    env=os.environ.copy()
    env['BERTMAXXING_PROJECT_ROOT']=str(root)
    env['PYTHONDONTWRITEBYTECODE']='1'
    tests=[BASE/'tests',BASE/'bertopic_pipeline/tests',BASE/'roberta_pipeline/tests',BASE/'phase3_results_pipeline/tests']
    commands=[('Preprocessing synthetic tests',[sys.executable,'-m','pytest','-q','tests'],BASE),
              ('BERTopic synthetic tests',[sys.executable,'-m','pytest','-q','tests'],BASE/'bertopic_pipeline'),
              ('RoBERTa synthetic tests',[sys.executable,'-m','pytest','-q','tests'],BASE/'roberta_pipeline'),
              ('Phase 3 synthetic tests',[sys.executable,'-m','pytest','-q','tests'],BASE/'phase3_results_pipeline'),
              ('Figure synthetic tests',[sys.executable,'-m','pytest','-q','tests'],BASE/'figure_pipeline'),
              ('Release candidate source-manifest verification',[sys.executable,str(BASE/'tools/verify_release_manifest.py')],BASE),
              ('Preprocessing privacy preflight',[sys.executable,str(BASE/'tools/check_public_release.py')],BASE),
              ('BERTopic privacy preflight',[sys.executable,str(BASE/'bertopic_pipeline/tools/check_public_package.py')],BASE),
              ('Preprocessing synthetic demo',[sys.executable,str(BASE/'tools/synthetic_pipeline_demo.py')],BASE),
              ('RoBERTa synthetic self-test',[sys.executable,str(BASE/'roberta_pipeline/tools/audit_saved_results.py'),'--self-test'],BASE)]
    if not args.tests_only:
        commands.extend([
          ('Historical compilation and cleaning',[sys.executable,str(BASE/'private_checks/run_all.py'),'--root',str(root)],BASE),
          ('Historical BERTopic audit',[sys.executable,str(BASE/'bertopic_pipeline/tools/audit_saved_results.py'),'--root',str(root)],BASE),
          ('Historical RoBERTa audit',[sys.executable,str(BASE/'roberta_pipeline/tools/audit_saved_results.py'),'--root',str(root)],BASE),
          ('Historical Phase 3 audit',[sys.executable,str(BASE/'phase3_results_pipeline/tools/audit_saved_results.py')],BASE),
        ])
    if args.include_figures and not args.tests_only:
        commands.append(('Historical isolated figure regeneration',
                         [sys.executable,str(BASE/'figure_pipeline/replay_figures.py'),'--root',str(root)],BASE))
    for name,cmd,cwd in commands:
        print('\n'+'='*65+'\n'+name,flush=True)
        try: result=subprocess.run(cmd,cwd=cwd,env=env,check=False)
        except FileNotFoundError: result=None
        if result is None or result.returncode:
            print('REQUIRES REVIEW:',name,'returncode=',None if result is None else result.returncode,flush=True)
            return 1
    print('\nPASS: All selected local staging checks completed.',flush=True)
    if args.include_figures and not args.tests_only:
        print('FIGURE NOTE: inspect pixel-identical values above; a zero exit code alone means files rendered and signatures validated.',flush=True)
    else:
        print('LIMIT: This run did not regenerate historical figures; add --include-figures.',flush=True)
    print('LIMIT: No live scrape, historical chunk-level RoBERTa replay or fresh transformer/BERTopic refit.',flush=True)
    return 0

if __name__=='__main__':raise SystemExit(main())
