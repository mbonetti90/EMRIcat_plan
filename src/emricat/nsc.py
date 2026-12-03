"""
GROUP 2 -- Nuclear star clusters (Step 2, slides 5-6).

This file contains the PHYSICAL RELATIONS only, as plain functions of numpy
arrays. No random numbers here: the random draws (nucleus or not, scatter
around the relations) are made in universe.py, for every replica.

What Group 2 provides
---------------------
* occupation fraction  f_nuc(M_*)          -> probability that a galaxy is nucleated
* median NSC mass       M_NSC(M_*)          [Msun]
* median NSC radius     R_eff(M_NSC)        [pc]
* relaxation time       t_relax(M_NSC, R_eff, M_bh)  [yr]
* the scatter of the mass and radius relations [dex] -> set in the config
  (``nsc.mass_scatter_dex``, ``nsc.radius_scatter_dex``)

Choices so far
--------------
* Mass:   Hoyer+23, single power law at all masses (baseline).
          Scott & Graham 13, Neumayer+20, Pechetti+20 kept for comparison (slide 5 plot).
* Radius: Pechetti+20, R_eff ~ M_NSC^0.33.
* Occupation, two cases (slide 6): "all" galaxies nucleated, or the Local
  Volume nucleation fraction (Hoyer+21 single logistic, or the double-logistic
  refit with a high-mass cutoff).
Parts of this are already coded by R. Caleno and T. Zana: port them here.

How to fill a function
----------------------
Keep the signature. Put the literature values as keyword defaults, citing the
paper and equation. Inputs and outputs in Msun, pc, yr (see core.py).
Relations are easiest written as  log10 Y = a + b (log10 X - x0).
"""

from __future__ import annotations

import numpy as np

from emricat import mock


# =============================================================================
# Occupation fraction  f_nuc(M_*)  in [0, 1]
# =============================================================================
def occupation_all(stellar_mass):
    """Every galaxy hosts an NSC."""
    return np.ones_like(np.asarray(stellar_mass, dtype=float))


def occupation_hoyer21(stellar_mass, kappa=1.40, log_m50=8.63):
    """Single logistic of Hoyer+21 (MNRAS 507, 3246), parameters from slide 6.

    Expected form (CHECK the paper):  f = 1 / (1 + exp[-kappa (log10 M_* - log_m50)])
    """
    raise NotImplementedError("Group 2: occupation_hoyer21")


def occupation_double_logistic(stellar_mass, kappa=1.28, log_m50=8.65, kappa_c=1.71, log_mc=10.96):
    """Rising logistic times a high-mass cutoff (E. Bortolas' refit, slide 6).

    Take the exact functional form from the fit script. A natural guess is
        f = 1/(1+exp[-kappa (x - log_m50)]) * 1/(1+exp[kappa_c (x - log_mc)]),  x = log10 M_*
    """
    raise NotImplementedError("Group 2: occupation_double_logistic")


# =============================================================================
# Median NSC mass  M_NSC(M_*)  [Msun]
# =============================================================================
def nsc_mass_hoyer23(stellar_mass):
    """Hoyer+23 single power law (BASELINE). Give equation, slope, normalisation and
    the intrinsic scatter (to be used as ``nsc.mass_scatter_dex``)."""
    raise NotImplementedError("Group 2: nsc_mass_hoyer23")


def nsc_mass_neumayer20(stellar_mass):
    """Neumayer, Seth & Boeker 2020 (comparison only)."""
    raise NotImplementedError("Group 2: nsc_mass_neumayer20")


def nsc_mass_scott13(stellar_mass):
    """Scott & Graham 2013 (comparison only)."""
    raise NotImplementedError("Group 2: nsc_mass_scott13")


def nsc_mass_pechetti20(stellar_mass):
    """Pechetti+20 M_NSC(M_*) (comparison only)."""
    raise NotImplementedError("Group 2: nsc_mass_pechetti20")


# =============================================================================
# Median NSC radius  R_eff(M_NSC)  [pc]
# =============================================================================
def nsc_radius_pechetti20(nsc_mass):
    """Pechetti+20: R_eff proportional to M_NSC^0.33 (BASELINE).
    Slide 5 quotes "about 2 pc at 1e8 Msun": double-check the normalisation."""
    raise NotImplementedError("Group 2: nsc_radius_pechetti20")


# =============================================================================
# Relaxation time of the nucleus  [yr]
# =============================================================================
# It sets the clock of the Broggi+22 EMRI curve (the peak comes at ~ t_relax/20,
# slide 7), so its DEFINITION MUST MATCH the one used by Broggi+22. Agree on it
# with Group 3.
#
#   half-mass:  t_rh = 0.138 N^(1/2) r_h^(3/2) / (m_*^(1/2) G^(1/2) lnLambda),  N = M_NSC / m_*
#   local:      t_r  = 0.34 sigma^3 / (G^2 m_* rho lnLambda)
# Use core.G_PC3_MSUN_YR2 to get the result directly in yr.
def relaxation_half_mass(nsc_mass, nsc_reff, mbh_mass, m_star=1.0, ln_lambda=None):
    """Half-mass relaxation time of the NSC [yr]. Note r_h vs R_eff (projected) and the
    choice of ln Lambda. See mock.toy_relaxation_time for a minimal version."""
    raise NotImplementedError("Group 2: relaxation_half_mass")


def relaxation_influence_radius(nsc_mass, nsc_reff, mbh_mass, m_star=1.0):
    """Relaxation time at the MBH influence radius [yr]. Needs a density profile
    (e.g. Dehnen) with the given mass and R_eff."""
    raise NotImplementedError("Group 2: relaxation_influence_radius")


# =============================================================================
# Available choices: config key -> function.  "toy" = mock.py, TESTING ONLY.
# =============================================================================
OCCUPATION = {"all": occupation_all, "hoyer21": occupation_hoyer21, "double_logistic": occupation_double_logistic}
NSC_MASS = {
    "hoyer23": nsc_mass_hoyer23,
    "neumayer20": nsc_mass_neumayer20,
    "scott13": nsc_mass_scott13,
    "pechetti20": nsc_mass_pechetti20,
    "toy": mock.toy_nsc_mass,
}
NSC_RADIUS = {"pechetti20": nsc_radius_pechetti20, "toy": mock.toy_nsc_radius}
RELAXATION = {"half_mass": relaxation_half_mass, "influence_radius": relaxation_influence_radius, "toy": mock.toy_relaxation_time}
