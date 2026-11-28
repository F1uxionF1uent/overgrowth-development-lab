# Validation evidence

[Baseline native/static output](baseline/checks.txt) · [399-file manifest](baseline/snapshot.json) · [full text audit of 101 lesson/solution pairs](baseline/lesson-review.csv) · [original directive](specifications/PHASE-I.md).

Pristine checkout procedure: open the tree recorded in the snapshot, bootstrap the pinned public source, run `python scripts/run_ci.py --native`. All 101 reference cases passed and the compiled fixture exercised the level scripts. A second direct check with `python -I tools/build_curriculum.py` failed at baseline with `ModuleNotFoundError: No module named 'tools'`. This regression was independent of the original test suite. The Phase II handover records clean rebuild, browser and graph evidence separately.
