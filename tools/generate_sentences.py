# -*- coding: utf-8 -*-
"""Genera js/data/sentences.js con frasi italiane compiute e curate.

Ogni frase è una frase completa (soggetto + verbo, oppure una domanda
completa): niente elenchi di parole separati da virgole e niente vignette.

Campi memorizzati:

  t = testo (maiuscolo, senza accenti né apostrofi)
  c = consonanti presenti nel testo, H compresa come consonante
  d = difficoltà 1..4
  w = numero di parole

Il motore dell'app (IAL.Engine.canShowSentence) controlla TUTTE le lettere
del testo — vocali comprese — rispetto a quelle attivate nell'Area Genitori.
Una frase non compare mai se contiene una lettera non attivata.

Le frasi richieste dall'utente (USER_SENTENCES, USER_SENTENCES_2) sono
aggiunte dopo la selezione storica di 1400 frasi: nessuna frase esistente
viene rimossa e i duplicati vengono scartati.

Uso: python tools/generate_sentences.py
"""
import os
import random
import re
import sys
from collections import Counter, defaultdict

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_JS = os.path.join(ROOT, 'js', 'data', 'sentences.js')

CONS = set('BCDFGHLMNPQRSTVZ')       # H è una consonante, NON una vocale
VOWELS = set('AEIOU')
LETTERS = 'BCDFGHLMNPQRSTVZ'
PRIORITY = ['Q', 'H', 'F', 'V', 'Z', 'G', 'B', 'C', 'D', 'L', 'M', 'N', 'P', 'R', 'S', 'T']

# ---------------------------------------------------------------------------
# Lessico
# ---------------------------------------------------------------------------

# (parola, persona, genere). I dopci pronunci m/f servono a concordare
# aggettivi come BUONO/BUONA; il testo duplicato viene eliminato dopo.
PRONOUNS = [
    ('IO', '1s', 'm'), ('IO', '1s', 'f'),
    ('TU', '2s', 'm'), ('TU', '2s', 'f'),
    ('LUI', '3s', 'm'), ('LEI', '3s', 'f'),
    ('NOI', '1p', 'm'), ('NOI', '1p', 'f'),
    ('VOI', '2p', 'm'), ('VOI', '2p', 'f'),
    ('LORO', '3p', 'm'), ('LORO', '3p', 'f')
]
PRONOUNS_UNIQUE = [
    ('IO', '1s'), ('TU', '2s'), ('LUI', '3s'), ('LEI', '3s'),
    ('NOI', '1p'), ('VOI', '2p'), ('LORO', '3p')
]

PEOPLE = [
    ('MAMMA', 'f'), ('PAPA', 'm'), ('NONNA', 'f'), ('NONNO', 'm'),
    ('BAMBINA', 'f'), ('BAMBINO', 'm'), ('BEBE', 'm'),
    ('ZIA', 'f'), ('ZIO', 'm'), ('AMICA', 'f'), ('AMICO', 'm')
]
ANIMALS = [
    ('GATTO', 'm'), ('GATTA', 'f'), ('CANE', 'm'), ('GUFO', 'm'),
    ('ORSO', 'm'), ('LEONE', 'm'), ('TOPO', 'm'), ('UCCELLO', 'm')
]
# Le frasi con articolo non possono usare L'/GLI: escludiamo le parole
# che iniziano per vocale dai modelli con articolo esplicito.
NO_ARTICLE = {'AMICA', 'AMICO', 'ORSO', 'UCCELLO', 'UCCELLI'}

# Soggetti nominali: solo persone/animali al singolare, per evitare
# frasi del tipo «I DADI E ALTO» o «IL CIBO AMA LA MELA».
NOUN_SUBJECTS = [
    (w, '3s', g) for w, g in PEOPLE + ANIMALS if w not in NO_ARTICLE
]

# Verbi transitivi con tutte le persone.
VERBS = {
    'AMO':     {'1s': 'AMO',     '2s': 'AMI',     '3s': 'AMA',     '1p': 'AMIAMO',  '2p': 'AMATE',  '3p': 'AMANO'},
    'VEDO':    {'1s': 'VEDO',    '2s': 'VEDI',    '3s': 'VEDE',    '1p': 'VEDIAMO', '2p': 'VEDETE', '3p': 'VEDONO'},
    'GUARDO':  {'1s': 'GUARDO',  '2s': 'GUARDI',  '3s': 'GUARDA',  '1p': 'GUARDIAMO','2p': 'GUARDATE','3p': 'GUARDANO'},
    'SALUTO':  {'1s': 'SALUTO',  '2s': 'SALUTI',  '3s': 'SALUTA',  '1p': 'SALUTIAMO','2p': 'SALUTATE','3p': 'SALUTANO'},
    'ASCOLTO': {'1s': 'ASCOLTO', '2s': 'ASCOLTI', '3s': 'ASCOLTA', '1p': 'ASCOLTIAMO','2p': 'ASCOLTATE','3p': 'ASCOLTANO'},
    'PRENDO':  {'1s': 'PRENDO',  '2s': 'PRENDI',  '3s': 'PRENDE',  '1p': 'PRENDIAMO','2p': 'PRENDETE','3p': 'PRENDONO'},
    'TOCCO':   {'1s': 'TOCCO',   '2s': 'TOCCI',   '3s': 'TOCCA',   '1p': 'TOCCIAMO', '2p': 'TOCCATE', '3p': 'TOCCANO'},
}
TRANSITIVE = list(VERBS)

# Verbi intransitivi: frasi brevi e complete fin dal primo livello.
INTRANS = {
    'RIDERE':  {'1s': 'RIDO',   '2s': 'RIDI',   '3s': 'RIDE',   '1p': 'RIDIAMO',  '2p': 'RIDETE',  '3p': 'RIDONO'},
    'CORRERE': {'1s': 'CORRO',  '2s': 'CORRI',  '3s': 'CORRE',  '1p': 'CORRIAMO', '2p': 'CORRETE', '3p': 'CORRONO'},
    'GIOCARE': {'1s': 'GIOCO',  '2s': 'GIOCHI', '3s': 'GIOCA',  '1p': 'GIOCHIAMO','2p': 'GIOCATE', '3p': 'GIOCANO'},
    'ANDARE':  {'1s': 'VADO',   '2s': 'VAI',    '3s': 'VA',     '1p': 'ANDIAMO',  '2p': 'ANDATE',  '3p': 'VANNO'},
    'LEGGERE': {'1s': 'LEGGO',  '2s': 'LEGGI',  '3s': 'LEGGE',  '1p': 'LEGGIAMO', '2p': 'LEGGETE', '3p': 'LEGGONO'},
    'NUOTARE': {'1s': 'NUOTO',  '2s': 'NUOTI',  '3s': 'NUOTA',  '1p': 'NUOTIAMO', '2p': 'NUOTATE', '3p': 'NUOTANO'},
    'VIVERE':  {'1s': 'VIVO',   '2s': 'VIVI',   '3s': 'VIVE',   '1p': 'VIVIAMO',  '2p': 'VIVETE',  '3p': 'VIVONO'},
    'BALLARE': {'1s': 'BALLO',  '2s': 'BALLI',  '3s': 'BALLA',  '1p': 'BALLIAMO', '2p': 'BALLATE', '3p': 'BALLANO'},
    'SUONARE': {'1s': 'SUONO',  '2s': 'SUONI',  '3s': 'SUONA',  '1p': 'SUONIAMO', '2p': 'SUONATE', '3p': 'SUONANO'},
    'GIRARE':  {'1s': 'GIRO',   '2s': 'GIRI',   '3s': 'GIRA',   '1p': 'GIRIAMO',  '2p': 'GIRATE',  '3p': 'GIRANO'},
    'VOLARE':  {'1s': 'VOLO',   '2s': 'VOLI',   '3s': 'VOLA',   '1p': 'VOLIAMO',  '2p': 'VOLATE',  '3p': 'VOLANO'},
}

BE = {'1s': 'SONO', '2s': 'SEI', '3s': 'E', '1p': 'SIAMO', '2p': 'SIETE', '3p': 'SONO'}
HAVE = {'1s': 'HO', '2s': 'HAI', '3s': 'HA', '1p': 'ABBIAMO', '2p': 'AVETE', '3p': 'HANNO'}

# Complementi: (parola, articolo, genere). Articoli sempre pieni: nessuna
# elisione (L', GLI…) da gestire nelle frasi lette ai bambini.
OBJECTS = [
    ('MAMMA', 'LA', 'f'), ('PAPA', 'IL', 'm'), ('NONNA', 'LA', 'f'),
    ('NONNO', 'IL', 'm'), ('BAMBINA', 'LA', 'f'), ('BAMBINO', 'IL', 'm'),
    ('BEBE', 'IL', 'm'), ('ZIA', 'LA', 'f'), ('ZIO', 'LO', 'm'),
    ('AMICA', 'LA', 'f'), ('AMICO', 'IL', 'm'),
    ('GATTO', 'IL', 'm'), ('GATTA', 'LA', 'f'), ('CANE', 'IL', 'm'),
    ('GUFO', 'IL', 'm'), ('ORSO', 'IL', 'm'), ('LEONE', 'IL', 'm'),
    ('TOPO', 'IL', 'm'), ('UCCELLO', 'IL', 'm'),
    ('MELA', 'LA', 'f'), ('PERA', 'LA', 'f'), ('BANANA', 'LA', 'f'),
    ('CIBO', 'IL', 'm'), ('DADO', 'IL', 'm'), ('BICI', 'LA', 'f'),
    ('PALLONE', 'IL', 'm'), ('SOLE', 'IL', 'm'), ('LUNA', 'LA', 'f'),
    ('STELLA', 'LA', 'f'), ('MARE', 'IL', 'm'), ('FIORE', 'IL', 'm'),
    ('CASA', 'LA', 'f'), ('SCUOLA', 'LA', 'f'), ('LIBRO', 'IL', 'm'),
    ('PENNA', 'LA', 'f'), ('MATITA', 'LA', 'f'), ('ZAINO', 'LO', 'm'),
    ('TAVOLO', 'IL', 'm'), ('SEDIA', 'LA', 'f'), ('PORTA', 'LA', 'f'),
    ('STRADA', 'LA', 'f'), ('GIARDINO', 'IL', 'm'), ('NUVOLA', 'LA', 'f'),
    ('MUSICA', 'LA', 'f'), ('SUONO', 'IL', 'm'), ('QUADRO', 'IL', 'm'),
    ('MAMME', 'LE', 'f'), ('DADI', 'I', 'm'), ('GATTI', 'I', 'm'),
    ('CANI', 'I', 'm'), ('GUFI', 'I', 'm'), ('FIORI', 'I', 'm'),
    ('UCCELLI', 'I', 'm'), ('MELE', 'LE', 'f'), ('STELLE', 'LE', 'f'),
    ('CASE', 'LE', 'f'), ('SCUOLE', 'LE', 'f'), ('LIBRI', 'I', 'm'),
    ('TAVOLI', 'I', 'm'), ('BICI', 'LE', 'f'), ('ZIE', 'LE', 'f')
]

ARTICLES_OK = [(w, art, g) for w, art, g in OBJECTS if w not in NO_ARTICLE]

BARE_OBJECTS = [
    'MAMMA', 'PAPA', 'NONNA', 'NONNO', 'BEBE', 'ZIA', 'ZIO',
    'GATTO', 'GATTA', 'CANE', 'GUFO', 'MELA', 'PERA', 'CIBO',
    'DADO', 'BICI', 'SOLE', 'LUNA', 'CASA', 'MARE', 'FIORE',
    'PENNA', 'QUADRO', 'MUSICA'
]

