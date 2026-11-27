"""Compile the pinned AngelScript and TinyXML harness with an existing g++/clang++."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]

def run(compiler):
    binary = shutil.which(compiler)
    if not binary:
        raise SystemExit(f"Compiler missing: {compiler}. See START-HERE.md.")
    source_root = ROOT / "upstream/overgrowth"
    sdk = source_root / "Projects/angelscript_2_32_0_sdk"
    core = sdk / "angelscript"
    addon = sdk / "add_on"
    xml = source_root / "Libraries/tinyxml"
    if not (core / "include/angelscript.h").is_file() or not (xml / "tinyxml.h").is_file():
        raise SystemExit("Initialize the pinned reference with scripts/bootstrap_upstream.py --apply")
    pin = json.loads((ROOT/"upstream/pin.json").read_text(encoding="utf-8"))["commit"]
    head = subprocess.check_output(["git","-C",str(source_root),"rev-parse","HEAD"],text=True).strip()
    if head != pin:
        raise SystemExit(f"Harness expects pinned engine {pin}, found {head}")
    output = ROOT / "build" / ("arena-harness.exe" if os.name == "nt" else "arena-harness")
    output.parent.mkdir(exist_ok=True)
    cpp = sorted((core / "source").glob("*.cpp"))
    cmd = [binary, "-std=c++11", "-O1", "-DTIXML_USE_STL", "-pthread",
           "-I", str(core / "include"), "-I", str(xml), "-I", str(source_root / "Source"),
           "-I", str(addon / "scriptarray"), "-I", str(addon / "scriptstdstring"),
           str(ROOT / "tests/native/arena_harness.cpp"),
           str(addon / "scriptarray/scriptarray.cpp"), str(addon / "scriptstdstring/scriptstdstring.cpp")]
    cmd.extend(str(xml / name) for name in ("tinyxml.cpp", "tinyxmlparser.cpp", "tinyxmlerror.cpp", "tinystr.cpp"))
    cmd.extend(str(name) for name in cpp)
    subprocess.run([*cmd, "-o", str(output)], check=True)
    subprocess.run([str(output), str(ROOT / "mod")], check=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default=os.environ.get("CXX", "g++"))
    run(parser.parse_args().compiler)
