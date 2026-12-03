#!/usr/bin/env python
"""Standard plots from one or more EMRI lists (one file per model, compared in the same panels).

    python scripts/make_diagnostic_plots.py output/*_emris.h5 --outdir figures
"""

import argparse

import h5py
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from emricat import plotting  # noqa: E402
from emricat.core import Catalogue  # noqa: E402

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("files", nargs="+")
    p.add_argument("--outdir", default="figures")
    a = p.parse_args()

    emris, tables = {}, {}
    for path in a.files:
        ev = Catalogue.read_hdf5(path, "emris")
        with h5py.File(path, "r") as f:
            tables[ev.meta["model"]] = {k: f["snapshots"][k][()] for k in f["snapshots"]}
        emris[ev.meta["model"]] = ev

    plotting.use_style()
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
    plotting.emri_histogram(emris, "event_redshift", ax=ax[0])
    plotting.emri_histogram(emris, "mbh_mass", bins=[4 + 0.25 * i for i in range(21)], log=True, ax=ax[1])
    plotting.emris_per_snapshot(tables, ax=ax[2])
    fig.tight_layout()
    plotting.savefig(fig, "emri_lists_overview", a.outdir)
    print(f"Saved {a.outdir}/emri_lists_overview.pdf/.png")
