"""Materialize the Persian curriculum from its authored lesson records."""
from collections import defaultdict
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
COURSE = ROOT / "curriculum"
RUNTIME = {
    "C01":"سطح بومی و manifest نیازمند آزمون Windows‌اند. مدل/بررسی فایل و harness میزبان مستقل را می‌شود در Work اجرا کرد.",
    "C02":"ثبت منبع static است. trace واقعی چرخه و dump مستندات از binary نصب‌شده بیاید.",
    "C03":"محاسبات مدل جدا از موتور اجرا می‌شوند. دقت و گام شبیه‌ساز موتور را جدا اندازه بگیر.",
    "C04":"profileها در مدل آفلاین اجرا می‌شوند. مالکیت camera/input و orthographic سراسری باید در Phoenix آزموده شود.",
    "C05":"نمونه‌ها قرارداد مبارزهٔ بازی‌اند. تماس native و فریم انیمیشن به بازپخش بازی نیاز دارد.",
    "C06":"نمونهٔ Blender مسیر عمومی را اجرا می‌کند. تولید skeleton، rig و clip قابل بارگذاری Phoenix به آزمون مستقل نیاز دارد.",
    "C07":"مسیر و ادراک در fixture قطعی اجرا می‌شوند. navmesh و raycast واقعی صحنه آزمون جدا دارند.",
    "C08":"مدل فرمان و گروه خارج از موتور است. انتخاب واحد و HUD تاکتیکی native هدف آزمایش بعدی‌اند.",
    "C09":"دارایی‌ها و هندسهٔ اولیه اصیل‌اند. رندر و collision سطح در بازی باید مشاهده شود.",
    "C10":"گراف پرچم و حالت داستان در Python آزموده شده. adapter کمپین native نیازمند چرخهٔ سیو واقعی است.",
    "C11":"cue و کنتراست مدل‌اند. audio، ورودی و UX به آزمون در بازی و حضور بازیکن نیاز دارند.",
    "C12":"گزارش local checks را بگیر. عملکرد GTX 1650، بازی در ویندوز و runner مستقل وضعیت جدا دارند.",
}

FIELDS = ("id","title","fa","terms","lab","engine","sources","motivation","theory","formula",
          "input","expect","build","mistake","recall","solution","artifact")

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")

def json_text(value):
    return json.dumps(value, ensure_ascii=False, indent=2)

def parse_file(path):
    for n, record in enumerate(path.read_text(encoding="utf-8").splitlines(),1):
        if not record.strip() or record.startswith("#"):
            continue
        cells = record.split("|")
        if len(cells) != len(FIELDS):
            raise ValueError(f"{path.name}:{n}: expected {len(FIELDS)} columns, got {len(cells)}")
        item = dict(zip(FIELDS, (cell.strip() for cell in cells), strict=True))
        item["input"], item["expect"] = json.loads(item["input"]), json.loads(item["expect"])
        item["engine"], item["sources"] = item["engine"].split(), item["sources"].split()
        item["terms"] = [part.split(":",1) for part in item["terms"].split(";")]
        file_key = path.stem
        if not item["id"].startswith(file_key + "."):
            raise ValueError(f"{item['id']} is outside {file_key}")
        yield item

def words(value, delimiter=" ~ "):
    return value.replace(delimiter, "\n\n")

