"""Generate navigable authored lessons, term notes, competency routes and the crosswalk."""
from collections import defaultdict
import csv
import io
import json
import math
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from tools.mastery_data import (TRACKS, STAGES, LEVELS, BLOCKS, texts, read, write, slug, unit,
                               module_for, term_index, term_path, lesson_path, map_data)

def rel(path, folder):
    return os.path.relpath(path,folder).replace(os.sep,"/")

def link(key,folder):
    return f"[{key}]({rel(lesson_path(key),folder)})"

def json_block(value):
    return "```json\n"+json.dumps(value,ensure_ascii=False,indent=2)+"\n```"

def safe_cell(v):
    return str(v).replace("|"," / ").replace("\n"," ")

def diagram_rows(edges):
    return ["| آغاز | رابطه | مقصد |","| --- | --- | --- |",*[f"| {safe_cell(a)} | {safe_cell(label)} | {safe_cell(b)} |" for a,b,label in edges]]

def main():
    lessons=texts("curriculum/universal/data")
    refs={r["id"]:r for r in texts("research/phase2/domains")}
    terms=term_index(lessons); applied=map_data(); inverse=defaultdict(list)
    scopes=defaultdict(list)
    scopefile=ROOT/"curriculum/universal/scope.json"
    if scopefile.exists():
        for row in read(scopefile):scopes[row["lesson"]].append(row)
    for a,us in applied.items():
        for u in us:inverse[u].append(a)
    allids={l["id"] for l in lessons}
    tracks={f"U{i:02}":(k,label) for k,label,lo,hi in TRACKS for i in range(lo,hi+1)}
    outlines=defaultdict(list)
    for l in lessons:
        key=l["id"]; d=unit(key); path=lesson_path(key); folder=str(Path(path).parent); stage=int(key[-2:])-1
        outlines[d].append(l)
        labels=" · ".join(f"{name} {minutes}" for name,minutes in zip(["خواندن","مطالعه","ساخت","آزمایش","ارزیابی"],l["minutes"]))
        parts=[f"# {key} · {l['title']}","",l["en"],"",f"{tracks[d][1]} · {d} · {STAGES[stage]} · {LEVELS[stage]}","",
               "پیش‌نیازها "+("، ".join(link(dep,folder) for dep in l["prerequisites"]) or "ورودی مستقل"),"",labels+" دقیقه","",
               "## مسئله و استدلال","",*sum(([p,""] for p in l["theory"]),[]),"## تعریف‌ها و اصطلاحات",""]
        for label,defn in l["concepts"].items():
            term=terms[slug(label)]
            parts.append(f"- [{label}]({rel(term_path(term),folder)}) — {term['definition']}")
        parts+=["","## مثال حل‌شده","",l["example"],"","## نمودار رابطه","",*diagram_rows(l["diagram"]),"",
                "## پیاده‌سازی و آزمایش","","```sh",f"python -m labs.universal.run {key}","```","",
                f"[کد اجرایی آزمایش]({rel('labs/universal/'+module_for(key)+'.py',folder)})","",
                "یک ورودی مرجع برای پیش‌بینی و اجرا","",json_block(l["cases"][0]["input"]),"",
                "## تمرین مستقل","",l["exercise"],"","## خطای رایج","",l["mistake"],"",
                "## سنجش و انتقال","",l["mastery"],"",l["project"],"",
                f"[پاسخ و خروجی‌های مرجع](../solutions/{key}.md)"]
        if scopes[key]:
            parts+=["","## مباحث تکمیلی دامنه",""]
            for row in scopes[key]:
                parts += [f"### {row['topic']}","",row["explanation"],"",row["application"],"",
                          f"[سند مطالعه]({row['evidence']})",""]
        parts+=["","## منابع و محل مطالعه",""]
        for rid in l["sources"]:
            r=refs[rid]; parts.append(f"- [{r['title']}]({r['url']}) — "+ " / ".join(str(s) for s in r["sections"]) + ".")
        if inverse[key]:
            parts+=["","## پروژهٔ اختیاری Phoenix","", " · ".join(link(a,folder) for a in inverse[key])]
        write(path,"\n".join(parts))
        s=[f"# پاسخ {key} · {l['title']}","",l["solution"],"","## مرجع آزمون",""]
        for k,c in enumerate(l["cases"],1):s.extend([f"### نمونهٔ {k}","",json_block(c),""])
        s+= [f"[بازگشت به درس](../{d}/{key}.md)"];write(f"curriculum/universal/solutions/{key}.md","\n".join(s))
    index=["# دورهٔ عمومی توسعهٔ بازی","", "از [سنجش ورودی](../learning-paths/README.md) شروع کن. هر حوزه سه درس از مدل پایه تا تمرین تحلیلی و پروژهٔ مستقل دارد. زمان، برآورد فعالیت است.", ""]
    for track,label,lo,hi in TRACKS:
        index += [f"## {label}",""]
        for i in range(lo,hi+1):
            d=f"U{i:02}"
            rows=outlines[d]
            index.append(f"- [{d} · {rows[0]['domain_title']}]({d}/README.md)")
            parts=[f"# {d} · {rows[0]['domain_title']}","",label,""]
            for l in rows:parts.append(f"- [{l['id']} · {l['title']}]({l['id']}.md) — {sum(l['minutes'])} دقیقه")
            parts+=["","## پروژهٔ دامنه","",rows[-1]["project"],"",rows[-1]["mastery"],"",
                    f"[اصطلاحات](../../../knowledge/notes/{d}.md) · [تخصص‌ها](../../specializations/README.md)"]
            write(f"curriculum/universal/{d}/README.md","\n".join(parts))
    write("curriculum/universal/README.md","\n".join(index))
    for d in outlines:
        note=[f"# {d} · مفهوم‌های مرجع",""]
        for t in terms.values():
            if t["home"]!=d:continue
            note.extend([f'<a id="term-{t["key"]}"></a>',f"## {t['label']}","",t["definition"],"",
                         "کاربرد و پروژه "+ " · ".join(link(k,"knowledge/notes") for k in t["lessons"]),""])
        write(f"knowledge/notes/{d}.md","\n".join(note))
    table=io.StringIO();fields=csv.writer(table,lineterminator="\n");fields.writerow(["applied","universal","canonical_term","applied_project"])
    indexed={l["id"]:l for l in lessons}; applied_rows={l["id"]:l for l in read("curriculum/ledger.json")}
    for a,us in applied.items():
        for u in us:fields.writerow([a,u,next(iter(indexed[u]["concepts"])),applied_rows[a]["artifact"]])
    write("curriculum/mappings/crosswalk.csv",table.getvalue())
    nav=["# انتخاب مسیر و برنامهٔ منعطف","","برای تشخیص ورودی، از اولین درس مسیر یک نمونه را بدون اجرای برنامه حل کن. اگر خروجی درست بود، نمونهٔ مرزی را مستقل پیاده کن. در صورت شکست محاسبه به پیش‌نیاز درس برگرد. اگر فقط پیاده‌سازی شکست خورد، همان درس را از مرحلهٔ مدل اجرا کن.","",
         "بازهٔ هفته از مجموع خواندن، مطالعه، ساخت، آزمایش و ارزیابی و ساعات آزاد هفتگی محاسبه می‌شود. پیش‌نیازهای خارج از مسیر به‌صورت خودکار پیش از مقصد می‌آیند. درس‌ها را می‌توان با شاهد تسلط قبلی رد کرد.",""]
    plans=[]
    for rt in read("curriculum/learning-paths/routes.json"):
        seen=set();ordered=[]
        def visit(k):
            if k in seen:return
            seen.add(k)
            for dep in indexed[k]["prerequisites"]:visit(dep)
            ordered.append(k)
        for d in rt["modules"]:
            for l in outlines[d]:visit(l["id"])
        mins=[sum(indexed[k]["minutes"][col] for k in ordered) for col in range(5)]
        hours=sum(mins)/60;slow,fast=rt["budget"];cal=[math.ceil(hours/fast),math.ceil(hours/slow)]
        plans.append(dict(**rt,lessons=ordered,minutes=mins,weeks=cal))
        nav += [f"## {rt['label']}","",f"{hours:.1f} ساعت · {slow} تا {fast} ساعت در هفته · حدود {cal[0]} تا {cal[1]} هفته","",
                "خواندن / مطالعه / ساخت / آزمایش / ارزیابی (دقیقه) "+ " / ".join(map(str,mins)),"",
                " · ".join(link(k,"curriculum/learning-paths") for k in ordered),"",indexed[ordered[-1]]["project"],""]
    nav+=["[شایستگی و جبران](../competencies/README.md) · [پروژه‌های تخصصی](../specializations/README.md)"]
    write("curriculum/learning-paths/README.md","\n".join(nav));write("curriculum/learning-paths/compiled.json",json.dumps(plans,ensure_ascii=False,indent=2))
    print(f"{len(lessons)} universal lessons, {len(terms)} canonical terms, {sum(map(len,applied.values()))} two-track links")
if __name__=="__main__":main()
