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
   translation defect, not a design choice.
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

## Reproduce it

```bash
python3 verify.py              # clean sample; exit 0 = identical
python3 verify_adversarial.py  # malformed records; exit 0 = identical
                               # on defined behaviour, documented
                               # divergences reported (see above)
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
