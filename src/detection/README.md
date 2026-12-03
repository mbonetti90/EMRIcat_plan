# Detection (to be implemented later)

This folder will contain the detection step: deciding which of the EMRIs
produced by EMRIcat LISA would detect. It is deliberately kept separate from
the `emricat` package, which stops at the list of EMRIs.

## Input: one EMRI list per model

`python -m emricat.pipeline configs/<model>.yaml` writes
`output/<model>_emris.h5`, with:

| HDF5 path | content |
|---|---|
| `/emris/<column>` | one entry per EMRI; columns and units are listed in `src/emricat/core.py` (`COLUMNS`) and stored as `unit`/`description` attributes of each dataset |
| `/emris` attributes | `model`, `t_obs_yr` (mission duration), `seed` |
| `/snapshots/<column>` | per-snapshot summary (shell edges, expected and drawn EMRIs) |
| file attribute `config` | the full run configuration (YAML text) |

Most relevant columns for detection: `event_redshift`, `mbh_mass` [Msun],
`stellar_mass` [Msun], `emri_rate` [1/yr].

Read a list with:

```python
from emricat.core import Catalogue
emris = Catalogue.read_hdf5("output/TNG100_emris.h5", "emris")
```

## To do

* Choose the detection criterion, e.g. an SNR fitting formula as a function of
  MBH mass, spin and luminosity distance, with a threshold (SNR >= 20?), possibly
  calibrated on full waveforms (FastEMRIWaveforms).
* Draw the extra EMRI parameters the SNR needs (compact object mass,
  eccentricity, inclination, sky position, MBH spin, plunge time in the mission).
* Output: the detected-EMRI catalogue per model.
