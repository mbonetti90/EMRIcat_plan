# `src/emricat/data/`: small reference tables shipped with the code

| file | content | owner | status |
|------|---------|-------|--------|
| `broggi22_fig6_emri.txt` | Broggi+22 Fig. 6 EMRI curve, columns `x=t/t_E`, `f=Gamma/Gamma_hat` | Group 3 (B. Sersante, D. Mancieri) | **TODO** |
| merger-interval table | cumulative distribution of the time between major mergers vs (M*, z, q) | Group 3 (A. Trinca) | **TODO** |

For plain text files, start with a header line beginning with `#` that gives the source and the units.
Large data (the MBHcat catalogues) go in the top-level `data/` folder instead, which git does not track.
