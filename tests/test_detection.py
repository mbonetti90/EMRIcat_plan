"""Detection step on a mock EMRI list, with TOY source parameters and SNR."""

import numpy as np

from emricat.core import Catalogue
from emricat.group5_detection.detect import detect, main
from emricat.pipeline import run, write_output


def test_detection_toy(mock_config):
    emris, table = run(mock_config, verbose=False)
    path = write_output(emris, table, mock_config)
    main([str(path), "--sources", "toy", "--snr", "toy", "--threshold", "10"])
    out = Catalogue.read_hdf5(path.with_name("mock_detected.h5"), "emris")
    assert len(out) == len(emris)
    np.testing.assert_array_equal(out["detected"], out["snr"] >= 10)


def test_luminosity_distance_column():
    emris = Catalogue({"event_redshift": np.array([0.5, 1.0]), "mbh_mass": np.array([1e6, 1e6])})
    detect(emris, sources="toy", snr="toy")
    assert 2500 < emris["luminosity_distance"][0] < 3200  # D_L(z=0.5) ~ 2.9 Gpc
    assert emris["luminosity_distance"][1] > emris["luminosity_distance"][0]