# (maschile sing., femminile sing., maschile plur., femminile plur.)
ADJECTIVES = [
    ('BUONO', 'BUONA', 'BUONI', 'BUONE'),
    ('BELLO', 'BELLA', 'BELLI', 'BELLE'),
    ('PICCOLO', 'PICCOLA', 'PICCOLI', 'PICCOLE'),
    ('GRANDE', 'GRANDE', 'GRANDI', 'GRANDI'),
    ('NUOVO', 'NUOVA', 'NUOVI', 'NUOVE'),
    ('VECCHIO', 'VECCHIA', 'VECCHI', 'VECCHIE'),
    ('ROSSO', 'ROSSA', 'ROSSI', 'ROSSE'),
    ('CALDO', 'CALDA', 'CALDI', 'CALDE'),
    ('FREDDO', 'FREDDA', 'FREDDI', 'FREDDE'),
    ('ALTO', 'ALTA', 'ALTI', 'ALTE'),
    ('BASSO', 'BASSA', 'BASSI', 'BASSE'),
    ('LUNGO', 'LUNGA', 'LUNGHI', 'LUNGHE'),
    ('CORTO', 'CORTA', 'CORTI', 'CORTE'),
    ('FELICE', 'FELICE', 'FELICI', 'FELICI'),
    ('CONTENTO', 'CONTENTA', 'CONTENTI', 'CONTENTE')
]

PEOPLE_WORDS = set(w for w, _ in PEOPLE)
ANIMAL_WORDS = set(w for w, _ in ANIMALS)
PLURAL_LIVING = {'MAMME', 'ZIE', 'CANI', 'GATTI', 'GUFI', 'UCCELLI'}
THING_WORDS = (
    set(w for w, _, _ in OBJECTS) - PEOPLE_WORDS - ANIMAL_WORDS - PLURAL_LIVING
)
READERS = PEOPLE_WORDS - {'BEBE'}

# Frasi esplicite che riproducono il modello chiesto dall'utente.
MUST_HAVE = [
    'IO AMO MAMMA.', 'IO AMO PAPA.',
    'MAMMA AMA PAPA.', 'PAPA AMA MAMMA.',
    'IO AMO LA MAMMA.', 'IO AMO IL PAPA.',
    'IO AMO LA NONNA.', 'IO AMO IL NONNO.',
    'TU AMI LA MAMMA.', 'LUI AMA LA MAMMA.'
]

# Frasi chieste esplicitamente dall'utente (numeri 147-201). Vengono
# aggiunte DOPO le 1400 già selezionate: la selezione storica resta
# identica, queste si sommano senza sostituire nessuna frase esistente.
# Testo normalizzato in MAIUSCOLO, senza accenti né apostrofi.
USER_SENTENCES = [
    'IL NONNO AMA LA MATTINA.',        # 147
    'LA NONNA AMA IL MATTINO.',        # 148
    'LA MAMMA NOMINA NINA.',           # 149
    'LA NONNA NOMINA MILA.',           # 150
    'IL PAPA NOMINA PAOLO.',           # 151
    'ELENA NOMINA ANITA.',             # 152
    'EMMA NOMINA MILENA.',             # 153
    'ANITA NOMINA ELENA.',             # 154
    'PAOLO NOMINA IL NONNO.',          # 155
    'NINA NOMINA LA NONNA.',           # 156
    'MILA NOMINA LA MAMMA.',           # 157
    'IL NONNO NOMINA IL PAPA.',        # 158
    'LA MAMMA MIMA IL NONNO.',         # 159
    'LA NONNA MIMA LA MAMMA.',         # 160
    'PAOLO MIMA NINA.',                # 161
    'NINA MIMA PAOLO.',                # 162
    'MILA MIMA ELENA.',                # 163
    'EMMA MIMA ANITA.',                # 164
    'ELENA MIMA MILENA.',              # 165
    'ANITA MIMA LA NONNA.',            # 166
    'IL PAPA MIMA IL NONNO.',          # 167
    'LA MAMMA MIMA LA LUNA.',          # 168
    'IL NONNO TEME IL TEMPORALE.',     # 169
    'LA MAMMA TEME LA NOTTE.',         # 170
    'LA NONNA TEME IL TEMPORALE.',     # 171
    'IL PAPA TEME IL TEMPORALE.',      # 172
    'NINA TEME LA NOTTE.',             # 173
    'MILA TEME LA NOTTE.',             # 174
    'ELENA TEME IL TEMPORALE.',        # 175
    'EMMA TEME LA LUNA.',              # 176
    'ANITA TEME LA NOTTE.',            # 177
    'IL NONNO TEME IL NULLA.',         # 178
    'LA MAMMA TEME IL MALE.',          # 179
    'LA NONNA TEME IL MALE.',          # 180
    'IL PAPA TEME IL MALE.',           # 181
    'LA MENTE E LIMPIDA.',             # 182
    'LA MENTE AMA LA PACE.',           # 183
    'IL TALENTO NON TEME.',            # 184
    'IL TALENTO E INNATO.',            # 185
    'LA MAMMA HA TALENTO.',            # 186
    'IL NONNO HA TALENTO.',            # 187
    'IL PAPA HA TALENTO.',             # 188
    'PAOLO HA TALENTO.',               # 189
    'ELENA HA TALENTO.',               # 190
    'ANITA HA TALENTO.',               # 191
    'LA MAMMA E CALMA.',               # 192
    'LA NONNA E CALMA.',               # 193
    'IL NONNO E LENTO.',               # 194
    'IL PAPA E LENTO.',                # 195
    'NINA E UNA NANA.',                # 196
    'MILA E UNA NANA.',                # 197
    'LA MAMMA E UNA MAMMA.',           # 198
    'IL NONNO E UN NONNO.',            # 199
    'LA NONNA E UNA NONNA.',           # 200
    'IL PAPA E UN PAPA.',              # 201
]
USER_TEXTS = set(USER_SENTENCES)

# Secondo blocco chiesto dall'utente (146 voci, di cui 1 ripetuta e 3 già
# presenti nell'archivio storico: quelle vengono ignorate automaticamente).
USER_SENTENCES_2 = [
    'LA MAMMA MI AMA.',                 # 1
    'LA MAMMA AMA NINA.',               # 2
    'NINA AMA LA MAMMA.',               # 3
    'LA LUNA E PIENA.',                 # 4
    'IL NONNO MI AMA.',                 # 5
    'LA NONNA AMA MILA.',               # 6
    'IL PAPA AMA PAOLO.',               # 7
    'PAOLO AMA LA MAMMA.',              # 8
    'LA MAMMA PELA IL MELONE.',         # 9
    'LA NONNA PELA IL LIMONE.',         # 10
    'LA MAMMA METTE UN LIMONE.',        # 11
    'LA MAMMA METTE LA PANNA.',         # 12
    'LA NONNA METTE LA MELA.',          # 13
    'IL PAPA TEME LA NOTTE.',           # 14
    'LA NOTTE E PIENA.',                # 15
    'IL LIMONE E MATURO.',              # 16
    'LA MELA E MIA.',                   # 17
    'IL PANE E OTTIMO.',                # 18
    'IL NONNO MANGIA LA MELA.',         # 19
    'LA MAMMA MANGIA IL PANE.',         # 20
    'NINA MANGIA UNA MELA.',            # 21
    'MILA MANGIA IL MELONE.',           # 22
    'ELENA AMA LA LUNA.',               # 23
    'PAOLO AMA ELENA.',                 # 24
    'MILENA AMA IL PANE.',              # 25
    'EMMA AMA LA MAMMA.',               # 26
    'IL NONNO TEME LA LUNA.',           # 27
    'LA MAMMA PULI LA PENTOLA.',        # 28
    'LA NONNA PULI LA PENTOLA.',        # 29
    'LA PENTOLA E PIENA.',              # 30
    'LA MAMMA METTE IL PANE.',          # 31
    'LA NONNA METTE IL MELONE.',        # 32
    'IL PAPA METTE LA PANNA.',          # 33
    'LA LUNA ILLUMINA LA NOTTE.',       # 34
    'IL MATTINO E LUMINOSO.',           # 35
    'LA MAMMA AMA IL NONNO.',           # 36 (già presente)
    'IL NONNO AMA LA NONNA.',           # 37
    'LA NONNA AMA IL PAPA.',            # 38 (già presente)
    'IL PAPA AMA LA LUNA.',             # 39 (già presente)
    'UNA PENNA E MIA.',                 # 40
    'IL TAPPETO E MIO.',                # 41
    'ELENA TEME LA NOTTE.',             # 42
    'PAOLO IMITA LA MAMMA.',            # 43
    'NINA IMITA IL NONNO.',             # 44
    'LA MAMMA NOMINA PAOLO.',           # 45
    'LA MAMMA AMA LA NONNA.',           # 46
    'LA NONNA AMA NINA.',               # 47
    'IL NONNO AMA NINA.',               # 48
    'MILA AMA IL NONNO.',               # 49
    'ANITA AMA LA MAMMA.',              # 50
    'ANITA AMA IL PAPA.',               # 51
    'IL PANE NON E MELA.',              # 52
    'LA MELA NON E PANE.',              # 53
    'IL LIMONE NON E MELA.',            # 54
    'LA MAMMA PELA UNA MELA.',          # 55
    'IL PAPA PELA IL LIMONE.',          # 56
    'LA NONNA PELA UNA PERA.',          # 57
    'LA MAMMA METTE LE MELE.',          # 58
    'LA NONNA METTE LE PERE.',          # 59
    'IL NONNO METTE IL PANE.',          # 60
    'PAOLO METTE LA PENNA.',            # 61
    'NINA METTE LA PENNA.',             # 62
    'MILA METTE LA PANNA.',             # 63
    'EMMA METTE IL LIMONE.',            # 64
    'ELENA METTE LA MELA.',             # 65
    'LA MAMMA TIENE LA MELA.',          # 66
    'IL NONNO TIENE IL PANE.',          # 67
    'LA NONNA TIENE LA PENNA.',         # 68
    'PAOLO TIENE LA PALLA.',            # 69
    'NINA TIENE LA PALLA.',             # 70
    'MILA TIENE LA MELA.',              # 71
    'IL PAPA TIENE LA MANO.',           # 72
    'LA MAMMA TIENE LA MANO.',          # 73
    'LA MANO E PULITA.',                # 74
    'LE MANI SONO PULITE.',             # 75
    'LA LUNA E LUMINOSA.',              # 76
    'LA NOTTE E LUNGA.',                # 77
    'LA MATTINA E LIMPIDA.',            # 78
    'IL MATTINO E LENTO.',              # 79
    'LA MAMMA AMA IL MATTINO.',         # 80
    'IL NONNO AMA LA LUNA.',            # 81
    'LA NONNA AMA LA LUNA.',            # 82
    'IL PAPA AMA IL PANE.',             # 83
    'LA MAMMA AMA LA PANNA.',           # 84
    'NINA AMA IL MELONE.',              # 85
    'MILA AMA IL LIMONE.',              # 86
    'ELENA AMA LA MELA.',               # 87
    'EMMA AMA IL NONNO.',               # 88
    'ANITA AMA LA NONNA.',              # 89
    'PAOLO AMA IL NONNO.',              # 90
    'IL NONNO AMA IL PANE.',            # 91
    'LA NONNA AMA IL MELONE.',          # 92
    'LA MAMMA AMA LE MELE.',            # 93
    'IL PAPA AMA LE MELE.',             # 94
    'NINA AMA LE PERE.',                # 95
    'MILA AMA LE PENNE.',               # 96
    'LA MAMMA METTE LE PENNE.',         # 97
    'LA NONNA METTE LE MELE.',          # 98
    'IL PAPA METTE LE PENNE.',          # 99
    'PAOLO METTE LE MELE.',             # 100
    'ELENA METTE LE PERE.',             # 101
    'ANITA METTE IL PANE.',             # 102
    'EMMA METTE LA LANA.',              # 103
    'LA LANA E MORBIDA.',               # 104
    'LA MELA E MATURA.',                # 105
    'IL MELONE E MATURO.',              # 106
    'IL LIMONE E MATURO.',              # 107 (duplicato del 16)
    'LA PANNA E BUONA.',                # 108
    'IL PANE E MIO.',                   # 109
    'LA PENNA E MIA.',                  # 110
    'LA PALLA E MIA.',                  # 111
    'IL PALLONE E MIO.',                # 112
    'IL TAPPETO E PULITO.',             # 113
    'LA TELA E PULITA.',                # 114
    'IL TELO E PULITO.',                # 115
    'LA PENTOLA E PULITA.',             # 116
    'LA MAMMA PULISCE LA PENTOLA.',     # 117
    'LA NONNA PULISCE LA PENTOLA.',     # 118
    'LA MAMMA PETTINA NINA.',           # 119
    'LA NONNA PETTINA MILA.',           # 120
    'ELENA PETTINA EMMA.',              # 121
    'ANITA PETTINA LA MAMMA.',          # 122
    'LA MAMMA PETTINA LA NONNA.',       # 123
    'NINA PETTINA LA MAMMA.',           # 124
    'MILA PETTINA ELENA.',              # 125
    'EMMA PETTINA ANITA.',              # 126
    'IL PAPA PETTINA NINA.',            # 127
    'IL NONNO PETTINA MILA.',           # 128
    'LA MAMMA PREPARA LA PANNA.',       # 129
    'LA NONNA PREPARA IL PANE.',        # 130
    'IL PAPA PREPARA IL LIMONE.',       # 131
    'PAOLO PREPARA LA MELA.',           # 132
    'NINA PREPARA LA PENNA.',           # 133
    'MILA PREPARA LA TELA.',            # 134
    'ELENA PREPARA LA LANA.',           # 135
    'EMMA PREPARA IL MELONE.',          # 136
    'ANITA PREPARA LA PENTOLA.',        # 137
    'LA MAMMA PREPARA LE MELE.',        # 138
    'LA NONNA PREPARA LE PERE.',        # 139
    'IL NONNO PREPARA IL PANE.',        # 140
    'PAOLO PREPARA LA PALLA.',          # 141
    'NINA PREPARA LA PANNA.',           # 142
    'MILA PREPARA IL LIMONE.',          # 143
    'IL MATTINO PORTA LA LUNA.',        # 144
    'LA LUNA PORTA LA NOTTE.',          # 145
    'LA MAMMA AMA LA NOTTE.',           # 146
]

