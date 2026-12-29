# Python structure checks

Run the example from the Nomi checkout with its installed Python environment.

```sh
.venv/bin/python examples/python-structure/demo.py
```

The demo uses `git` and `python3` on `PATH` and prints the directory containing the
temporary repository and both sets of reports.

| Review | CLI result | Structure report |
| --- | --- | --- |
| `existing`, full scope | `PASS` (exit `0`) | `src/sample_app/LegacyRates.py` is an `existing` naming violation. |
| `added`, diff scope | `BLOCKED` (exit `2`) | `src/sample_app/NewRates.py` and `src/sample_app/domain/pricing.py:2` are `new` violations. |

The project's `unittest` gate passes in both runs. The demo checks the runner's
`review.json` and the locations in `report.md`, then exits `0`.

## Use it in a project

1. Copy [the checker](check_python_structure.py) to `tools/check_python_structure.py`
   in the target repo and copy [the profile](profile.yaml) to a location of your
   choice. If you already have a profile, copy its `structure_checks` entry.
2. Replace `sample_app` with your package directory under `src/` and use your
   project's real gate command. Check that the two example rules match your
   project's conventions and adjust the script or coverage as needed.
3. Stage the checker with the files you want to review. The runner takes the
   checker from the selected Git tree. Run this command from the Nomi checkout.

   ```sh
   .venv/bin/python -m nomi_engineering_workflows run code-review \
     --repo /path/to/target --project /path/to/profile.yaml \
     --mode staged --structure-scope full
   ```

Use `--structure-scope diff` for subsequent reviews focused on new and worsened
violations.

The checker uses the Python standard library and scans the `src/` files provided
by the runner in `NOMI_STRUCTURE_ROOT`. It checks snake_case `.py` filenames
(allowing leading underscores, `__init__.py`, and `__main__.py`) and static
absolute and relative imports from `src/<package>/domain/` into `<package>.infra`.
It skips symlinks. The import rule reports one diagnostic per file with the first
offending line and counts violating import statements as its `magnitude`.
