"""Import prospective_scraper for ALL offline pytest tests."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'prospective_scraper'))
