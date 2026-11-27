"""Build a deterministic zip of the verified original mod files."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo
from deploy_mod import MOD, ROOT, contents, manifest_id

def package(output):
    expected = contents(MOD)
    output.parent.mkdir(parents=True, exist_ok=True)
    name = manifest_id()
    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(expected):
            payload = (MOD / path).read_bytes()
            if hashlib.sha256(payload).hexdigest() != expected[path]:
                raise OSError(f"Source changed while packaging: {path}")
            info = ZipInfo(f"{name}/{path}", (2026, 1, 1, 0, 0, 0))
            info.compress_type = ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info,payload,compresslevel=9)
    with ZipFile(output) as archive:
        if archive.testzip():
            raise ValueError("ZIP integrity check failed")
        exact = {member.removeprefix(name+"/"):hashlib.sha256(archive.read(member)).hexdigest()
                 for member in archive.namelist()}
        if exact != expected:
            raise ValueError("ZIP contents differ from source data")
    sha = hashlib.sha256(output.read_bytes()).hexdigest()
    print(f"{sha}  {output.name}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT/"build/White-Rim-v0.1.0.zip")
    package(parser.parse_args().output)
