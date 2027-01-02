/**
 * Java mirror of CONTILAY.cpy — the fixed-length DISPLAY record
 * layout of CONTI.DAT. Same field lengths, same offsets, same
 * implied-decimal scales as the copybook the COBOL program uses.
 * If the copybook changes, this class changes with it.
 */
public final class ContiLayout {

    /** PIC X(10) — account id. */
    public static final int NUMERO_LEN = 10;
    /** PIC 9(9)V99 — 11 digit characters, 2 implied decimals. */
    public static final int SALDO_DIGITS = 11;
    public static final int SALDO_SCALE = 2;
    /** PIC 9V9999 — 5 digit characters, 4 implied decimals. */
    public static final int TASSO_DIGITS = 5;
    public static final int TASSO_SCALE = 4;

    public static final int RECORD_LEN = NUMERO_LEN + SALDO_DIGITS + TASSO_DIGITS;
    public static final int NUMERO_OFF = 0;
    public static final int SALDO_OFF = NUMERO_OFF + NUMERO_LEN;
    public static final int TASSO_OFF = SALDO_OFF + SALDO_DIGITS;

    private ContiLayout() {
    }
}
