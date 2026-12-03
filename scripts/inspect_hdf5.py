#!/usr/bin/env python
"""Print the structure (groups, datasets with shape and dtype, attributes) of HDF5 files.

    python scripts/inspect_hdf5.py data/TNG100.hdf5
"""

import sys

import h5py


def show(name, obj):
    indent = "  " * name.count("/")
    if isinstance(obj, h5py.Dataset):
        print(f"{indent}{name.split('/')[-1]}  [shape={obj.shape}, dtype={obj.dtype}]")
    else:
        print(f"{indent}{name.split('/')[-1]}/")
    for k, v in list(obj.attrs.items())[:10]:
        print(f"{indent}  @{k} = {v!r}"[:200])


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print(path)
        with h5py.File(path, "r") as f:
            f.visititems(show)
