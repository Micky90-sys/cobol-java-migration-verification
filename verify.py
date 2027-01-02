#!/usr/bin/env python3
"""Automated equivalence check: COBOL original vs. Java translation.

Recompiles INTEREST.cbl with GnuCOBOL and Interest.java with the JDK,
re-runs both on the same CONTI.DAT input in a scratch directory, then
compares the monetary values (interest and new balance per account, plus
totals) as exact decimals.

Exit code 0 = every monetary value is identical to the cent.
Exit code 1 = a difference was found (details printed).

Requirements: cobc (GnuCOBOL) on PATH or COBC env var; javac/java on PATH
or JAVA_HOME env var.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent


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

    work = Path(tempfile.mkdtemp(prefix="cobol-verify-"))
    try:
        shutil.copy(HERE / "CONTI.DAT", work / "CONTI.DAT")

        # COBOL: compile (fixed format) and run. -I lets the COPY
        # statement find CONTILAY.cpy next to the source.
        subprocess.run([cobc, "-x", "-I", str(HERE), str(HERE / "INTEREST.cbl"),
                        "-o", str(work / "interest")],
                       check=True, capture_output=True, text=True)
        cobol_run = subprocess.run([str(work / "interest")], cwd=work,
                                   check=True, capture_output=True, text=True)

        # Java: compile and run.
        subprocess.run([javac, "-d", str(work), str(HERE / "Interest.java")],
                       check=True, capture_output=True, text=True)
        java_run = subprocess.run([java, "-cp", str(work), "Interest"], cwd=work,
                                  check=True, capture_output=True, text=True)

        cobol_rows = parse_movimenti(work / "MOVIMENTI.DAT")
        java_rows = parse_movimenti(work / "MOVIMENTI-JAVA.DAT")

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
