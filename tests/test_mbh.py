"""Group 1: MBHcat v2.1 reader, on a small synthetic file with the v2.1 layout
(as written by src/hdf5_MBHcat_catalog_v2.1.py)."""

import h5py
import numpy as np
import pytest

from emricat.config import config_from_dict
from emricat.group1_mbh import mbh

BOX = 100.0  # cMpc


@pytest.fixture
def v21_file(tmp_path):
    path = tmp_path / "fake_model.hdf5"
    rng = np.random.default_rng(0)
    with h5py.File(path, "w") as f:
        f.create_group("Header").attrs.update({"SimulationName": "Fake", "BoxSize": BOX})
        for z in (0.0001, 1.00312):
            g = f.create_group(f"AllBHs/Z{z:011.8f}")
            mass = 10 ** rng.uniform(5, 9, 50)
            mass[0] = 0.0  # unusable row: must be dropped
            g["BlackHoles/Mass"] = mass
            g["BlackHoles/NumberDensity"] = np.full(50, BOX**-3)
            g["Galaxies/StellarMass"] = 1e3 * mass + 1e8  # DarkMatterMass is optional: omitted
    return path


def test_mbhcat_reader(v21_file):
    cfg = config_from_dict({"population": {"reader": "mbhcat", "path": str(v21_file), "min_mbh_mass": 1e6}})
    reader = mbh.get_reader(cfg.population)
    np.testing.assert_allclose(reader.available_redshifts(), [0.0001, 1.00312])
    with pytest.warns(UserWarning, match="dropped 1 rows"):
        raw = reader.read_snapshot(1.00312)
    assert len(raw) == 49 and np.all(np.isnan(raw["halo_mass"])) and raw.meta["SimulationName"] == "Fake"
    np.testing.assert_allclose(raw["number_density"], BOX**-3)
    with pytest.raises(KeyError):
        reader.read_snapshot(2.0)
    with pytest.warns(UserWarning):
        cut = mbh.read_galaxies(reader, 1.00312, cfg.population)
    assert cut["mbh_mass"].min() >= 1e6
