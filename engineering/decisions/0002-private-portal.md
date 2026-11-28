# ADR 0002 · Private offline knowledge portal

Status: adopted for the explicitly requested local build, 2026-11-28. The canonical sources are the repository Markdown, lesson records, resource evidence and typed graph. An independent static compiler uses Python 3.10+ and handwritten local CSS and JavaScript. It emits static, mutually linked documents with a searchable text index, MathML, diagrams, local progress and offline media. Building requires no package installation, account, network call, service or database.

| Candidate | Benefit for this repository | Cost or constraint |
| --- | --- | --- |
| MkDocs Material | Built-in navigation and search | Python theme and plugin dependencies, approval and edition management |
| Jekyll | GitHub Pages integration | Ruby toolchain; still subject to account visibility restrictions |
| Docusaurus | Rich documentation components | React/Node build graph beyond current requirements |
| Astro/Starlight | Static output and strong docs defaults | Additional Node toolchain and plugin choices |
| Repository Python compiler | Reuses the existing canonical data, offline file URLs and existing CI | Markdown dialect, math and navigation need explicit renderer tests |

The authenticated [repository settings](https://github.com/F1uxionF1uent/overgrowth-development-lab/settings/pages) offered an upgrade or making the repository public to enable Pages. GitHub Free supports Pages from public repositories; privately published project sites require an eligible Enterprise Cloud organization. A private source on a paid personal plan would not by itself enforce private readership. No hosting or billing setting was changed. [Pages plans](https://docs.github.com/en/pages/getting-started-with-github-pages) · [private access controls](https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/about-privately-published-github-pages-sites)

Future hosting or dependency adoption needs a separate decision. Deployment preparation is an inert template outside the workflow-discovery directory. The public candidate uses an explicit input allowlist; its validator rejects private curriculum, mod and asset payloads. The private offline package has its own evidence boundary.
