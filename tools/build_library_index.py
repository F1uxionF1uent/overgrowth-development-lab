"""Merge both annotated corpora by canonical locator or DOI, preserving their stable source IDs."""
from collections import defaultdict
import csv
import io
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.mastery_data import ROOT, read, lines, texts, write, norm_url

def main():
    old=lines("research/source-catalog.jsonl")
    new=texts("research/phase2/domains")
    oldobs={r["id"]:r for r in lines("research/phase2/applied-access.jsonl")}
    newobs={r["id"]:r for r in lines("research/phase2/universal-access.jsonl")} if (ROOT/"research/phase2/universal-access.jsonl").exists() else {}
    additions=read("research/phase2/legacy-metadata.json") if (ROOT/"research/phase2/legacy-metadata.json").exists() else {}
    applied={r["id"]:r for r in read("curriculum/ledger.json")}
    universal=texts("curriculum/universal/data"); usages=defaultdict(list)
    for l in universal:
        for k in l["sources"]:usages[k].append(l)
    aliases={}; works=[]; urls={}; dois={}
    def accept(r):
        loc=norm_url(r["url"]);doi=(r["doi"] or "").lower().removeprefix("https://doi.org/")
        idx=urls.get(loc) if loc in urls else dois.get(doi) if doi else None
        if idx is None:
            idx=len(works);works.append({"work_id":r["id"],"title":r["title"],"records":[],"lessons":[],"domains":[]})
        urls[loc]=idx
        if doi:dois[doi]=idx
        work=works[idx];work["records"].append(r)
        for field in ("lessons","domains"):
            work[field]=sorted(set(work[field])|set(r[field]))
        aliases[r["id"]]=work["work_id"]
    for r in old:
        k=r["id"];a=additions.get(k,{})
        ls=r["lesson_ids"];access=oldobs[k]
        topic=r["relevant_sections"]
        accept(dict(id=k,title=r["title"],author=r["authors"],year=a.get("year") or r["publication_year"],
              edition=a.get("edition") or r["edition"],publisher=a.get("publisher"),doi=a.get("doi") or r["doi"],isbn=a.get("isbn") or r["isbn"],
              url=r["canonical_url"],access_url=a.get("source_url") or r["access_url"],purchase_or_library=r["purchase_url"] or r["library_url"],
              sections=a.get("sections") or r["verified_sections"],recommended_sections=topic,timestamps=a.get("timestamps") or r["verified_sections"],
              prerequisites=sorted({x for l in ls for x in applied[l]["prerequisites"]}),difficulty="applied · see lesson rubric",
              outcomes=[applied[l]["artifact"] for l in ls] or topic,license=r["license"],type=r["resource_type"],
              verification=a.get("verification") or "legacy annotation; section verification is explicit in sections; independent access result recorded",
              http_observation=access,checked=access["checked"],lessons=ls,domains=r["module_ids"],free_alternative=a.get("alternative_url") or r["free_alternative_id"],
              access_class=r["access_status"],field_provenance=a))
    for r in new:
        k=r["id"]; ls=usages[k]; rec=dict(r)
        rec.update(lessons=[l["id"] for l in ls],domains=sorted({l["id"][:3] for l in ls}),http_observation=newobs.get(k),
                   free_alternative=None,access_class="annotated primary or author access")
        accept(rec)
    write("research/combined-catalog.jsonl","\n".join(json.dumps(w,ensure_ascii=False,separators=(",",":")) for w in works))
    write("research/phase2/aliases.json",json.dumps(aliases,ensure_ascii=False,indent=2))
    out=io.StringIO(); writer=csv.writer(out,lineterminator="\n")
    writer.writerow(["work_id","source_id","title","author","year","edition","publisher","doi","isbn","url","access_url","purchase_or_library","sections","timestamps","prerequisites","difficulty","outcomes","domains","lessons","license","verification","checked","access_observed","free_alternative"])
    for w in works:
        for r in w["records"]:
            cells=[w["work_id"]]+[r[key] for key in ("id","title","author","year","edition","publisher","doi","isbn","url","access_url","purchase_or_library","sections","timestamps","prerequisites","difficulty","outcomes","domains","lessons","license","verification","checked")]
            cells += [(r["http_observation"] or {}).get("status"),r["free_alternative"]]
            writer.writerow([json.dumps(c,ensure_ascii=False) if isinstance(c,(dict,list)) else c for c in cells])
    write("research/combined-catalog.csv",out.getvalue())
    print(f"{len(old)} retained records + {len(new)} universal annotations = {len(aliases)} records / {len(works)} distinct canonical works")
if __name__=="__main__":main()
