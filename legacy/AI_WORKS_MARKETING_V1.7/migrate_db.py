"""Copy a closed V1.0~V1.5 DB safely using SQLite backup; never overwrite."""
import sqlite3,sys
from pathlib import Path
from core import DEFAULT_DB
from youtube_api import YouTubeStore
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python migrate_db.py PATH_TO_OLD_DB')
    source=Path(sys.argv[1]).resolve()
    if not source.is_file():raise SystemExit('Source DB not found')
    if DEFAULT_DB.exists():raise SystemExit('Destination already exists. No files changed.')
    DEFAULT_DB.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(source.as_uri()+'?mode=ro',uri=True) as src:
        if not {'brands','plans','logs','settings'} <= {r[0] for r in src.execute("SELECT name FROM sqlite_master WHERE type='table'")}:raise SystemExit('Not a V1.0~V1.5 database')
        with DEFAULT_DB.open('xb'):pass
        try:
            with sqlite3.connect(DEFAULT_DB) as dst:src.backup(dst)
            YouTubeStore(DEFAULT_DB)
        except Exception:
            DEFAULT_DB.unlink(missing_ok=True); raise
    print('Migration completed. Original DB unchanged.')
