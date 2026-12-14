import os
import tempfile

# Point the app at a throwaway data directory before anything imports app.config,
# so tests never touch the real archive.
os.environ.setdefault("PASTSELF_DATA_DIR", tempfile.mkdtemp(prefix="pastself-tests-"))
