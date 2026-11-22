import os
import tempfile

# Must run before `app` is imported so tests never touch the real washqueue.db.
_tmp = tempfile.mkdtemp(prefix="washqueue-tests-")
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_tmp}/test.db"
os.environ["SETUP_TOKEN"] = "test-setup-token"
os.environ.pop("ADMIN_PIN", None)
