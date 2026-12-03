"""
GROUP 5 -- Detection: which of the EMRIs would LISA detect?

Groups 1-4 end with the list of EMRIs of each model (one row per EMRI). This
step runs separately, afterwards: it reads that list, gives every EMRI the source parameters the
signal-to-noise ratio (SNR) depends on, computes the SNR and applies the
detection criterion.

    input:   output/<model>_emris.h5      written by  python -m emricat.pipeline <config>
    output:  output/<model>_detected.h5   the same EMRIs + source parameters, snr, detected

Usage:
    python -m emricat.group5_detection.detect output/mock_emris.h5 --sources toy --snr toy
    python -m emricat.group5_detection.detect output/TNG100_emris.h5            # baseline choices

What Group 5 provides
---------------------
1. source parameters for every EMRI (function ``sources_baseline``):
   compact-object mass, MBH spin, eccentricity, inclination, sky position,
   plunge time within the mission, ... Random draws are allowed here: this
   step has its own random seed (``--seed``).
2. the SNR of every EMRI (function ``snr_fitting_formula``), e.g. a fitting
   formula in MBH mass, spin and luminosity distance, calibrated on full
   waveforms (FastEMRIWaveforms) for a subsample.
3. the detection threshold (``--threshold``, SNR >= 20 is a common choice).

Same conventions as EMRIcat: functions of numpy arrays; units Msun, Mpc, yr;
alternatives by name in the dictionaries at the bottom; new columns declared
in COLUMNS in src/emricat/core.py; "toy" versions are for testing only.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from astropy import units as u

from emricat.core import Catalogue
from emricat.group4_universe.universe import COSMOLOGY


def luminosity_distance(z):
    """Luminosity distance [Mpc] (same cosmology as the EMRIcat shells)."""
    return np.asarray(COSMOLOGY.luminosity_distance(z).to_value(u.Mpc))


# =============================================================================
# 1. Source parameters of every EMRI
# =============================================================================
def sources_baseline(emris: Catalogue, rng) -> None:
    """Add the source parameters the SNR needs, one value per EMRI.

    TODO (Group 5):
    * choose the parameters and their distributions (CO mass, MBH spin,
      eccentricity at plunge, inclination, sky position, plunge time, ...);
    * declare every new column in COLUMNS in src/emricat/core.py.
    """
    raise NotImplementedError("Group 5: sources_baseline")


def sources_toy(emris: Catalogue, rng) -> None:
    """TOY: every compact object is a 10 Msun black hole."""
    emris["co_mass"] = np.full(len(emris), 10.0)


# =============================================================================
# 2. Signal-to-noise ratio
# =============================================================================
def snr_fitting_formula(emris: Catalogue) -> np.ndarray:
    """SNR of every EMRI from a fitting formula (BASELINE).

    Available columns: mbh_mass [Msun], event_redshift, luminosity_distance [Mpc],
    co_mass [Msun] and whatever sources_baseline adds.

    TODO (Group 5): choose the formula (e.g. Babak+17-like) and give its reference.
    """
    raise NotImplementedError("Group 5: snr_fitting_formula")


def snr_toy(emris: Catalogue) -> np.ndarray:
    """TOY: SNR = 100 (1 Gpc / D_L) exp[-(log10 M_bh - 5.7)^2 / 2] (CO mass ignored). NOT PHYSICS."""
    log_m = np.log10(emris["mbh_mass"])
    return 100.0 * (1e3 / emris["luminosity_distance"]) * np.exp(-0.5 * (log_m - 5.7) ** 2)


# =============================================================================
# Available choices: name -> function.  "toy" = TESTING ONLY.
# =============================================================================
SOURCES = {"baseline": sources_baseline, "toy": sources_toy}
SNR = {"fitting_formula": snr_fitting_formula, "toy": snr_toy}


# =============================================================================
# 3. The detection step, start to end
# =============================================================================
def detect(emris: Catalogue, sources: str = "baseline", snr: str = "fitting_formula", threshold: float = 20.0, seed: int = 12345) -> Catalogue:
    """Add luminosity_distance, the source parameters, snr and detected to the EMRI list (in place)."""
    emris["luminosity_distance"] = luminosity_distance(emris["event_redshift"])
    SOURCES[sources](emris, np.random.default_rng(seed))
    emris["snr"] = SNR[snr](emris)
    emris["detected"] = (emris["snr"] >= threshold).astype(np.int8)
    emris.meta.update({"sources": sources, "snr_model": snr, "snr_threshold": threshold, "detection_seed": seed})
    return emris


def main(argv=None):
    p = argparse.ArgumentParser(description="Detection step: SNR and detection criterion for EMRIcat EMRI lists.")
    p.add_argument("files", nargs="+", help="EMRI lists written by emricat.pipeline (output/<model>_emris.h5)")
    p.add_argument("--sources", default="baseline", choices=sorted(SOURCES))
    p.add_argument("--snr", default="fitting_formula", choices=sorted(SNR))
    p.add_argument("--threshold", type=float, default=20.0, help="minimum SNR for a detection")
    p.add_argument("--seed", type=int, default=12345)
    a = p.parse_args(argv)

    for path in map(Path, a.files):
        emris = Catalogue.read_hdf5(path, "emris")
        if len(emris) == 0:
            print(f"{path.name}: no EMRIs, skipped")
            continue
        detect(emris, a.sources, a.snr, a.threshold, a.seed)
        out = path.with_name(path.name.removesuffix(".h5").removesuffix("_emris") + "_detected.h5")
        out.unlink(missing_ok=True)
        emris.write_hdf5(out, "emris")
        print(f"{path.name}: {int(emris['detected'].sum())} of {len(emris)} EMRIs detected -> {out}")


if __name__ == "__main__":
    main()
