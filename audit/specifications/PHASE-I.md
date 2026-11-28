# MASTER EXECUTION DIRECTIVE — Overgrowth Total Conversion

Act as an autonomous research, curriculum engineering, software architecture, game development and repository orchestration agent in ChatGPT Work. Execute, do not merely propose. Create actual files, repositories, scripts, lessons, graphs, tests and reports. Use available GitHub, terminal, browser and research tools. Preserve progress at every milestone. Ask only for essential permissions or blockers.

## Project vision
Build an original native Overgrowth total conversion, not a web game or engine migration. Preserve Phoenix Engine and extend through verified modding interfaces first. Original humanoid characters, lore, factions, campaigns, weapons, abilities, movesets, AI, stealth, third-person action, isometric, beat ’em up, hack & slash, tactical and strategic modes, switchable camera/input profiles, custom UI/audio/VFX. Initial world: floating grassy island above clouds, distant floating rocks, training arena and development sandbox. Target Windows laptop, 32 GB RAM, GTX 1650; lightweight local-first tooling, VS Code, Codex, Git, Blender, AngelScript, C++, CMake, native editor. No paid services or public publication. Review new dependencies with me before installing/integrating. Preserve original installation; no destructive operations or silent overwrites. Distinguish verified facts, inference and proposed designs; never invent APIs or source paths.

## Git and repository
Inspect authenticated GitHub account and existing repositories. Create private `overgrowth-development-lab` unless suitable existing repository exists; preserve existing work. Clone https://github.com/WolfireGames/overgrowth and inspect default branch, commits, tags, releases, license, dependencies, submodules, scripts, tools, build instructions, CI, asset requirements. Pin SHA via submodule or reproducible bootstrap. Do not duplicate history or create public fork. Initialize main and feature branches, logical commits, README, START-HERE, AGENTS, CONTRIBUTING, CHANGELOG, ROADMAP, SECURITY, LICENSES, THIRD_PARTY_NOTICES, gitignore and gitattributes. If GitHub unavailable, deliver local Git archive and publishing instructions.

## Repository layout
- upstream/overgrowth: pinned engine reference
- mod/mod.xml and mod/Data: actual verified package layout; Scripts, Levels, Characters, Objects, Models, Animations, Attacks, Textures, Shaders, Sounds as supported
- curriculum/: README, curriculum.yaml, learning-path.md, prerequisite-graph.json, mastery-rubric.md, progress.json, modules/C01 through C12
- knowledge/: ontology, taxonomy, glossary, concepts, entities, relations, graphs, schemas
- research/: source-catalog, books, courses, videos, papers, documentation, repositories, transcripts, literature-notes, comparative-analysis
- engineering/: architecture, source-analysis, api-catalog, call-graphs, dependency-graphs, asset-pipelines, decisions, benchmarks
- design/: GDD, TDD, ART-BIBLE, WORLD-BIBLE, COMBAT-BIBLE, NARRATIVE-BIBLE, characters, mechanics, game-modes, levels
- labs/: mathematics, physics, graphics, animation, combat, ai, engine
- visualizations/: manim, diagrams, interactive, renders
- experiments/, assessments/, tests/, tools/, scripts/, assets/, reports/, workspace/, .github/workflows/
Refine against actual engine and document decisions.

## Complete curriculum
Overgrowth — Game Development Mastery: From First Principles to Total Conversion. Initial 300 hours / 24 weeks (planning estimate, not mastery guarantee). Fully author every lesson, not outlines. Primary instructional language Persian with English technical terminology, equations, code and original resource titles. Markdown/YAML compatible with GitHub, VS Code, Obsidian. Cross-cutting game design theory, cognitive science, player psychology, systems thinking, creative/art direction, software engineering, project management, research, licensing, accessibility, QA.

Every atomic lesson has stable ID, title/metadata, objectives, prerequisites, study and implementation time, motivation, first-principles explanation, definitions, terminology, mathematics, diagrams, worked examples, original instructional text, primary/secondary sources, verified chapters/sections/timestamps, papers, actual engine source files/symbols/APIs, practical implementation, graded exercises, executable lab, misconceptions, failure modes/debugging, retrieval questions, assessments, separate solutions, acceptance criteria, deliverables, mastery rubric, related concepts and evidence status. Mark nonapplicable items explicitly.

