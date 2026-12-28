# AI Video Studio · Guida rapida

1. Scarica lo ZIP ed estrailo in Documenti. Lascia la cartella in una posizione stabile.
2. Apri il terminale nella cartella che contiene VERSION. Su Mac puoi aprire Terminale, scrivere cd seguito da uno spazio, trascinare la cartella nella finestra e premere Invio.
3. Leggi [le istruzioni di installazione](SETUP.md). Su Mac serve [Homebrew](https://brew.sh), su Windows serve WinGet per l’installazione automatica. Esegui una riga per volta.

**Mac**

~~~sh
sh SETUP.sh --tools --demo
sh SETUP.sh studio
~~~

**Windows · PowerShell**

~~~powershell
.\SETUP.ps1 --tools --demo
.\SETUP.ps1 studio
~~~

Il primo comando installa gli strumenti e verifica l’editor con filmati di prova temporanei. Il secondo apre la finestra di selezione. Scegli una cartella con video MP4, assegna un nome al progetto e indica una cartella di uscita separata. Per iniziare salta il modello di segmentazione e le LUT personalizzate. Apri Editor.html in Chrome o Edge.

Puoi usare l’editor anche senza Claude Code o Codex. Se usi un assistente, riaprilo dopo l’installazione e prova a chiedergli di analizzare le clip, suggerire i tagli e preparare una pagina di revisione senza modificare gli originali.

Per aggiornare il programma usa di nuovo lo stesso link di download. Conserva i video e le tue modifiche fuori dalla cartella del programma. Il collaudo su Mac è ancora da completare.
