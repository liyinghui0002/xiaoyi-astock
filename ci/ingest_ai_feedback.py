"""One-shot ingestion of public Xiaoyi unit outputs into the multi-AI inbox."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.ai_feedback import ingest_all_xiaoyi_outputs

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("normal", "test"), default="normal")
    args = parser.parse_args()
    print(json.dumps(ingest_all_xiaoyi_outputs(args.mode), ensure_ascii=False, indent=2))
