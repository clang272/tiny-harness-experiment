#!/usr/bin/env python3
import argparse
import shutil
import urllib.parse
import urllib.request
from pathlib import Path

DEFAULT_REPO = "lmstudio-community/Qwen3.5-2B-GGUF"
DEFAULT_FILE = "Qwen3.5-2B-Q4_K_M.gguf"


def main() -> None:
    parser = argparse.ArgumentParser(description="Download a Qwen 3.5 2B GGUF model into ./models.")
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--file", default=DEFAULT_FILE)
    parser.add_argument("--models-dir", type=Path, default=Path("models"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    args.models_dir.mkdir(parents=True, exist_ok=True)
    destination = args.models_dir / args.file
    if destination.exists() and not args.force:
        print(f"Model already exists: {destination}")
        return
    if destination.exists():
        destination.unlink()

    quoted_file = urllib.parse.quote(args.file)
    url = f"https://huggingface.co/{args.repo}/resolve/main/{quoted_file}?download=true"
    print(f"Downloading {args.repo}/{args.file}")
    print(f"Destination: {destination}")
    with urllib.request.urlopen(url, timeout=300) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)
    print(f"Downloaded {destination} ({destination.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
