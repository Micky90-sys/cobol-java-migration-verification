import java.io.*;
import java.math.*;
import java.nio.file.*;
import java.util.*;

/**
 * Faithful Java translation of INTEREST.cbl (daily interest batch).
 *
 * "Faithful" includes the COBOL runtime's field semantics, not just the
 * happy path — see DIFFERENCES.md for the full verification report,
 * including the adversarial-input findings summarised here:
 *
 * 1. DISPLAY numeric parsing (measured on GnuCOBOL 3.1.2, probe programs):
 *    a PIC 9 field's bytes are accumulated as v = v*10 + (byte - '0').
 *    Digit bytes contribute their value; other bytes contribute their
 *    offset from '0' (space = -16, 'A' = +17, ...). If the running total
 *    would go negative it restarts from 0. This reproduces the COBOL
 *    result exactly on every input where that result is a stable
 *    function of the field content (clean digits, letters anywhere,
 *    spaces in most positions).
 *
 * 2. Documented exception: for a few byte patterns (an all-spaces field,
 *    a space as the last byte of a low-value field, a space after a
 *    running value of exactly 1) GnuCOBOL 3.1.2 returns large values
 *    that depend on the surrounding program — the same all-spaces
 *    balance reads as 40,737,095,516.00 inside INTEREST but as
 *    467,440,737,095,516.00 inside a probe program. That is undefined
 *    implementation behaviour, not a specification, so it is NOT
 *    replicated: this port applies rule 1 (an all-spaces field is 0).
 *
 * 3. Store truncation: assigning to PIC 9(9)V99 without ON SIZE ERROR
 *    drops high-order digits. Interest, new balance and (at 9(11)V99)
 *    the running total are fitted to their field sizes the same way.
 */
public class Interest {

    /** Parse a COBOL DISPLAY numeric field: digit bytes are accumulated
     *  as (byte - '0'), running total clamped at zero. See note 1 above. */
    static BigDecimal parseCobolNumeric(String field, int scale) {
        long v = 0;
        for (int i = 0; i < field.length(); i++) {
            v = v * 10 + (field.charAt(i) - '0');
            if (v < 0) {
                v = 0;
            }
        }
        return BigDecimal.valueOf(v).movePointLeft(scale);
    }

    /** Fit a non-negative value into a PIC 9(intDigits) field the way a
     *  COBOL store does: high-order digits beyond the field are dropped. */
    static BigDecimal fitToField(BigDecimal value, int intDigits) {
        BigDecimal limit = BigDecimal.TEN.pow(intDigits);
        return value.compareTo(limit) >= 0 ? value.remainder(limit) : value;
    }

    public static void main(String[] args) throws Exception {
        List<String> lines = Files.readAllLines(Path.of("CONTI.DAT"));
        List<String> out = new ArrayList<>();
        BigDecimal tot = BigDecimal.ZERO;
        int count = 0;
        for (String rawLine : lines) {
            if (rawLine.isEmpty()) continue;
            // LINE SEQUENTIAL: short records are space-padded by COBOL.
            // Field offsets/lengths come from ContiLayout, the Java
            // mirror of the CONTILAY.cpy copybook.
            String line = String.format("%-" + ContiLayout.RECORD_LEN + "s", rawLine);
            String numero = line.substring(ContiLayout.NUMERO_OFF,
                    ContiLayout.NUMERO_OFF + ContiLayout.NUMERO_LEN);
            BigDecimal saldo = parseCobolNumeric(line.substring(ContiLayout.SALDO_OFF,
                    ContiLayout.SALDO_OFF + ContiLayout.SALDO_DIGITS), ContiLayout.SALDO_SCALE);
            BigDecimal tasso = parseCobolNumeric(line.substring(ContiLayout.TASSO_OFF,
                    ContiLayout.TASSO_OFF + ContiLayout.TASSO_DIGITS), ContiLayout.TASSO_SCALE);
            BigDecimal interesse = fitToField(
                    saldo.multiply(tasso).divide(new BigDecimal("100"), 2, RoundingMode.HALF_UP), 9);
            BigDecimal nuovo = fitToField(saldo.add(interesse), 9);
            tot = fitToField(tot.add(interesse), 11);
            count++;
            out.add(String.format(Locale.US, "%s;%012.2f;%013.2f", numero, interesse, nuovo));
        }
        Files.write(Path.of("MOVIMENTI-JAVA.DAT"), out);
        System.out.println("CONTI ELABORATI: " + count);
        System.out.printf(Locale.US, "TOTALE INTERESSI: %.2f%n", tot);
    }
}
