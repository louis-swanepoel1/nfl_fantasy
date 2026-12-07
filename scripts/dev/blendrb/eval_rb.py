"""blendrb round: round two's eval2.table on the registered RB candidates. eval_rb.py GAP VARIANT [...]"""
import sys

import reg  # noqa: F401
import eval2

if __name__ == "__main__":
    eval2.table("RB", sys.argv[1], sys.argv[2:])
