"""
EMRIcat: EMRI catalogues from MBH population models.

The chain, one file per part (read them in this order):

    core.py       units, the data contract (COLUMNS), the Catalogue container
    config.py     every run option with its default
    mbh.py        GROUP 1   MBH + host galaxies from the MBHcat files      (Step 1)
    nsc.py        GROUP 2   nuclear star cluster relations, merger clock    (Step 2)
    emri.py       GROUP 3   EMRI rate curve                                 (Step 3)
    universe.py   replicas in cosmic shells and ALL the random draws,
                  ending with the list of EMRIs                             (Steps 4-5)
    pipeline.py   runs everything for one model:  python -m emricat.pipeline config.yaml
    plotting.py   common style and standard plots
    mock.py       toy versions of every ingredient (testing only)

Detection (SNR, threshold) is a separate task that reads the EMRI lists:
see src/detection/detect.py.
"""

__version__ = "0.0.2"
