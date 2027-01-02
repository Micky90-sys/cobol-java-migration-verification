import java.math.BigDecimal;

/**
 * Java mirror of PACKLAY.cpy — the binary record layout of
 * PACK.DAT, whose numeric fields are COMP-3 (packed decimal).
 * Same field sizes, same offsets, same implied-decimal scales
 * as the copybook the COBOL program uses.
 */
public final class PackLayout {

    /** PIC X(10) — account id. */
    public static final int NUMERO_LEN = 10;
    /** PIC 9(9)V99 COMP-3 — 11 digits + sign nibble = 6 bytes, 2 implied decimals. */
    public static final int SALDO_BYTES = 6;
    public static final int SALDO_DIGITS = 11;
    public static final int SALDO_SCALE = 2;
    /** PIC 9V9999 COMP-3 — 5 digits + sign nibble = 3 bytes, 4 implied decimals. */
    public static final int TASSO_BYTES = 3;
    public static final int TASSO_DIGITS = 5;
    public static final int TASSO_SCALE = 4;

    public static final int RECORD_LEN = NUMERO_LEN + SALDO_BYTES + TASSO_BYTES;
    public static final int NUMERO_OFF = 0;
    public static final int SALDO_OFF = NUMERO_OFF + NUMERO_LEN;
    public static final int TASSO_OFF = SALDO_OFF + SALDO_BYTES;

    private PackLayout() {
    }

    /**
     * Decode a COMP-3 field the way the GnuCOBOL 3.1.2 runtime was
     * measured to do it for an unsigned PIC 9 field (probe programs,
     * see DIFFERENCES.md): every digit nibble is accumulated at face
     * value — a nibble of 10 to 15 counts as 10 to 15, exactly like
     * the DISPLAY-field conversion — and the trailing sign nibble
     * is ignored (0xC, 0xF, 0xD, 0xB, 0xA and 0x0 all decode to the
     * same positive value). No truncation happens here: fitting to
     * the field size happens at the store points, through
     * Interest.fitToField, exactly as in the COBOL program.
     */
    static BigDecimal decodeComp3(byte[] buf, int off, int byteLen, int scale) {
        long v = 0;
        for (int i = 0; i < byteLen; i++) {
            int b = buf[off + i] & 0xFF;
            v = v * 10 + ((b >> 4) & 0xF);
            if (i < byteLen - 1) {
                v = v * 10 + (b & 0xF);
            }
        }
        return BigDecimal.valueOf(v).movePointLeft(scale);
    }
}
