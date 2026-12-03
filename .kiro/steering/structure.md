# GRIMOIRE - structure steering
- Backend code only in backend/; one module per concern as listed in README.
- Knowledge sources in backend/ks/, one file each; rules in backend/rules/engine.py.
- Prompts are text files in backend/prompts/; never inline prompts in Python.
- Frontend in frontend/src: components/, hooks/, api.ts, state.ts.
- Tests mirror modules: backend/tests/test_<module>.py.
- Demo data only in demo/. Generated files (replay_cache.json, benchmark.json,
  anchors.json) are written by backend/cli.py, never by hand.
- Update PROGRESS.md (one line per completed task) after each task.
