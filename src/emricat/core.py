"""
Shared basics used by every part of EMRIcat:

1. UNITS     -- the one unit system used everywhere,
2. COLUMNS   -- the data contract between groups (which column, which unit, who fills it),
3. Catalogue -- the one data container passed from step to step.

READ THIS FILE BEFORE WRITING ANY FUNCTION.
"""

from __future__ import annotations

import warnings

import h5py
import numpy as np

# =============================================================================
# 1. UNITS
# =============================================================================
# Every number exchanged between functions (arguments, return values, catalogue
# columns) is in these units:
#
#     mass     Msun (LINEAR, never log10)      time     yr (also for Gyr-scale times)
#     length   pc                              rate     1/yr (source frame)
#     volume   comoving Mpc^3 (cMpc^3)         density  cMpc^-3
#
# * The MBH reader (Group 1) converts on input; nothing downstream converts.
# * Write times as e.g. ``0.1 * GYR`` for readability.
# * Rates are in the source frame; the (1+z) time dilation is applied once,
#   in universe.py.

YR = 1.0
MYR = 1.0e6
GYR = 1.0e9
PC = 1.0
MPC = 1.0e6

#: Gravitational constant [pc (km/s)^2 / Msun], for e.g. sigma^2 ~ G M / R.
G_PC_KMS2_MSUN = 4.30091727e-3
#: Gravitational constant [pc^3 / (Msun yr^2)], gives times directly in yr.
G_PC3_MSUN_YR2 = 4.498502151469554e-15
#: Speed of light [pc/yr].
C_PC_YR = 0.30660139378555057


# =============================================================================
# 2. COLUMNS: the data contract
# =============================================================================
# Each step ADDS columns to the Catalogue it receives. All columns are listed
# here with unit, producer and meaning. To add a column, add it here first.
#
# Producers (one directory each in src/emricat/):
#     group1 -> group1_mbh/mbh.py              group2 -> group2_nsc/nsc.py
#     group3 -> group3_emri/emri.py            group4 -> group4_universe/universe.py (all random draws)
#     group5 -> group5_detection/detect.py (separate step, run on the EMRI lists)

# fmt: off
COLUMNS = {
    # name                 (unit,      producer,   description)
    # ---- one row per galaxy of a snapshot (Group 1) ------------------------
    "galaxy_id":          ("",        "group1",   "Row index of the MBH in the original model file"),
    "mbh_mass":           ("Msun",    "group1",   "Mass of the MBH"),
    "stellar_mass":       ("Msun",    "group1",   "Stellar mass of the host galaxy"),
    "halo_mass":          ("Msun",    "group1",   "Dark matter mass of the host (NaN if not provided)"),
    "number_density":     ("cMpc^-3", "group1",   "Comoving number density represented by the galaxy (1/V_box for simulations)"),
    "redshift":           ("",        "group1",   "Redshift of the snapshot"),
    # ---- one row per replica of a galaxy in the cosmic shell (Group 4) ----
    "replica_weight":     ("",        "group4",   "Real galaxies represented by this replica (1 in brute-force mode)"),
    "has_nsc":            ("",        "group4",   "1 if the replica hosts a nuclear star cluster (drawn from the occupation fraction)"),
    "nsc_mass":           ("Msun",    "group4",   "NSC mass: Group-2 median relation + drawn scatter (0 without NSC)"),
    "nsc_reff":           ("pc",      "group4",   "NSC effective radius: Group-2 median relation + drawn scatter"),
    "t_relax":            ("yr",      "group2",   "Relaxation time of the nucleus (sets the clock of the EMRI rate curve)"),
    "t_between_mergers":  ("yr",      "group4",   "Time between two major mergers, drawn from the Group-2 merger clock"),
    "t_since_merger":     ("yr",      "group4",   "Time since the last major merger (NSC reset), drawn in [0, t_between_mergers]"),
    "emri_rate_peak":     ("1/yr",    "group3",   "Peak EMRI rate of the Broggi+22 curve for this nucleus"),
    "t_emri_peak":        ("yr",      "group3",   "Time of the peak of the EMRI rate after the NSC reset"),
    "emri_rate":          ("1/yr",    "group4",   "Source-frame EMRI rate at t_since_merger"),
    "n_emri_expected":    ("",        "group4",   "Expected EMRIs in the mission: weight * rate * T_obs / (1+z)"),
    # ---- one row per EMRI (final list of Group 4, input of Group 5) --------
    "event_redshift":     ("",        "group4",   "Redshift of the EMRI, drawn uniformly in comoving volume inside the shell"),
    # ---- added by the detection step (Group 5) ----------------------------
    "luminosity_distance":("Mpc",     "group5",   "Luminosity distance of the EMRI"),
    "co_mass":            ("Msun",    "group5",   "Mass of the compact object spiralling into the MBH"),
    "snr":                ("",        "group5",   "LISA signal-to-noise ratio"),
    "detected":           ("",        "group5",   "1 if the EMRI passes the detection criterion"),
}
# fmt: on

