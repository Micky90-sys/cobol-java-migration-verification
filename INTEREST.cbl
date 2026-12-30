       IDENTIFICATION DIVISION.
       PROGRAM-ID. INTEREST.
      *
      *  Batch giornaliero: interessi attivi su conti correnti.
      *  Legge CONTI.DAT, scrive MOVIMENTI.DAT e un report.
      *
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT CONTI-FILE ASSIGN TO "CONTI.DAT"
               ORGANIZATION IS LINE SEQUENTIAL.
           SELECT MOV-FILE ASSIGN TO "MOVIMENTI.DAT"
               ORGANIZATION IS LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  CONTI-FILE.
       01  CONTI-REC.
           05  CT-NUMERO        PIC X(10).
           05  CT-SALDO         PIC 9(9)V99.
           05  CT-TASSO         PIC 9V9999.
       FD  MOV-FILE.
       01  MOV-REC              PIC X(40).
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
           OPEN INPUT CONTI-FILE
           OPEN OUTPUT MOV-FILE
           PERFORM UNTIL WS-FINE = "Y"
               READ CONTI-FILE
                   AT END MOVE "Y" TO WS-FINE
                   NOT AT END
                       PERFORM ELABORA-CONTO
               END-READ
           END-PERFORM
           CLOSE CONTI-FILE MOV-FILE
           DISPLAY "CONTI ELABORATI: " WS-CONTEGGIO
           DISPLAY "TOTALE INTERESSI: " WS-TOT-INTERESSI
           STOP RUN.
       ELABORA-CONTO.
           COMPUTE WS-INTERESSE ROUNDED =
               CT-SALDO * CT-TASSO / 100
           ADD WS-INTERESSE TO CT-SALDO GIVING WS-NUOVO-SALDO
           ADD WS-INTERESSE TO WS-TOT-INTERESSI
           ADD 1 TO WS-CONTEGGIO
           MOVE CT-NUMERO TO MB-NUMERO
           MOVE WS-INTERESSE TO MB-INTERESSE
           MOVE WS-NUOVO-SALDO TO MB-NUOVO-SALDO
           MOVE MOV-BUILD TO MOV-REC
           WRITE MOV-REC.
       END PROGRAM INTEREST.
