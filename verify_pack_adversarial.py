#!/usr/bin/env python3
"""Adversarial equivalence check, COMP-3 variant: PACKINT.cbl vs.
PackInterest.java.

Same method as verify_pack.py, but the packed input records carry
malformed COMP-3 fields, specified below as exact hex bytes:

- PADV000001: sign nibble 0xB on the balance (not a valid sign).
- PADV000002: digit nibble 0xA inside the balance.
- PADV000003: sign nibble 0xD (negative) on an unsigned balance.
- PADV000004: balance at the field maximum, new balance overflows.
- PADV000005: control — zero balance, ordinary rate.
- PADV000006: digit nibble 0xF inside the rate.
- PADV000007: every balance nibble 0xF — the accumulated value
  (EUR 1,666,666,666.65) exceeds the field's own capacity.

Measured behaviour of GnuCOBOL 3.1.2 (probe programs, and this
check): the sign nibble of an unsigned COMP-3 field is ignored,
digit nibbles are accumulated at face value (0xA counts as 10,
0xF as 15), and field fitting happens at the store points — the
same rules the Java decoder in PackLayout.java implements. On
the locally measured runtime every record above matches exactly,
so DOCUMENTED_EXCEPTIONS is empty. It exists for the same reason
as in verify_adversarial.py: if another GnuCOBOL version converts
malformed packed fields differently, the divergence is recorded
here with its measured values instead of being silently absorbed.

Exit code 0 = every monetary value matches, allowing only the
documented exceptions below. Exit code 1 = an unexpected difference.

Requirements: cobc (GnuCOBOL) on PATH or COBC env var; javac/java
on PATH or JAVA_HOME env var.
"""

import binascii
import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (account id, balance field as hex, rate field as hex)
ADVERSARIAL_RECORDS = [
    ("PADV000001", "00012345670b", "15000f"),
    ("PADV000002", "0001234a670f", "15000f"),
    ("PADV000003", "00012345670d", "15000f"),
    ("PADV000004", "99999999999f", "99999f"),
    ("PADV000005", "00000000000f", "23250f"),
    ("PADV000006", "00000010000f", "15f00f"),
    ("PADV000007", "ffffffffffff", "15000f"),
]

# account -> (expected Java interest, expected Java new balance).
# Empty on the locally measured GnuCOBOL 3.1.2: every malformed
# packed record matches exactly (see DIFFERENCES.md).
DOCUMENTED_EXCEPTIONS = {}


def build_pack_file(path, records):
    with open(path, "wb") as f:
        for numero, saldo_hex, tasso_hex in records:
            f.write(numero.encode("ascii"))
            f.write(binascii.unhexlify(saldo_hex))
            f.write(binascii.unhexlify(tasso_hex))


def find_tool(env_var, names, extra_dirs=()):
    if os.environ.get(env_var):
        return os.environ[env_var]
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    for d in extra_dirs:
        for name in names:
            candidate = Path(d) / name
            if candidate.exists():
                return str(candidate)
    sys.exit(f"ERROR: could not locate {names[0]} (set {env_var})")


def parse_movimenti(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        line = line.strip()
        if not line:
            continue
        numero, interesse, nuovo_saldo = line.split(";")
        rows[numero.strip()] = (Decimal(interesse), Decimal(nuovo_saldo))
    return rows


def main():
    cobc = find_tool("COBC", ["cobc"])
    java_home = os.environ.get("JAVA_HOME", "")
    javac = find_tool("JAVAC", ["javac"], [Path(java_home) / "bin"] if java_home else [])
    java = find_tool("JAVA", ["java"], [Path(java_home) / "bin"] if java_home else [])

    work = Path(tempfile.mkdtemp(prefix="cobol-verify-pack-adv-"))
    try:
        build_pack_file(work / "PACK.DAT", ADVERSARIAL_RECORDS)

        subprocess.run([cobc, "-x", "-I", str(HERE), str(HERE / "PACKINT.cbl"),
                        "-o", str(work / "packint")],
                       check=True, capture_output=True, text=True)
        cobol_run = subprocess.run([str(work / "packint")], cwd=work,
                                   check=True, capture_output=True, text=True)

        subprocess.run([javac, "-d", str(work), str(HERE / "PackInterest.java"),
                        str(HERE / "PackLayout.java"), str(HERE / "Interest.java"),
                        str(HERE / "ContiLayout.java")],
                       check=True, capture_output=True, text=True)
        java_run = subprocess.run([java, "-cp", str(work), "PackInterest"], cwd=work,
                                  check=True, capture_output=True, text=True)

        cobol_rows = parse_movimenti(work / "MOVIMENTI-PACK.DAT")
        java_rows = parse_movimenti(work / "MOVIMENTI-PACK-JAVA.DAT")

        ok = True
        if set(cobol_rows) != set(java_rows):
            print("MISMATCH: account sets differ")
            print("  COBOL:", sorted(cobol_rows))
            print("  Java :", sorted(java_rows))
            ok = False

        cobol_total = Decimal("0")
        java_total = Decimal("0")
        for numero in sorted(cobol_rows):
            c_int, c_new = cobol_rows[numero]
            j_int, j_new = java_rows.get(numero, (None, None))
            if numero in DOCUMENTED_EXCEPTIONS:
                exp_int, exp_new = DOCUMENTED_EXCEPTIONS[numero]
                as_documented = (j_int == exp_int and j_new == exp_new)
                if not as_documented:
                    ok = False
                print(f"{numero}: DOCUMENTED DIVERGENCE — COBOL interest {c_int} / "
                      f"new balance {c_new} | Java interest {j_int} / "
                      f"new balance {j_new} (documented values) | "
                      f"{'AS DOCUMENTED' if as_documented else 'NOT AS DOCUMENTED'}")
                continue
            cobol_total += c_int
            if j_int is not None:
                java_total += j_int
            match = (c_int == j_int and c_new == j_new)
            if not match:
                ok = False
            print(f"{numero}: interest COBOL {c_int} / Java {j_int} | "
                  f"new balance COBOL {c_new} / Java {j_new} | "
                  f"{'MATCH' if match else 'DIFFER'}")

        print(f"TOTAL INTEREST (documented exceptions excluded): COBOL {cobol_total} / "
              f"Java {java_total} | {'MATCH' if cobol_total == java_total else 'DIFFER'}")
        if cobol_total != java_total:
            ok = False

        print("COBOL run:", cobol_run.stdout.strip().replace("\n", " | "))
        print("Java run :", java_run.stdout.strip().replace("\n", " | "))
        print("RESULT:", "IDENTICAL on all defined behaviour — divergences only as documented."
              if ok else "UNEXPECTED DIFFERENCES FOUND — see above.")
        return 0 if ok else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
