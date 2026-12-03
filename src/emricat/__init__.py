"""
EMRIcat: EMRI catalogues from MBH population models.

One directory per group:

    group1_mbh/mbh.py              GROUP 1  MBH + host galaxies from the MBHcat files      (Step 1)
    group2_nsc/nsc.py              GROUP 2  nuclear star cluster relations, merger clock    (Step 2)
    group3_emri/emri.py            GROUP 3  EMRI rate curve                                 (Step 3)
    group4_universe/universe.py    GROUP 4  replicas in cosmic shells and ALL the random
                                            draws, ending with the list of EMRIs            (Steps 4-5)
    group5_detection/detect.py     GROUP 5  source parameters, SNR, threshold; a separate
                                            step run on the EMRI lists

Shared files (read core.py first):

    core.py       units, the data contract (COLUMNS), the Catalogue container
    config.py     every run option with its default
    pipeline.py   runs groups 1-4 for one model:  python -m emricat.pipeline config.yaml
    plotting.py   common style and standard plots
    mock.py       toy versions of every ingredient (testing only)
"""

__version__ = "0.0.3"
