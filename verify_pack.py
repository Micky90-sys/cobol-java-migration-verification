#!/usr/bin/env python3
"""Automated equivalence check, COMP-3 variant: PACKINT.cbl vs.
PackInterest.java.

Same method as verify.py, but the input file is binary: PACK.DAT
records of 19 bytes whose numeric fields are COMP-3 (packed
decimal, layout in PACKLAY.cpy). The packed input is generated
here from the same three accounts as the clean DISPLAY sample
(CONTI.DAT), encoded the way GnuCOBOL itself writes unsigned
COMP-3 (sign nibble 0xF, measured with a probe program), so both
variants must produce the same EUR 3,014.35 total.

Exit code 0 = every monetary value is identical to the cent.
Exit code 1 = a difference was found (details printed).

Requirements: cobc (GnuCOBOL) on PATH or COBC env var; javac/java
on PATH or JAVA_HOME env var.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent

# (account id, balance digits PIC 9(9)V99, rate digits PIC 9V9999) —
# the same accounts and values as CONTI.DAT.
CLEAN_RECORDS = [
    ("IT00000001", "00012345670", "15000"),
    ("IT00000002", "00000987654", "00000"),
    ("IT00000003", "00005000000", "23250"),
]


def encode_comp3(digits, sign=0xF):
    """Encode a digit string as COMP-3: one nibble per digit plus a
    trailing sign nibble, packed two nibbles per byte."""
    nibbles = [int(c) for c in digits] + [sign]
    if len(nibbles) % 2:
        nibbles = [0] + nibbles
    out = bytearray()
    for i in range(0, len(nibbles), 2):
        out.append((nibbles[i] << 4) | nibbles[i + 1])
    return bytes(out)


def build_pack_file(path, records):
    with open(path, "wb") as f:
        for numero, saldo_digits, tasso_digits in records:
            f.write(numero.encode("ascii"))
            f.write(encode_comp3(saldo_digits))
            f.write(encode_comp3(tasso_digits))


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

    work = Path(tempfile.mkdtemp(prefix="cobol-verify-pack-"))
    try:
        build_pack_file(work / "PACK.DAT", CLEAN_RECORDS)

        # COBOL: compile (fixed format, copybook on the -I path) and run.
        subprocess.run([cobc, "-x", "-I", str(HERE), str(HERE / "PACKINT.cbl"),
                        "-o", str(work / "packint")],
                       check=True, capture_output=True, text=True)
        cobol_run = subprocess.run([str(work / "packint")], cwd=work,
                                   check=True, capture_output=True, text=True)

        # Java: PackInterest also uses PackLayout and Interest.fitToField.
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
            cobol_total += c_int
            if j_int is not None:
                java_total += j_int
            match = (c_int == j_int and c_new == j_new)
            if not match:
                ok = False
            print(f"{numero}: interest COBOL {c_int} / Java {j_int} | "
                  f"new balance COBOL {c_new} / Java {j_new} | "
                  f"{'MATCH' if match else 'DIFFER'}")

        print(f"TOTAL INTEREST: COBOL {cobol_total} / Java {java_total} | "
              f"{'MATCH' if cobol_total == java_total else 'DIFFER'}")
        if cobol_total != java_total:
            ok = False

        print("COBOL run:", cobol_run.stdout.strip().replace("\n", " | "))
        print("Java run :", java_run.stdout.strip().replace("\n", " | "))
        print("RESULT:", "IDENTICAL — all monetary values match to the cent."
              if ok else "DIFFERENCES FOUND — see above.")
        return 0 if ok else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