### C01 Modding Foundations — 12h
C01.01 Modding Theory and Total Conversion; .02 Development Environment; .03 Engine Files and Asset Dependencies; .04 Mod Packages and File Resolution; .05 Level Editor and Greyboxing; .06 AngelScript and Gameplay Hooks; .07 Git, Debugging and Testing; .08 Floating Arena Capstone. Cover taxonomy, layers, actual manifest and directories, shadowing/conflicts, XML dependencies, character definitions, skeleton/ragdoll, editor, hotspots, navmesh, level/character scripts, per-mod hooks, state machines, victory/defeat/reset, regression. Capstone Floating Arena v0.1, minimal valid mod with local deployment procedure if runtime unavailable.

### C02 Phoenix Engine Architecture — 18h
C02.01 Game Engine Architecture; .02 Source Code Archaeology; .03 Game Loop, Time and Lifecycle; .04 Object Model and SceneGraph; .05 AngelScript–C++ Binding; .06 Input, Camera and Character Controllers; .07 Physics, Animation and Combat Pipeline; .08 Rendering, Assets and Memory; .09 Build, Debugging and Profiling; .10 Phoenix Workbench Capstone. Analyze actual initialization, update order, shutdown, ownership, level lifecycle, bindings, input, movement, attacks, animation, physics, navigation, rendering, resource loading, mod discovery, logging, dependencies. Produce architecture map, source/symbol/API indexes, dependency/call graphs, sequence diagrams, extension points, capability matrix, limitations. Verify generated API docs such as aslevel_docs.h and aschar_docs.h. Workbench: scene/object/camera inspectors, script logger, combat/performance monitor, overlays and tests where API permits.

### C03 Applied Mathematics & Physics — 35h
Linear algebra, vectors, dot/cross products, matrices, spaces, transforms, trigonometry, quaternions, projection, interpolation, splines, calculus, integration, fixed timestep, collision, momentum/impulse, rigid bodies, constraints, IK, procedural motion. Capstone Math and Physics Laboratory.
### C04 Camera & Controllers — 25h
Input abstraction, command pattern, camera-relative movement, third-person/isometric/orthographic/perspective/side/top-down, collision, lock-on, transitions, controllers, mode switching. Capstone Multi-Profile Framework.
### C05 Combat Engineering — 40h
Risk–reward, attack state machines, startup/active/recovery, hitboxes/hurtboxes, hit detection, buffering, cancel windows, combos, parry, dodge, block, posture, stamina, knockback, weapons, abilities, feedback, group combat, balance/testing. Capstone Extensible Combat Framework.
### C06 Character & Animation — 35h
Design, anatomy, modeling, topology, UV, materials, rigging, skinning, weights, animation principles, combat animation, retargeting, IK, blending, procedural animation, ragdoll, verified asset conversion. Capstone Original Playable Character.
### C07 AI & Stealth — 25h
FSM, behavior trees, utility AI, steering, navigation, A*, perception, FOV, hearing, occlusion, awareness, investigation, combat AI, coordination, tactical decisions. Capstone NPC Framework.
### C08 Tactical & Strategy — 20h
Selection, commands, formations, group behavior, positioning, resources, strategic decisions, multi-agent coordination, mode integration, tactical UI. Capstone Tactical Command Mode.
### C09 World & Technical Art — 30h
Level design, composition, greyboxing, encounters, environment art, worldbuilding, color, lighting, atmosphere, terrain, islands, clouds, materials, GLSL, shader math, VFX, culling, LOD, instancing, performance. Capstone Floating Island Environment.
### C10 Narrative & Campaign — 20h
Narrative theory, interactive storytelling, worldbuilding, arcs, factions, dialogue, quests, branching, environmental storytelling, progression, mission scripting, narrative state. Capstone First Story Mission.
### C11 Game Feel, UX, UI & Audio — 20h
Player experience, responsiveness, feedback, hitstop, camera shake, UI architecture, HUD, menus, accessibility, audio, interactive sound, combat sound, VFX, user testing. Capstone Integrated Experience Layer.
### C12 Production & Optimization — 20h
Production, scope, agile, milestones, vertical slices, backlog, risks, Git, build engineering, automated validation, profiling, CPU/GPU/memory, playtesting, QA, packaging, licensing, distribution. Capstone Tested Packaged Vertical Slice.

## Research corpus (mandatory starting points; discover more)
Prioritize actual source, official docs, authors, universities, peer-reviewed papers, established books, GDC, professional tutorials, community resources and open-source implementations. Verify links, editions, metadata and relevant sections. Include free routes for essential topics, legitimate library/lending/open-access options and publisher purchase links. Archive only authorized material; no unauthorized copyrighted books or full transcripts, no paywall bypass. Write original explanations.

