import java.io.*;
import java.math.*;
import java.nio.file.*;
import java.util.*;

public class Interest {
    public static void main(String[] args) throws Exception {
        List<String> lines = Files.readAllLines(Path.of("CONTI.DAT"));
        List<String> out = new ArrayList<>();
        BigDecimal tot = BigDecimal.ZERO;
        int count = 0;
        for (String line : lines) {
            if (line.isBlank()) continue;
            String numero = line.substring(0, 10);
            BigDecimal saldo = new BigDecimal(line.substring(10, 21)).movePointLeft(2);
            BigDecimal tasso = new BigDecimal(line.substring(21, 26)).movePointLeft(4);
            BigDecimal interesse = saldo.multiply(tasso).divide(new BigDecimal("100"), 2, RoundingMode.HALF_UP);
            BigDecimal nuovo = saldo.add(interesse);
            tot = tot.add(interesse);
            count++;
            out.add(String.format(Locale.US, "%s;%012.2f;%013.2f", numero, interesse, nuovo));
        }
        Files.write(Path.of("MOVIMENTI-JAVA.DAT"), out);
        System.out.println("CONTI ELABORATI: " + count);
        System.out.printf(Locale.US, "TOTALE INTERESSI: %.2f%n", tot);
    }
}