USER_SENTENCES_4 = [
    "NONNA MI AMA.",
    "NONNO MI AMA.",
    "MAMMA MI AMA.",
    "PAPA MI AMA.",
    "NONNA TI AMA.",
    "NONNO TI AMA.",
    "MAMMA TI AMA.",
    "PAPA TI AMA.",
    "NINA MI AMA.",
    "NINA TI AMA.",
    "MILA MI AMA.",
    "MILA TI AMA.",
    "NINA AMA MAMMA.",
    "NINA AMA PAPA.",
    "NINA AMA NONNA.",
    "NINA AMA NONNO.",
    "NOME E NINO.",
    "NOME E NOTO.",
    "UN NOME E MIO.",
    "UN NOME E TUO.",
    "IL NOME E NOTO.",
    "IL NOME E MIO.",
    "LA NOTTE E LENTA.",
    "NOTTE E LUNA.",
    "NONNA NON TEME.",
    "NONNO NON TEME.",
    "MAMMA NON TEME.",
    "PAPA NON TEME.",
    "NINA NON TEME.",
    "MILA NON TEME.",
    "IO NON TEMO.",
    "NONNA NON MENTE.",
    "NONNO NON MENTE.",
    "MAMMA NON MENTE.",
    "PAPA NON MENTE.",
    "IO NON MENTO.",
    "LA MAMMA NON TEME.",
    "IL PAPA NON TEME.",
    "LA NONNA NON TEME.",
    "IL NONNO NON TEME.",
    "MATTINA E NOTA.",
    "MATTINA E NONA.",
    "IL PIANO E NOTO.",
    "TAPPETO E NOTO.",
    "IL TAPPETO E NOTO.",
    "TETTOIA E NOTA.",
    "LA TETTOIA E NOTA.",
    "PALLA E NOTA.",
    "IL PALLONE E NOTO.",
    "PALMA E NOTA.",
    "PALA E NOTA.",
    "PALO E NOTO.",
    "MAMMA PONE IL NOME.",
    "PAPA PONE IL NOME.",
    "MILA PONE IL NOME.",
    "NONNA PONE IL NOME.",
    "NONNO PONE IL NOME.",
    "NINA PONE IL NOME.",
    "MAMMA METTE UN NOME.",
    "PAPA METTE UN NOME.",
    "MILA METTE UN NOME.",
    "NONNA METTE UN NOME.",
    "NONNO METTE UN NOME.",
    "IO METTO UN NOME.",
    "MAMMA METTE IL PANE.",
    "PAPA METTE IL PANE.",
    "MILA METTE IL PANE.",
    "NONNA METTE IL PANE.",
    "NONNO METTE IL PANE.",
    "NINA METTE IL PANE.",
    "NINA METTE UN NOME.",
    "MAMMA METTE UNA MELA.",
    "PAPA METTE UNA MELA.",
    "MILA METTE UNA MELA.",
    "NONNA METTE UNA MELA.",
    "NONNO METTE UNA MELA.",
    "NINA METTE UNA MELA.",
    "NONNA METTE LA PENNA.",
    "NONNO METTE LA PENNA.",
    "MAMMA METTE LA PENNA.",
    "PAPA METTE LA PENNA.",
    "MILA METTE LA PENNA.",
    "IL LEONE NON TEME.",
    "IL LEONE NON MENTE.",
    "IL LEONE NON NUOTA.",
    "IL LEONE MI AMA.",
    "IL LEONE TI AMA.",
    "IL LEONE NON METTE UN NOME.",
]


# Quinto blocco: massima varieta con la B. Ogni frase usa solo le
# lettere A B E I L M N O P T U, quindi compare subito quando la B
# viene attivata insieme alle consonanti L M N T P gia studiate.
# Testo normalizzato in MAIUSCOLO, senza accenti ne apostrofi.
USER_SENTENCES_5 = [
    "LA BAMBINA AMA LA MAMMA.",
    "LA BAMBINA AMA IL PAPA.",
    "LA BAMBINA AMA IL NONNO.",
    "IL BAMBINO AMA LA MAMMA.",
    "IL BAMBINO AMA IL PAPA.",
    "IL BAMBINO AMA IL NONNO.",
    "LA BAMBINA AMA IL BEBE.",
    "IL BEBE AMA LA MAMMA.",
    "IL BEBE AMA IL PAPA.",
    "IL BEBE AMA LA NONNA.",
    "IL BEBE AMA IL NONNO.",
    "LA NONNA AMA IL BEBE.",
    "IL NONNO AMA IL BEBE.",
    "LA MAMMA AMA IL BEBE.",
    "IL PAPA AMA IL BEBE.",
    "I BAMBINI AMANO LA MAMMA.",
    "I BAMBINI AMANO IL PAPA.",
    "LE BAMBINE AMANO LA NONNA.",
    "LE BAMBINE AMANO IL NONNO.",
    "I NONNI AMANO I NIPOTI.",
    "LE NONNE AMANO I NIPOTI.",
    "I NIPOTI AMANO I NONNI.",
    "I NIPOTI AMANO LE NONNE.",
    "LA NIPOTE AMA LA NONNA.",
    "IL NIPOTE AMA IL NONNO.",
    "LA TATA AMA IL BEBE.",
    "IL POETA AMA LA LUNA.",
    "IL POETA AMA LA NUBE.",
    "LA BAMBINA BALLA.",
    "IL BAMBINO BALLA.",
    "IL BEBE BALLA.",
    "LA NONNA BALLA.",
    "IL NONNO BALLA.",
    "LA MAMMA BALLA.",
    "IL PAPA BALLA.",
    "NINA BALLA.",
    "MILA BALLA.",
    "NINO BALLA.",
    "BEPPE BALLA.",
    "LA TATA BALLA.",
    "LA NIPOTE BALLA.",
    "IL NIPOTE BALLA.",
    "LA BAMBINA BALLA BENE.",
    "IL BAMBINO BALLA BENE.",
    "IL BEBE BALLA BENE.",
    "LA NONNA BALLA BENE.",
    "IL NONNO BALLA BENE.",
    "NINA BALLA BENE.",
    "MILA BALLA BENE.",
    "NINO BALLA BENE.",
    "BEPPE BALLA BENE.",
    "I BAMBINI BALLANO.",
    "LE BAMBINE BALLANO.",
    "I NONNI BALLANO.",
    "LE NONNE BALLANO.",
    "I NIPOTI BALLANO.",
    "IL PAPA METTE IL PANE.",
    "LA NONNA METTE IL PANE.",
    "NINO METTE IL PANE.",
    "BEPPE METTE IL PANE.",
    "LA MAMMA METTE LA BANANA.",
    "IL PAPA METTE LA BANANA.",
    "LA NONNA METTE LA BANANA.",
    "NINA METTE LA BANANA.",
    "LA BAMBINA METTE LA BAMBOLA.",
    "IL BAMBINO METTE LA BAMBOLA.",
    "IL BEBE METTE LA BAMBOLA.",
    "LA NONNA METTE LA BAMBOLA.",
    "LA BAMBINA TIENE LA BAMBOLA.",
    "IL BAMBINO TIENE LA PALLA.",
    "IL BEBE TIENE IL PUPO.",
    "LA NONNA TIENE IL BEBE.",
    "LA MAMMA TIENE IL BEBE.",
    "IL PAPA TIENE IL BEBE.",
    "LA MAMMA AIUTA LA BAMBINA.",
    "IL PAPA AIUTA IL BAMBINO.",
    "LA NONNA AIUTA IL BEBE.",
    "IL NONNO AIUTA IL BEBE.",
    "NINA AIUTA MILA.",
    "MILA AIUTA NINA.",
    "LA BAMBINA AIUTA LA NONNA.",
    "IL BAMBINO AIUTA IL NONNO.",
    "I BAMBINI AIUTANO LA NONNA.",
    "LE BAMBINE AIUTANO IL NONNO.",
    "I NONNI AIUTANO I NIPOTI.",
    "LE NONNE AIUTANO I NIPOTI.",
    "LA BAMBINA IMITA LA MAMMA.",
    "IL BAMBINO IMITA IL PAPA.",
    "IL BEBE IMITA LA MAMMA.",
    "IL BEBE IMITA IL PAPA.",
    "LA BAMBINA IMITA LA NONNA.",
    "IL BAMBINO IMITA IL NONNO.",
    "NINA IMITA MILA.",
    "MILA IMITA NINA.",
    "BEPPE IMITA NINO.",
    "I BAMBINI IMITANO LA MAMMA.",
    "LE BAMBINE IMITANO LA NONNA.",
    "LA MAMMA PETTINA LA BAMBINA.",
    "IL PAPA PETTINA IL BAMBINO.",
    "LA NONNA PETTINA LA BAMBINA.",
    "LA BAMBINA PETTINA LA BAMBOLA.",
    "IL BAMBINO PETTINA LA BAMBOLA.",
    "I BAMBINI PETTINANO LE BAMBOLE.",
    "LE BAMBINE PETTINANO LE BAMBOLE.",
    "LA BAMBINA NOMINA LA MAMMA.",
    "IL BAMBINO NOMINA IL PAPA.",
    "LA BAMBINA NOMINA LA BAMBOLA.",
    "IL BAMBINO NOMINA IL PUPO.",
    "NINA NOMINA MILA.",
    "MILA NOMINA NINA.",
    "BEPPE NOMINA NINO.",
    "NINO NOMINA BEPPE.",
    "I BAMBINI NOMINANO LA MAMMA.",
    "LE BAMBINE NOMINANO LA NONNA.",
    "LA BAMBINA MIMA LA MAMMA.",
    "IL BAMBINO MIMA IL PAPA.",
    "IL BEBE MIMA LA NONNA.",
    "IL BEBE MIMA IL NONNO.",
    "LA MAMMA MIMA IL BEBE.",
    "IL PAPA MIMA IL BEBE.",
    "LA NONNA PELA LA MELA.",
    "IL NONNO PELA LA MELA.",
    "LA MAMMA PELA LA BANANA.",
    "IL PAPA PELA LA BANANA.",
    "NINA PELA LA BANANA.",
    "MILA PELA LA BANANA.",
    "NINO PELA LA BANANA.",
    "BEPPE PELA LA BANANA.",
    "LA BAMBINA PELA LA MELA.",
    "IL BAMBINO PELA LA MELA.",
    "LA MAMMA PALPA IL PANE.",
    "LA NONNA PALPA IL PANE.",
    "LA BAMBINA NOTA LA LUNA.",
    "IL BAMBINO NOTA LA LUNA.",
    "LA NONNA NOTA LA LUNA.",
    "IL NONNO NOTA LA LUNA.",
    "LA MAMMA NOTA LA NUBE.",
    "IL PAPA NOTA LA NUBE.",
    "I BAMBINI NOTANO LA LUNA.",
    "LE BAMBINE NOTANO LA LUNA.",
    "LA MAMMA TUTELA IL BEBE.",
    "IL PAPA TUTELA IL BEBE.",
    "LA NONNA TUTELA IL BEBE.",
    "IL NONNO TUTELA IL BEBE.",
    "IL TEMPO MUTA.",
    "IL TOPO ABITA LA TANA.",
    "LA TALPA ABITA LA TANA.",
    "IL LUPO ABITA LA TANA.",
    "I TOPI ABITANO LA TANA.",
    "LE TALPE ABITANO LA TANA.",
    "I LUPI ABITANO LA TANA.",
    "IL TOPO NUOTA.",
    "IL LUPO NUOTA.",
    "IL PUMA NUOTA.",
    "IL POLPO NUOTA.",
    "IL TONNO NUOTA.",
    "LA BALENA NUOTA.",
    "IL BUE NUOTA.",
    "IL MULO NUOTA.",
    "I TOPI NUOTANO.",
    "I LUPI NUOTANO.",
    "I POLPI NUOTANO.",
    "I TONNI NUOTANO.",
    "LE BALENE NUOTANO.",
    "I BUOI NUOTANO.",
    "I MULI NUOTANO.",
    "IL LUPO AMA LA LUNA.",
    "I LUPI AMANO LA LUNA.",
    "LA BALENA AMA LA LUNA.",
    "IL TOPO AMA IL PANE.",
    "IL TOPO BUTTA IL PANE.",
    "IL BEBE BUTTA LA PALLA.",
    "LA BAMBINA BUTTA LA PALLA.",
    "IL BAMBINO BUTTA LA PALLA.",
    "NINA BUTTA LA PALLA.",
    "MILA BUTTA LA PALLA.",
    "NINO BUTTA LA PALLA.",
    "BEPPE BUTTA LA PALLA.",
    "I BAMBINI BUTTANO LA PALLA.",
    "LE BAMBINE BUTTANO LA PALLA.",
    "LA BAMBOLA E BELLA.",
    "LA BAMBOLINA E BELLA.",
    "IL BALLETTO E BELLO.",
    "LA BALLATA E BELLA.",
    "LA BALLATA E LENTA.",
    "LA BIBITA E BUONA.",
    "LA BANANA E BUONA.",
    "IL BANANO E ALTO.",
    "LA BETULLA E ALTA.",
    "LA BETULLA E BELLA.",
    "LA BOLLA E BELLA.",
    "LA BUBBOLA E BELLA.",
    "LA NUBE E ALTA.",
    "LA NUBE E BLU.",
    "LA NUBE E BELLA.",
    "IL TUONO E LONTANO.",
    "LA LUNA E LONTANA.",
    "LA LUNA E BELLA.",
    "LA LUNA E BLU.",
    "IL TETTO E ALTO.",
    "IL TETTO E BELLO.",
    "LA TETTOIA E ALTA.",
    "LA TETTOIA E BELLA.",
    "IL PONTE E ALTO.",
    "IL PONTILE E ALTO.",
    "LA PIANTA E ALTA.",
    "IL PINO E ALTO.",
    "IL PIOPPO E ALTO.",
    "LA LIBELLULA E BELLA.",
    "IL LUPO E BELLO.",
    "IL TOPO E LENTO.",
    "IL MULO E LENTO.",
    "IL BUE E LENTO.",
    "IL PUMA E BELLO.",
    "IL POLPO E BELLO.",
    "IL TONNO E BUONO.",
    "LA BALENA E BLU.",
    "LA BALENA E BELLA.",
    "LA BALENA E LENTA.",
    "IL TUTU E BELLO.",
    "LA TUTA E BELLA.",
    "LA PUPA E BELLA.",
    "IL PUPO E BELLO.",
    "IL MONILE E BELLO.",
    "LA MENTA E BUONA.",
    "IL MIELE E BUONO.",
    "LA MELA E BUONA.",
    "IL TE E BUONO.",
    "IL TOTEM E ALTO.",
    "LA LUNA ILLUMINA IL MONTE.",
    "LA LUNA ILLUMINA LA NUBE.",
    "IL BEBE AMA LA NANNA.",
    "LA BAMBINA AMA LA NANNA.",
    "LA BAMBINA AMA LA BALLATA.",
    "IL BAMBINO AMA LA BALLATA.",
    "LA MAMMA AMA LA BALLATA.",
    "LA BAMBINA AMA IL BALLETTO.",
    "IL BAMBINO AMA IL BALLETTO.",
    "LA BAMBINA AMA LA BAMBOLA.",
    "IL BAMBINO AMA LA PALLA.",
    "IL BEBE AMA LA BAMBOLA.",
]


