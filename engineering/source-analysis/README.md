# Pinned source inventory

The [pin](../../upstream/pin.json) identifies the default branch observed, commit, date, license and two submodule object IDs. The public API release list and git tag list were empty when checked. That observation and the installed game's build string describe different things.

| Output | Meaning |
| --- | --- |
| [inventory.csv.gz](inventory.csv.gz) | Entire git tree including vendor paths and gitlinks, using tracked objects |
| [coverage.json](coverage.json) | Exact scanner scope and output counts |
| [anchors.tsv](anchors.tsv) / [anchors.json](anchors.json) | Manually selected source contracts resolved at the pin |
| [registrations.csv.gz](../api-catalog/registrations.csv.gz) | Literal registration matches in native and script source |
| [symbol-candidates.csv.gz](../api-catalog/symbol-candidates.csv.gz) | Syntax candidates for browsing, including imperfect heuristic matches |
| [includes.csv.gz](../dependency-graphs/includes.csv.gz) | Include directives by source path and literal target |
| [data-literals.csv.gz](../asset-pipelines/data-literals.csv.gz) | Source mentions of Data paths, some repeated or conditional |
| [xml-references.csv.gz](../asset-pipelines/xml-references.csv.gz) | XML node and path observations in the sparse source |
| [calls.tsv](../call-graphs/calls.tsv) | Hand-reviewed direct or ordered relations with anchor IDs |

Rebuild `python tools/index_engine.py` after bootstrapping. Source analysis scanned **1,395** text files of **13,655** tracked entries. Vendor directories are inventoried. Scanning narrows to engine sources, scripts, shaders, Blender scripts and selected config. Candidates do not imply compile-time or runtime completeness. Source code and commercial file bodies are outside these exports.
