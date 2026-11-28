"""Shared readers and stable addresses for the two learning tracks."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT=Path(__file__).resolve().parents[1]

def read(path):
    return json.loads((ROOT/path).read_text(encoding="utf-8"))

def lines(path):
    return [json.loads(line) for line in (ROOT/path).read_text(encoding="utf-8").splitlines() if line]

def texts(folder):
    return [row for p in sorted((ROOT/folder).glob("*.json")) for row in json.loads(p.read_text(encoding="utf-8"))]

def write(path, text):
    target=ROOT/path
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(text.rstrip()+"\n",encoding="utf-8",newline="\n")

def slug(term):
    normalized=unicodedata.normalize("NFKC",term).casefold().strip()
    base=re.sub(r"[^a-z0-9]+","-",normalized).strip("-")[:65]
    return (base or "term")+"-"+hashlib.sha1(normalized.encode()).hexdigest()[:8]

def unit(key):
    return key.split(".")[0]

def domain_no(key):
    return int(unit(key)[1:])

TRACKS=[
("science","محاسبات، برنامه‌نویسی و ریاضیات",1,4),
("engine","شبیه‌سازی و مهندسی موتور",5,8),
("play","طراحی و تعامل",9,12),
("world","شخصیت، جهان و روایت",13,16),
("production","تجربه، شبکه، ابزار و تولید",17,20),
("research","کیفیت، انتشار و پژوهش",21,24)]
STAGES=["مدل‌سازی","ساخت","تحلیل و انتقال"]
LEVELS=["L1–L2","L3","L4–L5"]
BLOCKS={"foundations":(1,4),"engine_math":(5,8),"play_design":(9,12),"art_world":(13,16),"systems_production":(17,20),"research_specialist":(21,24)}

def module_for(key):
    return next(k for k,(lo,hi) in BLOCKS.items() if lo<=domain_no(key)<=hi)

def term_index(items):
    terms={}
    for l in items:
        for label,definition in l["concepts"].items():
            k=slug(label)
            rec=terms.setdefault(k,{"key":k,"label":label,"definition":definition,"home":unit(l["id"]),"lessons":[]})
            if l["id"] not in rec["lessons"]:rec["lessons"].append(l["id"])
    return terms

def term_path(record):
    return f"knowledge/notes/{record['home']}.md#term-{record['key']}"

def lesson_path(key):
    return f"curriculum/universal/{unit(key)}/{key}.md" if key.startswith("U") else f"curriculum/modules/{unit(key)}/{key}.md"

def norm_url(url):
    s=urlsplit(url.strip())
    return urlunsplit((s.scheme.lower(),s.netloc.lower(),s.path.rstrip("/"),s.query,s.fragment))

def map_data():
    return {x.split("|")[0]:x.split("|")[1].split() for x in (ROOT/"curriculum/mappings/applied.psv").read_text(encoding="utf-8").splitlines() if x and not x.startswith("#")}