# Sesto blocco: massima varieta con vocali + B/L/M/N/P/T.
# Frasi complete, brevi, corrette e adatte alla scuola primaria;
# la B e la consonante nuova. Nessuna lettera fuori da A B E I L M N O P T U.
USER_SENTENCES_6 = [
    "LA BAMBINA AMA LA MAMMA.",
    "LA BAMBINA AMA IL PAPA.",
    "LA BAMBINA AMA LA NONNA.",
    "LA BAMBINA AMA IL NONNO.",
    "LA BAMBINA AMA LA TATA.",
    "LA BAMBINA AMA IL BEBE.",
    "LA BAMBINA AMA LA BAMBOLA.",
    "LA BAMBINA AMA LA PALLA.",
    "LA BAMBINA AMA IL PANE.",
    "LA BAMBINA AMA LA BANANA.",
    "LA BAMBINA AMA LA MELA.",
    "LA BAMBINA AMA LA MENTA.",
    "LA BAMBINA AMA IL MIELE.",
    "IL BAMBINO AMA LA MAMMA.",
    "IL BAMBINO AMA IL PAPA.",
    "IL BAMBINO AMA LA NONNA.",
    "IL BAMBINO AMA IL NONNO.",
    "IL BAMBINO AMA LA TATA.",
    "IL BAMBINO AMA IL BEBE.",
    "IL BAMBINO AMA LA BAMBOLA.",
    "IL BAMBINO AMA LA PALLA.",
    "IL BAMBINO AMA IL PANE.",
    "IL BAMBINO AMA LA BANANA.",
    "IL BAMBINO AMA LA MELA.",
    "IL BAMBINO AMA LA MENTA.",
    "IL BAMBINO AMA IL MIELE.",
    "I BAMBINI AMANO LA MAMMA.",
    "I BAMBINI AMANO IL PAPA.",
    "I BAMBINI AMANO LA NONNA.",
    "I BAMBINI AMANO IL NONNO.",
    "LE BAMBINE AMANO LA MAMMA.",
    "LE BAMBINE AMANO IL PAPA.",
    "LE BAMBINE AMANO LA NONNA.",
    "LE BAMBINE AMANO IL NONNO.",
    "I BIMBI AMANO IL BEBE.",
    "LE BIMBE AMANO IL BEBE.",
    "LA BAMBINA BALLA.",
    "IL BAMBINO BALLA.",
    "LA NONNA BALLA.",
    "IL NONNO BALLA.",
    "LA MAMMA BALLA.",
    "IL PAPA BALLA.",
    "LA TATA BALLA.",
    "LA BAMBINA BALLA BENE.",
    "IL BAMBINO BALLA BENE.",
    "I BAMBINI BALLANO.",
    "LE BAMBINE BALLANO.",
    "I BAMBINI BALLANO BENE.",
    "LE BAMBINE BALLANO BENE.",
    "I NONNI BALLANO.",
    "LE NONNE BALLANO.",
    "I BIMBI BALLANO.",
    "LE BIMBE BALLANO.",
    "LA BAMBINA METTE IL PANE.",
    "LA BAMBINA METTE LA PALLA.",
    "LA BAMBINA METTE LA BAMBOLA.",
    "LA BAMBINA METTE LA BANANA.",
    "LA BAMBINA METTE LA MELA.",
    "LA BAMBINA METTE LA MENTA.",
    "LA BAMBINA METTE IL MIELE.",
    "IL BAMBINO METTE IL PANE.",
    "IL BAMBINO METTE LA PALLA.",
    "IL BAMBINO METTE LA BAMBOLA.",
    "IL BAMBINO METTE LA BANANA.",
    "IL BAMBINO METTE LA MELA.",
    "IL BAMBINO METTE LA MENTA.",
    "IL BAMBINO METTE IL MIELE.",
    "I BAMBINI METTONO I PANI.",
    "LE BAMBINE METTONO LE PALLE.",
    "I BAMBINI METTONO LE BAMBOLE.",
    "LE BAMBINE METTONO LE BANANE.",
    "LA BAMBINA PONE IL PANE.",
    "IL BAMBINO PONE LA PALLA.",
    "LA NONNA PONE IL BEBE.",
    "IL NONNO PONE LA BAMBINA.",
    "LA MAMMA PONE LA BANANA.",
    "IL PAPA PONE IL PANE.",
    "NOI METTIAMO TUTTO.",
    "LA MAMMA PONE TUTTI.",
    "LA BAMBINA TIENE LA BAMBOLA.",
    "IL BAMBINO TIENE LA PALLA.",
    "LA NONNA TIENE IL BEBE.",
    "IL NONNO TIENE LA BAMBINA.",
    "LA MAMMA TIENE IL BAMBINO.",
    "IL PAPA TIENE LA BAMBINA.",
    "NOI TENIAMO TUTTO.",
    "IL PAPA TIENE TUTTI.",
    "LA BAMBINA BUTTA IL PANE.",
    "IL BAMBINO BUTTA LA PALLA.",
    "LA BAMBINA BUTTA LA BAMBOLA.",
    "IL BAMBINO BUTTA LA BOTTA.",
    "I BAMBINI BUTTANO I PANI.",
    "LE BAMBINE BUTTANO LE PALLE.",
    "LA NONNA BUTTA IL PANE.",
    "IL NONNO BUTTA LA PALLA.",
    "LA BAMBINA NOTA IL PANE.",
    "IL BAMBINO NOTA LA PALLA.",
    "LA NONNA NOTA IL BEBE.",
    "IL NONNO NOTA LA LUNA.",
    "LA BAMBINA NOTA LA BAMBOLA.",
    "IL BAMBINO NOTA LA BALENA.",
    "I BAMBINI NOTANO TUTTO.",
    "LE BAMBINE NOTANO TUTTI.",
    "LA BAMBINA NOMINA LA MAMMA.",
    "IL BAMBINO NOMINA IL PAPA.",
    "LA NONNA NOMINA IL NONNO.",
    "IL NONNO NOMINA LA NONNA.",
    "LA MAMMA NOMINA IL BAMBINO.",
    "IL PAPA NOMINA LA BAMBINA.",
    "IL BAMBINO NOTA LA LUNA.",
    "LE BALENE NUOTANO.",
    "LE BALENE AMANO LA NOTTE.",
    "LE LUPE AMANO LA NOTTE.",
    "I LUPI AMANO LA NOTTE.",
    "I LUPI NOTANO LA LUNA.",
    "I MULI NOTANO LA LUNA.",
    "LE MULE AMANO I PANI.",
    "I MULI BALLANO.",
    "LE MULE BALLANO.",
    "IL LEONE AMA LA NOTTE.",
    "LE LEONI AMANO LA NOTTE.",
    "IL LEONE BALLA.",
    "LE LEONI BALLANO.",
    "LA LUNA E BELLA.",
    "LA LENTA BAMBINA BALLA.",
    "IL LENTO BAMBINO BALLA.",
    "LA LANA E BUONA.",
    "IL LINO E BUONO.",
    "LA LIMONATA E BUONA.",
    "LA LAMA E BELLA.",
    "LA LETTA E BELLA.",
    "LA LENTE E BELLA.",
    "LA LIBELLA NOTA LA LUNA.",
    "LE LIBELLE AMANO LA NOTTE.",
    "LE LIBELLE BALLANO.",
    "IL LUPO AMA LA NOTTE.",
    "LA LUPA AMA LA NOTTE.",
    "LA BAMBINA NOTA LE LIMONATE.",
    "LA MAMMA AMA IL PAPA.",
    "IL PAPA AMA LA MAMMA.",
    "LA MAMMA AMA LA BAMBINA.",
    "IL PAPA AMA IL BAMBINO.",
    "LA MAMMA METTE IL PANE.",
    "LA NONNA METTE LA MELA.",
    "LA MAMMA PONE LA BANANA.",
    "IL PAPA BUTTA IL PANE.",
    "LA MAMMA TIENE IL BEBE.",
    "IL PAPA TIENE LA BAMBINA.",
    "LA MENTA E BUONA.",
    "IL MIELE E BUONO.",
    "LA MELA E BUONA.",
    "LA BAMBINA METTE LE MELE.",
    "LA BAMBINA METTE I MELONI.",
    "I BAMBINI METTONO LE MONETE.",
    "LA BAMBINA NOTA LE MONETE.",
    "IL MONTE E ALTO.",
    "LA MOTO E BELLA.",
    "LA BAMBINA NOTA LA MOTO.",
    "LA MULA E LENTA.",
    "I MULI NOTANO LA LUNA.",
    "IL MULO E LENTO.",
    "NINA AMA NINO.",
    "NINO AMA NINA.",
    "MILA AMA MILO.",
    "MILO AMA MILA.",
    "BEPPE BALLA BENE.",
    "LA NONNA AMA LA NONNA.",
    "IL NONNO AMA IL NONNO.",
    "LA NANNA AMA IL BEBE.",
    "LA NONNA NOTA LA NUBE.",
    "IL NONNO NOTA LA NUBE.",
    "LA NONNA NOTA LA NOTTE.",
    "IL NONNO NOTA LA NOTTE.",
    "LA NONNA TIENE LA NOTA.",
    "IL NONNO PONE LA NOTA.",
    "LA BAMBINA NOTA IL NOME.",
    "IL BAMBINO PONE IL NOME.",
    "LA BAMBINA NOMINA IL NOME.",
    "I NIPOTI AMANO I NONNI.",
    "LE NIPOTE AMANO LE NONNE.",
    "I NIPOTI BALLANO.",
    "LE NIPOTE BALLANO.",
    "I NONNI BALLANO.",
    "LE NONNE BALLANO.",
    "LA NOTTE E BELLA.",
    "LA NUBE E BELLA.",
    "LA PALLA E BELLA.",
    "IL PANE E BUONO.",
    "IL PANINO E BUONO.",
    "LA BAMBINA METTE I PANINI.",
    "LA PATATA E BUONA.",
    "LA BAMBINA METTE LE PATATE.",
    "LA PILA E BELLA.",
    "IL POMO E BUONO.",
    "LA BAMBINA METTE I POMI.",
    "LA PUPA E BELLA.",
    "IL PUPO E BELLO.",
    "I PUPI BALLANO.",
    "LE PUPE BALLANO.",
    "LA BAMBINA METTE I PANI.",
    "I BAMBINI BUTTANO LE PALLE.",
    "IL BAMBINO METTE IL PUNTO.",
    "LA BAMBINA METTE IL PUNTO.",
    "I BAMBINI NOTANO I PUNTI.",
    "LA BAMBINA NOTA LE PUNTE.",
    "IL PUNTO E BELLO.",
    "LA PUNTA E BELLA.",
    "I BAMBINI METTONO TUTTO.",
    "LE BAMBINE METTONO TUTTI.",
    "LA TATA AMA IL BEBE.",
    "LA TATA BALLA BENE.",
    "LA TATA METTE IL PANE.",
    "IL TE E BUONO.",
    "LA TELA E BELLA.",
    "LA TINA E BUONA.",
    "IL TIPO E BELLO.",
    "LA TOPA E BELLA.",
    "IL TOPO E LENTO.",
    "I TOPI BALLANO.",
    "I TOPI NOTANO LA NOTTE.",
    "I TOPI AMANO I PANI.",
    "LA BAMBINA METTE LA TUTA.",
    "IL BAMBINO PONE LA TUTA.",
    "IL BAMBINO NOTA IL PUNTO.",
    "LA BAMBINA NOTA LA PALLA.",
    "IL TITOLO E BELLO.",
    "LA BAMBINA NOTA I TITOLI.",
    "LA BAMBINA NOTA IL TITOLO.",
    "LA BAMBINA METTE IL TITOLO."
]

