"""Extend the stable Phase I graph using canonical Phase II learning assets."""
from collections import defaultdict
from tools.mastery_data import (ROOT, STAGES, TRACKS, texts, read, map_data, slug, term_index,
                               term_path, lesson_path, module_for, unit)

def add(g):
    lessons=texts("curriculum/universal/data")
    terms=term_index(lessons)
    doms={unit(l["id"]):l["domain_title"] for l in lessons}
    refs=texts("research/phase2/domains")
    def prov(path,origin="authored Phase II material",**detail):return dict(path=path,origin=origin,**detail)
    for d,label in doms.items():
        ev=prov(f"curriculum/universal/{d}/README.md")
        g.node(d,"domain",label,ev)
        g.node("track:"+d,"track","مسیر مستقل · "+label,ev)
        g.node("module:"+d,"module",label,ev)
        g.edge("track:"+d,"PART_OF",d,ev)
        g.edge("module:"+d,"PART_OF","track:"+d,ev)
        g.node("capstone:"+d,"capstone",next(l["project"] for l in lessons if l["id"]==d+".03"),ev)
        g.edge("capstone:"+d,"PART_OF",d,ev)
        for i,stage in enumerate(STAGES,1):
            key=f"unit:{d}.{i:02}";g.node(key,"unit",stage,ev);g.edge(key,"PART_OF","module:"+d,ev)
    for r in refs:
        e=prov(r["url"],"primary or editorial record reviewed",checked=r["checked"],verification=r["verification"])
        g.node("uref:"+r["id"],"resource",r["title"],e,"authored")
    explicit={"Breadth-first search":"algorithm","Hash table":"data_structure","Stack":"data_structure","Quaternion":"mathematical_object",
              "Vector":"mathematical_object","State pattern":"design_pattern","Functional programming":"programming_paradigm",
              "Bayes' theorem":"theorem","Bayes’ theorem":"theorem","Bayes rule":"theorem","Finite state machine":"algorithm"}
    for t in terms.values():
        e=prov(term_path(t),"canonical English term with Persian definition",definition=t["definition"])
        g.node("uc:"+t["key"],explicit.get(t["label"],"concept"),t["label"],e)
        g.node("definition:"+t["key"],"definition",t["definition"],e)
        g.edge("uc:"+t["key"],"DEFINED_IN","definition:"+t["key"],e)
    for l in lessons:
        k=l["id"];d=unit(k);ev=prov(lesson_path(k));lab=prov("labs/universal/"+module_for(k)+".py","independent executable model",case=k)
        g.node(k,"lesson",l["title"],ev)
        for prefix,kind,title in (("skill","skill",l["mastery"]),("exercise","exercise",l["exercise"]),
                                  ("lab","experiment",l["en"]),("assessment","assessment",l["mastery"]),("project","capstone",l["project"])):
            g.node(prefix+":"+k,kind,title,lab if prefix=="lab" else ev,"fixture" if prefix=="lab" else "authored")
        g.edge(k,"PART_OF","unit:"+k,ev)
        g.edge(k,"TEACHES","skill:"+k,ev)
        g.edge("exercise:"+k,"IMPLEMENTS","skill:"+k,ev)
        g.edge("lab:"+k,"DEMONSTRATES","exercise:"+k,lab,"fixture")
        g.edge("assessment:"+k,"ASSESSES","lab:"+k,ev)
        g.edge("project:"+k,"DEPENDS_ON","assessment:"+k,ev)
        g.edge("project:"+k,"SPECIALIZES","capstone:"+d,ev)
        for label in l["concepts"]:
            term="uc:"+slug(label)
            g.edge(k,"TEACHES",term,ev);g.edge("project:"+k,"APPLIES",term,ev)
            g.edge("skill:"+k,"USES",term,ev)
        for r in l["sources"]:g.edge(k,"REFERENCES","uref:"+r,ev)
    for l in lessons:
        for parent in l["prerequisites"]:g.edge(parent,"PREREQUISITE_OF",l["id"],prov(lesson_path(l["id"])))
    for a,us in map_data().items():
        for u in us:g.edge(a,"APPLIES",u,prov("curriculum/mappings/applied.psv","authored two-track bridge"))
    names={t["label"].casefold():t for t in terms.values()}
    synonyms={"BFS":"breadth-first search","ECS":"entity component system","CCD":"continuous collision detection",
              "IK":"inverse kinematics","FSM":"finite state machine","FK":"forward kinematics","LOD":"level of detail"}
    for alias,full in synonyms.items():
        target=names.get(full) or next((v for s,v in names.items() if s.startswith(full+" (")),None)
        if not target:continue
        k="alias:"+alias;ev=prov(term_path(target),"English abbreviation")
        g.node(k,"synonym",alias,ev);g.edge(k,"EQUIVALENT_TO","uc:"+target["key"],ev)
    extra=prov("curriculum/competencies/README.md","assessment framework")
    for word,label,target,kind in [
        ("bayes","Bayes theorem","U03.03","theorem"),("functional","Functional programming","U02.02","programming_paradigm"),
        ("command","Command pattern","U19.01","design_pattern"),("stack","Stack","U01.02","data_structure"),
        ("quaternion","Quaternion","U05.01","mathematical_object"),("bfs","Breadth-first search","U01.01","algorithm"),
        ("git","Git","U02.03","tool"),("latency","Latency","U17.02","keyword"),
        ("semantic-validity","Does syntactic validity predict task success?","U24.03","research_question")]:
        ev=prov(lesson_path(target),"curriculum classification")
        k="classification:"+word;g.node(k,kind,label,ev);g.edge(target,"REFERENCES",k,ev)
    e=prov("engineering/decisions/0002-private-portal.md","architecture record")
    g.node("decision:private-portal","decision","Offline portal with local-only completion tracking",e)
    g.edge("decision:private-portal","EXTENDS","decision:D01",e)
    for route in read("curriculum/learning-paths/compiled.json"):
        e=prov("curriculum/learning-paths/compiled.json","prerequisite-closed route")
        k="route:"+route["id"];g.node(k,"track",route["label"],e)
        for l in route["lessons"]:g.edge(k,"USES",l,e)
