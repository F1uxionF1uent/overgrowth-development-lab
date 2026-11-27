# Hosted validation evidence

[Run 2 · success](https://github.com/F1uxionF1uent/overgrowth-development-lab/actions/runs/46080553588) ran at 02:36 Asia/Tehran on 2026-11-28. The runner was `ubuntu-slim` within the account's included capacity. The tested commit was `3cbc37242c2d352ce55b78241e611dcbb01dacf9`.

The work step checked out the private repository and passed the entire static suite and four Python tests. The tests contain 101 lesson fixtures, two campaign branches and the deployment transaction. Graph verification covered 1,005 nodes, 3,298 edges and 16 requirements. The package check covered all 26 files. The workflow's native and Manim render inputs were off. The compiled AngelScript/TinyXML fixture was run in a clean local clone.

[Run 1 · failed checkout](https://github.com/F1uxionF1uent/overgrowth-development-lab/actions/runs/46080413113) stopped before tests because the private Git Smart HTTP checkout did not authenticate. The follow-up commit switched to Basic authentication using the existing workflow token, masked the encoded credential, and cleared the credential variables after checkout. Run 2 verified the fix.