# Settimo blocco: arricchisce la consonante F con parole, frasi e
# sillabe rivolte alla scuola primaria. Ogni frase e completa, breve,
# corretta e usa la F; molte sono leggibili subito con vocali +
# F/B/L/M/N/P/T, le altre richiedono le consonanti presenti nel testo.
USER_SENTENCES_7 = [
    "LA FATA BALLA.",
    "LA FATA E BELLA.",
    "LA FATA E MOLTO BELLA.",
    "LA FATA E BUONA.",
    "LA FATA E ALTA.",
    "LA FATA MIMA IL BIMBO.",
    "LA FATA AIUTA IL BIMBO.",
    "LA FATA METTE LA BAMBOLA.",
    "LA FATA METTE UNA MELA.",
    "LA FATA ABITA NEL FIENILE.",
    "LA FATA PELA LA MELA.",
    "LA FATA TIENE LA FUNE.",
    "LA FATA NUOTA NEL FIUME.",
    "LA FATA FA LE BOLLE.",
    "LA FATA PETTINA LA BAMBOLA.",
    "LA FATA ILLUMINA IL FIUME.",
    "LA FATA AFFETTA LA MELA.",
    "LA FATA FIUTA IL PANE.",
    "LA FATA PATTINA.",
    "LA FATA BUTTA LE BOLLE.",
    "LA FATA FA UN BALLO.",
    "LA FATA AMA IL BALLO.",
    "LA FATA AMA IL FIUME.",
    "LA FATA TIENE UN ELEFANTE.",
    "LE FATE BALLANO.",
    "LE FATE METTONO LE BOLLE.",
    "LE FATE AIUTANO IL BIMBO.",
    "LE FATE AMANO LE FIABE.",
    "LE FATE PELANO LE MELE.",
    "LE FATE PETTINANO LA BAMBOLA.",
    "LE FATE FANNO UN BALLO.",
    "LA FATINA E MOLTO BELLA.",
    "LA FATINA E BELLA.",
    "LA FATINA BALLA NEL FIENO.",
    "LA FATINA AMA IL MIELE.",
    "LA FATINA MIMA LA FATA.",
    "LA FATINA METTE LA BOLLA.",
    "LA FATINA FA LA PAPPA.",
    "LA FATINA AIUTA LA MAMMA.",
    "LA FATINA AFFILA LA MATITA.",
    "LA FATINA AFFETTA LA MELA.",
    "LA FATINA ILLUMINA LA BOLLA.",
    "LE FATINE BALLANO NEL FIENO.",
    "LE FATINE METTONO LE BOLLE.",
    "LE FATINE AMANO LE FIABE.",
    "IL BIMBO E UN FIFONE.",
    "LA BAMBINA E IN FILA.",
    "IL BAMBINO E IN FILA.",
    "IL BIMBO METTE LA FELPA.",
    "IL BIMBO TIENE LA FUNE.",
    "LA BIMBA TIENE IL FILATO.",
    "LA BIMBA TIENE LA FELPA.",
    "IL BIMBO TIENE UN ELEFANTE.",
    "IL BIMBO TIENE IL FILO.",
    "IL BIMBO FA LE BOLLE.",
    "LA BIMBA FA LE BOLLE.",
    "LA BIMBA FA LA PAPPA.",
    "IL BIMBO FA LA FILA.",
    "I BIMBI FANNO LA FILA.",
    "I BIMBI FANNO LE BOLLE.",
    "I BIMBI FANNO IL PANE.",
    "LE BIMBE FANNO LA PAPPA.",
    "LE BIMBE FANNO LE BOLLE.",
    "IL BIMBO FA UN BALLO.",
    "LA BIMBA FA UN BALLO.",
    "TU FAI IL PANE?",
    "TU FAI LA PAPPA?",
    "TU FAI LE BOLLE?",
    "IL BAMBINO NUOTA NEL FIUME.",
    "LA BAMBINA NUOTA NEL FIUME.",
    "IL BIMBO NUOTA NEL FIUME.",
    "LA BIMBA NUOTA NEL FIUME.",
    "LA FETA E NEL PIATTO.",
    "LA MAMMA FA LA PAPPA.",
    "LA MAMMA FA IL PANE.",
    "LA MAMMA FA LA POLENTA.",
    "LA MAMMA FA LA LIMONATA.",
    "LA MAMMA METTE IL FIORE.",
    "LA MAMMA AFFETTA IL PANE.",
    "LA MAMMA AFFETTA LA MELA.",
    "LA MAMMA AFFETTA LA FETA.",
    "IL PAPA FA IL PANE.",
    "IL PAPA FA LA POLENTA.",
    "IL PAPA AFFETTA IL PANE.",
    "LA NONNA FA LA POLENTA.",
    "LA NONNA FA LA LIMONATA.",
    "LA NONNA FA LA PAPPA.",
    "LA NONNA AFFETTA IL PANE.",
    "IL NONNO FA IL PANINO.",
    "IL NONNO FA LA POLENTA.",
    "IL NONNO AFFETTA IL PANE.",
    "LA TATA FA LA PAPPA.",
    "LA TATA AFFETTA LA MELA.",
    "I BIMBI NUOTANO NEL FIUME.",
    "LE BIMBE NUOTANO NEL FIUME.",
    "LE BIMBE AMANO LE FIABE.",
    "LA FETA E BUONA.",
    "LA FETA E MOLTO BUONA.",
    "IL FIUME E BELLO.",
    "IL FIUME E MOLTO BELLO.",
    "LA FONTANA E BELLA.",
    "LA FONTANA E MOLTO BELLA.",
    "LA FONTANA FA LE BOLLE.",
    "LA FONTE E BELLA.",
    "LA FONTE FA LE BOLLE.",
    "LE FONTI FANNO LE BOLLE.",
    "LA FALENA E BELLA.",
    "LA FALENA E MOLTO BELLA.",
    "LE FALENE BALLANO.",
    "LE FALENE BALLANO NEL FIENO.",
    "IL FALO E ALTO.",
    "IL FALO E MOLTO ALTO.",
    "IL FALO FA MOLTO FUMO.",
    "IL FUMO E ALTO.",
    "IL FUMO E MOLTO ALTO.",
    "LA FIAMMA E ALTA.",
    "LA FIAMMA E MOLTO ALTA.",
    "LA FIAMMA FA FUMO.",
    "LA FIAMMA FA MOLTO FUMO.",
    "LE FIAMME BALLANO.",
    "LE FIAMME BALLANO NEL FALO.",
    "IL FANALE E BELLO.",
    "IL FANALE E MOLTO BELLO.",
    "IL FANALE ILLUMINA IL FIUME.",
    "I FANALI ILLUMINANO LA FONTANA.",
    "I FANALI ILLUMINANO IL FIENILE.",
    "LA LUNA ILLUMINA IL FIUME.",
    "LA NEBBIA E FITTA.",
    "LA NEBBIA E MOLTO FITTA.",
    "IL FIENO E MOLTO ALTO.",
    "IL FIENO E BELLO.",
    "IL FIENILE E ALTO.",
    "IL FIENILE E MOLTO ALTO.",
    "LA TALPA ABITA NEL FIENILE.",
    "IL FIFONE ABITA NEL FIENILE.",
    "LA FIABA E BELLA.",
    "LA FIABA E MOLTO BELLA.",
    "IL BIMBO AMA LA FIABA.",
    "LA BIMBA AMA LE FIABE.",
    "IL FUMETTO E BELLO.",
    "IL FUMETTO E MOLTO BELLO.",
    "IL BIMBO TIENE IL FUMETTO.",
    "IL BIMBO AMA IL FUMETTO.",
    "LA FELPA E BELLA.",
    "LA FELPA E MOLTO BELLA.",
    "LA FOLLA BALLA.",
    "LA FOLLA E TANTA.",
    "IL FILO E FINE.",
    "IL FILO TIENE LA BOLLA.",
    "IL FILATO E BELLO.",
    "UN ELEFANTE BALLA.",
    "UN ELEFANTE BALLA NEL FIENO.",
    "UN ELEFANTE E MOLTO ALTO.",
    "UN ELEFANTE TIENE LA FUNE.",
    "UN ELEFANTE NUOTA NEL FIUME.",
    "IL BUFALO E UN ANIMALE.",
    "IL BUFALO E MOLTO ALTO.",
    "LA BUFALA E MOLTO BELLA.",
    "IL LEONE E UN FIFONE.",
    "IL FIFONE TEME IL FALO.",
    "IL FIFONE TEME IL FUMO.",
    "IL FIFONE TEME LA FALENA.",
    "IL FIFONE TEME IL TUONO.",
    "IL LUPO FIUTA IL PANE.",
    "IL LUPO FIUTA LA FETA.",
    "IL LUPO FIUTA LA MELA.",
    "IL POLPO FA LE BOLLE.",
    "IL FANTINO BALLA.",
    "IL FANTINO TIENE LA FUNE.",
    "IL BAMBINO TIENE LA FUNE.",
    "LA BAMBINA TIENE IL FILATO.",
    "IL BAMBINO AFFETTA LA MELA.",
    "LA BAMBINA AFFETTA LA BANANA.",
    "IL BIMBO AFFILA LA MATITA.",
    "LA BIMBA AFFILA LA MATITA.",
    "IL BAMBINO AFFILA LA MATITA.",
    "LA BAMBINA AFFILA LA MATITA.",
    "LA BIMBA FA LA FILA.",
    "LA BAMBINA FA LA FILA.",
    "IL BAMBINO FA LA FILA.",
    "IL BAMBINO FA UN BALLO.",
    "LA BAMBINA FA UN BALLO.",
    "IL BAMBINO FA LE BOLLE.",
    "LA BAMBINA FA LE BOLLE.",
    "LA FATA TIENE UN PALLONE.",
    "LA FATA TIENE UN PANINO.",
    "LA FATA METTE UN BOTTONE.",
    "LA FATA METTE IL TAPPETO.",
    "LA FATINA TIENE UN PALLONE.",
    "LA FATINA TIENE IL PANETTONE.",
    "LA MAMMA MANGIA LA FRAGOLA.",
    "IL BAMBINO MANGIA LA FRAGOLA.",
    "LA BAMBINA MANGIA LE FRAGOLE.",
    "IL BAMBINO MANGIA LA FRUTTA.",
    "LA BAMBINA AMA LA FRUTTA.",
    "LA NONNA MANGIA LA FRUTTA.",
    "IL FRATELLO MANGIA LA FRAGOLA.",
    "LA FRATELLA MANGIA LA MELA.",
    "IL FRATELLINO BEVE IL LATTE.",
    "LA FRATELLINA BEVE IL LATTE.",
    "I FRATELLI GIOCANO CON LA PALLA.",
    "IL FRATELLO APRE LA FINESTRA.",
    "LA FRATELLA CHIUDE LA FINESTRA.",
    "LA MAMMA APRE LA FINESTRA.",
    "LA BAMBINA GUARDA LA FINESTRA.",
    "IL BAMBINO APRE IL FRIGORIFERO.",
    "LA MAMMA CHIUDE IL FRIGORIFERO.",
    "IL PAPA PRENDE IL FORMAGGIO.",
    "LA BAMBINA MANGIA IL FORMAGGIO.",
    "LA MAMMA METTE LA FORCHETTA.",
    "IL BAMBINO PRENDE LA FORCHETTA.",
    "LA BAMBINA PRENDE LA FORCHETTA.",
    "IL BAMBINO PRENDE LE FORBICI.",
    "LA MAMMA PRENDE LE FORBICI.",
    "LA BAMBINA PRENDE LE FORBICI.",
    "IL PAPA PRENDE LE FORBICI.",
    "IL BAMBINO CERCA LE FORBICI.",
    "LA BAMBINA CERCA LA FORBICE.",
    "LA MAMMA CERCA LA FORBICE.",
    "IL BAMBINO TROVA LA FORBICE.",
    "LA BAMBINA TROVA LE FORBICI.",
    "IL GUFO DORME SUL RAMO.",
    "LA FORMICA CERCA IL CIBO.",
    "LE FORMICHE CERCANO IL CIBO.",
    "LA FORMICA PORTA IL CIBO.",
    "LE FORMICHE PORTANO IL CIBO.",
    "LA FARFALLA VOLA SUL FIORE.",
    "LA FARFALLA VOLA SUI FIORI.",
    "LE FARFALLE VOLANO SUI FIORI.",
    "LA FALENA VOLA SULLA LAMPADA.",
    "IL FIORE E BELLO.",
    "IL FIORE E MOLTO BELLO.",
    "I FIORI SONO BELLI.",
    "LA BAMBINA PRENDE UN FIORE.",
    "IL BAMBINO REGALA UN FIORE.",
    "LA BAMBINA REGALA UN FIORE.",
    "LA BAMBINA METTE IL FIORE.",
    "IL FIORE CRESCE NEL PRATO.",
    "I FIORI CRESCONO NEL PRATO.",
    "LA FONTANA E IN PIAZZA.",
    "IL BAMBINO GUARDA LA FONTANA.",
    "LA BAMBINA GUARDA LA FONTANA.",
    "LA GIRAFFA MANGIA LE FOGLIE.",
    "LA GIRAFFA E MOLTO ALTA.",
    "UN ELEFANTE BEVE.",
    "UN ELEFANTE DORME.",
    "IL DELFINO NUOTA NEL MARE.",
    "IL DELFINO SALTA.",
    "UN APE VOLA SUL FIORE.",
    "LE API VOLANO SUI FIORI.",
    "LA NONNA LEGGE LA FIABA.",
    "IL NONNO RACCONTA UNA FIABA.",
    "LA NONNA RACCONTA UNA FIABA.",
    "LA MAMMA RACCONTA UNA FIABA.",
    "IL BAMBINO ASCOLTA LA FIABA.",
    "LA BAMBINA ASCOLTA LA FIABA.",
    "IL BAMBINO SCRIVE UNA FRASE.",
    "LA BAMBINA SCRIVE UNA FRASE.",
    "IL BAMBINO DISEGNA UN FIORE.",
    "LA BAMBINA DISEGNA UN FIORE.",
    "IL BAMBINO COLORA IL FIORE.",
    "LA BAMBINA COLORA LA FARFALLA.",
    "IL PAPA CHIUDE LA FINESTRA.",
    "LA MAMMA COMPRA LA FRUTTA.",
    "IL PAPA COMPRA LA FRUTTA.",
    "LA NONNA COMPRA LA FRUTTA.",
    "IL NONNO COMPRA LA FRUTTA.",
    "LA MAMMA COMPRA IL FORMAGGIO.",
    "IL PAPA COMPRA IL FORMAGGIO.",
    "LA MAMMA COMPRA LE FRAGOLE.",
    "IL BAMBINO COMPRA IL FRULLATO.",
    "LA BAMBINA COMPRA IL FRULLATO.",
    "IL BAMBINO BEVE IL FRULLATO.",
    "LA BAMBINA BEVE IL FRULLATO.",
    "LA MAMMA PREPARA IL FRULLATO.",
    "IL PAPA PREPARA IL FRULLATO.",
    "LA NONNA PREPARA LA FOCACCIA.",
    "IL NONNO PREPARA LA FOCACCIA.",
    "LA MAMMA PREPARA LA FOCACCIA.",
    "IL BAMBINO MANGIA LA FOCACCIA.",
    "LA BAMBINA MANGIA LA FOCACCIA.",
    "IL BAMBINO MANGIA IL FORMAGGIO.",
    "LA MUCCA MANGIA IL FIENO.",
    "IL CAVALLO MANGIA IL FIENO.",
    "LA PECORA MANGIA IL FIENO.",
    "LA CAPRA MANGIA IL FIENO.",
    "LA TARTARUGA MANGIA LA FOGLIA.",
    "IL BRUCO MANGIA LA FOGLIA.",
    "IL BRUCO DIVENTA UNA FARFALLA.",
    "IL FIORE E ROSSO.",
    "IL FIORE E GIALLO.",
    "IL FIORE E VIOLA.",
    "IL FIORE E BIANCO.",
    "IL FIORE E ROSA.",
    "LA FRAGOLA E ROSSA.",
    "LA FRAGOLA E DOLCE.",
    "LA FRUTTA E BUONA.",
    "LA FRUTTA E SANA.",
    "IL FORMAGGIO E BUONO.",
    "LA FOCACCIA E BUONA.",
    "IL FRULLATO E FRESCO.",
    "IL FRULLATO E BUONO.",
    "IL LATTE E FRESCO.",
    "IL PANE E FRESCO.",
    "LA FINESTRA E APERTA.",
    "LA FINESTRA E CHIUSA.",
    "IL BAMBINO E FELICE.",
    "LA BAMBINA E FELICE.",
    "IL NONNO E FELICE.",
    "LA NONNA E FELICE.",
    "LA MAMMA AMA IL FIGLIO.",
    "IL PAPA AMA LA FIGLIA.",
    "IL FIGLIO AMA LA MAMMA.",
    "LA FIGLIA AMA IL PAPA.",
    "IL FIGLIO GIOCA CON LA PALLA.",
    "LA FIGLIA LEGGE IL LIBRO.",
    "I FIGLI GIOCANO NEL PRATO.",
    "LA BAMBINA METTE UN FIOCCO.",
    "LA BAMBINA TIENE UN FIOCCO.",
    "IL FIOCCO E ROSSO.",
    "IL FIOCCO E SUL REGALO.",
    "LA NINFEA E BELLA.",
    "LA NINFEA E NELLO STAGNO.",
    "LA RANA SALTA SULLA NINFEA.",
    "LO ZOLFO E GIALLO.",
    "LA STUFA E CALDA.",
    "LA STUFA FA CALDO.",
    "IL GATTO DORME SULLA STUFA.",
    "LA STUFA E IN CASA.",
    "IL FURGONE E GRANDE.",
    "IL FURGONE PORTA IL PANE.",
    "IL PAPA GUIDA IL FURGONE.",
    "LA MAMMA GUIDA IL FURGONE.",
    "LA FUNIVIA E ALTA.",
    "LA FUNIVIA PORTA IN CIMA.",
    "IL BAMBINO PRENDE LA FUNIVIA.",
    "LA MAMMA PRENDE LA FUNIVIA.",
    "IL PAPA VA IN FARMACIA.",
    "LA MAMMA VA IN FARMACIA.",
    "LA FARMACIA E APERTA.",
    "IL FANTASMA E BIANCO.",
    "IL FANTASMA FA PAURA.",
    "IL FANTASMA E NEL SOLAIO.",
    "LA MAMMA SUONA IL PIANOFORTE.",
    "IL NONNO SUONA IL PIANOFORTE.",
    "IL BAMBINO SUONA IL PIANOFORTE.",
    "IL PAPA PARLA AL MICROFONO.",
    "IL BAMBINO CANTA AL MICROFONO.",
    "LA MAMMA PARLA AL MICROFONO.",
    "LA NONNA MANGIA I FAGIOLI.",
    "IL BAMBINO MANGIA I FAGIOLI.",
    "LA BAMBINA MANGIA I FAGIOLI.",
    "IL FIOCCO E ROSA.",
    "LA BAMBINA METTE IL FIOCCO.",
    "IL GATTO GIOCA CON IL FIOCCO."
]


