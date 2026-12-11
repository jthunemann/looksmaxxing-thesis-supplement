# Known historical source fingerprints (not private data)

These hashes identify specific historical **code** files and the final saved
analysis input. They were recorded from the researcher's original JupyterLab
inventory and archived notebook comparisons, not independently reconstructed
from 2026 network events.

| Source | SHA-256 | Scope |
|---|---|---|
| `config.py` (surviving standalone) | `0f72d98c93f45fcf0a51308148797a91f79b14886dfbcf052272cb8f3650b784` | Researcher's local inventory matched notebook snapshot. |
| `scraper.py` (notebook snapshot) | `429c9dee0bb771a685bff275da380947e19114057f1d9f3aae7342d8ce2eb95d` | Earlier version embedded in historical notebook. |
| `scraper.py` (surviving standalone) | `2dc549ed97f1b961afcbff6bc16c0468a84a0bdc9a2c0be14b743b95284e0695` | Later standalone version, with modified message extraction. |
| `scraper_incremental.py` (notebook and surviving) | `66ec900ecf6169f505d25d645dc21592f046097ef9a71d58b1d944ef01a0a039` | Byte-for-byte matching version. |
| Final saved analysis-ready CSV | `62354c72a2d5df59af79c07f86c14e891cc21a1751e021fffae34b701f5976b6` | File identity verified against adopted eight-topic BERTopic input manifest. File is PRIVATE and is not included. |

**Not established by these hashes:** exactly which scraper file bytes were
executed in each historical collection run, that all original HTML was
captured accurately, or that the 2026 collection schedule met approval terms.

The 16 historical source CSV SHA-256 hashes have not been supplied publicly.
The included *private* manifest generator can capture them from the researcher's
current files in JupyterLab, but should not be described as original 2026
authenticated collection timestamps.
