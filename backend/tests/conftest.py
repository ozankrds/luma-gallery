import os
import tempfile

os.environ["APP_ENV"] = "local"
os.environ["LOCAL_DATA_DIR"] = tempfile.mkdtemp(prefix="luma-tests-")
