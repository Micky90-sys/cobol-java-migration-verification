      *  CONTILAY.CPY - tracciato record del file conti.
      *  Layout del record di CONTI.DAT: campi DISPLAY a lunghezza
      *  fissa, saldo con 2 decimali impliciti, tasso con 4 decimali
      *  impliciti. Usato da INTEREST via COPY; specchiato in Java
      *  da ContiLayout.java (stesse lunghezze, stessi offset).
       01  CONTI-REC.
           05  CT-NUMERO        PIC X(10).
           05  CT-SALDO         PIC 9(9)V99.
           05  CT-TASSO         PIC 9V9999.
