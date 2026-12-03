"""
GROUP 3 -- EMRI rate over time and merger clock (Step 3, slides 7-10).

This file contains the PHYSICAL INGREDIENTS only. No random numbers here:
the random draws (time between mergers, time since the last merger) are made
in universe.py, for every replica.

The time-dependent EMRI rate (Broggi+22, MNRAS 514, 3270)
--------------------------------------------------------
After a major merger the nucleus is reset (t = 0); the EMRI rate rises, peaks
at t_E and slowly declines. In units of the peak, all nuclei follow the same
curve (Fig. 6):

    Gamma(t) = Gamma_hat_E * f(t / t_E),        f(1) = 1,   t_E ~ t_relax / 20

Group 3 provides
* f(x)                          the dimensionless curve      -> RATE_CURVE
* Gamma_hat_E, t_E per nucleus  peak rate [1/yr], peak time [yr] -> RATE_NORMALIZATION
* the distribution of the time between major mergers, as a function of
  stellar mass and redshift (A. Trinca, from merger trees)   -> MERGER_CLOCK

Only two-body relaxation is considered (slide 2).

Open questions for Group 3
--------------------------
* Beyond the table (t/t_E > ~10) the curve must be extrapolated: power law,
  constant or zero? (``tail`` option of ``broggi22_curve``.)
* Inspection paradox: the merger interval that contains a random observation
  time is longer, on average, than a typical interval (its distribution is
  Delta_t p(Delta_t) / <Delta_t>). Decide whether the merger-tree distribution
  should be length-weighted before it is used here.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from emricat import mock

DATA_DIR = Path(__file__).resolve().parent / "data"


# =============================================================================
# Dimensionless rate curve f(x = t / t_E)
# =============================================================================
def broggi22_curve(path=DATA_DIR / "broggi22_fig6_emri.txt", tail: str = "powerlaw", n_tail: int = 10):
    """Load Broggi+22 Fig. 6 and return the function f(x).

    The table (reproduced by B. Sersante and D. Mancieri) must be committed as
    ``src/emricat/data/broggi22_fig6_emri.txt``, two columns: x = t/t_E, f = Gamma/Gamma_hat.

    tail : what to do beyond the last tabulated x
        "powerlaw" (slope of the last ``n_tail`` points), "constant" or "zero".
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Group 3: commit the Broggi+22 Fig. 6 table as {path}")
    x_tab, f_tab = np.loadtxt(path, unpack=True)
    slope = np.polyfit(np.log(x_tab[-n_tail:]), np.log(f_tab[-n_tail:]), 1)[0]
    tail_value = {"powerlaw": None, "constant": f_tab[-1], "zero": 0.0}[tail]

    def f(x):
        x = np.asarray(x, dtype=float)
        inside = np.interp(x, np.r_[0.0, x_tab], np.r_[0.0, f_tab])  # linear rise from f(0) = 0
        beyond = f_tab[-1] * (np.maximum(x, x_tab[-1]) / x_tab[-1]) ** slope if tail_value is None else tail_value
        return np.where(x > x_tab[-1], beyond, np.where(x < 0, 0.0, inside))

    return f


# =============================================================================
# Peak rate and peak time of each nucleus
# =============================================================================
def normalization_broggi22(mbh_mass, nsc_mass, nsc_reff, t_relax):
    """Return (Gamma_hat_E [1/yr], t_E [yr]) for each nucleus.

    TODO (Group 3):
    * scaling of the peak rate with the MBH and nucleus properties (Broggi+22);
    * check: Milky-Way-like MBH (4e6 Msun) peak rate ~1e-7 /yr (slide 8);
    * t_E ~ t_relax / 20 (slide 7): confirm the factor.
    """
    raise NotImplementedError("Group 3: normalization_broggi22")


# =============================================================================
# Merger clock: time between two major mergers
# =============================================================================
# Interface: a QUANTILE function (inverse cumulative distribution).
#     merger_interval(stellar_mass, redshift, u) -> Delta_t [yr]
# where u in (0, 1) are uniform random numbers drawn in universe.py.
# For a tabulated distribution: interpolate its inverse CDF at u.
def merger_interval_trees(stellar_mass, redshift, u, table_path: str = ""):
    """Quantiles of the time between major mergers from merger trees (A. Trinca). BASELINE.

    Plan: a pre-computed table (in src/emricat/data/) of the cumulative
    distribution of Delta_t in bins of (log M_*, z, mass ratio); interpolate
    its inverse at u for each replica (vectorised over the bins).
    Expected trend (slide 10): <Delta_t> ~ 2 Gyr at z = 0, ~0.5 Gyr at z ~ 2.
    """
    raise NotImplementedError("Group 3: merger_interval_trees")


# =============================================================================
# Available choices: config key -> function.  "toy" = mock.py, TESTING ONLY.
# =============================================================================
RATE_CURVE = {"broggi22": broggi22_curve, "toy": lambda: mock.toy_rate_curve}  # values return f(x)
RATE_NORMALIZATION = {"broggi22": normalization_broggi22, "toy": mock.toy_rate_normalization}
MERGER_CLOCK = {"merger_trees": merger_interval_trees, "toy": mock.toy_merger_interval}
