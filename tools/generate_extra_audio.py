#!/usr/bin/env python3
"""Genera con un'unica voce gli audio non coperti da audio/w.

Copre sillabe, coppie di vocali, frasi e parole usate solo in esercizi
laterali (più le parole nuove dell'archivio non ancora in audio/w):
tutto ciò che l'app pronuncia con IAL.UI.say ma che non è presente nel
manifesto delle parole.

Uso:
    python tools/generate_extra_audio.py                 # genera i file mancanti
    python tools/generate_extra_audio.py --limit 10      # prova rapida
    python tools/generate_extra_audio.py --redo "PA,CHI E?"  # forza alcuni audio

Richiede edge-tts (pip install edge-tts). I file vanno in audio/extra/ e
vengono elencati in js/data/audio-extra.js, da caricare dopo audio.js.
"""
import argparse
import asyncio
import hashlib
import re
import sys
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
WORDS_JS = ROOT / "js" / "data" / "words.js"
SENTENCES_JS = ROOT / "js" / "data" / "sentences.js"
CONFIG_JS = ROOT / "js" / "config.js"
BASE_AUDIO_JS = ROOT / "js" / "data" / "audio.js"
OUT_DIR = ROOT / "audio" / "extra"
MANIFEST = ROOT / "js" / "data" / "audio-extra.js"

DEFAULT_VOICE = "it-IT-ElsaNeural"
DEFAULT_RATE = "-30%"
MIN_SIZE = 2000
# Nomi riservati da Windows: non possono essere usati come file (es. CON.mp3).
RESERVED_NAMES = ({"con", "prn", "aux", "nul"} |
                  {"com" + str(i) for i in range(1, 10)} |
                  {"lpt" + str(i) for i in range(1, 10)})


def slug(text: str) -> str:
    value = text.lower()
    # Punteggio finale diverso => file diverso (".": fine, "?": domanda).
    value = (value.replace("?", "-domanda").replace("!", "-esclama")
                  .replace(".", "-punto").replace(",", "-virgola")
                  .replace("'", "").replace("’", ""))
    stem = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    if stem in RESERVED_NAMES:
        stem += "-sillaba"
    return stem


def audio_path(key: str) -> Path:
    return OUT_DIR / (slug(key) + ".mp3")


def is_ready(key: str) -> bool:
    path = audio_path(key)
    return path.exists() and path.stat().st_size > MIN_SIZE


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def base_audio_keys() -> set:
    text = read_text(BASE_AUDIO_JS)
    return set(re.findall(r'"([^"]+)"\s*:\s*"audio/w/', text))


def pronounce_map() -> dict:
    text = read_text(BASE_AUDIO_JS)
    block = re.search(r"IAL\.PRONOUNCE_MAP\s*=\s*\{(.*?)\n\};", text, re.S)
    if not block:
        return {}
    return dict(re.findall(r'"([^"]+)"\s*:\s*"([^"]*)"', block.group(1)))


def spoken_text(key: str, mapping: dict) -> str:
    """Stessa logica di components.js: spokenText()."""
    phrase = any(ch.isspace() for ch in key)
    parts = re.split(r"(\s+)", str(key))
    out = []
    for part in parts:
        if not part or part.isspace():
            out.append(part)
            continue
        match = re.match(r"^([A-Za-zÀ-ÖØ-öø-ÿ]+)([^A-Za-zÀ-ÖØ-öø-ÿ]*)$", part)
        if not match:
            out.append(part.lower())
            continue
        word, tail = match.group(1), match.group(2)
        upper = word.upper()
        replacement = mapping.get(upper)
        if replacement and (upper != "E" or phrase):
            out.append(replacement + tail)
        else:
            out.append(word.lower() + tail)
    return "".join(out)


def block_source(name: str) -> str:
    text = read_text(WORDS_JS)
    match = re.search(re.escape(name) + r"\s*=\s*\[(.*?)\n\];", text, re.S)
    return match.group(1) if match else ""


def all_syllables() -> list:
    """Tutte le sillabe che possono comparire negli esercizi."""
    found = set()
    for arr in re.findall(r"s:\s*\[([^\]]*)\]", read_text(WORDS_JS)):
        found.update(re.findall(r"'([A-Z]+)'", arr))

    config = read_text(CONFIG_JS)
    vowels = re.search(r"VOWELS:\s*\[([^\]]+)\]", config)
    consonants = re.search(r"CONSONANTS:\s*\[([^\]]+)\]", config)
    if vowels and consonants:
        v = re.findall(r"'([A-Z])'", vowels.group(1))
        c = [x for x in re.findall(r"'([A-Z])'", consonants.group(1)) if x != "H"]
        for vowel in v:
            found.add(vowel)
            for other in v:
                found.add(vowel + other)
        for consonant in c:
            found.update(consonant + vowel for vowel in v)
            if consonant == "Q":
                found.update("QU" + vowel for vowel in v)
    return sorted(found)


