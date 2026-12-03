"""Shared basics: Catalogue, config, cosmology."""

import numpy as np
import pytest

from emricat.config import config_from_dict
from emricat.core import MYR, Catalogue
from emricat.group4_universe import universe


def test_catalogue(tmp_path):
    cat = Catalogue({"mbh_mass": np.array([1e6, 1e7]), "stellar_mass": np.array([1e9, 1e10])}, meta={"model": "x"})
    cat["redshift"] = 1.0  # scalars are broadcast
    assert len(cat) == 2 and np.all(cat["redshift"] == 1.0)
    with pytest.raises(ValueError):
        cat["halo_mass"] = np.ones(3)
    with pytest.warns(UserWarning):
        cat["not_in_contract"] = np.ones(2)
    assert len(cat.select(cat["mbh_mass"] > 5e6)) == 1
    assert len(cat.repeat([2, 3])) == 5

    cat.write_hdf5(tmp_path / "c.h5", "g")
    back = Catalogue.read_hdf5(tmp_path / "c.h5", "g")
    assert back.meta["model"] == "x"
    np.testing.assert_array_equal(back["mbh_mass"], cat["mbh_mass"])


def test_config():
    with pytest.raises(KeyError):
        config_from_dict({"nsc": {"mass_relaton": "hoyer23"}})  # typo
    assert config_from_dict({"universe": {"shell_dt": "1.0e8"}}).universe.shell_dt == 1e8  # PyYAML string


def test_shell_volume_matches_slide13():
    """Slide 13: at z=1 with dt=100 Myr one TNG100 galaxy (110.7 cMpc box) stands for ~6500."""
    assert 6000 < universe.shell_volume_thin(1.0, 100 * MYR) / 110.7**3 < 7000
    (shell,) = universe.make_shells([1.0], shell_dt=100 * MYR)
    assert shell.volume == pytest.approx(universe.shell_volume_thin(1.0, 100 * MYR), rel=0.01)
