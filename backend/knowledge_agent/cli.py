"""Operational commands: python -m knowledge_agent.cli {migrate,seed}"""
from __future__ import annotations

import argparse
import logging

from .config import get_settings
from .services import build_services, seed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["migrate", "seed"])
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO)
    s = get_settings()
    if args.command == "migrate":
        from .store.postgres import migrate

        print("applied:", migrate(s.admin_database_url or s.database_url) or "nothing new")
    else:
        print("documents indexed:", seed(build_services(s)))


if __name__ == "__main__":
    main()
