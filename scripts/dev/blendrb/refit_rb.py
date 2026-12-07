"""blendrb round: block refits of the registered RB L2 candidates (round two's refit2.run, paired with its RB base
refit). .cache/venv/bin/python scripts/dev/blendrb/refit_rb.py VARIANT [VARIANT ...]"""
import sys

import reg  # noqa: F401  (registers the candidates)
import refit2 as R2

if __name__ == "__main__":
    for v in sys.argv[1:]:
        R2.run("RB", v)
