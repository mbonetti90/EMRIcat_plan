"""
Run options. One YAML file (see ``configs/``) fully specifies a run.

Every option, with its default and meaning, is listed in the dataclasses
below. Missing options take the default; misspelled options raise an error.

Physical prescriptions are chosen BY NAME: e.g. ``nsc.mass_relation: hoyer23``
picks ``nsc.NSC_MASS["hoyer23"]``. To see the available names, look at the
dictionaries at the bottom of group1_mbh/mbh.py, group2_nsc/nsc.py and
group3_emri/emri.py.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field

import yaml


@dataclass
class RunConfig:
    model_name: str = "mock"  # label of the MBH population model; names the output file
    output_dir: str = "output"
    seed: int = 12345  # master random seed: same seed + same config = same EMRI list
    t_obs: float = 4.0  # LISA mission duration (observer frame) [yr]
    z_max: float = 4.0  # farthest redshift considered (LISA EMRI horizon)
    chunk_size: int = 2_000_000  # replicas processed at once (memory control)


@dataclass
class PopulationConfig:  # GROUP 1
    reader: str = "mock"  # key of mbh.READERS: "mbhcat" or "mock"
    path: str = ""  # MBHcat file of the model (in data/)
    redshifts: list | None = None  # snapshots to use; None = all up to z_max
    min_stellar_mass: float = 0.0  # resolution cut [Msun]
    min_mbh_mass: float = 0.0  # resolution cut [Msun]
    params: dict = field(default_factory=dict)  # extra options for the reader (mock only, for now)


@dataclass
class NSCConfig:  # GROUP 2
    occupation: str = "all"  # key of nsc.OCCUPATION: "all", "hoyer21", "double_logistic"
    mass_relation: str = "hoyer23"  # key of nsc.NSC_MASS
    mass_scatter_dex: float = 0.0  # log-normal scatter around the mass relation
    radius_relation: str = "pechetti20"  # key of nsc.NSC_RADIUS
    radius_scatter_dex: float = 0.0  # log-normal scatter around the radius relation
    relaxation: str = "half_mass"  # key of nsc.RELAXATION
    merger_clock: str = "merger_trees"  # key of nsc.MERGER_CLOCK


@dataclass
class EMRIConfig:  # GROUP 3
    rate_curve: str = "broggi22"  # key of emri.RATE_CURVE
    rate_normalization: str = "broggi22"  # key of emri.RATE_NORMALIZATION


@dataclass
class UniverseConfig:  # GROUP 4
    shell_dt: float | None = 1.0e8  # cosmic-time width of each shell [yr]; None = midpoints between snapshots
    max_replicas_per_galaxy: int | None = None  # None = brute force; K = at most K weighted replicas per galaxy


@dataclass
class Config:
    run: RunConfig = field(default_factory=RunConfig)
    population: PopulationConfig = field(default_factory=PopulationConfig)
    nsc: NSCConfig = field(default_factory=NSCConfig)
    emri: EMRIConfig = field(default_factory=EMRIConfig)
    universe: UniverseConfig = field(default_factory=UniverseConfig)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)


def config_from_dict(d: dict) -> Config:
    """Build a Config from a (possibly partial) nested dict, rejecting unknown keys."""
    sections = {f.name: f.default_factory for f in dataclasses.fields(Config)}
    unknown = set(d) - set(sections)
    if unknown:
        raise KeyError(f"Unknown config section(s) {sorted(unknown)}; allowed: {sorted(sections)}")
    built = {}
    for name, cls in sections.items():
        given = dict(d.get(name) or {})
        types = {f.name: str(f.type) for f in dataclasses.fields(cls)}
        bad = set(given) - set(types)
        if bad:
            raise KeyError(f"Unknown option(s) {sorted(bad)} in '{name}'; allowed: {sorted(types)}")
        # PyYAML reads 1.0e8 as a string (it wants 1.0e+8): convert numeric options.
        for k, v in given.items():
            if isinstance(v, str) and types[k].startswith(("float", "int")):
                given[k] = int(float(v)) if types[k].startswith("int") else float(v)
        built[name] = cls(**given)
    return Config(**built)


def load_config(path) -> Config:
    with open(path) as f:
        return config_from_dict(yaml.safe_load(f) or {})
