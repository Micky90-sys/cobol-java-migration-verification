# COBOL → Java Migration Verification — Worked Sample

A complete, runnable sample of a **migration verification**: a legacy COBOL
batch module, its faithful Java translation, and an automated check proving
the two produce identical monetary results — to the cent.

> This is a demonstration sample built for evaluation purposes, with
> synthetic data. It is not client work and does not represent past
> employment or engagements.

## What's in here

| File | What it is |
|---|---|
| `INTEREST.cbl` | The original: a GnuCOBOL batch program that reads current accounts from a fixed-length file, computes accrued interest per account, and writes a movements file. |
| `Interest.java` | The faithful Java translation (Java 21, `BigDecimal` throughout, no floating point for money). |
| `CONTI.DAT` | Sample input: 3 accounts in mainframe-style fixed-length records. |
| `MOVIMENTI.DAT` | Expected output of the COBOL program. |
| `MOVIMENTI-JAVA.DAT` | Expected output of the Java program. |
| `verify.py` | Recompiles both programs from source, re-runs them on the same input, and compares every monetary value. Exit 0 = identical. |
| `CONTI-ADVERSARIAL.DAT` | Attack set: 6 records with malformed numeric fields (spaces, a letter, an all-spaces field, a balance that overflows its field). |
| `MOVIMENTI-ADV.DAT` | Expected output of the COBOL program on the adversarial set. |
| `MOVIMENTI-JAVA-ADV.DAT` | Expected output of the Java program on the adversarial set. |
| `verify_adversarial.py` | Same check as `verify.py`, on the adversarial set. Exit 0 = identical on defined behaviour, with the documented divergences reported. |
| `DIFFERENCES.md` | The verification report for this module — method, per-account comparison tables (clean and adversarial), and every difference found, stated explicitly. |

## Run the check

```bash
python3 verify.py
python3 verify_adversarial.py
```

Requires GnuCOBOL (`cobc`) and a JDK (`javac`/`java`, or set `JAVA_HOME`).
Result on the sample data: **3 accounts, total interest €3,014.35, identical
in both implementations** — see `DIFFERENCES.md` for the full report,
including the one presentational difference in output formatting.

## The adversarial set — where a real divergence was hiding

Equivalence on clean data is necessary but not sufficient, so the sample
also attacks the translation with malformed records. It found real
divergences, now fixed: the first Java version **crashed** on any
numeric field containing a space or a letter (killing the whole batch),
and — worse, because it was silent — produced a balance
**€1,000,000,000.00 too high** on the record whose new balance overflows
its COBOL field, because COBOL stores drop high-order digits and the
naive port did not. The fixed port replicates the measured GnuCOBOL
field semantics (a space inside a field is worth −16, an `A` is worth
+17 — see the report) and the store truncation. One case is a
**documented divergence, not a match**: on an all-spaces balance field
GnuCOBOL itself returns program-dependent garbage (two different values
in two different programs), so the port deliberately treats it as 0 and
says so. Running the same check in CI then proved the wider point:
on the GitHub Actions runner the three space/letter records diverged
by €18.40 in total interest, so malformed-byte conversion is not
stable across GnuCOBOL versions and is reported as a documented
divergence rather than replicated. The clean sample, the overflow
record and the control record match exactly in both implementations;
see `DIFFERENCES.md` for the numbers.

## The service this sample demonstrates

**COBOL → Java migration verification**, fixed scope, one module at a time.

**You send:**
- One COBOL module (program or copybook-driven routine), and
- A sample of its input data — anonymised or synthetic is fine.

**You get back:**
- A faithful Java translation of the module (same logic, same record
  layouts, same rounding rules — no silent redesign),
- An automated equivalence check that re-runs both versions on your sample
  data and compares the results value by value,
- A differences report in the format of `DIFFERENCES.md`: what matches,
  what differs, and whether each difference is monetary or presentational.

**How engagements work:**
- Fixed-scope pilot first: a single module, agreed in writing before work
  starts. If the pilot report is useful, we scale module by module.
- Written-first, asynchronous collaboration: requirements, questions and
  delivery notes in writing (email / ticket / shared repo), so every
  decision is on record.
- Delivery through a private repository: branch per module, pull request
  with the translation, the check, and the report.

## Why verification is a separate step

Machine translation — human or AI-assisted — of legacy code is fast now.
What stays expensive is *trusting* the result in a system that moves money.
An independent, reproducible equivalence check on your own data is the
cheapest way to close that gap before a module goes anywhere near
production.

## Contact

Nerlin Makaya Nsimba — Backend Partner (Python / Java)
Based in Dalmine, near Milan, Italy (CET) · EN / FR / IT
makaya90@gmail.com