#: Columns the MBH reader (Group 1) must provide.
REQUIRED_GALAXY_COLUMNS = ("galaxy_id", "mbh_mass", "stellar_mass", "number_density", "redshift")


def print_contract() -> None:
    """Print the data contract (``python -m emricat.core``)."""
    for name, (unit, producer, desc) in COLUMNS.items():
        print(f"{name:19s} [{unit:7s}] {producer:9s}  {desc}")


# =============================================================================
# 3. Catalogue: the data container
# =============================================================================
class Catalogue:
    """A table of numpy columns (all the same length) plus a metadata dict.

    >>> cat = Catalogue({"mbh_mass": m, "stellar_mass": ms}, meta={"model": "TNG100"})
    >>> cat["mbh_mass"]                  # a numpy array
    >>> cat["nsc_mass"] = m_nsc          # add a column (scalars are broadcast)
    >>> big = cat.select(cat["stellar_mass"] > 1e9)
    >>> cat.write_hdf5("file.h5", group="emris")
    """

    def __init__(self, columns: dict | None = None, meta: dict | None = None):
        self.columns: dict[str, np.ndarray] = {}
        self.meta: dict = dict(meta or {})
        for name, values in (columns or {}).items():
            self[name] = values

    def __len__(self) -> int:
        return len(next(iter(self.columns.values()))) if self.columns else 0

    def __contains__(self, name: str) -> bool:
        return name in self.columns

    def __getitem__(self, name: str) -> np.ndarray:
        return self.columns[name]

    def __setitem__(self, name: str, values) -> None:
        """Add or replace a column; warns if it is not declared in COLUMNS."""
        if name not in COLUMNS:
            warnings.warn(f"Column '{name}' is not declared in emricat/core.py COLUMNS.", stacklevel=2)
        arr = np.asarray(values)
        if arr.ndim == 0:
            arr = np.full(len(self), arr)
        if self.columns and len(arr) != len(self):
            raise ValueError(f"Column '{name}' has length {len(arr)}, catalogue has {len(self)}.")
        self.columns[name] = arr

    def __repr__(self) -> str:
        return f"Catalogue(n={len(self)}, columns={list(self.columns)})"

    def require(self, names, who: str = "") -> None:
        """Raise a clear error if any column in ``names`` is missing."""
        missing = [n for n in names if n not in self.columns]
        if missing:
            raise KeyError(f"{who}: missing columns {missing}; present: {list(self.columns)}")

    def select(self, rows) -> "Catalogue":
        """New Catalogue with the selected rows (boolean mask, index array or slice)."""
        return _trusted({k: v[rows] for k, v in self.columns.items()}, self.meta)

    def repeat(self, counts) -> "Catalogue":
        """New Catalogue where row i is repeated counts[i] times."""
        return _trusted({k: np.repeat(v, counts) for k, v in self.columns.items()}, self.meta)

    @staticmethod
    def concatenate(cats) -> "Catalogue":
        """Stack catalogues with the same columns (meta taken from the first)."""
        cats = [c for c in cats if len(c) > 0]
        if not cats:
            return Catalogue()
        return _trusted({k: np.concatenate([c[k] for c in cats]) for k in cats[0].columns}, cats[0].meta)

    def write_hdf5(self, path, group: str) -> None:
        """Write columns as datasets (with unit/description attributes) and meta as attributes."""
        with h5py.File(path, "a") as f:
            g = f.require_group(group)
            for k, v in self.meta.items():
                g.attrs[k] = v
            for name, arr in self.columns.items():
                ds = g.create_dataset(name, data=arr, compression="gzip")
                if name in COLUMNS:
                    ds.attrs["unit"], _, ds.attrs["description"] = COLUMNS[name]

    @classmethod
    def read_hdf5(cls, path, group: str) -> "Catalogue":
        """Inverse of :meth:`write_hdf5`."""
        with h5py.File(path, "r") as f:
            g = f[group]
            return _trusted({k: g[k][()] for k in g}, dict(g.attrs))


def _trusted(columns: dict, meta: dict) -> Catalogue:
    """Build a Catalogue from columns that are already checked (no warnings)."""
    cat = Catalogue(meta=meta)
    cat.columns = columns
    return cat


if __name__ == "__main__":
    print_contract()
