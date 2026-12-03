"""
Common plotting for EMRIcat: one style, one colour per model, standard plots.

    from emricat import plotting
    plotting.use_style()                                   # once per script/notebook
    ax = plotting.mass_function({"TNG100": cat})           # every function returns its axes
    plotting.savefig(ax.figure, "mbh_mass_function")       # -> figures/*.pdf and *.png

Conventions
-----------
* Functions take an optional ``ax`` (to build multi-panel figures) and return it.
* Model comparisons take a dict ``{model_name: Catalogue}``. A model keeps the
  same colour in every figure (``MODEL_COLORS``; add new models there).
* Masses are shown as log10(M / Msun), rates in 1/yr.
* Add the plots your group needs in the corresponding section below.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from emricat.group2_nsc import nsc
from emricat.group3_emri import emri

# =============================================================================
# Style
# =============================================================================
#: Colour-blind-checked categorical palette, used in this order.
PALETTE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
MODEL_COLORS = {
    "TNG50": PALETTE[0], "TNG100": PALETTE[1], "TNG300": PALETTE[2], "Horizon-AGN": PALETTE[3],
    "SIMBA": PALETTE[4], "L-Galaxies": PALETTE[5], "BACH": PALETTE[6], "mock": "#7f7f7f",
}  # fmt: skip


def use_style() -> None:
    """Activate the common matplotlib style (emricat.mplstyle)."""
    plt.style.use(str(Path(__file__).with_name("emricat.mplstyle")))


def model_color(name: str) -> str:
    """Fixed colour of a model (unknown models take the next free palette colour)."""
    if name not in MODEL_COLORS:
        free = [c for c in PALETTE if c not in MODEL_COLORS.values()]
        MODEL_COLORS[name] = free[0] if free else "black"
    return MODEL_COLORS[name]


def savefig(fig, name: str, outdir="figures") -> None:
    """Save as <outdir>/<name>.pdf (papers) and .png (slides)."""
    Path(outdir).mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(Path(outdir) / f"{name}.{ext}")


def _axes(ax):
    return ax if ax is not None else plt.subplots()[1]


def _log(x):
    """log10 with non-positive values -> NaN."""
    x = np.asarray(x, dtype=float)
    return np.log10(np.where(x > 0, x, np.nan))


def _running_quantiles(x, y, bins, q=(0.16, 0.5, 0.84)):
    """Quantiles of y in bins of x (bins with < 5 points are NaN)."""
    idx = np.digitize(x, bins) - 1
    out = np.full((len(q), len(bins) - 1), np.nan)
    for i in range(len(bins) - 1):
        yi = y[(idx == i) & np.isfinite(y)]
        if yi.size >= 5:
            out[:, i] = np.quantile(yi, q)
    return 0.5 * (bins[1:] + bins[:-1]), out


def _median_band(ax, x, y, bins, name):
    xc, (lo, med, hi) = _running_quantiles(x, y, bins)
    ax.plot(xc, med, color=model_color(name), label=name)
    ax.fill_between(xc, lo, hi, color=model_color(name), alpha=0.2, lw=0)


# =============================================================================
# Group 1: MBH populations (one row per galaxy, weighted by number_density)
# =============================================================================
def mass_function(cats: dict, column="mbh_mass", bins=np.arange(4, 12.6, 0.25), ax=None):
    """Mass function dn/dlog10M [cMpc^-3 dex^-1] of each model."""
    ax = _axes(ax)
    for name, cat in cats.items():
        phi, _ = np.histogram(_log(cat[column]), bins=bins, weights=cat["number_density"])
        phi = phi / np.diff(bins)
        ax.plot(0.5 * (bins[1:] + bins[:-1])[phi > 0], phi[phi > 0], color=model_color(name), label=name)
    ax.set(yscale="log", xlabel=f"log10({column} / Msun)", ylabel="dn/dlogM  [cMpc$^{-3}$ dex$^{-1}$]")
    ax.legend()
    return ax


def mbh_vs_stellar_mass(cats: dict, bins=np.arange(7, 12.6, 0.25), ax=None):
    """Median (line) and 16-84% range (band) of M_bh at given M_*."""
    ax = _axes(ax)
    for name, cat in cats.items():
        _median_band(ax, _log(cat["stellar_mass"]), _log(cat["mbh_mass"]), bins, name)
    ax.set(xlabel="log10(M_* / Msun)", ylabel="log10(M_bh / Msun)")
    ax.legend()
    return ax


# =============================================================================
# Group 2: NSC relations (reproduce slides 5 and 6)
# =============================================================================
def _plot_relations(table, x_log, transform, ax, skip=("toy",)):
    for name, fn in table.items():
        if name in skip:
            continue
        try:
            ax.plot(x_log, transform(fn(10**x_log)), label=name)
        except NotImplementedError:
            print(f"plotting: '{name}' not implemented yet, skipped")
    ax.legend()


def nsc_mass_relations(ax=None, log_mstar=np.linspace(4, 12, 200)):
    """All M_NSC(M_*) relations of nsc.NSC_MASS (slide 5)."""
    ax = _axes(ax)
    _plot_relations(nsc.NSC_MASS, log_mstar, np.log10, ax)
    ax.set(xlabel="log10(M_* / Msun)", ylabel="log10(M_NSC / Msun)")
    return ax


def occupation_fraction(ax=None, log_mstar=np.linspace(2.5, 12.5, 300)):
    """All nucleation fractions of nsc.OCCUPATION, in % (slide 6)."""
    ax = _axes(ax)
    _plot_relations(nsc.OCCUPATION, log_mstar, lambda f: 100 * f, ax)
    ax.set(xlabel="log10(M_* / Msun)", ylabel="f_nuc  [%]", ylim=(-3, 103))
    return ax


# =============================================================================
# Group 3: EMRI rate
# =============================================================================
def rate_curve(name="broggi22", ax=None, x=np.linspace(0, 15, 400)):
    """Dimensionless curve f(t/t_E) (slide 7), also beyond the tabulated range."""
    ax = _axes(ax)
    ax.plot(x, emri.RATE_CURVE[name]()(x), label=name)
    ax.set(xlabel="t / t_E", ylabel="Gamma / Gamma_hat")
    ax.legend()
    return ax


def rate_vs_mbh_mass(cats: dict, bins=np.arange(4, 10.1, 0.25), ax=None):
    """EMRI rate vs MBH mass (nucleated replicas). Dotted line: Milky Way MBH (slide 8)."""
    ax = _axes(ax)
    for name, cat in cats.items():
        has = cat["has_nsc"] == 1
        _median_band(ax, _log(cat["mbh_mass"][has]), _log(cat["emri_rate"][has]), bins, name)
    ax.axvline(np.log10(4e6), color="0.4", ls=":", lw=1)
    ax.set(xlabel="log10(M_bh / Msun)", ylabel="log10(EMRI rate / yr$^{-1}$)")
    ax.legend()
    return ax


# =============================================================================
# EMRI lists (one row per EMRI): the deliverable, one list per model
# =============================================================================
def emri_histogram(emris: dict, column="event_redshift", bins=np.linspace(0, 4, 21), log=False, ax=None):
    """Number of EMRIs per bin of a column, per model (e.g. "event_redshift", "mbh_mass" with log=True)."""
    ax = _axes(ax)
    for name, ev in emris.items():
        x = _log(ev[column]) if log else ev[column]
        ax.hist(x, bins=bins, histtype="step", lw=2, color=model_color(name), label=f"{name} ({len(ev)})")
    ax.set(xlabel=f"log10({column})" if log else column, ylabel="EMRIs per bin (whole mission)")
    ax.legend()
    return ax


def emris_per_snapshot(tables: dict, ax=None):
    """Expected (line) and drawn (circles) EMRIs per snapshot shell, per model."""
    ax = _axes(ax)
    for name, t in tables.items():
        ax.plot(t["z"], t["n_emri_expected"], color=model_color(name), label=f"{name} expected")
        ax.plot(t["z"], t["n_emri"], "o", mfc="none", color=model_color(name), label=f"{name} drawn")
    ax.set(yscale="log", xlabel="snapshot z", ylabel="EMRIs per shell (whole mission)")
    ax.legend()
    return ax
