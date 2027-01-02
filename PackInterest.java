import java.io.*;
import java.math.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/**
 * Faithful Java translation of PACKINT.cbl — the variant of the
 * interest batch whose input file (PACK.DAT) carries its numeric
 * fields in COMP-3 (packed decimal). Same computation as
 * Interest.java, step for step; only the input decoding differs.
 *
 * The COMP-3 decoding replicates the measured GnuCOBOL 3.1.2
 * behaviour for unsigned fields (probe programs; full findings in
 * DIFFERENCES.md): digit nibbles are accumulated at face value
 * (an invalid nibble of 10-15 counts as 10-15) and the sign
 * nibble is ignored. Field fitting at the store points is shared
 * with the DISPLAY variant (Interest.fitToField).
 */
public class PackInterest {

    public static void main(String[] args) throws Exception {
        byte[] all = Files.readAllBytes(Path.of("PACK.DAT"));
        List<String> out = new ArrayList<>();
        BigDecimal tot = BigDecimal.ZERO;
        int count = 0;
        for (int off = 0; off + PackLayout.RECORD_LEN <= all.length;
             off += PackLayout.RECORD_LEN) {
            String numero = new String(all, off + PackLayout.NUMERO_OFF,
                    PackLayout.NUMERO_LEN, StandardCharsets.US_ASCII);
            BigDecimal saldo = PackLayout.decodeComp3(all,
                    off + PackLayout.SALDO_OFF, PackLayout.SALDO_BYTES,
                    PackLayout.SALDO_SCALE);
            BigDecimal tasso = PackLayout.decodeComp3(all,
                    off + PackLayout.TASSO_OFF, PackLayout.TASSO_BYTES,
                    PackLayout.TASSO_SCALE);
            BigDecimal interesse = Interest.fitToField(
                    saldo.multiply(tasso).divide(new BigDecimal("100"), 2, RoundingMode.HALF_UP), 9);
            BigDecimal nuovo = Interest.fitToField(saldo.add(interesse), 9);
            tot = Interest.fitToField(tot.add(interesse), 11);
            count++;
            out.add(String.format(Locale.US, "%s;%012.2f;%013.2f", numero, interesse, nuovo));
        }
        Files.write(Path.of("MOVIMENTI-PACK-JAVA.DAT"), out);
        System.out.println("CONTI ELABORATI: " + count);
        System.out.printf(Locale.US, "TOTALE INTERESSI: %.2f%n", tot);
    }
}
