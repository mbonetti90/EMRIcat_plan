# Group 5: detection (separate step, run on the EMRI lists)

Groups 1-4 end with one list of EMRIs per model. Group 5 decides which of them
LISA would detect. Everything is in `detect.py`: functions still to be written
raise `NotImplementedError`, and toy versions let the step run today.

```bash
python -m emricat.pipeline configs/mock.yaml                          # -> output/mock_emris.h5
```

```bash
python -m emricat.group5_detection.detect output/mock_emris.h5 --sources toy --snr toy   # -> output/mock_detected.h5
```

## What to write (in `detect.py`)

| function | what it does |
|---|---|
| `sources_baseline` | draws the source parameters the SNR needs for every EMRI: compact-object mass, MBH spin, eccentricity, inclination, sky position, plunge time within the mission, ... |
| `snr_fitting_formula` | SNR of every EMRI, e.g. a fitting formula in MBH mass, spin and luminosity distance, calibrated on full waveforms (FastEMRIWaveforms) |
| threshold | command-line option `--threshold` (default SNR ≥ 20) |

Declare every new column in `COLUMNS` in `src/emricat/core.py`.
Then remove `@todo` from `test_detection_snr_fitting_formula` in `tests/test_todo.py` and complete the test.

## Input and output

The input is `output/<model>_emris.h5`, written by `python -m emricat.pipeline`:

| HDF5 path | content |
|---|---|
| `/emris/<column>` | one entry per EMRI; columns and units in `COLUMNS` in `src/emricat/core.py` (also stored as `unit`/`description` attributes) |
| `/emris` attributes | `model`, `t_obs_yr` (mission duration), `seed` |
| `/snapshots/<column>` | per-snapshot summary (shells, expected and drawn EMRIs) |
| file attribute `config` | the full EMRIcat configuration (YAML text) |

The output `output/<model>_detected.h5` holds the same `/emris` rows plus
`luminosity_distance`, the source parameters, `snr` and `detected`, with
the detection settings as attributes.