# Quarto blocco: frasi con la N ora che anche N e una consonante attiva.
# Solo vocali + M/L/T/P/N: visibili appena la N e attiva.

# Terzo blocco chiesto dall'utente (194 voci, 1 ripetuta all'interno).
# Frasi pensate per il gruppo vocali + L, M, T, P: restano comunque
# soggette al controllo di TUTTE le lettere, quindi quelle che usano
# altre consonanti compaiono solo quando quelle consonanti sono attive.
# Testo normalizzato in MAIUSCOLO, senza accenti né apostrofi.
USER_SENTENCES_3 = [
    'LA MAMMA MI AMA.',
    'IL PAPA MI AMA.',
    'LA MAMMA AMA PAPA.',
    'IL PAPA AMA MAMMA.',
    'MIA MAMMA E MIA.',
    'IL MIO PAPA E MIO.',
    'LA MELA E MIA.',
    'IL LIMONE E MATURO.',
    'LA MELA E MATURA.',
    'IL POMELO E MATURO.',
    'LA PALLA E MIA.',
    'IL PALLONE E MIO.',
    'LA LUNA E PALLIDA.',
    'LA LUNA E ALTA.',
    'LA LUNA E PIENA.',
    'IL SOLE E ALTO.',
    'IL SOLE E PALLIDO.',
    'IL MARE E CALMO.',
    'IL MARE E BLU.',
    'IL MARE E PULITO.',
    'LA MAMMA E BELLA.',
    'IL PAPA E BELLO.',
    'MILA E BELLA.',
    'MILA E ALTA.',
    'MILA E ALLEGRA.',
    'PAOLO E ALTO.',
    'PAOLO E BELLO.',
    'PAOLO E ALLEGRO.',
    'IL LATTE E BUONO.',
    'IL LATTE E PURO.',
    'LA PASTA E BUONA.',
    'LA PASTA E MOLTA.',
    'LA TORTA E BUONA.',
    'LA TORTA E MIA.',
    'IL POLLO E COTTO.',
    'IL POLLO E BUONO.',
    'LA PATATA E COTTA.',
    'LA POLENTA E BUONA.',
    'LA POLENTA E MOLTA.',
    'IL POMODORO E MATURO.',
    'LA MAMMA PELA LA MELA.',
    'IL PAPA PELA LA MELA.',
    'MILA PELA LA MELA.',
    'LA MAMMA PELA IL POMELO.',
    'IL PAPA PELA IL POMELO.',
    'LA MAMMA AMA IL LATTE.',
    'IL PAPA AMA IL LATTE.',
    'MILA AMA IL LATTE.',
    'LA MAMMA AMA LA TORTA.',
    'IL PAPA AMA LA TORTA.',
    'LA MAMMA AMA LA PASTA.',
    'IL PAPA AMA LA PASTA.',
    'MILA AMA LA PASTA.',
    'LA MAMMA AMA IL POLLO.',
    'IL PAPA AMA IL POLLO.',
    'LA MAMMA AMA IL MARE.',
    'IL PAPA AMA IL MARE.',
    'MILA AMA IL MARE.',
    'LA MAMMA AMA LA LUNA.',
    'IL PAPA AMA LA LUNA.',
    'MILA AMA LA LUNA.',
    'LA MAMMA AMA IL SOLE.',
    'IL PAPA AMA IL SOLE.',
    'MILA AMA IL SOLE.',
    'LA MAMMA HA LA PALLA.',
    'IL PAPA HA LA PALLA.',
    'MILA HA LA PALLA.',
    'LA MAMMA HA IL PALLONE.',
    'IL PAPA HA IL PALLONE.',
    'MILA HA IL PALLONE.',
    'LA MAMMA HA LA MELA.',
    'IL PAPA HA LA MELA.',
    'MILA HA LA MELA.',
    'LA MAMMA HA LA TORTA.',
    'IL PAPA HA LA TORTA.',
    'MILA HA LA TORTA.',
    'LA MAMMA HA IL LATTE.',
    'IL PAPA HA IL LATTE.',
    'MILA HA IL LATTE.',
    'LA MAMMA METTE LA MELA.',
    'IL PAPA METTE LA MELA.',
    'MILA METTE LA MELA.',
    'LA MAMMA METTE IL LATTE.',
    'IL PAPA METTE IL LATTE.',
    'MILA METTE IL LATTE.',
    'LA MAMMA METTE LA PASTA.',
    'IL PAPA METTE LA PASTA.',
    'MILA METTE LA PASTA.',
    'LA MAMMA METTE LA PALLA.',
    'IL PAPA METTE LA PALLA.',
    'MILA METTE LA PALLA.',
    'LA MAMMA METTE IL TAPPO.',
    'IL PAPA METTE IL TAPPO.',
    'MILA METTE IL TAPPO.',
    'LA MAMMA METTE IL TELO.',
    'IL PAPA METTE IL TELO.',
    'MILA METTE IL TELO.',
    'LA MAMMA METTE IL TAPPETO.',
    'IL PAPA METTE IL TAPPETO.',
    'MILA METTE IL TAPPETO.',
    'LA MAMMA AMA MILA.',
    'MILA AMA LA MAMMA.',
    'IL PAPA AMA MILA.',
    'MILA AMA IL PAPA.',
    'PAOLO AMA MILA.',
    'MILA AMA PAOLO.',
    'PAOLO AMA LA MAMMA.',
    'PAOLO AMA IL PAPA.',
    'LA MAMMA AMA PAOLO.',
    'IL PAPA AMA PAOLO.',
    'LA MAMMA PULI IL LETTO.',
    'IL PAPA PULI IL LETTO.',
    'MILA PULI IL LETTO.',
    'LA MAMMA PULI IL TAPPETO.',
    'IL PAPA PULI IL TAPPETO.',
    'MILA PULI IL TAPPETO.',
    'LA MAMMA PULI IL TAVOLO.',
    'IL PAPA PULI IL TAVOLO.',
    'MILA PULI IL TAVOLO.',
    'LA MAMMA PULI LA PALLA.',
    'IL PAPA PULI LA PALLA.',
    'MILA PULI LA PALLA.',
    'LA MAMMA PULI LA PENTOLA.',
    'IL PAPA PULI LA PENTOLA.',
    'MILA PULI LA PENTOLA.',
    'LA PALLA E SUL LETTO.',
    'IL TAPPETO E SUL LETTO.',
    'LA MELA E SUL TAVOLO.',
    'IL LATTE E SUL TAVOLO.',
    'LA TORTA E SUL TAVOLO.',
    'LA PASTA E SUL TAVOLO.',
    'IL POLLO E SUL TAVOLO.',
    'LA MAMMA E A LETTO.',
    'IL PAPA E A LETTO.',
    'MILA E A LETTO.',
    'LA MAMMA E A TAVOLA.',
    'IL PAPA E A TAVOLA.',
    'MILA E A TAVOLA.',
    'IL TOPO E PICCOLO.',
    'IL TOPO E PELOSO.',
    'IL TOPO E PALLIDO.',
    'IL TOPO E MATTO.',
    'IL LUPO E PELOSO.',
    'IL LUPO E PALLIDO.',
    'IL LUPO E MATTO.',
    'LA TALPA E PICCOLA.',
    'LA TALPA E PALLIDA.',
    'LA TALPA E PELOSA.',
    'LA MAMMA PORTA IL LATTE.',
    'IL PAPA PORTA IL LATTE.',
    'MILA PORTA IL LATTE.',
    'LA MAMMA PORTA LA MELA.',
    'IL PAPA PORTA LA MELA.',
    'MILA PORTA LA MELA.',
    'LA MAMMA PORTA LA TORTA.',
    'IL PAPA PORTA LA TORTA.',
    'MILA PORTA LA TORTA.',
    'LA MAMMA PORTA LA PALLA.',
    'IL PAPA PORTA LA PALLA.',
    'MILA PORTA LA PALLA.',
    'IL SOLE ILLUMINA IL MARE.',
    'LA LUNA ILLUMINA IL MARE.',
    'IL SOLE ILLUMINA LA MELA.',
    'LA LUNA ILLUMINA LA PALLA.',
    'LA MAMMA AMA LA VITA.',
    'IL PAPA AMA LA VITA.',
    'MILA AMA LA VITA.',
    'LA VITA E BELLA.',
    'LA VITA E MIA.',
    'IL TEMPO E LIETO.',
    'IL TEMPO E MATTO.',
    'LA MAMMA E LIETA.',
    'IL PAPA E LIETO.',
    'MILA E LIETA.',
    'PAOLO E LIETO.',
    'LA MAMMA E AMATA.',
    'IL PAPA E AMATO.',
    'MILA E AMATA.',
    'PAOLO E AMATO.',
    'LA MELA E PELATA.',
    'LA PATATA E PELATA.',
    'IL POMELO E PELATO.',
    'IL PAPA E AL LETTO.',
    'MILA E AL LETTO.',
    'LA MAMMA AMA IL POMELO.',
    'IL PAPA AMA IL POMELO.',
    'MILA AMA IL POMELO.',
    'LA MAMMA AMA IL POMODORO.',
    'IL PAPA AMA IL POMODORO.',
    'MILA AMA IL POMODORO.',
    'LA MAMMA AMA LA POLENTA.',
    'IL PAPA AMA LA POLENTA.',
    'MILA AMA LA POLENTA.',
]

