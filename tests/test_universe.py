"""Steps 4-5 and the whole chain, with TOY ingredients (tests the code, not the physics)."""

import h5py
import numpy as np

from emricat.core import Catalogue
from emricat.group4_universe import universe
from emricat.pipeline import run, write_output


def test_chain_runs_and_is_reproducible(mock_config):
    emris, table = run(mock_config, verbose=False)
    again, _ = run(mock_config, verbose=False)
    assert len(table["z"]) == 3 and table["n_emri_expected"].sum() > 0
    np.testing.assert_array_equal(emris["mbh_mass"], again["mbh_mass"])
    if len(emris):  # one row per EMRI, redshift inside the shells
        assert np.all((emris["event_redshift"] > 0) & (emris["event_redshift"] < 2.2))
    with h5py.File(write_output(emris, table, mock_config), "r") as f:
        assert "emris" in f and "snapshots" in f and "config" in f.attrs


def test_replica_chunks_cover_all_replicas():
    gal = Catalogue({"galaxy_id": np.arange(4), "mbh_mass": np.ones(4)})
    n_sim = np.array([0, 3, 7, 1])
    reps = Catalogue.concatenate(universe.replica_chunks(gal, n_sim, np.ones(4), chunk_size=4))
    np.testing.assert_array_equal(np.bincount(reps["galaxy_id"], minlength=4), n_sim)


def test_replica_weights_keep_the_expected_number():
    gal = Catalogue({"number_density": np.array([1e-9, 1e-6, 1e-4])})
    shell = universe.Shell(0, 1.0, 0.99, 1.01, 1e9)
    n_sim, w = universe.draw_replica_counts(gal, shell, np.random.default_rng(1), max_per_galaxy=100)
    assert n_sim.max() <= 100
    assert abs(n_sim[-1] * w[-1] - 1e5) < 5 * np.sqrt(1e5)  # Poisson around N = n * V
