"""
Run the EMRIcat chain for one MBH population model (slide 3):

    for each snapshot z of the model:
        galaxies = mbh.read_galaxies(...)              # Step 1  (Group 1)
        emris    = universe.simulate_shell(...)        # Steps 4-5 (Group 4), calling nsc.py (Group 2)
                                                       #            and emri.py (Group 3)
    write all EMRIs to  <output_dir>/<model_name>_emris.h5

The output file (input of the detection step, Group 5) contains
    /emris       one row per EMRI, columns as in core.COLUMNS
    /snapshots   one row per snapshot: shell edges and volume, number of
                 replicas, expected and drawn EMRIs, CPU time
    attribute "config": the full configuration used (YAML text)

Usage:
    python -m emricat.pipeline configs/mock.yaml
"""

from __future__ import annotations

import argparse
from pathlib import Path

import h5py
import numpy as np
import yaml

from emricat.config import Config, load_config
from emricat.core import Catalogue
from emricat.group1_mbh import mbh
from emricat.group4_universe import universe


def run(cfg: Config, verbose: bool = True) -> tuple[Catalogue, dict]:
    """Run the chain. Returns (EMRI list, per-snapshot summary table)."""
    reader = mbh.get_reader(cfg.population)
    z = reader.available_redshifts()
    if cfg.population.redshifts is not None:
        z = z[np.isin(np.round(z, 6), np.round(cfg.population.redshifts, 6))]
    z = z[z <= cfg.run.z_max]
    if len(z) == 0:
        raise ValueError("No snapshot selected: check population.redshifts and run.z_max.")

    all_emris, summaries = [], []
    for shell in universe.make_shells(z, cfg.universe.shell_dt):
        galaxies = mbh.read_galaxies(reader, shell.z, cfg.population)
        emris, summary = universe.simulate_shell(galaxies, shell, cfg)
        all_emris.append(emris)
        summaries.append(summary)
        if verbose:
            print(f"z = {shell.z:6.3f}: {summary['n_galaxies']} galaxies, {summary['n_replicas']:.3g} replicas, "
                  f"{summary['n_emri_expected']:.3g} EMRIs expected, {summary['n_emri']} drawn ({summary['cpu_seconds']:.1f} s)")

    emris = Catalogue.concatenate(all_emris)
    emris.meta = {"model": cfg.run.model_name, "t_obs_yr": cfg.run.t_obs, "seed": cfg.run.seed}
    table = {k: np.array([s[k] for s in summaries]) for k in summaries[0]}
    return emris, table


def write_output(emris: Catalogue, table: dict, cfg: Config) -> Path:
    """Write the EMRI list and the snapshot summary (overwrites an existing file)."""
    path = Path(cfg.run.output_dir) / f"{cfg.run.model_name}_emris.h5"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.unlink(missing_ok=True)
    emris.write_hdf5(path, "emris")
    with h5py.File(path, "a") as f:
        f.attrs["config"] = yaml.safe_dump(cfg.to_dict(), sort_keys=False)
        for k, v in table.items():
            f.create_dataset(f"snapshots/{k}", data=v)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run the EMRIcat chain for one MBH population model.")
    parser.add_argument("config", help="YAML configuration file (see configs/)")
    cfg = load_config(parser.parse_args(argv).config)
    emris, table = run(cfg)
    path = write_output(emris, table, cfg)
    print(f"{len(emris)} EMRIs ({table['n_emri_expected'].sum():.3g} expected) written to {path}")


if __name__ == "__main__":
    main()
