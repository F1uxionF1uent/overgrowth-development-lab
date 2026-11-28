# Architecture Decision Record — GitHub Pages Knowledge Portal (ADR-PORTAL-001)

## Decision
Use a **zero-dependency Python 3 static site generator** (`tools/build_portal.py`) built and deployed automatically via **GitHub Actions** (`.github/workflows/pages.yml`) to **GitHub Pages**.

## Alternatives Evaluated
1. **MkDocs Material**: Excellent RTL and search, but introduces external Python package dependencies (`mkdocs-material`, `pymdown-extensions`) and requires maintaining `mkdocs.yml` navigation sync.
2. **Docusaurus / Astro Starlight**: Strong interactive components, but requires Node.js/npm toolchain and heavy dependency trees.
3. **Jekyll**: Native GitHub Pages support, but Ruby-based and weaker for custom JSONL/CSV Knowledge Graph and Resource Catalog explorers.
4. **Zero-dependency Python 3 SSG (`tools/build_portal.py`) — Selected**:
   - **Zero new dependencies** in CI or on Windows (uses Python 3 standard library only).
   - **Single source of truth**: Reads all canonical Markdown (`curriculum/modules/C01..C12`, `curriculum/universal/U01..U24`, `design/`, `engineering/`, `labs/`, `research/`, `audit/`, `reports/`, root docs) and structured data (`knowledge/nodes.jsonl`, `knowledge/edges.jsonl`, `research/combined-catalog.jsonl`, `workspace/TASKS.json`, `audit/QUALITY-SCORECARD.json`, `audit/REQUIREMENTS-TRACEABILITY.csv`) directly at build time with zero manual duplication.
   - **Bilingual RTL/LTR**: Native `lang="fa" dir="rtl"` layout with automatic `dir="ltr"` for code blocks, paths, identifiers, and equations.
   - **Visual Identity**: Derived from the project's floating grassy basalt island artwork (`assets/portal/hero-island.png`), with basalt slate, cloud ivory, alpine moss, crystal turquoise, and sunrise amber tokens plus Light/Dark mode toggle.
   - **Built-in Validation**: `--validate` verifies HTML generation, RTL attributes, zero broken internal links, and valid JSON explorer artifacts before deployment.

## Privacy & Local Progress Boundary
- Progress checkboxes store state strictly in browser `localStorage` (`odl_progress_v1`) with no backend, user accounts, or analytics trackers.
- Repository visibility was explicitly set to **Public** by the repository owner for free GitHub Pages hosting.