# Tessere di COMPLETA LA PAROLA: sillabe di parole senza campo `s`
# (soprattutto quelle di COMPLETE_EXTRA) che altrimenti non verrebbero
# coperte da all_syllables() e cadrebbero nella sintesi vocale del dispositivo.
COMPLETE_TILE_SYLLABLES = """
BIS CCHIE DIE TTIG BOS LIO CCHIAIO TAG RRA CCO CHIG CCIO DIA CCIA RIO
TIS FAN NES FIO GGIO VIA BBIA SSIA GIAR GIOR GIOIE VAG LEO CCHI MAG MAS
DAG MIC NAS NIN FEA LLON PIA GUI PIE SSA QUAR TTRO QUIE ZZO VIO SCOIA
SEG NAG SPAG HE SVEG ZZI TOS TIE TTOIA RRE CIC VAS SSOIO ZEN ZOM BIE
""".split()


def sentences() -> list:
    text = read_text(SENTENCES_JS)
    return re.findall(r't:\s*"((?:[^"\\]|\\.)*)"', text)


def complete_extra_words() -> list:
    return re.findall(r"\{\s*w:\s*'([A-Z]+)'", block_source("IAL.COMPLETE_EXTRA"))


def archive_words() -> list:
    """Tutte le parole dell'archivio: quasi tutte sono già in audio/w."""
    words = re.findall(r"\{\s*w:\s*'([A-Z]+)'", block_source("IAL.WORDS"))
    words += complete_extra_words()
    return words


def desired_keys() -> list:
    base = base_audio_keys()
    extras = set()
    extras.update(all_syllables())
    extras.update(COMPLETE_TILE_SYLLABLES)
    extras.update(sentences())
    extras.update(complete_extra_words())
    extras.update(archive_words())
    extras.add("TETTOIA")
    return sorted(k for k in extras if k not in base)


def write_manifest(keys: list) -> list:
    rows = []
    available = []
    for key in keys:
        if not is_ready(key):
            continue
        path = audio_path(key)
        digest = hashlib.sha1(path.read_bytes()).hexdigest()[:10]
        url = f"audio/extra/{slug(key)}.mp3?v={digest}"
        rows.append(f'  {json_quote(key)}: "{url}"')
        available.append(key)

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(
        "/* Audio preregistrato di sillabe, frasi e testi aggiuntivi.\n"
        " * Stessa voce di audio/w: it-IT-ElsaNeural, rate -30%.\n"
        " * Generato da tools/generate_extra_audio.py: non modificare a mano. */\n"
        "window.IAL = window.IAL || {};\n"
        "IAL.AUDIO_EXTRA_MAP = {\n" + ",\n".join(rows) + "\n};\n"
        "\n"
        "/* Integra questi audio nel manifesto principale, senza toccare audio.js. */\n"
        "IAL.AUDIO_MAP = IAL.AUDIO_MAP || {};\n"
        "Object.keys(IAL.AUDIO_EXTRA_MAP).forEach(function (key) {\n"
        "  IAL.AUDIO_MAP[key] = IAL.AUDIO_EXTRA_MAP[key];\n"
        "});\n",
        encoding="utf-8",
    )
    return available


def json_quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


async def make_one(key: str, text: str, voice: str, rate: str, sem: asyncio.Semaphore,
                   errors: list, force: bool = False) -> bool:
    if not force and is_ready(key):
        return True
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = audio_path(key)
    async with sem:
        for attempt in range(3):
            try:
                await edge_tts.Communicate(text, voice, rate=rate, volume="+0%").save(str(path))
                if is_ready(key):
                    return True
            except Exception as exc:  # rete instabile o servizio occupato
                if attempt == 2:
                    errors.append(f"{key}: {exc}")
            await asyncio.sleep(1.0 + attempt)
    return False


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--rate", default=DEFAULT_RATE)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--redo", default="",
                        help="chiavi da rigenerare, separate da virgola (es. \"PA,CHI E?\")")
    args = parser.parse_args()

    keys = desired_keys()
    if args.redo:
        wanted = [k.strip().upper() for k in args.redo.split(",") if k.strip()]
        unknown = [k for k in wanted if k not in keys]
        if unknown:
            print("Chiavi sconosciute: " + ", ".join(unknown), file=sys.stderr)
            return 2
        keys = wanted
    elif args.limit:
        keys = keys[: args.limit]

    mapping = pronounce_map()
    sem = asyncio.Semaphore(max(1, args.concurrency))
    errors = []
    done = 0
    todo = len(keys) if args.redo else len([k for k in keys if not is_ready(k)])
    print(f"Testi: {len(keys)} · da generare: {todo} · voce: {args.voice}", flush=True)

    async def worker(key):
        nonlocal done
        was_ready = is_ready(key)
        ok = await make_one(key, spoken_text(key, mapping), args.voice, args.rate,
                            sem, errors, force=bool(args.redo))
        if ok and not was_ready:
            done += 1
            if todo and (done % 50 == 0 or done == todo):
                print(f"  {done}/{todo}", flush=True)
        return ok

    await asyncio.gather(*(worker(k) for k in keys))

    available = write_manifest(desired_keys())
    total_bytes = sum(audio_path(k).stat().st_size for k in available)
    print(f"Manifesto: {len(available)} audio · {total_bytes / 1024 / 1024:.1f} MB", flush=True)
    if errors:
        print("Errori:", file=sys.stderr)
        for error in errors[:20]:
            print("  " + error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
