# Verification Report — INTEREST: COBOL → Java

**Module:** `INTEREST` — daily batch job that reads current accounts from a
fixed-length file, computes accrued interest for each account, and writes a
movements file with the interest credited and the new balance.

**Purpose of this document:** show exactly how a translated module is checked
against the original, and what the comparison found. This is the same format
used for client verification reports.

## Method

1. **Faithful translation, not a redesign.** The Java version (`Interest.java`)
   follows the COBOL program (`INTEREST.cbl`) step by step: same input record
   layout, same order of operations, same output structure. Nothing was
   "modernised" along the way, so any behavioural difference would be a
   translation defect, not a design choice. The record layout itself lives
   in a copybook (`CONTILAY.cpy`, pulled into the COBOL program with `COPY`)
   and is mirrored on the Java side by `ContiLayout.java`, which supplies
   the field offsets, lengths and scales `Interest.java` uses — the same
   single-source-of-truth discipline a real codebase applies to shared
   layouts.
2. **Same input.** Both programs ran on the identical `CONTI.DAT` sample
   (3 accounts, fixed-length records: 10-char account id, 11-digit balance
   with 2 implied decimals, 5-digit rate with 4 implied decimals).
3. **Same rounding rule.** The COBOL `COMPUTE ... ROUNDED` (round half up to
   2 decimals) is matched in Java by `BigDecimal` with
   `RoundingMode.HALF_UP`. Money is never handled in floating point.
4. **Automated comparison.** `verify.py` recompiles both programs from
   source, re-runs them in a clean directory, and compares every monetary
   value as an exact decimal. It exits non-zero if any value differs.

## Results

| Account | Balance (€) | Rate % | COBOL interest (€) | COBOL new balance (€) | Java interest (€) | Java new balance (€) | Match |
|---|---|---|---|---|---|---|---|
| IT00000001 | 123,456.70 | 1.5000 | 1,851.85 | 125,308.55 | 1,851.85 | 125,308.55 | ✓ |
| IT00000002 | 9,876.54 | 0.0000 | 0.00 | 9,876.54 | 0.00 | 9,876.54 | ✓ |
| IT00000003 | 50,000.00 | 2.3250 | 1,162.50 | 51,162.50 | 1,162.50 | 51,162.50 | ✓ |
| **Total interest** | | | **3,014.35** | | **3,014.35** | | ✓ |

Accounts processed: 3 / 3 in both programs.

## Differences found

**Monetary differences: NONE.** Every interest amount and every new balance
is identical to the cent between the COBOL original and the Java translation,
including the total.

**Presentational differences (output formatting only, values unaffected):**

- In `MOVIMENTI.DAT` (COBOL), the new-balance field is 12 characters wide
  (picture `9(9).99`: 9 integer digits, decimal point, 2 decimals).
- In `MOVIMENTI-JAVA.DAT` (Java), the same field is formatted to 13
  characters (`%013.2f`), so each Java line carries **one extra leading
  zero** in the new-balance field (e.g. `0000125308.55` vs `000125308.55`).
- The interest field is 12 characters in both outputs and matches exactly.
- A byte-for-byte `diff` of the two files therefore shows a difference on
  every line; the value-level comparison in `verify.py` shows none. If a
  downstream consumer requires byte-identical files, the Java format string
  is a one-line change — flagged here rather than silently "fixed", because
  in a real migration the target format is the client's decision.

## Adversarial records — attacking the translation with malformed input

Clean data is the easy half of a migration. The dangerous divergences
between a COBOL original and its translation appear on **malformed
records**: numeric fields containing spaces or letters, and values that
overflow their field. `CONTI-ADVERSARIAL.DAT` contains six such records.
Both programs were run on them; the Java version was then fixed, and
`verify_adversarial.py` re-runs the whole set.

### What the COBOL original actually does (measured, not assumed)

GnuCOBOL 3.1.2 was probed with dedicated test programs to establish how
it converts a `PIC 9` DISPLAY field containing non-digit bytes. The
measured rule: bytes are accumulated left to right as
`v = v*10 + (byte - '0')`, and if the running total would go negative
it restarts from 0. Consequences:

- A **space** inside a field contributes **−16** whenever the running
  total is at least 2 at that point — not 0. `ADV0000001`'s balance
  bytes `0000012 456` are read by COBOL as **€1,044.56** (a naive
  space→0 port would compute €1,204.56; the "intended" value was
  €1,234.56). `ADV0000002`'s rate bytes `15 00` are read as **1.3400**,
  not 1.5000.
- A **letter** contributes its offset from `'0'`: `'A'` = +17.
  `ADV0000006`'s balance `0000012345A` is read as **€1,234.67**.
- A **store that overflows** its field drops the high-order digits
  (no `ON SIZE ERROR` clause): `ADV0000004`'s new balance
  €1,099,998,999.99 is stored as **€99,998,999.99**.

One input class has **no defined COBOL behaviour to replicate**: an
all-spaces numeric field (and, found while probing, a space as the last
byte of a low-value field, or a space after a running total of exactly
1). GnuCOBOL returns large values that are **not a function of the
field content**: the identical all-spaces balance reads as
€40,737,095,516.00 inside `INTEREST` but as €467,440,737,095,516.00
inside a probe program — deterministic per program, meaningless as a
specification. The Java port deliberately treats an all-spaces field
as 0 for this class and the divergence is documented, not hidden
(see `ADV0000003` below).

### Results

| Account | Input defect | COBOL interest / new balance (€) | Java before fix | Java after fix (€) | Status |
|---|---|---|---|---|---|
| ADV0000001 | Space inside balance (replaces a digit) | 15.67 / 1,060.23 | **Crash** — `NumberFormatException` on the space; no output file written at all | 15.67 / 1,060.23 | ✓ Match |
| ADV0000002 | Space inside rate | 134.00 / 10,134.00 | **Crash** — same exception | 134.00 / 10,134.00 | ✓ Match |
| ADV0000003 | Balance field all spaces | 611,056,432.74 / 348,151,948.74 — **undefined behaviour** (from the €40,737,095,516.00 "balance" above) | **Crash** — same exception | 0.00 / 0.00 (deliberate: field = 0) | ⚠ Documented divergence |
| ADV0000004 | Balance at field maximum €999,999,999.99, rate 9.9999 → new balance overflows `PIC 9(9)V99` | 99,999,000.00 / 99,998,999.99 | Runs, but new balance **1,099,998,999.99** — silently €1,000,000,000.00 too high (the digit COBOL drops) | 99,999,000.00 / 99,998,999.99 | ✓ Match |
| ADV0000005 | Zero balance, rate 2.3250 (control) | 0.00 / 0.00 | 0.00 / 0.00 | 0.00 / 0.00 | ✓ Match |
| ADV0000006 | Letter `A` as last balance digit | 18.52 / 1,253.19 | **Crash** — `NumberFormatException` on `A` | 18.52 / 1,253.19 | ✓ Match |

Total interest over the five defined-behaviour records:
**€99,999,168.19 in both programs** under the locally measured
GnuCOBOL 3.1.2. (The COBOL run's own printed total,
€711,055,600.93, includes the undefined-behaviour record's
€611,056,432.74.)

**CI finding (2026-12-30): malformed-byte conversion is not stable
across GnuCOBOL versions.** The same check on the GitHub Actions runner
produced a COBOL total of **€99,999,186.59** against Java's
€99,999,168.19 — a €18.40 difference on records `ADV0000001`,
`ADV0000002` and `ADV0000006`, the three records with a space or a
letter inside a numeric field. The clean sample and the overflow and
control records still matched exactly. Conclusion: how a COBOL runtime
converts non-digit bytes in a `PIC 9` field is implementation
behaviour that changes between versions, not a specification a
migration can or should replicate byte for byte. The Java port keeps
the documented 3.1.2-measured parsing (so malformed input never crashes
the batch), and `verify_adversarial.py` now asserts those documented
Java values for the three malformed-byte records while reporting the
COBOL values, instead of requiring a cross-version match. In a real
migration this is the point where the client decides the policy for
malformed records — reject, quarantine, or a stated parsing rule —
rather than inheriting whichever garbage a runtime version produces.

### The fix

Two changes to `Interest.java`, both driven by the measurements above:

