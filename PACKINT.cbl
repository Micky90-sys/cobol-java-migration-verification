       IDENTIFICATION DIVISION.
       PROGRAM-ID. PACKINT.
      *
      *  Variante di INTEREST con input impacchettato: legge
      *  PACK.DAT (record binari da 19 byte, campi numerici in
      *  COMP-3, tracciato in PACKLAY.CPY), scrive
      *  MOVIMENTI-PACK.DAT e lo stesso report di INTEREST.
      *  Stessa logica di calcolo, cambia solo la codifica
      *  dell'input.
      *
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT PACK-FILE ASSIGN TO "PACK.DAT"
               ORGANIZATION IS SEQUENTIAL.
           SELECT MOVP-FILE ASSIGN TO "MOVIMENTI-PACK.DAT"
               ORGANIZATION IS LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  PACK-FILE.
       COPY PACKLAY.
       FD  MOVP-FILE.
       01  MOVP-REC             PIC X(40).
       WORKING-STORAGE SECTION.
       01  WS-FINE              PIC X VALUE "N".
       01  WS-INTERESSE         PIC 9(9)V99.
       01  WS-NUOVO-SALDO       PIC 9(9)V99.
       01  WS-TOT-INTERESSI     PIC 9(11)V99 VALUE 0.
       01  WS-CONTEGGIO         PIC 9(5) VALUE 0.
       01  MOV-BUILD.
           05  MB-NUMERO        PIC X(10).
           05  FILLER           PIC X VALUE ";".
           05  MB-INTERESSE     PIC 9(9).99.
           05  FILLER           PIC X VALUE ";".
           05  MB-NUOVO-SALDO   PIC 9(9).99.
       PROCEDURE DIVISION.
       MAIN.
           OPEN INPUT PACK-FILE
           OPEN OUTPUT MOVP-FILE
           PERFORM UNTIL WS-FINE = "Y"
               READ PACK-FILE
                   AT END MOVE "Y" TO WS-FINE
                   NOT AT END
                       PERFORM ELABORA-CONTO
               END-READ
           END-PERFORM
           CLOSE PACK-FILE MOVP-FILE
           DISPLAY "CONTI ELABORATI: " WS-CONTEGGIO
           DISPLAY "TOTALE INTERESSI: " WS-TOT-INTERESSI
           STOP RUN.
       ELABORA-CONTO.
           COMPUTE WS-INTERESSE ROUNDED =
               PK-SALDO * PK-TASSO / 100
           ADD WS-INTERESSE TO PK-SALDO GIVING WS-NUOVO-SALDO
           ADD WS-INTERESSE TO WS-TOT-INTERESSI
           ADD 1 TO WS-CONTEGGIO
           MOVE PK-NUMERO TO MB-NUMERO
           MOVE WS-INTERESSE TO MB-INTERESSE
           MOVE WS-NUOVO-SALDO TO MB-NUOVO-SALDO
           MOVE MOV-BUILD TO MOVP-REC
           WRITE MOVP-REC.
       END PROGRAM PACKINT.
