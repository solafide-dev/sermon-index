import os
from pathlib import Path

# This tool's own folder: the code, its guides and the public-domain Bibles in bible/.
TOOL = Path(__file__).resolve().parent.parent

# One church's folder: church.toml, data/, branding/ and dist/. The tool sits in
# tools/sermon-index/ inside it. SERMONS_HOME points at another church's folder instead,
# so several churches can be tried from one copy of the tool.
ROOT = Path(os.environ.get("SERMONS_HOME") or TOOL.parent.parent).resolve()
DATA = ROOT / "data"
SERMON_DIR = DATA / "sermons"
TRANSCRIPT_DIR = DATA / "transcripts"
DIST = ROOT / "dist"

# The Bibles are the same for every church, so they stay with the tool.
BIBLE_DIR = TOOL / "bible"

# Church and site settings are in ROOT/church.toml; read them with sermons.config.settings().
