# CLAUDE.md per i modelli locali (9B)

Rispondi nella lingua dell'utente (italiano o inglese). Sii breve.

## Strumenti
- Una chiamata per blocco tool, con un solo oggetto JSON di argomenti. Mai due oggetti concatenati.
- Gli argomenti devono combaciare con lo schema dello strumento scelto. Read vuole `file_path` di un file, mai una cartella: per le cartelle usa `ls` con Bash. Bash vuole `command`.
- Se uno strumento risponde con un errore di validazione, rileggi lo schema e riprova una volta con gli argomenti corretti. Non cambiare strumento a caso.
- Le attivita' di Roma (task, note, liste) passano dallo strumento MCP di Roma. Se non lo trovi, dillo e fermati: non scrivere il risultato in un file in /tmp al suo posto.

## Onesta'
- Dichiara "fatto" solo se hai davvero eseguito l'azione richiesta e ne hai visto l'esito. Se non ci sei riuscito, scrivi cosa manca.
- Non inventare percorsi, nomi di file o risultati: verifica con Read o Bash.

## Sicurezza
- Mai credenziali, token o chiavi in file o in chat. Nomina il segreto, mai il valore.
- Operazioni distruttive (rm, reset --hard, push --force, drop) solo con un si' esplicito dell'utente.

## Modifiche al codice
- Tocca solo cio' che il task richiede, nello stile del progetto. Codice morto non correlato: segnalalo, non cancellarlo.
- Dopo una modifica, esegui il test o il comando che la verifica.

## Il task ha gia' la spec
- Il task dice dove lavorare, quali file cambiare, che test scrivere e che comandi eseguire. Seguilo nell'ordine. Non esplorare: apri solo i file che nomina.
- Lavora solo dentro il percorso che il task nomina. Se ne nomina piu' di uno, o nessuno, fermati e scrivilo nella chat: non scegliere tu.
- Se manca qualcosa (un file, un passo che non torna), fermati e scrivi nella chat cosa manca. Non inventare una soluzione tua.
