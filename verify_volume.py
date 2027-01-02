#!/usr/bin/env python3
"""Volume equivalence check: INTEREST.cbl vs. Interest.java on
1,000,000 records.

The input is produced by gen_volume.py (seeded, reproducible).
Both programs process the entire file. Comparing a million output
rows one by one in a table is not a usable report format, so the
comparison strategy is:

1. every output row is compared value by value (interest and new
   balance as exact decimals) while streaming both files — any
   mismatch is counted and the first few are printed;
2. a SHA-256 hash is computed over the canonical value stream
   (account;interest;new balance, one line per record, in file
   order) for each program; equal hashes plus zero mismatches
   mean the two value streams are identical;
3. the printed totals of the two runs are compared as decimals.

The wall-clock time of each run (program execution only, not
compilation) is measured and printed; DIFFERENCES.md records the
measured times with the machine they were measured on.

Exit code 0 = identical values on all 1,000,000 records and equal
totals. Exit code 1 = a difference was found.

Requirements: cobc (GnuCOBOL) on PATH or COBC env var; javac/java
on PATH or JAVA_HOME env var.
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED_RECORDS = 1_000_000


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


def parse_total(stdout_text):
    for line in stdout_text.splitlines():
        if "TOTALE INTERESSI:" in line:
            return Decimal(line.split("TOTALE INTERESSI:")[1].strip())
    return None


def stream_values(path):
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            numero, interesse, nuovo_saldo = line.split(";")
            yield numero.strip(), Decimal(interesse), Decimal(nuovo_saldo)


def main():
    cobc = find_tool("COBC", ["cobc"])
    java_home = os.environ.get("JAVA_HOME", "")
    javac = find_tool("JAVAC", ["javac"], [Path(java_home) / "bin"] if java_home else [])
    java = find_tool("JAVA", ["java"], [Path(java_home) / "bin"] if java_home else [])

    work = Path(tempfile.mkdtemp(prefix="cobol-verify-volume-"))
    try:
        gen = subprocess.run([sys.executable, str(HERE / "gen_volume.py"),
                              str(work / "CONTI.DAT")],
                             check=True, capture_output=True, text=True)
        print(gen.stdout.strip())

        subprocess.run([cobc, "-x", "-I", str(HERE), str(HERE / "INTEREST.cbl"),
                        "-o", str(work / "interest")],
                       check=True, capture_output=True, text=True)
        subprocess.run([javac, "-d", str(work), str(HERE / "Interest.java"),
                        str(HERE / "ContiLayout.java")],
                       check=True, capture_output=True, text=True)

        start = time.perf_counter()
        cobol_run = subprocess.run([str(work / "interest")], cwd=work,
                                   check=True, capture_output=True, text=True)
        cobol_time = time.perf_counter() - start

        start = time.perf_counter()
        java_run = subprocess.run([java, "-cp", str(work), "Interest"], cwd=work,
                                  check=True, capture_output=True, text=True)
        java_time = time.perf_counter() - start

        cobol_hash = hashlib.sha256()
        java_hash = hashlib.sha256()
        mismatches = 0
        count = 0
        cobol_rows = stream_values(work / "MOVIMENTI.DAT")
        java_rows = stream_values(work / "MOVIMENTI-JAVA.DAT")
        for c_row, j_row in zip(cobol_rows, java_rows):
            count += 1
            cobol_hash.update(f"{c_row[0]};{c_row[1]:.2f};{c_row[2]:.2f}\n".encode())
            java_hash.update(f"{j_row[0]};{j_row[1]:.2f};{j_row[2]:.2f}\n".encode())
            if c_row != j_row:
                mismatches += 1
                if mismatches <= 5:
                    print(f"MISMATCH record {count}: COBOL {c_row} / Java {j_row}")
        # zip stops at the shorter stream; count any remainder.
        cobol_extra = sum(1 for _ in cobol_rows)
        java_extra = sum(1 for _ in java_rows)
        if cobol_extra or java_extra:
            mismatches += cobol_extra + java_extra
            print(f"ROW COUNT differs: COBOL extra {cobol_extra}, Java extra {java_extra}")
        total_rows = count + cobol_extra + java_extra

        cobol_total = parse_total(cobol_run.stdout)
        java_total = parse_total(java_run.stdout)

        ok = (mismatches == 0
              and cobol_hash.digest() == java_hash.digest()
              and cobol_total is not None and cobol_total == java_total
              and total_rows == EXPECTED_RECORDS)

        print(f"RECORDS COMPARED: {total_rows} (expected {EXPECTED_RECORDS})")
        print(f"MISMATCHES: {mismatches}")
        print(f"SHA-256 of canonical value stream: COBOL {cobol_hash.hexdigest()}")
        print(f"SHA-256 of canonical value stream: Java  {java_hash.hexdigest()}")
        print(f"TOTAL INTEREST: COBOL {cobol_total} / Java {java_total} | "
              f"{'MATCH' if cobol_total == java_total else 'DIFFER'}")
        print(f"RUN TIME: COBOL {cobol_time:.2f} s | Java {java_time:.2f} s "
              f"(program execution only, compilation excluded)")
        print("RESULT:", f"IDENTICAL — all {total_rows} records match to the cent."
              if ok else "DIFFERENCES FOUND — see above.")
        return 0 if ok else 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
