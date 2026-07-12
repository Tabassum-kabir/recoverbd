# backend/migrate.py
import sys
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

from alembic.config import Config
from alembic import command

def get_config():
    cfg = Config(os.path.join(BASE_DIR, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BASE_DIR, "alembic"))
    from app.config import settings
    cfg.set_main_option("sqlalchemy.url", settings.DATABASE_URL)
    return cfg

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["revision", "upgrade", "downgrade", "current", "history"])
    parser.add_argument("--message", "-m", default="migration")
    args = parser.parse_args()
    cfg = get_config()

    if args.command == "revision":
        command.revision(cfg, autogenerate=True, message=args.message)
        print("Migration file created.")
    elif args.command == "upgrade":
        command.upgrade(cfg, "head")
        print("Database upgraded to head.")
    elif args.command == "downgrade":
        command.downgrade(cfg, "-1")
    elif args.command == "current":
        command.current(cfg)
    elif args.command == "history":
        command.history(cfg)