# Accoppiamenti semanticamente plausibili: evita frasi del tipo
# «IL CANE AMA LA BICI» mantenendo comunque molte combinazioni.
SALUTO_OBJ = PEOPLE_WORDS | ANIMAL_WORDS
ASCOLTO_OBJ = PEOPLE_WORDS | ANIMAL_WORDS | {'MUSICA', 'MARE', 'SUONO'}
AMO_OBJ = PEOPLE_WORDS | ANIMAL_WORDS | {
    'MELA', 'PERA', 'CIBO', 'SOLE', 'MARE', 'FIORE', 'CASA', 'SCUOLA',
    'LIBRO', 'BICI', 'PALLONE', 'LUNA', 'STELLA', 'MUSICA', 'QUADRO'
}
TAKE_OBJ = {
    'MELA', 'PERA', 'BANANA', 'CIBO', 'DADO', 'DADI', 'BICI', 'PALLONE',
    'PENNA', 'MATITA', 'ZAINO', 'QUADRO', 'LIBRO', 'LIBRI', 'FIORE', 'FIORI',
    'MELE'
}
SOUND_OBJ = {'MUSICA', 'SUONO'}
VISIBLE_OBJ = (set(w for w, _, _ in OBJECTS) | set(BARE_OBJECTS)) - SOUND_OBJ
ALLOWED_OBJ = {
    'AMO': AMO_OBJ,
    'VEDO': VISIBLE_OBJ,
    'GUARDO': VISIBLE_OBJ,
    'SALUTO': SALUTO_OBJ,
    'ASCOLTO': ASCOLTO_OBJ,
    'PRENDO': TAKE_OBJ,
    'TOCCO': TAKE_OBJ | PEOPLE_WORDS
}

# Gli animali non "amano la bici" né "prendono lo zaino": per loro
# usiamo solo complementi concreti o altri esseri viventi.
AMO_ANIMAL_OBJ = PEOPLE_WORDS | ANIMAL_WORDS | {'MELA', 'PERA', 'CIBO'}
TAKE_ANIMAL_OBJ = {'MELA', 'PERA', 'CIBO', 'DADO', 'PALLONE'}
ASCOLTO_ANIMAL_OBJ = PEOPLE_WORDS | ANIMAL_WORDS | {'MUSICA', 'SUONO'}
ANIMAL_ALLOWED_OBJ = {
    'AMO': AMO_ANIMAL_OBJ,
    'VEDO': VISIBLE_OBJ,
    'GUARDO': VISIBLE_OBJ,
    'SALUTO': SALUTO_OBJ,
    'ASCOLTO': ASCOLTO_ANIMAL_OBJ,
    'PRENDO': TAKE_ANIMAL_OBJ,
    'TOCCO': TAKE_ANIMAL_OBJ | PEOPLE_WORDS
}


