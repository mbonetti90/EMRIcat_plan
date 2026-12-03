"""
TOY versions of every ingredient.  ***NOT PHYSICS -- TESTING ONLY.***

They let the full chain run today, before the real prescriptions exist, to
test the code, the plots and the running time (``configs/mock.yaml``).
The numbers are rough placeholders. The real functions live in mbh.py,
nsc.py and emri.py; the toys are selected there with the name "toy".
"""

from __future__ import annotations

import numpy as np

from emricat.core import G_PC3_MSUN_YR2, GYR, Catalogue


# ---- Group 1: fake galaxies with MBHs in a box ------------------------------
def mock_snapshot(redshift: float, n_gal: int = 20_000, box_size_cmpc: float = 100.0) -> Catalogue:
    """Stellar masses 1e8-1e12 Msun with a declining mass function; M_bh ~ 1e-3 M_* (0.4 dex scatter)."""
    rng = np.random.default_rng(round(redshift * 1e6))  # same snapshot every time
    log_ms = rng.uniform(8.0, 12.0, size=4 * n_gal)
    keep = rng.uniform(size=log_ms.size) < 10 ** (-0.4 * (log_ms - 8.0)) * np.exp(-(10 ** (log_ms - 11.0)))
    log_ms = log_ms[keep][:n_gal]
    n = log_ms.size
    return Catalogue(
        {
            "galaxy_id": np.arange(n),
            "mbh_mass": 10 ** (log_ms - 3.0 + rng.normal(0.0, 0.4, size=n) - 0.1 * redshift),
            "stellar_mass": 10**log_ms,
            "halo_mass": 10 ** (log_ms + 1.5),
            "number_density": np.full(n, box_size_cmpc**-3.0),
            "redshift": np.full(n, float(redshift)),
        },
        meta={"SimulationName": "mock"},
    )


# ---- Group 2 ----------------------------------------------------------------
def toy_nsc_mass(stellar_mass):
    """M_NSC = 1e-3 M_*."""
    return 1e-3 * np.asarray(stellar_mass)


def toy_nsc_radius(nsc_mass):
    """R_eff = 3 pc (M_NSC / 1e6 Msun)^0.33."""
    return 3.0 * (np.asarray(nsc_mass) / 1e6) ** 0.33


def toy_relaxation_time(nsc_mass, nsc_reff, mbh_mass, m_star=1.0, ln_lambda=10.0):
    """Spitzer half-mass relaxation time [yr], ignoring the MBH:
    t_rh = 0.138 N^(1/2) r^(3/2) / (m^(1/2) G^(1/2) lnLambda),  N = M/m."""
    n_star = np.asarray(nsc_mass) / m_star
    return 0.138 * np.sqrt(n_star) * np.asarray(nsc_reff) ** 1.5 / (np.sqrt(m_star * G_PC3_MSUN_YR2) * ln_lambda)


def toy_merger_interval(stellar_mass, redshift, u):
    """Merger clock: quantiles of an exponential distribution with mean 2 Gyr / (1+z)^1.2 (rough slide-10 trend)."""
    return -2.0 * GYR / (1.0 + np.asarray(redshift)) ** 1.2 * np.log1p(-np.asarray(u))


# ---- Group 3 ----------------------------------------------------------------
def toy_rate_curve(x):
    """f(x = t/t_E) with f(1) = 1: rises as x e^(1-x), then declines as x^-0.6."""
    x = np.asarray(x, dtype=float)
    return np.where(x < 1.0, x * np.exp(1.0 - x), np.maximum(x, 1.0) ** -0.6)


def toy_rate_normalization(mbh_mass, nsc_mass, nsc_reff, t_relax):
    """Peak rate 3e-7 /yr (M_bh/1e6)^-0.19 (Babak+17-like); peak time t_relax / 20 (slide 7)."""
    return 3e-7 * (np.asarray(mbh_mass) / 1e6) ** -0.19, np.asarray(t_relax) / 20.0