def curriculum():
    modules = read_json(COURSE / "modules.json")
    source_dir = COURSE / "authored"
    grouped = {mid: list(parse_file(source_dir / f"{mid}.psv")) for mid in modules
               if (source_dir / f"{mid}.psv").is_file()}
    anchors = {item["id"]:item for item in read_json(ROOT / "engineering/source-analysis/anchors.json")}
    from tools.research_catalog import load_sources
    references = {r["id"]:r for r in load_sources()}
    flat, all_cases, terms = [], {}, {}
    from tools.transfer import transfers
    transfer = transfers()
    for mid, rows in grouped.items():
        if not rows:
            raise ValueError(f"Empty module {mid}")
        mod = modules[mid]
        base, remainder = divmod(mod["hours"]*60,len(rows))
        links = []
        for index,item in enumerate(rows):
            ident = item["id"]
            if ident != f"{mid}.{index+1:02}":
                raise ValueError(f"Expected sequential lesson ID in {mid}: {ident}")
            duration = base + (index < remainder)
            direct_parents = [rows[index-1]["id"]] if index else [
                grouped[parent][-1]["id"] for parent in mod["prerequisites"] if parent in grouped]
            item["concepts"] = [key for key,_ in item["terms"]]
            for term in item["terms"]:
                terms.setdefault(*term)
            info = dict(id=ident,module=mid,title=item["title"],title_fa=item["fa"],
                        path=f"curriculum/modules/{mid}/{ident}.md",
                        solution=f"curriculum/solutions/{ident}.md", study_min=duration*2//5,
                        implementation_min=duration-duration*2//5, prerequisites=direct_parents,
                        sources=item["sources"],anchors=item["engine"], concepts=item["concepts"],
                        lab=item["lab"], artifact=item["artifact"],capstone=index==len(rows)-1,
                        verification="offline_fixture_and_static_evidence")
            flat.append(info)
            all_cases[ident] = {"lab":item["lab"],"input":item["input"],"expect":item["expect"]}
            put(ROOT / info["path"], lesson(item, info, mod, anchors, references, transfer[item["lab"]]))
            put(ROOT / info["solution"], solution(item, info, mod, transfer[item["lab"]]))
            links.append(f"| [{ident}]({ident}.md) | {item['fa']} | {duration} | `{item['lab']}` |")
        put(COURSE / "modules" / mid / "README.md",
            "\n".join([f"# {mid} · {mod['fa']}", "", f"{mod['title']} · {mod['hours']} ساعت", "",
            f"**پروژهٔ پایانی** — {mod['capstone']}. {mod['goal']}",
            "", "### درس‌ها", "", "| شناسه | درس | دقیقه | آزمایش |", "| --- | --- | --- | --- |", *links,
            "", "### ارزیابی پروژه", "", mod["artifact"] + ".", "", RUNTIME[mid],
            "", "[مقیاس تسلط](../../mastery-rubric.md) · [مرجع نمودارها](../../../visualizations/README.md)"]))
    put(COURSE / "ledger.json", json_text(flat))
    put(COURSE / "curriculum.yaml", json_text({"hours":sum(v["hours"] for v in modules.values()),
         "weeks":24,"primary_language":"fa","modules":modules,"lessons":flat}))
    put(ROOT / "labs/data/cases.json", json_text(all_cases))
    put(COURSE / "concepts.json", json_text(terms))
    put(COURSE / "prerequisite-graph.json", json_text({
        "nodes":[{"id":item["id"],"title":item["title"]} for item in flat],
        "edges":[{"source":dep,"target":item["id"],"relation":"PREREQUISITE_OF"}
                 for item in flat for dep in item["prerequisites"]]}))
    ledger = COURSE / "progress.json"
    if ledger.exists():
        progress = read_json(ledger)
    else:
        progress = {"schema_version":1,"mastery_scale":"L0–L5","progress":{}}
    for item in flat:
        progress["progress"].setdefault(item["id"],{"mastery":None,"completed_at":None,
                                                   "evidence":[],"next_review":None})
    put(ledger, json_text(progress))
    path = ["# مسیر ۲۴ هفته‌ای", "", "بودجهٔ برنامه‌ریزی ۷۵۰ دقیقه در هفته است. درسِ روی مرز را در همان نقطهٔ ثبت‌شده ادامه بده.",
            "", "| هفته | محدودهٔ مطالعه و تمرین |", "| --- | --- |"]
    start = 0
    schedule = defaultdict(list)
    for item in flat:
        remain = item["study_min"]+item["implementation_min"]
        while remain:
            week = start//750 + 1
            amount = min(remain,750-start%750)
            schedule[week].append(f"[{item['id']}]({item['path'].removeprefix('curriculum/')}) ({amount}د)")
            start += amount
            remain -= amount
    for week,items in schedule.items():
        path.append(f"| {week} | {' · '.join(items)} |")
    path.extend(["", "کار بدنی/دیداری طولانی را با زمان استراحت جدا کن. تحویل هر مرحله را با معیار همان درس و پروژه بررسی کن.",
                 "", "هفته‌های بازخوانی به‌طور موازی از چرخهٔ ۱، ۳، ۷ و ۱۴ روز استفاده می‌کنند."])
    put(COURSE / "learning-path.md", "\n".join(path))
    print(f"{len(grouped)} modules, {len(flat)} lessons, {start} authored lesson minutes")