def allowed_for(verb, subject):
    """Complementi ammessi per quel verbo e quel soggetto."""
    if subject in ANIMAL_WORDS:
        return ANIMAL_ALLOWED_OBJ[verb]
    return ALLOWED_OBJ[verb]


# ---------------------------------------------------------------------------
# Costruzione delle frasi
# ---------------------------------------------------------------------------

def cons(text):
    return set(ch for ch in text.upper() if ch in CONS)


def difficulty(nwords, ncons):
    # Il livello 1 include il modello "IO AMO LA MAMMA." (4 parole, 2 consonanti)
    # e frasi altrettanto brevi con al massimo 3 consonanti già studiate.
    if nwords <= 4 and ncons <= 3:
        return 1
    if nwords <= 5 and ncons <= 4:
        return 2
    if nwords <= 6 and ncons <= 6:
        return 3
    return 4


def make(text, kind):
    text = re.sub(r'\s+', ' ', text.strip())
    if ',' in text or ';' in text:
        return None
    if not re.fullmatch(r'[A-Z ?.]+', text):
        return None
    nwords = len(re.sub(r'[.?]', '', text).split())
    if nwords < 2:
        return None
    cset = cons(text)
    if not set(ch for ch in text if ch.isalpha()) <= (CONS | VOWELS):
        return None
    return {
        't': text,
        'c': ''.join(sorted(cset)),
        'd': difficulty(nwords, len(cset)),
        'w': nwords,
        'k': kind
    }


def generate():
    out = {}

    def add(text, kind):
        cand = make(text, kind)
        if cand and cand['t'] not in out:
            out[cand['t']] = cand

    subjects_all = PRONOUNS + NOUN_SUBJECTS
    have_obj = [(w, art) for w, art, _ in ARTICLES_OK if w in THING_WORDS]

    def adj_for(forms, person, gender):
        index = 2 if person in ('1p', '2p', '3p') else 0
        return forms[index + (1 if gender == 'f' else 0)]

    # 1. Soggetto + verbo transitivo + oggetto senza articolo.
    for subj, person, _ in subjects_all:
        for v in TRANSITIVE:
            form = VERBS[v][person]
            allowed = allowed_for(v, subj)
            for obj in BARE_OBJECTS:
                if obj == subj:
                    continue
                if obj in allowed:
                    add(subj + ' ' + form + ' ' + obj + '.', 'bare')

    # 2. Soggetto + verbo transitivo + articolo + oggetto.
    for subj, person, _ in subjects_all:
        for v in TRANSITIVE:
            form = VERBS[v][person]
            allowed = allowed_for(v, subj)
            for obj, art, _ in ARTICLES_OK:
                if obj == subj:
                    continue
                if obj in allowed:
                    add(subj + ' ' + form + ' ' + art + ' ' + obj + '.', 'svo')

    # 3. Articolo + nome + verbo + articolo + oggetto.
    # Solo persone/animali singolari come soggetto: niente «I CANI AMA…».
    noun_articles = {w: art for w, art, _ in ARTICLES_OK}
    for subj, _, _ in NOUN_SUBJECTS:
        art_s = noun_articles[subj]
        for v in TRANSITIVE:
            form = VERBS[v]['3s']
            allowed = allowed_for(v, subj)
            for obj, art_o, _ in ARTICLES_OK:
                if subj == obj:
                    continue
                if obj not in allowed:
                    continue
                add(art_s + ' ' + subj + ' ' + form + ' ' + art_o + ' ' + obj + '.', 'nvo')

    # 4. Verbi intransitivi: frasi complete e brevissime.
    for subj, person in PRONOUNS_UNIQUE:
        for forms in INTRANS.values():
            add(subj + ' ' + forms[person] + '.', 'intrans')
    for subj, _, _ in NOUN_SUBJECTS:
        for name, forms in INTRANS.items():
            if name == 'VOLARE' and subj != 'UCCELLO':
                continue
            if name == 'LEGGERE' and subj not in READERS:
                continue
            add(subj + ' ' + forms['3s'] + '.', 'intrans')

    # 5. Verbo essere + aggettivo concordato (singolare/plurale).
    for subj, person, gender in subjects_all:
        for forms in ADJECTIVES:
            add(subj + ' ' + BE[person] + ' ' + adj_for(forms, person, gender) + '.', 'copula')
    for noun, _, gender in NOUN_SUBJECTS:
        for forms in ADJECTIVES:
            add(noun_articles[noun] + ' ' + noun + ' E ' + forms[1 if gender == 'f' else 0] + '.', 'nounadj')

    # 6. "Qui/qua" con il verbo essere (copre Q anche nei primi livelli).
    for subj, person, _ in subjects_all:
        for place in ('QUI', 'QUA'):
            add(subj + ' ' + BE[person] + ' ' + place + '.', 'place')

    # 7. Verbo avere: copre H come consonante, non come vocale.
    # Solo oggetti concreti (niente «HO LA MAMMA» o «HA IL NONNO»).
    for subj, person in PRONOUNS_UNIQUE:
        for obj, art in have_obj:
            add(subj + ' ' + HAVE[person] + ' ' + art + ' ' + obj + '.', 'have')
        add(subj + ' ' + HAVE[person] + ' QUATTRO DADI.', 'have')
    for subj, _, _ in NOUN_SUBJECTS:
        for obj, art in have_obj:
            add(subj + ' ' + HAVE['3s'] + ' ' + art + ' ' + obj + '.', 'have')
        add(subj + ' ' + HAVE['3s'] + ' QUATTRO DADI.', 'have')

    # 8. Domande complete.
    for v in TRANSITIVE:
        add('COSA ' + VERBS[v]['2s'] + '?', 'question')
        add('COSA ' + VERBS[v]['3s'] + '?', 'question')
    for obj, art, _ in ARTICLES_OK:
        add('DOVE E ' + art + ' ' + obj + '?', 'question')
        if obj in PEOPLE_WORDS | ANIMAL_WORDS:
            add('CHI E ' + art + ' ' + obj + '?', 'question')
    for place in ('QUI', 'QUA'):
        add('CHI E ' + place + '?', 'question')
    for subj, person, gender in subjects_all:
        for forms in ADJECTIVES:
            add(subj + ' ' + BE[person] + ' ' + adj_for(forms, person, gender) + '?', 'question')
    add('CHI E?', 'question')

    # 9. Frasi esplicite dell'utente: entrano nel bacino dei candidati, ma
    #    la selezione di base le esclude (vedi select) per non alterare
    #    le 1400 frasi già pubblicate.
    for text in USER_SENTENCES:
        add(text, 'user')
    for text in USER_SENTENCES_2:
        add(text, 'user2')
    for text in USER_SENTENCES_3:
        add(text, 'user3')
    for text in USER_SENTENCES_4:
        add(text, 'user4')
    for text in USER_SENTENCES_5:
        add(text, 'user5')
    for text in USER_SENTENCES_6:
        add(text, 'user6')
    for text in USER_SENTENCES_7:
        add(text, 'user7')

    return list(out.values())


# ---------------------------------------------------------------------------
# Selezione con copertura garantita di tutte le consonanti
# ---------------------------------------------------------------------------

OLD_TARGETS = {1: 300, 2: 500, 3: 350, 4: 250}


def select_base(candidates, targets):
    """Selezione storica: identica a quella che ha prodotto le 1400 frasi."""
    rng = random.Random(20261128)
    bydiff = defaultdict(list)
    for c in candidates:
        bydiff[c['d']].append(c)
    for d in bydiff:
        rng.shuffle(bydiff[d])

    chosen_by_d = {d: [] for d in (1, 2, 3, 4)}
    seen = set()
    counts = Counter()
    min_per_letter = 60

    # Modelli esplicitamente richiesti: "IO AMO LA MAMMA." e simili.
    by_text = {c['t']: c for c in candidates}
    for text in MUST_HAVE:
        cand = by_text.get(text)
        if not cand or text in seen or len(chosen_by_d[cand['d']]) >= targets[cand['d']]:
            continue
        chosen_by_d[cand['d']].append(cand)
        seen.add(text)
        for ch in cand['c']:
            counts[ch] += 1

    # Prisma le consonanti rare: ogni lettera compare in almeno 60 frasi.
    for ch in PRIORITY:
        for d in (1, 2, 3, 4):
            for c in bydiff[d]:
                if counts[ch] >= min_per_letter:
                    break
                if c['t'] in seen or len(chosen_by_d[d]) >= targets[d]:
                    continue
                if ch not in c['c']:
                    continue
                chosen_by_d[d].append(c)
                seen.add(c['t'])
                for ch2 in c['c']:
                    counts[ch2] += 1

    # Riempie le quote rimanenti con frasi non ancora scelte.
    for d in (1, 2, 3, 4):
        for c in bydiff[d]:
            if len(chosen_by_d[d]) >= targets[d]:
                break
            if c['t'] in seen:
                continue
            chosen_by_d[d].append(c)
            seen.add(c['t'])
            for ch in c['c']:
                counts[ch] += 1

    return chosen_by_d, counts, seen


def select(candidates):
    # Le 1400 frasi storiche restano intatte: la selezione di base usa solo
    # i candidati generati dai modelli (kind != user/user2). Le frasi chieste
    # dall'utente si aggiungono dopo, senza sostituire nulla.
    base_candidates = [c for c in candidates if c['k'] not in ('user', 'user2', 'user3', 'user4', 'user5', 'user6', 'user7')]
    chosen_by_d, counts, seen = select_base(base_candidates, OLD_TARGETS)

    by_text = {c['t']: c for c in candidates}
    requested = dict.fromkeys(USER_SENTENCES + USER_SENTENCES_2 + USER_SENTENCES_3 + USER_SENTENCES_4 + USER_SENTENCES_5 + USER_SENTENCES_6 + USER_SENTENCES_7)
    for text in requested:
        cand = by_text.get(text)
        if not cand or cand['t'] in seen:
            continue
        chosen_by_d[cand['d']].append(cand)
        seen.add(cand['t'])
        for ch in cand['c']:
            counts[ch] += 1

    chosen = [c for d in (1, 2, 3, 4) for c in chosen_by_d[d]]
    chosen.sort(key=lambda c: (c['d'], c['w'], c['t']))
    return chosen, counts


def js_string(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def main():
    candidates = generate()
    chosen, counts = select(candidates)

    lines = [
        '/* ============================================================',
        '   IMPARO A LEGGERE — archivio di frasi italiane compiute',
        '   Ogni voce: t = testo, c = consonanti richieste (H inclusa),',
        '   d = difficoltà 1..4, w = numero di parole.',
        '   Ogni frase ha soggetto e verbo (o è una domanda completa):',
        '   nessun elenco di parole separate da virgole e nessuna immagine.',
        '   L\'app controlla TUTTE le lettere del testo rispetto a quelle',
        '   attivate nell\'Area Genitori (vocali comprese; H è consonante).',
        '   File generato da tools/generate_sentences.py.',
        '   ============================================================ */',
        'window.IAL = window.IAL || {};',
        '',
        'IAL.SENTENCES = ['
    ]
    for i, c in enumerate(chosen):
        comma = ',' if i < len(chosen) - 1 else ''
        lines.append('  { t: %s, c: %s, d: %d, w: %d }%s' % (
            js_string(c['t']), js_string(c['c']), c['d'], c['w'], comma))
    lines.append('];')
    lines.append('')
    open(OUT_JS, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))

    print('Candidati generati:', len(candidates))
    print('Frasi selezionate:', len(chosen))
    print('Per difficoltà:', dict(sorted(Counter(c['d'] for c in chosen).items())))
    print('Per numero di parole:', dict(sorted(Counter(c['w'] for c in chosen).items())))
    print('Per consonante:', ' '.join('%s:%d' % (ch, counts[ch]) for ch in LETTERS))
    for d in (1, 2, 3, 4):
        samples = [c['t'] for c in chosen if c['d'] == d][:8]
        print('d%d: %s' % (d, ' | '.join(samples)))


if __name__ == '__main__':
    main()
