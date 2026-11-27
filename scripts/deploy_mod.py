"""Preview and copy the White Rim package into an Overgrowth user-data root."""
import argparse
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import shutil
import stat
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod"

def manifest_id():
    return ET.parse(MOD / "mod.xml").getroot().findtext("Id")

def is_link(path):
    return path.is_symlink() or (
        path.exists() and bool(getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
    )

def contents(source):
    if is_link(source) or not source.is_dir():
        raise ValueError(f"Expected a regular package directory: {source}")
    result = {}
    for path in sorted(source.rglob("*")):
        if is_link(path):
            raise ValueError(f"Refusing symlink or reparse point in package: {path}")
        if path.is_file():
            with path.open("rb") as stream:
                hasher = hashlib.sha256()
                for block in iter(lambda: stream.read(1024 * 256), b""):
                    hasher.update(block)
            result[path.relative_to(source).as_posix()] = hasher.hexdigest()
    return result

def layout(user_root, install):
    user_root = user_root.expanduser().resolve()
    ancestors = [user_root, *user_root.parents]
    if install and install.expanduser().resolve() in ancestors:
        raise ValueError("The target is inside the provided commercial installation.")
    if any((entry / "Overgrowth.exe").exists() for entry in ancestors):
        raise ValueError("The target is inside a game executable directory.")
    mod_root = user_root / "Data/Mods"
    destination = mod_root / manifest_id()
    for path in (user_root / "Data", mod_root, destination, user_root / "ModBackups"):
        if is_link(path):
            raise ValueError(f"Refusing a redirected deployment location: {path}")
    return user_root, destination

def copy_verified(source, staging_root, destination, expected):
    with tempfile.TemporaryDirectory(prefix=".white-rim-", dir=staging_root) as staging:
        temporary = Path(staging) / "package"
        shutil.copytree(source, temporary)
        if contents(temporary) != expected or contents(source) != expected:
            raise OSError("Checksum differs after copy. Existing packages were preserved.")
        if destination.exists() or is_link(destination):
            raise FileExistsError(destination)
        temporary.rename(destination)

def operate(user_root, install=None, action="deploy", apply=False):
    root, destination = layout(user_root, install)
    print(f"{'Apply' if apply else 'Preview'} {action}: {destination}")
    if action == "backup":
        if not destination.is_dir():
            print("No installed White Rim package to back up.")
            return None
        source = destination
        token = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%fZ")
        destination = root / "ModBackups" / f"{manifest_id()}-{token}"
    else:
        source = MOD
    expected = contents(source)
    for path, sha in expected.items():
        print(f"{sha[:12]}  {path}")
    if action == "deploy" and destination.exists():
        if expected == contents(destination):
            print("Identical existing package verified.")
            return destination
        raise FileExistsError(f"Existing package preserved at {destination}. Preview backup or use a new user root.")
    if not apply:
        return None
    root.mkdir(parents=True, exist_ok=True)
    lock = root / ".white-rim-deploy.lock"
    lock.mkdir()
    try:
        layout(root, install)
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy_verified(source, root, destination, expected)
    finally:
        lock.rmdir()
    print(f"Verified {len(expected)} files at {destination}")
    return destination

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-data", type=Path, required=True)
    parser.add_argument("--game-install", type=Path)
    parser.add_argument("--action", choices=("deploy","backup"), default="deploy")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    try:
        operate(args.user_data,args.game_install,args.action,args.apply)
    except (FileExistsError, ValueError, OSError) as error:
        raise SystemExit(str(error)) from error
