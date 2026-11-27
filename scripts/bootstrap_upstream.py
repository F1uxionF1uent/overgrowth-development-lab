"""Create a sparse, detached public engine reference in the project workspace."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PIN = json.loads((ROOT / "upstream/pin.json").read_text(encoding="utf-8"))
SPARSE_PATHS = (
    "/*", "!/*/", "/.github/workflows/", "/Source/", "/Data/Scripts/",
    "/Data/GLSL/", "/Data/BlenderScript/", "/Data/*.xml", "/Docs/", "/Tools/",
    "/Projects/CMakeLists.txt", "/Projects/cmake/", "/Projects/angelscript_2_32_0_sdk/",
    "/Libraries/tinyxml*/",
)

def git(directory, *args, capture=False, check=True):
    return subprocess.run(
        ["git", "-C", str(directory), *args], check=check, text=True,
        stdout=subprocess.PIPE if capture else None,
    )

def bootstrap(apply=False):
    target = ROOT / PIN["checkout"]
    remote, commit = PIN["url"], PIN["commit"]
    print(f"{'Apply' if apply else 'Preview'}: {remote} @ {commit} -> {target}")
    if not apply:
        return
    if target.exists() or target.is_symlink():
        if target.is_symlink() or not (target / ".git").exists():
            raise SystemExit("Existing destination is outside this bootstrap. Use a fresh checkout.")
        head = git(target, "rev-parse", "HEAD", capture=True).stdout.strip()
        origin = git(target, "remote", "get-url", "origin", capture=True).stdout.strip()
        dirty = git(target, "status", "--porcelain", capture=True).stdout.strip()
        if head != commit or origin != remote or dirty:
            raise SystemExit(f"Preserving existing engine checkout. HEAD={head}, dirty={bool(dirty)}")
        print("Existing reference verified")
        return
    lock = target.parent / ".overgrowth-bootstrap.lock"
    lock.mkdir()
    try:
        if target.exists() or target.is_symlink():
            raise SystemExit(f"Destination appeared: {target}")
        with tempfile.TemporaryDirectory(prefix=".overgrowth-", dir=target.parent) as temporary:
            checkout = Path(temporary) / "reference"
            git(target.parent, "clone", "--depth=1", "--filter=blob:none", "--no-checkout",
                "--no-recurse-submodules", "--branch", PIN["branch_observed"], remote, str(checkout))
            if git(checkout, "cat-file", "-e", commit + "^{commit}", check=False).returncode:
                git(checkout, "fetch", "--depth=1", "--filter=blob:none", "origin", commit)
            git(checkout, "sparse-checkout", "set", "--no-cone", *SPARSE_PATHS)
            git(checkout, "checkout", "--detach", commit)
            if target.exists() or target.is_symlink():
                raise SystemExit(f"Existing destination preserved: {target}")
            checkout.rename(target)
    finally:
        lock.rmdir()
    print(f"Verified checkout: {git(target, 'rev-parse', 'HEAD', capture=True).stdout.strip()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Create a new local checkout")
    bootstrap(parser.parse_args().apply)
