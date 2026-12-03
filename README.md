# EMRIcat

EMRI (Extreme Mass Ratio Inspiral) catalog generator built on population models from the MBHcat project.

## Description

EMRIcat produces synthetic EMRI catalogs derived from massive black hole population models provided by MBHcat. This repository contains the full code development of the project. The MBH Catalog data and derived files are available on the [shared Drive Folder of the project](https://drive.google.com/drive/folders/1DmhK1o_SMBfirUcNTxr9NMd-RNMdSKmN?usp=drive_link) under ``Models_folder``.

## Project Coordinators

- Elisa Bortolas — elisa.bortolas@inaf.it
- Luca Broggi — luca.broggi@unimib.it
- Alessandro Trinca — alessandro.trinca@inaf.it
- Matteo Bonetti — matteo.bonetti@unimib.it

## Installation

### 1. Create a Python environment

**With conda (recommended):**

```bash
conda env create -f environment.yml
conda activate emricat
pip install -e .                       # installs the emricat package from src/
```

**With venv:**

```bash
python -m venv emricat_env
source emricat_env/bin/activate        # Linux/macOS
emricat_env\Scripts\activate           # Windows
pip install -r requirements.txt
pip install -e .                       # installs the emricat package from src/
```

### 2. Set up the data folder

Input data from MBHcat are stored in the `data/` folder, which is **not tracked by git** due to file size constraints. The data are hosted on Google Drive.

**Option A: Automatic download**

```bash
python download_data.py
```

This downloads the full shared data folder into `data/`.

**Option B: Symlink to Google Drive**

If you have Google Drive synced locally, create a symlink:

```bash
ln -s /path/to/your/GoogleDrive/EMRIcat_data ./data
```

## Folder structure

```
EMRIcat/
├── README.md
├── CONTRIBUTING.md        # how to fill a stub, conventions, git workflow
├── requirements.txt
├── environment.yml
├── pyproject.toml         # makes `src/emricat` installable (pip install -e .)
├── download_data.py
├── .gitignore
├── data/                  # not tracked by git
│   └── ...                # MBHcat model data
├── src/
│   ├── emricat/           # the EMRIcat Python package, one directory per group (see "Code framework" below)
│   └── hdf5_MBHcat_catalog_v2.1.py   # MBHcat v2.1 catalogue script (defines the HDF5 format we read)
├── configs/               # YAML run configurations
├── scripts/               # command-line utilities
├── tests/                 # pytest test suite
├── notebooks/
│   └── ...                # Jupyter notebooks
└── output/
    └── ...                # generated catalogs (not tracked by git)
```

## Usage

See [Code framework](#code-framework) below. In short:

```bash
python -m emricat.pipeline configs/mock.yaml
```

## Contributing

1. Clone the repository.
2. Set up the environment and data (see above).
3. Create a feature branch: `git checkout -b feature/your-feature`
4. Commit and push your changes.
5. Open a merge request.

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for how to fill a stub and the code conventions.

## License

_To be defined._

---

# Code framework

EMRI rate predictions span ~3 orders of magnitude, largely because the
low-mass end of the MBH mass function (the LISA sweet spot) is unknown.
EMRIcat takes the galaxy + MBH models of MBHcat, adds a nuclear star cluster
(NSC) to each galaxy, assigns an EMRI rate from two-body relaxation only
(Broggi+22), and draws single EMRIs by Monte Carlo. **Running the same chain on
every model isolates the effect of the MBH mass function on what LISA sees.**
The result is one list of EMRIs per model. Detection (SNR, threshold) is a
separate step, run afterwards on those lists.

> **Status: skeleton.** The chain runs end to end. The functions of Groups 2,
> 3 and 5 are stubs: they raise `NotImplementedError` until filled in. Toy
> versions of every ingredient let everything run today.

## The package: one directory per group

```
src/emricat/
├── group1_mbh/          mbh.py        MBH + host galaxies from the MBHcat files       (Step 1)
├── group2_nsc/          nsc.py        nuclear star cluster relations, merger clock     (Step 2)
├── group3_emri/         emri.py       EMRI rate curve (Broggi+22)                      (Step 3)
├── group4_universe/     universe.py   replicas in cosmic shells + ALL random draws
│                                      -> list of EMRIs per model                       (Steps 4-5)
├── group5_detection/    detect.py     source parameters, SNR, threshold (separate step, after the lists)
│
├── core.py        shared: units, the data contract (COLUMNS), the Catalogue container   ← read first
├── config.py      shared: every run option with its default
├── pipeline.py    shared: runs groups 1-4 for one model and writes the EMRI list
├── plotting.py    shared: common style and standard plots (one section per group)
├── mock.py        shared: toy versions of every ingredient (testing only, NOT physics)
├── emricat.mplstyle
└── data/          small reference tables (Broggi+22 curve, merger-interval table)
```

## How the chain works

```
 MBHcat file (one per model)
        │  for each snapshot z:
        ▼
 mbh.py        galaxies: M_bh, M_*, number density                        GROUP 1
        │
        ▼
 universe.py   the snapshot is a shell of the Universe around LISA:      GROUP 4
               every galaxy is replicated N_i = n_i ΔV_c times, then
               for EVERY replica it draws
                 1. nucleus or not       from f_nuc(M_*)               ← nsc.py  (GROUP 2)
                 2. NSC mass and radius  median relation + scatter     ← nsc.py
                    relaxation time                                     ← nsc.py
                 3. time between mergers from the merger clock         ← nsc.py
                 4. time since merger    -> EMRI rate Γ(t)             ← emri.py (GROUP 3)
                 5. λ = Γ T_obs / (1+z)
                 6. n ~ Poisson(λ)       -> each success is one EMRI
        ▼
 output/<model>_emris.h5      one row per EMRI
        │
        ▼
 detect.py                    source parameters, SNR, threshold           GROUP 5
        ▼
 output/<model>_detected.h5
```

Groups 2 and 3 write **physical relations only** (medians, probabilities,
curves, distributions). Every random draw of the EMRI population is made by
Group 4 in `universe.py`, in one place.

| Directory | Group | Slides | Status / what to do |
|---|---|---|---|
| `group1_mbh/` | **1** | 4 | reads MBHcat v2.1. To do: check each model (several MBHs per galaxy, stellar-mass definition, resolution cuts); denser snapshots |
| `group2_nsc/` | **2** | 5-6, 9-10 | to fill: occupation fraction (Hoyer+21, double logistic), M_NSC (Hoyer+23), R_eff (Pechetti+20), scatter values, relaxation time, merger clock from merger trees |
| `group3_emri/` | **3** | 7-8 | to fill: Broggi+22 curve table and normalisation (Γ̂_E, t_E) |
| `group4_universe/` | **4** | 12-14 | working; to do: assess the computational cost |
| `group5_detection/` | **5** | 14 | to fill: source parameters, SNR formula, threshold (see its `README.md`) |

List the functions still to write with:

```bash
grep -rn "NotImplementedError" src/emricat/
```

## Quick start

After the installation above:

```bash
python -m pytest
```

```bash
python -m emricat.pipeline configs/mock.yaml
```

```bash
python scripts/make_diagnostic_plots.py output/mock_emris.h5 --outdir figures
```

```bash
python -m emricat.group5_detection.detect output/mock_emris.h5 --sources toy --snr toy
```

```bash
python -m emricat.core
```

The last command prints the data contract (every column, its unit, who fills
it). The mock run takes about a second and writes `output/mock_emris.h5`:

* `/emris`: one row per EMRI (galaxy, NSC and rate properties, `event_redshift`);
* `/snapshots`: one row per snapshot (shell, replicas, expected and drawn EMRIs, CPU time);
* file attribute `config`: the full configuration used.

The detection command then writes `output/mock_detected.h5`: the same EMRIs
plus luminosity distance, source parameters, `snr` and `detected`.

To run on a real model, copy `configs/baseline_template.yaml` and set
`population.path` to the model's MBHcat file in `data/`. The run then stops
with a `NotImplementedError` at the first function still to be written.

Other scripts: `scripts/inspect_hdf5.py` prints the structure of any HDF5
file, and `scripts/estimate_cost.py` estimates the cost of the Monte Carlo.

## Conventions

1. **One container, one contract.** Data travel as a `Catalogue` (numpy
   columns). Every column is declared in `COLUMNS` in `core.py`.
2. **One unit system:** Msun, pc, yr, 1/yr, cMpc. The MBH reader converts on
   input; nothing else converts.
3. **Choices by name.** Each ingredient has a small dictionary of options at the
   bottom of its file (e.g. `NSC_MASS = {"hoyer23": ..., "neumayer20": ...}`);
   the YAML picks one. Comparing prescriptions means changing one line of config.
4. **Reproducible.** The same seed and config always give the same EMRIs.

## Monte Carlo cost (to be assessed)

Brute force means one row per replica. For TNG100 (110.7 cMpc box,
~3×10⁵ galaxies, 100 Myr shells to z = 4), `scripts/estimate_cost.py` gives
~6.5×10³ copies per galaxy at z = 1 (as on slide 13) and ~3.5×10¹¹ replicas in
total. That is ~25 core-hours at the toy speed (~4-5×10⁶ replicas/s). Real
prescriptions will be slower, and TNG50-like boxes need ~10× more replicas.

Cheaper option: `universe.max_replicas_per_galaxy: K` simulates at most K
replicas per galaxy, each standing for N_i/K galaxies. The expected number of
EMRIs is unchanged; those galaxies only share the same NSC and merger draw,
a second-order effect since λ ≪ 1. Validate K against the brute force (`null`).

## Open questions flagged in the code

* Relaxation-time definition: it must match the one used to scale the Broggi+22 curves (`nsc.py`).
* Rate curve beyond t/t_E ≈ 10: power law, constant, or zero? (`emri.py`).
* Merger interval containing a random time: length-weighted distribution or not? (`nsc.py`).
* Time since the last merger capped at the age of the Universe (`universe.py`).
* Each model's own cosmology vs Planck18 for the shell volumes (`universe.py`).
* Detection criterion and the source parameters it needs (`detect.py`).
* MBHcat v2.1 has one row per MBH: galaxies with several MBHs appear more than once (`mbh.py`).
