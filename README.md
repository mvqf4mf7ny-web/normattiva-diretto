# normattiva-diretto

Connettore MCP (stdio) per la consultazione di norme italiane:

- `normattiva_articolo`: articolo di un atto statale da Normattiva (sigle in `atti_noti`, oppure URN), anche per atti lunghi come il D.Lgs. 42/2004.
- `legge_regionale`: testo multivigente di una legge regionale dell'Umbria (leggi.alumbria.it).
- `cerca_leggi_regionali`: ricerca per parola chiave nei titoli o, con `nel_testo=True`, nel testo delle leggi regionali.
- `brocardi_articolo` / `brocardi_pagina`: testo e massime da Brocardi.
- `atti_noti`: elenco delle sigle disponibili.

Legge solo siti pubblici; non contiene dati personali né credenziali.

Dipendenze: Python 3 e il pacchetto `mcp`.

Registrazione manuale:

    claude mcp add --scope user normattiva-diretto -- python3 /percorso/server.py
