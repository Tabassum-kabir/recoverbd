import sys
from pathlib import Path

# Dynamically calculate the absolute path to 'backend' directory
backend_root = str(Path(__file__).resolve().parent)

# Explicitly inject backend and site-packages at the absolute top of Python's search path
sys.path.insert(0, backend_root)
sys.path.insert(0, str(Path(backend_root) / "venv" / "Lib" / "site-packages"))

import alembic.config

if __name__ == "__main__":
    alembic.config.main(argv=['current'])