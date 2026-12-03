"""
GROUP 1 -- MBH population and host galaxies (Step 1, slide 4).

Reads one snapshot of an MBH population model and returns a Catalogue with
one row per MBH and the columns ``core.REQUIRED_GALAXY_COLUMNS``:

    galaxy_id, mbh_mass [Msun], stellar_mass [Msun], number_density [cMpc^-3], redshift
    (+ halo_mass [Msun], NaN when not available)

Remember (slide 4): galaxies cannot be followed between snapshots, so each
snapshot is an independent population. Nothing downstream links snapshots.

Open items for Group 1
----------------------
* Denser snapshots (every 50-100 Myr) from the model owners.
* Per model: stellar-mass definition, resolution cuts
  (``population.min_stellar_mass`` / ``min_mbh_mass`` in the config), and what
  to do with galaxies hosting several MBHs (each MBH is one row in MBHcat v2.1).
"""

from __future__ import annotations

import warnings
from pathlib import Path

import h5py
import numpy as np

from emricat import mock
from emricat.core import REQUIRED_GALAXY_COLUMNS, Catalogue


# Every reader has the same two methods:
#     available_redshifts() -> sorted array of snapshot redshifts
#     read_snapshot(z)      -> Catalogue with the columns listed above
# A model in another format needs a new class with these methods, added to READERS.


class MBHcatReader:
    """Reader for MBHcat catalogues, format v2.1.

    The format is defined in ``src/hdf5_MBHcat_catalog_v2.1.py`` (``write_hdf5``).
    One file per model. The part used here::

        /Header                       attrs: SimulationName, HubbleConstant, OmegaMatter, BoxSize, ...
        /AllBHs/Z<z:011.8f>/          one group per snapshot, e.g. "Z01.00312000"
            BlackHoles/Mass           [Msun]
            BlackHoles/NumberDensity  [Mpc^-3]  (1/V_box for simulations, weight for SAMs)
            Galaxies/StellarMass      [Msun]
            Galaxies/DarkMatterMass   [Msun]    optional -> halo_mass

    v2.1 is already in Msun and Mpc (no little h): no unit conversion needed.
    """

    def __init__(self, path: str, **params):
        self.path = Path(path)

    def _groups(self) -> dict[float, str]:
        """Map snapshot redshift -> group name inside /AllBHs."""
        if not self.path.is_file():
            raise FileNotFoundError(f"MBHcat file not found: {self.path} (set population.path in the config).")
        with h5py.File(self.path, "r") as f:
            return {float(name[1:]): name for name in f["AllBHs"]}

    def available_redshifts(self) -> np.ndarray:
        return np.sort(list(self._groups()))

    def read_snapshot(self, redshift: float) -> Catalogue:
        groups = self._groups()
        z = min(groups, key=lambda zz: abs(zz - redshift))
        if abs(z - redshift) > 1e-6:
            raise KeyError(f"No snapshot at z={redshift} in {self.path}; available: {sorted(groups)}")

        with h5py.File(self.path, "r") as f:
            g = f["AllBHs"][groups[z]]
            mbh = g["BlackHoles/Mass"][()].astype(float)
            density = g["BlackHoles/NumberDensity"][()].astype(float)
            mstar = g["Galaxies/StellarMass"][()].astype(float)
            mhalo = g["Galaxies/DarkMatterMass"][()].astype(float) if "DarkMatterMass" in g["Galaxies"] else np.full(mbh.size, np.nan)
            meta = {k: v for k, v in f["Header"].attrs.items() if k in ("SimulationName", "HubbleConstant", "OmegaMatter", "OmegaLambda", "BoxSize")}

        # Drop unusable rows: no MBH mass, no host mass, or no weight.
        ok = np.isfinite(mbh * mstar * density) & (mbh > 0) & (mstar > 0) & (density > 0)
        if not ok.all():
            warnings.warn(f"{self.path.name} z={z}: dropped {(~ok).sum()} rows with non-positive/NaN values.")

        return Catalogue(
            {
                "galaxy_id": np.flatnonzero(ok),
                "mbh_mass": mbh[ok],
                "stellar_mass": mstar[ok],
                "halo_mass": mhalo[ok],
                "number_density": density[ok],
                "redshift": np.full(ok.sum(), z),
            },
            meta=meta,
        )


class MockReader:
    """Synthetic population from ``mock.mock_snapshot``. TESTING ONLY.

    params: ``redshifts`` (list), ``n_gal`` (int), ``box_size_cmpc`` (float).
    """

    def __init__(self, path: str = "", redshifts=(0.1, 0.5, 1.0, 2.0, 3.0), n_gal: int = 20_000, box_size_cmpc: float = 100.0):
        self.redshifts, self.n_gal, self.box = redshifts, n_gal, box_size_cmpc

    def available_redshifts(self) -> np.ndarray:
        return np.sort(np.asarray(self.redshifts, dtype=float))

    def read_snapshot(self, redshift: float) -> Catalogue:
        return mock.mock_snapshot(redshift, self.n_gal, self.box)


#: Config key ``population.reader`` -> reader class.
READERS = {"mbhcat": MBHcatReader, "mock": MockReader}


def get_reader(cfg_population):
    """The reader chosen in the config (``population.reader``)."""
    if cfg_population.reader not in READERS:
        raise KeyError(f"Unknown population.reader '{cfg_population.reader}'; available: {sorted(READERS)}")
    return READERS[cfg_population.reader](cfg_population.path, **cfg_population.params)


def read_galaxies(reader, redshift: float, cfg_population) -> Catalogue:
    """Read one snapshot, check it, apply the resolution cuts of the config."""
    cat = reader.read_snapshot(redshift)
    cat.require(REQUIRED_GALAXY_COLUMNS, who="mbh.read_galaxies")
    for col in ("mbh_mass", "stellar_mass"):  # catches the classic log10 / 1e10 Msun mistakes
        if len(cat) and np.median(cat[col]) < 100:
            raise ValueError(f"{col}: median {np.median(cat[col]):.3g} looks like log10(M), expected linear Msun.")
    keep = (cat["stellar_mass"] >= cfg_population.min_stellar_mass) & (cat["mbh_mass"] >= cfg_population.min_mbh_mass)
    return cat.select(keep)
