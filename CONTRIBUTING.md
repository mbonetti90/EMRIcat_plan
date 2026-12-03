# Contributing to EMRIcat

## Where your code goes

| Group | File | What you write |
|---|---|---|
| Group 1 | `src/emricat/mbh.py` | MBH population readers |
| Group 2 | `src/emricat/nsc.py` | NSC relations: occupation, mass, radius, relaxation time; merger clock |
| Group 3 | `src/emricat/emri.py` | EMRI rate curve and normalisation |
| coordinators | `src/emricat/universe.py` | replicas and all the random draws |
| Detection | `src/detection/detect.py` | source parameters, SNR, detection threshold (see `src/detection/README.md`) |

Functions still to be written raise `NotImplementedError`. List them with:

```bash
grep -n "NotImplementedError" src/emricat/*.py src/detection/*.py
```

## Filling a function: the recipe

1. **Read the docstring and the top of the file.** They give the signature,
   units, references and open questions. Keep the signature: `universe.py` calls it.
2. **No random numbers in `mbh.py`, `nsc.py`, `emri.py`.** Write the physical
   relation (e.g. the *median* M_NSC, the *probability* f_nuc, the *quantile
   function* of the merger interval). All draws of the EMRI population happen
   in `universe.py`. (The detection step draws its own source parameters.)
3. **Work on numpy arrays**, one element per galaxy or replica. Avoid Python loops.
4. **Units:** Msun, pc, yr, 1/yr (see the top of `src/emricat/core.py`).
5. **Literature values** go in as keyword defaults, citing paper and equation.
6. **Test:** in `tests/test_todo.py`, remove `@todo` from your test and complete it.
7. **Plot:** add a diagnostic plot to your group's section of `src/emricat/plotting.py`.
8. **Switch it on:** if your function is the new baseline, set it in
   `configs/baseline_template.yaml`.

## Adding an alternative prescription

Write a new function with the same signature and add it to the dictionary at
the bottom of the file, e.g. `NSC_MASS["myrelation"] = nsc_mass_myrelation`.
Select it in the YAML with `nsc.mass_relation: myrelation`.

## Adding a new column

Declare it first in `COLUMNS` in `src/emricat/core.py` (unit, producer,
description). The `Catalogue` warns about undeclared columns.

## Code style

* Comments are welcome: many people will read this code.
* Keep the toy versions in `src/emricat/mock.py`; they are for tests only.
* Run `python -m pytest` before pushing.

## Git workflow

The reference repository is on GitLab.

1. Create a feature branch named after your group and topic, e.g.
   `git checkout -b feature/g2-hoyer23`.
2. Commit and push your changes.
3. Open a merge request to `main`.

Do not commit large data files such as the MBHcat HDF5 catalogues: `.gitignore`
excludes them. Data live on the shared Drive (see `data/README_DATA.md`).
Small reference tables go in `src/emricat/data/` (see its README).
