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

## Reproduce it

```bash
python3 verify.py   # needs GnuCOBOL (cobc) and a JDK; exit 0 = identical
```

Expected output ends with:

```
TOTAL INTEREST: COBOL 3014.35 / Java 3014.35 | MATCH
RESULT: IDENTICAL — all monetary values match to the cent.
```