1. **COBOL field parsing** (`parseCobolNumeric`): accumulate each byte
   as `(byte - '0')` with the running total clamped at zero, instead of
   handing the raw field to `BigDecimal` — which threw on any non-digit
   byte and killed the whole batch on the first malformed record.
2. **Store truncation** (`fitToField`): interest, new balance and the
   running total are fitted to their COBOL field sizes
   (`9(9)V99` / `9(11)V99`), dropping high-order digits exactly as a
   COBOL store without `ON SIZE ERROR` does. This is the silent one:
   the pre-fix port *ran* on `ADV0000004` and produced a balance
   €1,000,000,000.00 too high, with no error anywhere.

The crash on malformed input was the lucky failure mode — loud and
immediate. The overflow divergence was the dangerous one: correct-
looking output, wrong money. Both are now covered by
`verify_adversarial.py`, which exits non-zero if any value diverges
outside the documented exceptions (the all-spaces record and, since
the CI finding above, the three malformed-byte records whose COBOL
conversion is version-dependent).

## COMP-3 variant — the same batch on packed-decimal input

Real account files rarely carry DISPLAY numerics: balances and rates
are usually **COMP-3 (packed decimal)** — two digit nibbles per byte
plus a trailing sign nibble. `PACKINT.cbl` is the same batch with
that input encoding: 19-byte binary records (layout in the copybook
`PACKLAY.cpy`, mirrored in Java by `PackLayout.java`), decoded by
`PackInterest.java`. Same computation, same rounding, same store
fitting — only the input decoding differs. The packed input files
are generated by the check scripts from documented record tables,
encoded the way GnuCOBOL itself writes unsigned COMP-3 (sign nibble
`0xF`, measured with a writer probe).

### Clean sample

The same three accounts as `CONTI.DAT`, packed. Result: **identical
to the cent**, total interest **€3,014.35 in both programs** — the
packed and DISPLAY variants agree with each other as well
(`verify_pack.py`).

### What the runtime does with malformed packed fields (measured)

Probe programs established how GnuCOBOL 3.1.2 converts COMP-3 fields
whose bytes are not valid packed decimal:

- **The sign nibble of an unsigned field is ignored.** `0xC`, `0xF`,
  `0xD` (negative), `0xB`, `0xA` and `0x0` all decode to the same
  positive value.
- **Digit nibbles are accumulated at face value.** A nibble of `0xA`
  counts as 10 and `0xF` as 15, the same accumulation rule measured
  for DISPLAY fields: the balance bytes `00 01 23 4A 67 0F` are read
  as **€123,506.70**, not €123,456.70.
- **Field fitting still happens at the stores, not at the read.**
  A balance field of all `0xFF` bytes accumulates to
  €1,666,666,666.65 — beyond the field's own `9(9)V99` capacity —
  and the computation uses that full value; only the stores
  (interest, new balance, total) truncate, exactly as in the
  DISPLAY program.

`PackLayout.decodeComp3` implements precisely those rules, and
`verify_pack_adversarial.py` runs seven malformed packed records
through both programs:

| Account | Input defect | COBOL interest / new balance (€) | Java interest / new balance (€) | Status |
|---|---|---|---|---|
| PADV000001 | Sign nibble `0xB` on balance | 1,851.85 / 125,308.55 | 1,851.85 / 125,308.55 | ✓ Match |
| PADV000002 | Digit nibble `0xA` inside balance | 1,852.60 / 125,359.30 | 1,852.60 / 125,359.30 | ✓ Match |
| PADV000003 | Sign nibble `0xD` (negative) on unsigned balance | 1,851.85 / 125,308.55 | 1,851.85 / 125,308.55 | ✓ Match |
| PADV000004 | Balance at field maximum, new balance overflows | 99,999,000.00 / 99,998,999.99 | 99,999,000.00 / 99,998,999.99 | ✓ Match |
| PADV000005 | Zero balance (control) | 0.00 / 0.00 | 0.00 / 0.00 | ✓ Match |
| PADV000006 | Digit nibble `0xF` inside rate (rate read as 1.6500) | 1.65 / 101.65 | 1.65 / 101.65 | ✓ Match |
| PADV000007 | Every balance nibble `0xF` (accumulates past field capacity) | 25,000,000.00 / 691,666,666.65 | 25,000,000.00 / 691,666,666.65 | ✓ Match |

