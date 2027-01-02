      *  PACKLAY.CPY - tracciato record del file conti impacchettato.
      *  Stessi dati di CONTILAY.CPY, ma i campi numerici sono in
      *  COMP-3 (packed decimal): saldo 6 byte (11 cifre + segno),
      *  tasso 3 byte (5 cifre + segno), record totale 19 byte.
      *  Usato da PACKINT via COPY; specchiato in Java da
      *  PackLayout.java (stesse lunghezze, stessi offset).
       01  PACK-REC.
           05  PK-NUMERO        PIC X(10).
           05  PK-SALDO         PIC 9(9)V99 COMP-3.
           05  PK-TASSO         PIC 9V9999 COMP-3.
