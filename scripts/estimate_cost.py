#!/usr/bin/env python
"""Back-of-the-envelope cost of the brute-force Monte Carlo (Group 4, Steps 4-5).

Given the box size and number of galaxies per snapshot of a model, prints the
copies of each galaxy per shell (slide 12), the total number of replicas out
to z_max and the CPU time for a given speed (replicas per second per core).

    python scripts/estimate_cost.py --box 110.7 --ngal 3e5

Measure the speed from the "n_replicas" and "cpu_seconds" columns of the
/snapshots group of an output file (the mock run gives ~4e6 replicas/s).
"""

import argparse

import numpy as np

from emricat.group4_universe.universe import (
    cosmic_time,
    redshift_at_cosmic_time,
    shell_volume_thin,
)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--box", type=float, required=True, help="box side [cMpc]")
    p.add_argument("--ngal", type=float, required=True, help="galaxies with an MBH per snapshot")
    p.add_argument("--dt", type=float, default=1e8, help="shell width [yr]")
    p.add_argument("--zmax", type=float, default=4.0)
    p.add_argument("--speed", type=float, default=4e6, help="replicas per second per core")
    a = p.parse_args()

    v_box = a.box**3
    print(f"{'z':>5} {'copies per galaxy':>18}")
    for z in (0.1, 0.5, 1, 2, 3, 4):
        print(f"{z:5.1f} {shell_volume_thin(z, a.dt) / v_box:18.3g}")

    t_now, t_min = float(cosmic_time(0.0)), float(cosmic_time(a.zmax))
    shells = [redshift_at_cosmic_time(t) for t in np.arange(t_now - a.dt / 2, t_min, -a.dt)]
    total = sum(shell_volume_thin(z, a.dt) / v_box * a.ngal for z in shells)
    print(f"\n{len(shells)} shells, {total:.3g} replicas in total")
    print(f"CPU time at {a.speed:.2g} replicas/s: {total / a.speed / 3600:.3g} core-hours")