- Overgrowth: https://github.com/WolfireGames/overgrowth ; https://wiki.wolfire.com/ ; https://www.youtube.com/@WolfireGames ; https://steamcommunity.com/app/25000/workshop/ ; https://www.moddb.com/games/overgrowth ; https://www.angelcode.com/angelscript/sdk/docs/manual/ ; Constance editor/modding tutorials; DeepWiki as secondary evidence.
- Game design: Jesse Schell The Art of Game Design; Salen/Zimmerman Rules of Play; Adams/Dormans Game Mechanics; Raph Koster A Theory of Fun; Tynan Sylvester Designing Games; GMTK, GDC, MIT Game Lab, CalArts, Machinations.
- Math/physics: Freya Holmér Math for Game Devs 2022 complete lectures and exercises; 3Blue1Brown Essence of Linear Algebra; Daniel Shiffman Nature of Code; Dunn/Parberry 3D Math Primer; Eric Lengyel Foundations of Game Engine Development; Ian Millington Game Physics Engine Development; Christer Ericson Real-Time Collision Detection; Gaffer on Games; Bullet Physics.
- Engineering: Jason Gregory Game Engine Architecture; Robert Nystrom Game Programming Patterns; Fabien Sanglard Game Engine Black Book; The Cherno, Handmade Hero, Pikuma, LearnCpp, LearnOpenGL, CMake, RenderDoc, Tracy, PresentMon, Recast/Detour, Pro Git.
- Combat: Wolfire devlogs, GDC combat, GMTK, Masahiro Sakurai on Creating Games, Core-A Gaming, Fighting Game Glossary; Overgrowth, Sifu, Absolver, Sekiro, Devil May Cry studies.
- Character/animation: Blender Studio and Manual, Grant Abbitt, Dikko, Pierrick Picaut, Animation Mentor, Mixamo; Richard Williams Animator's Survival Kit; Thomas/Johnston Illusion of Life; Michael Mattesi Force; Uldis Zarins Anatomy for Sculptors.
- AI: Ian Millington Artificial Intelligence for Games; Mat Buckland Programming Game AI by Example; Game AI Pro, AI and Games, Red Blob Games, Craig Reynolds steering, GDC AI/stealth.
- World/art: Level Design Book, World of Level Design, 80 Level, FZD School, Marco Bucci, Polycount, Game Art Tricks; James Gurney Color and Light; Marcos Mateu-Mestre Framed Ink; Christopher Totten Architectural Approach to Level Design; Book of Shaders, LearnOpenGL, Scratchapixel, Inigo Quilez, Shadertoy, Ben Cloward.
- Narrative: Writing Excuses, Brandon Sanderson lectures, GDC narrative, Ink, Twine; John Truby Anatomy of Story; Robert McKee Story; Game Narrative Toolbox; Interactive Storytelling for Video Games.
- UX/audio: Steve Swink Game Feel; Game UI Database, Interface In Game, Game Accessibility Guidelines, Nielsen Norman Group, Audiokinetic, FMOD, Sonniss (verify licenses).
- Production: Jason Schreier Blood Sweat and Pixels; Clinton Keith Agile Game Development; Heather Maxwell Chandler Game Production Handbook; GitHub Skills, GDC production, Game Developer postmortems, IGDA, Steamworks docs.

Catalog JSONL, CSV, Markdown: id, title, authors, publication_year, edition, resource_type, canonical_url, access_url, purchase_url, DOI, ISBN, license, access_status, language, duration, relevant_sections, module_ids, lesson_ids, concept_ids, source_quality, verification_status, verified_at, notes. Deduplicate, check links, mark obsolete/inaccessible/unverified. Collect permitted captions, chapter markers and timestamps, otherwise original notes.

## Knowledge graph
Persistent JSON/JSONL, JSON Schema, CSV nodes/edges, GraphML if feasible, Mermaid/Graphviz and Obsidian notes. Stable IDs, provenance, confidence, verification. Entities: concepts, principles, mathematical objects, algorithms, data structures, mechanics, engine systems, source files, symbols, APIs, assets, resources, books, chapters, videos, lectures, lessons, exercises, experiments, requirements, decisions, tests, capstones, mastery. Relations: PREREQUISITE_OF, PART_OF, IMPLEMENTS, USES, EXPOSES, CALLS, DEPENDS_ON, TEACHES, EXPLAINS, DEMONSTRATES, REFERENCES, DEFINED_IN, VERIFIED_BY, VALIDATES, SUPPORTED_BY, CONTRADICTS, EXTENDS, ASSESSES. Connect every major requirement to lessons, tasks, experiments and tests.

