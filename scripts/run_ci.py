"""Run the same project checks locally and on the optional GitHub Actions runner."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]

def invoke(*args):
    subprocess.run(args,check=True,cwd=ROOT)

def verify(native=False,render=False):
    invoke(sys.executable,"tools/validate.py")
    invoke(sys.executable,"-m","unittest","discover","-s","tests","-v")
    invoke("git","diff","--check")
    invoke("git","fsck","--full","--no-dangling")
    if native:
        invoke(sys.executable,"scripts/test_native.py")
    if render:
        cli=shutil.which("manim")
        if not cli:
            raise SystemExit("Requested Manim render requires an existing Manim CE executable.")
        invoke(cli,"-ql","--media_dir","visualizations/renders","visualizations/manim/scenes.py",
               "DotProduct","EulerComparison","GateStateMachine")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native",action="store_true",help="Run pinned C++ fixture on an existing compiler")
    parser.add_argument("--render",action="store_true",help="Render representative scenes with an existing Manim runtime")
    args=parser.parse_args()
    verify(args.native,args.render)
