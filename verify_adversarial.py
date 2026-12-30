#!/usr/bin/env python3
"""Adversarial equivalence check: COBOL original vs. Java translation.

Same method as verify.py, but the input is CONTI-ADVERSARIAL.DAT —
records with malformed numeric fields (spaces or letters inside PIC 9
fields, an all-spaces field, a balance whose new balance overflows its
field). Both programs read a file named CONTI.DAT, so the adversarial
set is copied under that name into the scratch directory.

Exit code 0 = every monetary value matches, allowing only the
documented exceptions below. Exit code 1 = an unexpected difference.

Documented exception (see DIFFERENCES.md, "Adversarial records"):
ADV0000003 has an all-spaces balance field. GnuCOBOL 3.1.2 converts
that field to a large value that depends on the surrounding program
(40,737,095,516.00 inside INTEREST; 467,440,737,095,516.00 inside a
probe program) — undefined implementation behaviour, not a
specification. The Java port deliberately treats an all-spaces field
as 0. For this record the check therefore asserts the Java values are
the documented ones (0.00 / 0.00) and reports the COBOL values as the
known divergence, instead of requiring a match.

Requirements: cobc (GnuCOBOL) on PATH or COBC env var; javac/java on
PATH or JAVA_HOME env var.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent

# account -> (expected Java interest, expected Java new balance)
DOCUMENTED_EXCEPTIONS = {
    "ADV0000003": (Decimal("0.00"), Decimal("0.00")),
}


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

    work = Path(tempfile.mkdtemp(prefix="cobol-verify-adv-"))
    try:
        shutil.copy(HERE / "CONTI-ADVERSARIAL.DAT", work / "CONTI.DAT")

        subprocess.run([cobc, "-x", str(HERE / "INTEREST.cbl"), "-o", str(work / "interest")],
                       check=True, capture_output=True, text=True)
        cobol_run = subprocess.run([str(work / "interest")], cwd=work,
                                   check=True, capture_output=True, text=True)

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
            if numero in DOCUMENTED_EXCEPTIONS:
                exp_int, exp_new = DOCUMENTED_EXCEPTIONS[numero]
                as_documented = (j_int == exp_int and j_new == exp_new)
                if not as_documented:
                    ok = False
                print(f"{numero}: DOCUMENTED DIVERGENCE — COBOL interest {c_int} / "
                      f"new balance {c_new} (undefined GnuCOBOL behaviour on an "
                      f"all-spaces field) | Java interest {j_int} / new balance "
                      f"{j_new} (deliberate: field = 0) | "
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