## Source intelligence
Use Git, ripgrep, clangd, ctags, Doxygen, Graphviz, Tree-sitter, Python standard library as available; review new dependencies first. Inventory, directory taxonomy, C++/AngelScript symbols, XML asset references, native bindings, API catalog, dependency/call/asset graphs, extension registry. Cite path, SHA, line or symbol. Measure coverage, distinguish static evidence from inference.

## Manim and labs
Generate executable Manim scenes for vectors, dot/cross, transforms, matrices, projection, quaternions, interpolation, Bézier/splines, trajectories, integration, collision, impulse, constraints, IK, FOV, raycasting, A*, steering, combat state machines/frame data, blending, rendering. Consistent technical visual language inspired by Freya's pedagogy, no copied proprietary assets. Store source, metadata, lesson references, render commands, expected outputs, validation and renders when feasible. No web application. Labs in Python/C++/AngelScript/Blender/native Overgrowth: objectives, prerequisites, setup, parameters, expected behavior, implementation, procedure, observations, debugging, acceptance tests, extensions. Label isolated simulations as such.

## Windows bootstrap and CI
PowerShell environment/Git/Steam/game version detection, upstream initialization, mod directory discovery, safe deployment/backup, dependency checks, indexing, docs, curriculum validation, lab execution and Manim rendering. Dry-run, paths with spaces, no hardcoded personal paths or silent overwrites, no unapproved installation. START-HERE.md. Free CI: Markdown/YAML/JSON schema, graph integrity, lesson IDs/completeness, prerequisite cycles, links/catalog, XML, Python tests, Manim syntax/representative renders, verified mod structure, no commercial assets, documentation references, repository integrity. No proprietary assets assumed. Static and runtime verification separate.

## Project management and assessment
Structured backlog: epics, features, stories, research/technical/learning tasks, experiments, dependencies, risks, acceptance criteria, definition of done, milestones, estimates, priority, verification. Connect learning and development. Avoid hundreds of unnecessary GitHub issues. Mastery L0 unfamiliar, L1 explain, L2 model/calculate, L3 implement, L4 debug/validate/optimize, L5 extend/teach. Diagnostic assessments, quizzes, practical exams, separate keys, rubrics, retrieval/spaced repetition, progress and remediation. AGENTS.md must include vision, layout, pinned engine, verified APIs, limitations, conventions, testing, licensing, milestone/task, lessons/source/decisions and resumption instructions; include Codex bootstrap prompt.

## Execution phases and persistent state
A environment/repo; B research corpus; C engine intelligence; D all 12 fully authored modules; E knowledge graph; F labs/Manim; G initial mod, Floating Arena and Workbench, Windows scripts; H final validation, commits/push and handover. Continue independent tasks when blocked. Maintain workspace/EXECUTION-STATE.json, TASKS.json, BLOCKERS.md, DECISIONS.md, NEXT-ACTIONS.md and reports/PROGRESS.md, VALIDATION.md, FINAL-HANDOVER.md. Each task: ID, description, dependencies, status, artifact paths, evidence, validation, blockers, next action. Status pending/in progress/implemented/statically verified/runtime verified/blocked/requires approval. Save checkpoints before session limits. Never replace unfinished work with claims of completion.

## Definition of done and handover
Deliver private Git repo or local archive, pinned upstream, all 12 modules with complete lessons, verified resources/free alternatives, persistent graph, source-grounded engine docs, API/symbol indexes, exercises/assessments, labs, Manim, design docs, backlog, safe bootstrap, mod foundation, static CI and runtime boundaries. Audit requirements; volume is not quality. Indicative scale only: 100–150 lessons, 200–400 resources, 40–60 labs, 30–50 Manim scenes, 500–1500 graph nodes. Report actual counts, repository URL/tree, branches/SHAs, upstream version/SHA, source analysis coverage, test and CI results, implemented vs runtime-unverified capabilities, limitations, blockers, approvals, exact Windows setup, first lesson and development task, continuation instructions for Work/Codex. Begin execution immediately. Do not ask me to repeat specified requirements.