def lesson(item, info, mod, anchors, refs, boundary):
    front = ["---"]
    for key in ("id","title","module","study_min","implementation_min","prerequisites","lab","verification"):
        front.append(f"{key}: {json.dumps(info[key],ensure_ascii=False)}")
    front += ["---", "", f"# {info['id']} · {item['fa']}", "", f"{item['title']}", "", "## مسئله و هدف", "",
              item["motivation"],
              "", f"در پایان، خروجی `{info['lab']}` را با ورودی مرزی دوباره تولید کن و {item['artifact']} را تحویل بده.",
              "", "## مدل از اصول اولیه", "", words(item["theory"]), "",
              "## تعریف‌ها و قرارداد", "",
              "| Concept | تعریف یا نقش |", "| --- | --- |"]
    front += [f"| `{key}` | {meaning} |" for key,meaning in item["terms"]]
    front += ["", "### محاسبه، قرارداد یا نمودار", "", item["formula"], "", "## مثال و آزمایش", "",
              "فرض fixture با دادهٔ زیر ثبت شده است. ابتدا مقدار هدف را دستی پیش‌بینی کن. سپس فرمان را اجرا و خروجی را با پیش‌بینی و کلید مقایسه کن.",
              "", "```json", json_text(item["input"]), "```", "", "```sh",
              f"python -m labs.run {info['id']}", "```", "",
              "## پیاده‌سازی و آزمون", "", words(item["build"]), "", f"**تحویل** — {item['artifact']}.",
              "", "### شرط قبولی", "",
              f"فیلدهای `{', '.join(item['expect'])}` باید با کلید هم‌خوان باشند. یک ورودی مرزی تازه تعریف کن، نتیجه را پیش‌بینی کن و سپس با اجرا بررسی کن.",
              "", "### خطا و عیب‌یابی", "", item["mistake"], "", "## بازیابی فعال و سنجش", "",
              f"۱. {item['recall']}", "", "۲. متغیری را که بیشترین اثر روی خروجی دارد عوض کن. مرز تغییر رفتار و دلیل آن را در سه جمله توضیح بده.",
              "", "امتیاز از ۱۰: توضیح متغیرها ۲، نتیجهٔ بازتولیدپذیر ۳، آزمون مرزی ۳، تحلیل و ثبت محدودیت ۲. حد عبور ۸ و موفقیت آزمون مرزی.",
              "", f"[کلید و مسیر کنترل](../../solutions/{info['id']}.md) · [Rubric L0–L5](../../mastery-rubric.md)",
              "", "## مراجع و وضعیت شواهد", ""]
    for aid in item["engine"]:
        anchor = anchors[aid]
        url = quote(anchor["url"],safe=":/#%")
        front.append(f"- `{aid}` · `{anchor['source_file']}:{anchor['line']}` · {anchor['summary']}. [کد در SHA ثابت]({url})")
    if not item["engine"]:
        front.append("- API مستقیم native در این مدل کاربرد ندارد. رابطه با موتور در مرحلهٔ انتقال capstone بررسی می‌شود.")
    for sid in item["sources"]:
        ref = refs[sid]
        front.append(f"- [{sid} · {ref['title']}]({ref['canonical_url'].replace(' ','%20')}) — {ref['relevant_sections'][0]}.")
        for chapter in ref["verified_sections"]:
            stamp = chapter["seconds"]
            hours, remainder = divmod(stamp, 3600)
            minutes, seconds = divmod(remainder, 60)
            topic = chapter["label"]
            front.append(f"  - [{hours:02}:{minutes:02}:{seconds:02} · {topic}]({ref['canonical_url']}&t={stamp}s)")
    if not any(refs[sid]["resource_type"] == "paper" for sid in item["sources"]):
        front.append("- مقاله برای این تمرین الزامی نیست. از سند اولیه و مسیر مطالعهٔ فوق استفاده کن.")
    if not any(refs[sid]["resource_type"] == "video" for sid in item["sources"]):
        front.append("- زمان‌بندی ویدئو برای این درس کاربرد ندارد.")
    else:
        front.append("- بخش مطالعه در فهرست آمده است. نقطهٔ زمانی فقط در صورت ثبت در شواهد منبع معتبر است.")
    front.extend(["", RUNTIME[info["module"]], ""])
    if info["capstone"]:
        front.extend(["## تحویل پروژهٔ ماژول", "", mod["goal"], "", mod["artifact"]+"."])
    front += ["", "## آزمایش انتقال و خواندن سورس", "", boundary["reason"], "", "تغییرهای زیر را روی ورودی مثال اعمال کن و پیش از اجرا خروجی را بنویس.", "", "```json", json_text(boundary["changes"]), "```", "", f"`python -m tools.transfer {info['id']}`"]
    if item["engine"]:
        anchor = anchors[item["engine"][0]]
        front += ["", f"در [تعریف ثابت]({quote(anchor['url'],safe=':/#%')}) عبارت `{anchor['symbol_or_literal']}` را پیدا کن. ورودی یا مالک state را در یک خط ثبت کن و مشخص کن کدام نتیجهٔ fixture از آن خط قابل استنتاج است."]
    from tools.mastery_data import map_data, unit
    bridge = map_data()[info["id"]]
    front += ["", "## پیوند به مبانی عمومی", "", " · ".join(f"[{k}](../../universal/{unit(k)}/{k}.md)" for k in bridge)]
    return "\n".join(front)

def solution(item, info, mod, boundary):
    lines = [f"# پاسخ {item['id']} · {item['fa']}", "", "## حل مثال", "", words(item["solution"]), "",
             "خروجی‌های داوری در fixture مرجع", "", "```json", json_text(item["expect"]), "```", "",
             "برای بررسی اختلاف، ابتدا ورودی و واحد آن را با پروندهٔ درس تطبیق بده و خطا را با fixture کوچک‌تر بازتولید کن.",
             "", "## نمره‌دهی تحویل", "", f"نمونهٔ قابل بررسی: {item['artifact']}.",
             "۳ نمره برای بازتولید، ۳ برای آزمون مرزی، ۲ برای استدلال و ۲ برای ثبت دامنهٔ نتیجه.",
             "", f"[بازگشت به درس](../modules/{info['module']}/{item['id']}.md)"]
    lines += ["", "## کلید انتقال", "", boundary["reason"], "", "```json", json_text(boundary["expect"]), "```"]
    return "\n".join(lines)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    curriculum()
