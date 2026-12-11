import os
from pathlib import Path

# The code, and the public-domain Bibles in data/bible/.
REPO = Path(__file__).resolve().parent.parent

# One church's site: site.toml, data/ and dist/. SERMONS_HOME points at a folder outside the
# repo, so several churches can be tried without committing their data. Default: the repo.
ROOT = Path(os.environ.get("SERMONS_HOME") or REPO).resolve()
DATA = ROOT / "data"
SERMON_DIR = DATA / "sermons"
TRANSCRIPT_DIR = DATA / "transcripts"
DIST = ROOT / "dist"

# The Bibles are the same for every church, so they stay in the repo.
BIBLE_DIR = REPO / "data" / "bible"

# Church and site settings are in ROOT/site.toml; read them with sermons.config.settings().
