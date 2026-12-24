#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from maildesk.worker import run_once  # noqa: E402


parser = argparse.ArgumentParser(description="Parazit Mail Desk outbox işleyicisi")
parser.add_argument("--limit", type=int, default=10)
args = parser.parse_args()
print(json.dumps(run_once(args.limit), ensure_ascii=False, default=str))
