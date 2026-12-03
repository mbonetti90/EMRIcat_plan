"""
Science tests, one per function still to be written. They are SKIPPED: when
you implement a function, remove ``@todo`` from its test and complete it.
"""

import numpy as np
import pytest

todo = pytest.mark.skip(reason="TODO: implement the function, then this test")


@todo
def test_group1_real_mbhcat_file():
    """Read a real MBHcat file; compare its MBH mass function with arXiv:2605.00092."""


@todo
def test_group2_hoyer21_is_one_half_at_m50():
    from emricat.group2_nsc.nsc import occupation_hoyer21

    assert occupation_hoyer21(np.array([10**8.63]))[0] == pytest.approx(0.5)


@todo
def test_group2_double_logistic_peaks_near_1e10():
    """Slide 6: maximum ~70% at log M_* ~ 10, dropping at higher mass."""


@todo
def test_group2_hoyer23_values():
    """Check a few M_NSC(M_*) values against the paper (and the slide-5 plot)."""


@todo
def test_group2_pechetti20_radius():
    """R_eff at a reference NSC mass, from the paper."""


@todo
def test_group2_milky_way_relaxation_time():
    """MW-like nucleus (~2.5e7 Msun, ~4 pc, 4e6 Msun MBH): t_relax of a few Gyr (check value)."""


@todo
def test_group2_mean_merger_interval():
    """Slide 10: <Delta t> ~ 2 Gyr at z = 0 and ~0.5 Gyr at z ~ 2 (within x2)."""

@todo
def test_group3_broggi22_curve_peaks_at_one():
    from emricat.group3_emri.emri import broggi22_curve

    x = np.linspace(0.05, 10, 2000)
    assert x[np.argmax(broggi22_curve()(x))] == pytest.approx(1.0, abs=0.1)


@todo
def test_group3_milky_way_peak_rate():
    """Slide 8: MW-like MBH peak rate ~1e-7 /yr."""


@todo
def test_detection_snr_fitting_formula():
    """Reproduce a few SNR values of the chosen reference (e.g. Babak+17 horizon at SNR = 20)."""
