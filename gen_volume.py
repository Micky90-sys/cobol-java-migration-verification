#!/usr/bin/env python3
"""Deterministic generator for the volume-test input file.

Writes COUNT fixed-length records in the CONTI.DAT layout
(CONTILAY.cpy): 10-char account id, 11-digit balance with 2
implied decimals (up to EUR 999,999.99), 5-digit rate with 4
implied decimals (0.0000-5.0000). The pseudo-random sequence is
seeded, so every run — locally or in CI — produces the identical
file, byte for byte. Balances and rates stay inside the COBOL
field sizes on purpose: the volume test measures equivalence and
run time on valid production-shaped data; overflow behaviour is
covered by the adversarial sets.

Usage: python3 gen_volume.py [output-path]   (default CONTI-VOLUME.DAT)
"""

import random
import sys
from pathlib import Path

SEED = 20270102
COUNT = 1_000_000


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("CONTI-VOLUME.DAT")
    rng = random.Random(SEED)
    with out.open("w") as f:
        for i in range(1, COUNT + 1):
            numero = f"VOL{i:07d}"
            saldo_cents = rng.randrange(0, 100_000_000)
            tasso_units = rng.randrange(0, 50_001)
            f.write(f"{numero}{saldo_cents:011d}{tasso_units:05d}\n")
    print(f"wrote {COUNT} records to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
