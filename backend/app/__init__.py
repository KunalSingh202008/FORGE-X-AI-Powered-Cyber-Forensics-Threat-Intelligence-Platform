"""FORGE-X backend application."""

import os

# Must be set before any module imports SQLAlchemy. It permits local execution
# where Windows application-control policy rejects optional extension DLLs.
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT_RUNTIME", "1")