Total interest over the seven records: **€125,004,557.95 in both
programs. No documented exceptions were needed** — unlike the
DISPLAY malformed-byte cases above, the packed-decimal conversion
rules measured here are the ordinary arithmetic of the format, and
the port replicates them exactly. The standing caveat applies
unchanged: conversion of invalid bytes is runtime behaviour, so on
a client's system the probes are re-run against that system's
compiler before any of this is relied on.

## Volume test — 1,000,000 records

Three accounts prove equivalence on samples; a batch job lives or
dies on full files. `gen_volume.py` generates **1,000,000 records**
in the `CONTI.DAT` layout (seeded generator, byte-identical on
every run; balances up to €999,999.99, rates 0.0000–5.0000 — valid
production-shaped data, overflow cases stay in the adversarial
sets). `verify_volume.py` runs both programs over the whole file
and compares:

- **every record**, value by value, while streaming both outputs;
- a **SHA-256 hash of the canonical value stream** (account,
  interest, new balance per line, in file order) for each program;
- the **printed totals** of the two runs.

Measured result (this machine: a shared-CPU Linux VM, ~1.5 vCPU /
6 GB RAM, GnuCOBOL 3.1.2, Temurin JDK 21):

| | COBOL | Java |
|---|---|---|
| Records processed | 1,000,000 | 1,000,000 |
| Value mismatches | 0 | 0 |
| SHA-256 of value stream | `896678ae1eff6e9b2011ebc51c4737170f35ed90178873c4cc72496ba2f59877` | `896678ae1eff6e9b2011ebc51c4737170f35ed90178873c4cc72496ba2f59877` |
| Total interest (€) | 12,500,389,462.14 | 12,500,389,462.14 |
| Run time (execution only) | 1.27 s | 16.21 s |

**Monetary differences at volume: NONE** — all 1,000,000 records
identical to the cent, hashes equal, totals equal. The run-time
gap is real and is reported, not hidden: the COBOL original
processes the file about thirteen times faster than this Java
port, whose per-record work is dominated by text parsing and
formatting in a translation that deliberately prioritises
identical semantics over speed. A production port would profile
and optimise the I/O path *after* equivalence is proven — in that
order, because a fast port that moves different money is worse
than a slow one that moves the same money. The volume check also
runs in CI, so the equivalence result (not the times, which are
machine-specific) is re-verified on every push.

## Reproduce it

```bash
python3 verify.py              # clean sample; exit 0 = identical
python3 verify_adversarial.py  # malformed records; exit 0 = identical
                               # on defined behaviour, documented
                               # divergences reported (see above)
python3 verify_pack.py         # COMP-3 clean sample; exit 0 = identical
python3 verify_pack_adversarial.py
                               # malformed packed records; exit 0 =
                               # identical (no exceptions needed locally)
python3 verify_volume.py       # 1,000,000 records; exit 0 = identical
                               # values, equal hashes, equal totals
```

Expected output of `verify.py` ends with:

```
TOTAL INTEREST: COBOL 3014.35 / Java 3014.35 | MATCH
RESULT: IDENTICAL — all monetary values match to the cent.
```

Expected output of `verify_adversarial.py` ends with:

```
TOTAL INTEREST (documented exceptions excluded): COBOL 99999000.00 / Java 99999000.00 | MATCH
RESULT: IDENTICAL on all defined behaviour — divergences only as documented.
```

Expected output of `verify_pack_adversarial.py` ends with:

```
TOTAL INTEREST (documented exceptions excluded): COBOL 125004557.95 / Java 125004557.95 | MATCH
RESULT: IDENTICAL on all defined behaviour — divergences only as documented.
```

Expected output of `verify_volume.py` ends with (times vary by machine):

```
RECORDS COMPARED: 1000000 (expected 1000000)
MISMATCHES: 0
TOTAL INTEREST: COBOL 12500389462.14 / Java 12500389462.14 | MATCH
RESULT: IDENTICAL — all 1000000 records match to the cent.
```
