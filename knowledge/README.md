# گراف دانش White Rim

[واژه‌نامه](glossary.md) · [ontology](ontology.json) · [taxonomy](taxonomy.json) · [JSON Schema](schemas/graph.schema.json)

| Export | مسیر |
| --- | --- |
| برای پردازش | [Nodes JSONL](nodes.jsonl) · [Edges JSONL](edges.jsonl) |
| برای فیلتر و مطالعه | [Nodes CSV](nodes.csv) · [Edges CSV](edges.csv) |
| برای Gephi / yEd | [Directed GraphML](white-rim.graphml) |
| برای Obsidian | [Note index](notes/White-Rim.md) |

هر record به منشأ، وضعیت و درجهٔ اطمینان متصل است. confidence در این repo مقدار رتبه‌ای برای نوع شاهد است. از آن به‌عنوان احتمال آماری استفاده نکن. GraphML label و نوع را برای مرور نگه می‌دارد و JSONL provenance کامل را عرضه می‌کند. `python tools/build_graph.py` خروجی‌ها را از منابع نسخه‌دار می‌سازد. شناسهٔ edge از source، relation و target تعیین می‌شود.

```mermaid
flowchart TD
    A["Master directive"] --> R["Requirement"]
    R --> T["Task"]
    R --> E["Experiment"]
    R --> C["Lesson"]
    T --> V["Test"]
    E --> V
    C --> S["Source anchor"]
    C --> M["Exercise and mastery"]
```
