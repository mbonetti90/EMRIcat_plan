"""
GROUP 4 -- Fill the Universe and draw the EMRIs (Steps 4-5, slides 12-14).

This is the only file where RANDOM NUMBERS are drawn. Starting from the
galaxies of one snapshot, it produces the list of EMRIs that LISA would see
from the corresponding shell of the Universe: one row per EMRI. Those lists
(one per model) are the input of the detection step (Group 5, group5_detection/detect.py).

What happens for each snapshot
------------------------------
Step 4 (slides 12-13): the snapshot represents a comoving shell around LISA,
of volume Delta V_c. Each simulated galaxy i stands for

    N_i = n_i * Delta V_c          n_i = number density (1/V_box for simulations)

real galaxies, its "replicas". On average this reproduces a light cone.

Step 5 (slide 14): every replica gets its own random draws

    1. nucleus or not          Bernoulli(f_nuc(M_*))                 f_nuc from nsc.py
    2. NSC mass and radius     median relation x 10^N(0, scatter)    relations from nsc.py
                               -> relaxation time                    nsc.py
    3. time between mergers    Delta_t from the merger clock         nsc.py
    4. time since last merger  t ~ U(0, Delta_t) -> rate Gamma(t)    curve from emri.py
    5. expected EMRIs          lambda = Gamma T_obs / (1+z)          (clocks at z tick slower)
    6. observed EMRIs          n ~ Poisson(lambda)  (usually 0, rarely 1)

Replicas with n > 0 become EMRIs and get a redshift drawn inside the shell.

Computational cost (to be assessed)
-----------------------------------
Brute force is one row per replica: ~1e3-1e5 replicas per galaxy (slide 12),
up to ~1e11-1e12 rows per model (see scripts/estimate_cost.py). Replicas are
processed in chunks of ``run.chunk_size`` to bound memory.
Cheaper option: ``universe.max_replicas_per_galaxy: K`` simulates at most K
replicas per galaxy, each standing for w = N_i/K real galaxies
(``replica_weight``), and uses lambda = w Gamma T_obs/(1+z). The expected
number of EMRIs is unchanged; the w galaxies only share the same NSC and
merger draw, a second-order effect since lambda << 1. Validate K against the
brute force (K = None) on one snapshot.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from astropy import cosmology as _astropy_cosmology
from astropy import units as u

from emricat.core import C_PC_YR, GYR, MPC, Catalogue
from emricat.group2_nsc import nsc
from emricat.group3_emri import emri

# =============================================================================
# Cosmology (plain numbers in cMpc and yr)
# =============================================================================
# NOTE: each model was run with its own cosmology (stored in the MBHcat header).
# Using Planck18 for the shells is a few-% effect; to be discussed.
COSMOLOGY = _astropy_cosmology.Planck18


def comoving_distance(z):
    """Comoving distance [cMpc]."""
    return np.asarray(COSMOLOGY.comoving_distance(z).to_value(u.Mpc))


def cosmic_time(z):
    """Age of the Universe at redshift z [yr]."""
    return np.asarray(COSMOLOGY.age(z).to_value(u.Gyr)) * GYR


def redshift_at_cosmic_time(t):
    """Inverse of cosmic_time, for a scalar t [yr]."""
    return float(_astropy_cosmology.z_at_value(COSMOLOGY.age, t / GYR * u.Gyr).value)


def shell_volume(z_lo, z_hi):
    """Full-sky comoving volume between two redshifts [cMpc^3]."""
    v = COSMOLOGY.comoving_volume([z_lo, z_hi]).to_value(u.Mpc**3)
    return float(v[1] - v[0])


def shell_volume_thin(z, dt):
    """Thin-shell approximation of slide 13: dV_c = 4 pi D_c^2 c (1+z) dt  [cMpc^3]."""
    return float(4 * np.pi * comoving_distance(z) ** 2 * (1 + z) * C_PC_YR * dt / MPC)


def sample_redshift_in_shell(z_lo, z_hi, n, rng):
    """n redshifts uniformly distributed in comoving volume between z_lo and z_hi."""
    zg = np.linspace(z_lo, z_hi, 200)
    vg = COSMOLOGY.comoving_volume(zg).to_value(u.Mpc**3)
    return np.interp(rng.uniform(size=n), (vg - vg[0]) / (vg[-1] - vg[0]), zg)


# =============================================================================
# Shells: the slice of the Universe represented by each snapshot
# =============================================================================
@dataclass
class Shell:
    index: int  # position of the snapshot in the list
    z: float  # snapshot redshift
    z_lo: float  # shell edges
    z_hi: float
    volume: float  # full-sky comoving volume [cMpc^3]


def make_shells(redshifts, shell_dt=None) -> list[Shell]:
    """One Shell per snapshot.

    shell_dt [yr] given: the shell spans t(z) -/+ shell_dt/2 (slide 13). Correct only
        when snapshots are ~shell_dt apart (otherwise shells leave gaps).
    shell_dt None: shells extend to the midpoints between snapshots, so they
        tile the redshift range with no gaps.
    """
    z = np.sort(np.asarray(redshifts, dtype=float))
    if shell_dt is None:
        mid = 0.5 * (z[1:] + z[:-1])
        lo = np.r_[max(0.0, 2 * z[0] - mid[0]), mid]
        hi = np.r_[mid, 2 * z[-1] - mid[-1]]
    else:
        t, t_now = cosmic_time(z), float(cosmic_time(0.0))
        lo = [0.0 if ti + shell_dt / 2 >= t_now else redshift_at_cosmic_time(ti + shell_dt / 2) for ti in t]
        hi = [redshift_at_cosmic_time(ti - shell_dt / 2) for ti in t]
    return [Shell(i, float(z[i]), float(lo[i]), float(hi[i]), shell_volume(lo[i], hi[i])) for i in range(len(z))]


# =============================================================================
# Step 4: replicas
# =============================================================================
def draw_replica_counts(galaxies: Catalogue, shell: Shell, rng, max_per_galaxy=None):
    """Number of replicas to simulate per galaxy, and the weight of each replica.

    N_i = n_i * Delta V_c is not an integer: the number of real galaxies is
    drawn as Poisson(N_i). With ``max_per_galaxy = K`` at most K are simulated,
    each with weight N_real / K.
    """
    n_real = rng.poisson(galaxies["number_density"] * shell.volume)
    if max_per_galaxy is None:
        return n_real, np.ones(len(n_real))
    n_sim = np.minimum(n_real, max_per_galaxy)
    return n_sim, np.where(n_sim > 0, n_real / np.maximum(n_sim, 1), 0.0)


def replica_chunks(galaxies: Catalogue, n_sim, weight, chunk_size: int):
    """Yield the replicas in chunks of at most chunk_size rows.

    Replica r belongs to galaxy g = searchsorted(cumsum(n_sim), r, side="right"),
    so even a galaxy with more replicas than chunk_size is split correctly.
    """
    ends = np.cumsum(n_sim)
    total = int(ends[-1]) if len(ends) else 0
    for start in range(0, total, chunk_size):
        g = np.searchsorted(ends, np.arange(start, min(start + chunk_size, total)), side="right")
        chunk = galaxies.select(g)
        chunk["replica_weight"] = weight[g]
        yield chunk


# =============================================================================
# Step 5: random draws for every replica
# =============================================================================
def _pick(table: dict, name: str, option: str):
    """table[name] with a readable error listing the valid names."""
    if name not in table:
        raise KeyError(f"Unknown {option} '{name}'; available: {sorted(table)}")
    return table[name]


def _lognormal(median, scatter_dex, rng):
    """median x 10^N(0, scatter_dex): log-normal scatter that keeps the median."""
    return median * 10 ** rng.normal(0.0, scatter_dex, size=np.shape(median)) if scatter_dex > 0 else median


def draw_nuclei(rep: Catalogue, cfg_nsc, rng) -> None:
    """Draws 1-2: nucleus or not, NSC mass and radius; then the relaxation time."""
    f_nuc = _pick(nsc.OCCUPATION, cfg_nsc.occupation, "nsc.occupation")(rep["stellar_mass"])
    has = rng.uniform(size=len(rep)) < f_nuc

    m_nsc, r_eff, t_relax = np.zeros(len(rep)), np.full(len(rep), np.nan), np.full(len(rep), np.nan)
    if has.any():
        median_mass = _pick(nsc.NSC_MASS, cfg_nsc.mass_relation, "nsc.mass_relation")(rep["stellar_mass"][has])
        m_nsc[has] = _lognormal(median_mass, cfg_nsc.mass_scatter_dex, rng)
        median_radius = _pick(nsc.NSC_RADIUS, cfg_nsc.radius_relation, "nsc.radius_relation")(m_nsc[has])
        r_eff[has] = _lognormal(median_radius, cfg_nsc.radius_scatter_dex, rng)
        t_relax[has] = _pick(nsc.RELAXATION, cfg_nsc.relaxation, "nsc.relaxation")(m_nsc[has], r_eff[has], rep["mbh_mass"][has])

    rep["has_nsc"] = has.astype(np.int8)
    rep["nsc_mass"], rep["nsc_reff"], rep["t_relax"] = m_nsc, r_eff, t_relax


@lru_cache(maxsize=None)
def _rate_curve(name: str):
    return _pick(emri.RATE_CURVE, name, "emri.rate_curve")()  # loaded once per run


def draw_emri_rates(rep: Catalogue, cfg, age: float, rng) -> None:
    """Draws 3-4: time between mergers, time since the last merger, EMRI rate at that time.

    The time since the last merger is capped at the age of the Universe ``age`` [yr]
    (no major merger yet -> the NSC is as old as the galaxy). TO BE DISCUSSED.
    Replicas without a nucleus have zero rate (two-body relaxation only).
    """
    n = len(rep)
    clock = _pick(nsc.MERGER_CLOCK, cfg.nsc.merger_clock, "nsc.merger_clock")
    dt_merger = clock(rep["stellar_mass"], rep["redshift"], rng.uniform(size=n))
    t_since = np.minimum(rng.uniform(size=n) * dt_merger, age)

    has = rep["has_nsc"] == 1
    gamma_hat, t_peak, rate = np.zeros(n), np.full(n, np.nan), np.zeros(n)
    if has.any():
        norm = _pick(emri.RATE_NORMALIZATION, cfg.emri.rate_normalization, "emri.rate_normalization")
        gamma_hat[has], t_peak[has] = norm(rep["mbh_mass"][has], rep["nsc_mass"][has], rep["nsc_reff"][has], rep["t_relax"][has])
        rate[has] = gamma_hat[has] * _rate_curve(cfg.emri.rate_curve)(t_since[has] / t_peak[has])

    rep["t_between_mergers"], rep["t_since_merger"] = dt_merger, t_since
    rep["emri_rate_peak"], rep["t_emri_peak"], rep["emri_rate"] = gamma_hat, t_peak, rate


def draw_emris(rep: Catalogue, shell: Shell, t_obs: float, rng) -> Catalogue:
    """Draws 5-6: expected and Poisson-drawn EMRIs. Returns one row per EMRI."""
    lam = rep["replica_weight"] * rep["emri_rate"] * t_obs / (1.0 + shell.z)
    rep["n_emri_expected"] = lam
    n = rng.poisson(lam)
    emris = rep.select(n > 0).repeat(n[n > 0])
    emris["event_redshift"] = sample_redshift_in_shell(shell.z_lo, shell.z_hi, len(emris), rng)
    return emris


# =============================================================================
# One snapshot, start to end
# =============================================================================
def simulate_shell(galaxies: Catalogue, shell: Shell, cfg) -> tuple[Catalogue, dict]:
    """All random draws for one snapshot. Returns (EMRI list, summary of the shell).

    Random numbers come from ``numpy.random.default_rng([seed, shell, chunk])``:
    the same config always gives the same EMRIs.
    """
    t0 = time.perf_counter()
    n_sim, weight = draw_replica_counts(
        galaxies, shell, np.random.default_rng([cfg.run.seed, shell.index, 0]), cfg.universe.max_replicas_per_galaxy
    )
    age = float(cosmic_time(shell.z))

    emris, n_rep, expected = [], 0, 0.0
    for j, rep in enumerate(replica_chunks(galaxies, n_sim, weight, cfg.run.chunk_size)):
        rng = np.random.default_rng([cfg.run.seed, shell.index, j + 1])
        draw_nuclei(rep, cfg.nsc, rng)
        draw_emri_rates(rep, cfg, age, rng)
        emris.append(draw_emris(rep, shell, cfg.run.t_obs, rng))
        n_rep += len(rep)
        expected += float(rep["n_emri_expected"].sum())

    emris = Catalogue.concatenate(emris)
    summary = {
        "z": shell.z, "z_lo": shell.z_lo, "z_hi": shell.z_hi, "shell_volume": shell.volume,
        "n_galaxies": len(galaxies), "n_replicas": n_rep, "n_real_galaxies": float(np.sum(n_sim * weight)),
        "n_emri_expected": expected, "n_emri": len(emris), "cpu_seconds": time.perf_counter() - t0,
    }  # fmt: skip
    return emris, summary
