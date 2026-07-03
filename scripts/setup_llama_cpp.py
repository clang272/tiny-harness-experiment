#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import tarfile
import urllib.request
from pathlib import Path

GITHUB_LATEST = "https://api.github.com/repos/ggml-org/llama.cpp/releases/latest"


def main() -> None:
    parser = argparse.ArgumentParser(description="Download a prebuilt llama.cpp server binary into ./runtime.")
    parser.add_argument("--runtime-dir", type=Path, default=Path("runtime/llama.cpp"))
    parser.add_argument("--asset-contains", default="bin-ubuntu-x64.tar.gz")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    release = read_json(GITHUB_LATEST)
    tag = release["tag_name"]
    asset = select_asset(release["assets"], args.asset_contains)
    install_dir = args.runtime_dir / tag
    archive_path = args.runtime_dir / asset["name"]
    launcher = Path("runtime/bin/llama-server")

    if launcher.exists() and not args.force:
        print(f"llama-server already installed: {launcher}")
        print_server_command(launcher)
        return

    args.runtime_dir.mkdir(parents=True, exist_ok=True)
    download(asset["browser_download_url"], archive_path)

    if install_dir.exists() and args.force:
        shutil.rmtree(install_dir)
    install_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:gz") as tar:
        tar.extractall(install_dir, filter="data")

    server = find_executable(install_dir, "llama-server")
    if server is None:
        raise SystemExit(f"Could not find llama-server inside {install_dir}")

    launcher.parent.mkdir(parents=True, exist_ok=True)
    if launcher.exists() or launcher.is_symlink():
        launcher.unlink()
    os.symlink(os.path.relpath(server, launcher.parent), launcher)
    print(f"Installed llama.cpp {tag}: {launcher} -> {server}")
    print_server_command(launcher)


def read_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"accept": "application/vnd.github+json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def select_asset(assets: list[dict], contains: str) -> dict:
    for asset in assets:
        if contains in asset["name"]:
            return asset
    names = "\n".join(asset["name"] for asset in assets)
    raise SystemExit(f"No release asset contained {contains!r}. Available assets:\n{names}")


def download(url: str, destination: Path) -> None:
    if destination.exists():
        print(f"Using existing archive: {destination}")
        return
    print(f"Downloading {url}")
    with urllib.request.urlopen(url, timeout=300) as response, destination.open("wb") as output:
        shutil.copyfileobj(response, output)
    print(f"Downloaded {destination}")


def find_executable(root: Path, name: str) -> Path | None:
    for candidate in root.rglob(name):
        if candidate.is_file():
            candidate.chmod(candidate.stat().st_mode | 0o111)
            return candidate
    return None


def print_server_command(server: Path) -> None:
    print("Example:")
    print(f"  {server} -m models/Qwen3.5-2B-Q4_K_M.gguf --host 127.0.0.1 --port 8080 -c 2048 -ngl 0")


if __name__ == "__main__":
    main()
