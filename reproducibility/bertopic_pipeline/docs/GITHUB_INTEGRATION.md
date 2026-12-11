# Add this module to the existing GitHub repository

This ZIP contains **only** `reproducibility/bertopic_pipeline/`.
It should not replace or overwrite the preprocessing package or GitHub Pages
website. No private research records or assignment files are included.

1. In a clean GitHub Codespace at the repository root, create a new branch:

   ```bash
   git switch main
   git pull --ff-only
   git switch -c reproducibility-bertopic
   ```

2. Upload `BERTmaxxing_BERTopic_Reproducibility_GitHub_Ready.zip` to the
   repository root, then extract:

   ```bash
   python3 -m zipfile -e BERTmaxxing_BERTopic_Reproducibility_GitHub_Ready.zip .
   cd reproducibility/bertopic_pipeline
   python3 tools/run_one_pass.py --tests-only
   cd ../..
   ```

   Install the audit requirements if necessary with
   `python3 -m pip install -r reproducibility/bertopic_pipeline/requirements-audit.txt`
   in the same Python environment.

3. Review **each** staged file before any commit:

   ```bash
   git status --short
   git add reproducibility/bertopic_pipeline
   git diff --cached --stat
   git diff --cached --check
   git diff --cached
   ```

   Never stage a private research CSV, embedding `.npy` or an input notebook.
   After reviewing, commit and push your feature branch; open a PR to `main`.

4. The *private* 29-check audit is best run in the researcher's JupyterLab;
   **do not** copy the real research CSVs/NPYs into a public Codespace.

## Single JupyterLab Python cell (local private verification)

Upload this ZIP into `/home/jovyan/Looksmaxxing_scraper/project #/`, then:

```python
from pathlib import Path
from zipfile import ZipFile
import subprocess, sys
root = Path('/home/jovyan/Looksmaxxing_scraper')
work = root / 'project #'
archive = work / 'BERTmaxxing_BERTopic_Reproducibility_GitHub_Ready.zip'
with ZipFile(archive) as z:
    z.extractall(work)
package = work / 'reproducibility' / 'bertopic_pipeline'
subprocess.run(
    [sys.executable, 'tools/run_one_pass.py', '--root', str(root)],
    cwd=package, check=True
)
```

This executes synthetic tests, a static release preflight, and the same read-only
saved-output audit that previously passed 29 checks. The code does not execute
any new transformer inference or model fitting.
