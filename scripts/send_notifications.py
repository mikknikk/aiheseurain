#!/usr/bin/env python3
"""Render and deliver queued notifications using editable Mustache-style text templates."""
import argparse
import json
import os
import re
import sqlite3
import time
import urllib.request
from urllib.parse import urlencode
from email.utils import parsedate_to_datetime
from pathlib import Path
from datetime import datetime, timedelta, timezone

def parse_notification_datetime(value):
    """Parse ISO timestamps on Python versions predating fromisoformat."""
    value = str(value).strip().replace("Z", "+00:00")
    if hasattr(datetime, "fromisoformat"):
        return datetime.fromisoformat(value)
    match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(?::(\d{2})(?:\.(\d{1,6}))?)?([+-]\d{2}:?\d{2})?", value)
    if not match:
        raise ValueError("Invalid ISO datetime")
    day, clock, seconds, fraction, offset = match.groups()
    parsed = datetime.strptime(day + " " + clock + ":" + (seconds or "00"), "%Y-%m-%d %H:%M:%S")
    if fraction:
        parsed = parsed.replace(microsecond=int(fraction.ljust(6, "0")))
    if offset:
        digits = offset[1:].replace(":", "")
        delta = timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
        parsed = parsed.replace(tzinfo=timezone(delta if offset[0] == "+" else -delta))
    return parsed

def helsinki_datetime(value):
    """Use the server's IANA timezone database, including daylight saving time."""
    if value.tzinfo is None:
        return value
    previous = os.environ.get("TZ")
    try:
        os.environ["TZ"] = "Europe/Helsinki"
        time.tzset()
        return datetime.fromtimestamp(value.timestamp())
    finally:
        if previous is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = previous
        time.tzset()


DEFAULT_TEMPLATES = {
    "bingo-event-fulfilled": (
        "**Havaittu uusi tapahtuma**\\n"
        "**Ennusteen alkuperäinen teksti:** {{statement}}\\n"
        "**Lopullinen tapahtuma-aika:** {{fulfillment.occurred_at_display}}"
        "{{#fulfillment.occurred_at_precision}} ({{fulfillment.occurred_at_precision}}){{/fulfillment.occurred_at_precision}}\\n"
        "**Lopullisen tapahtuman lähteet:**\\n"
        "{{#fulfillment.sources}}- [{{title}}]({{url}})\\n{{/fulfillment.sources}}"
    ),

    "tv-broadcast-created": (
        "**TV-esitykset ja suoratoistosisällöt**\n"
        "{{#programs}}**{{title}}**\n"
        "{{#program.letterboxd_url}}[Letterboxd]({{program.letterboxd_url}}) · {{/program.letterboxd_url}}"
        "{{#program.tmdb_url}}[TMDB]({{program.tmdb_url}}) · {{/program.tmdb_url}}"
        "{{#program.imdb_url}}[IMDb]({{program.imdb_url}}){{/program.imdb_url}}\n"
        "{{#episodes}}- {{#broadcast}}{{date}}{{#time}} klo {{time}}{{/time}}"
        "{{#channel.name}} – *{{channel.name}}*{{/channel.name}}"
        "{{#episode}} · {{episode}}{{/episode}}"
        "{{#broadcast.language_display}} · {{broadcast.language_display}}{{/broadcast.language_display}}"
        "{{#urls.broadcast}} · [Ohjelmatiedot]({{urls.broadcast}}){{/urls.broadcast}}{{/broadcast}}"
        "{{#streaming}}*{{service.name}}*{{#episode}} · {{episode}}{{/episode}}"
        "{{#streaming.language_display}} · {{streaming.language_display}}{{/streaming.language_display}}"
        "{{#available_from_display}} · Saataville: {{available_from_display}}{{/available_from_display}}"
        "{{#available_until_display}} · Poistuu: {{available_until_display}}{{/available_until_display}}"
        "{{#urls.program}} · [Ohjelmasivu]({{urls.program}}){{/urls.program}}"
        "{{#urls.streaming}} · [Katso]({{urls.streaming}}){{/urls.streaming}}{{/streaming}}\n"
        "{{/episodes}}{{/programs}}"
    ),    "publication-created": (
        "**Uusi julkaisu**\n"
        "{{#publications}}━━━━━━━━━━━━━━━━━━━━\n"
        "**{{title}}**\n"
        "{{#description}}{{description}}\n{{/description}}"
        "**Aihe:** {{topic_id}} · **Tehtävätyyppi:** {{task_type_id}}\n"
        "{{#published_at_fi}}**Julkaistu:** {{published_at_fi}}\n{{/published_at_fi}}"
        "{{#author}}**Tekijä:** {{author}}\n{{/author}}"
        "{{#creator}}**Laatija:** {{creator}}\n{{/creator}}"
        "{{#profiles_text}}**Profiilit:** {{profiles_text}}\n{{/profiles_text}}"
        "{{#categories_text}}**Kategoriat:** {{categories_text}}\n{{/categories_text}}"
        "{{#source_text}}**Lähde:** {{source_text}}\n{{/source_text}}"
        "{{#language_text}}**Kieli:** {{language_text}}\n{{/language_text}}"
        "{{#link}}[Avaa julkaisu]({{link}})\n{{/link}}"
        "{{#reader_url}}[Avaa julkaisu Lukijassa]({{reader_url}})\n{{/reader_url}}"
        "{{#enclosures}}**Liite:** {{url}}{{#type}} ({{type}}){{/type}}{{#length}} · {{length}} tavua{{/length}}\n{{/enclosures}}"
        "{{/publications}}"
    ),
    "screening-created": (
        "**Uusia elokuvanäytöksiä**\n"
        "{{#movies}}**{{title}}**\n"
        "{{#film.letterboxd_url}}[Letterboxd]({{film.letterboxd_url}}) · {{/film.letterboxd_url}}"
        "{{#film.tmdb_url}}[TMDb]({{film.tmdb_url}}) · {{/film.tmdb_url}}"
        "{{#film.imdb_url}}[IMDb]({{film.imdb_url}}){{/film.imdb_url}}\n"
        "{{#cities}}*{{name}}*\n"
        "{{#screenings}}- {{date}}{{#time}} klo {{time}}{{/time}} – {{venue_name}}{{#room}}, {{room}}{{/room}}{{#dialogue_language}} – {{dialogue_language}}{{/dialogue_language}}{{#subtitle_languages}} (tekstitys: {{subtitle_languages}}){{/subtitle_languages}}\n"
        "{{/screenings}}{{/cities}}{{/movies}}"
    ),
    "movie-first-screening": (
        "**Uusi elokuva: {{film.title}}**\n"
        "{{#film.letterboxd_url}}[Letterboxd]({{film.letterboxd_url}}) · {{/film.letterboxd_url}}"
        "{{#film.tmdb_url}}[TMDb]({{film.tmdb_url}}) · {{/film.tmdb_url}}"
        "{{#film.imdb_url}}[IMDb]({{film.imdb_url}}){{/film.imdb_url}}\n"
        "{{screening.date}}{{#screening.time}} klo {{screening.time}}{{/screening.time}} – "
        "{{venue.name}}, {{venue.city}}{{#screening.room}}, {{screening.room}}{{/screening.room}}"
    ),
    "screening-cancelled": (
        "**Näytös peruttu: {{film.title}}**\n"
        "{{screening.date}}{{#screening.time}} klo {{screening.time}}{{/screening.time}} – "
        "{{venue.name}}, {{venue.city}}{{#screening.room}}, {{screening.room}}{{/screening.room}}\n"
        "{{#screening.urls.screening}}{{screening.urls.screening}}{{/screening.urls.screening}}"
    ),
    "screening-unconfirmed": (
        "**Näytöksen tila muuttui vahvistamattomaksi: {{film.title}}**\n"
        "{{screening.date}}{{#screening.time}} klo {{screening.time}}{{/screening.time}} – "
        "{{venue.name}}, {{venue.city}}{{#screening.room}}, {{screening.room}}{{/screening.room}}\n"
        "Näytöksen järjestämistä ei ole tällä hetkellä vahvistettu. Tarkista tiedot järjestäjän sivulta."
    ),
}

TOKEN = re.compile(r"{{\s*([#/]?)([a-zA-Z0-9_.-]+|\.)\s*}}")

def _lookup(name, contexts):
    if name == ".":
        return contexts[-1]
    parts = name.split(".")
    for context in reversed(contexts):
        value = context
        found = True
        for part in parts:
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                found = False
                break
        if found:
            return value
    return ""

def render_template(template, context):
    """Render variables and nested Mustache sections; unknown values become empty."""
    def render_block(source, contexts):
        result = []
        pos = 0
        while True:
            match = TOKEN.search(source, pos)
            if not match:
                result.append(source[pos:])
                break
            result.append(source[pos:match.start()])
            marker, name = match.group(1), match.group(2)
            if marker == "/":
                # A closing tag is consumed by the caller's section parser.
                result.append(match.group(0))
                pos = match.end()
                continue
            if marker == "#":
                depth = 1
                scan = match.end()
                close_start = close_end = None
                for candidate in TOKEN.finditer(source, scan):
                    if candidate.group(2) == name and candidate.group(1) == "#":
                        depth += 1
                    elif candidate.group(2) == name and candidate.group(1) == "/":
                        depth -= 1
                        if depth == 0:
                            close_start, close_end = candidate.start(), candidate.end()
                            break
                if close_start is None:
                    # An unmatched section is rendered as empty rather than leaking syntax.
                    pos = match.end()
                    continue
                inner = source[match.end():close_start]
                value = _lookup(name, contexts)
                if isinstance(value, list):
                    for item in value:
                        result.append(render_block(inner, contexts + [item]))
                elif isinstance(value, dict):
                    if value:
                        result.append(render_block(inner, contexts + [value]))
                elif value:
                    result.append(render_block(inner, contexts))
                pos = close_end
                continue
            value = _lookup(name, contexts)
            result.append("" if value is None or isinstance(value, (dict, list)) else str(value))
            pos = match.end()
        return "".join(result)
    rendered = render_block(template or "", [context])
    # Any malformed unmatched closing tokens are omitted.
    return TOKEN.sub(lambda m: "" if m.group(1) == "/" else m.group(0), rendered).strip()

# Finnish display names for ISO 639-1 and ISO 639-2/T language codes.
# Keep the original ISO codes in the source data; translate only notification text.
LANGUAGE_NAMES = {
    "fi": "suomi", "fin": "suomi",
    "sv": "ruotsi", "swe": "ruotsi",
    "en": "englanti", "eng": "englanti",
    "ja": "japani", "jpn": "japani",
    "zh": "kiina", "zho": "kiina", "chi": "kiina",
    "hi": "hindi", "hin": "hindi",
    "te": "telugu", "tel": "telugu",
    "ta": "tamili", "tam": "tamili",
    "ko": "korea", "kor": "korea",
    "th": "thai", "tha": "thai",
    "id": "indonesia", "ind": "indonesia",
    "ms": "malaiji", "msa": "malaiji", "may": "malaiji",
    "ar": "arabia", "ara": "arabia",
    "bn": "bengali", "ben": "bengali",
    "ur": "urdu", "urd": "urdu",
    "fa": "persia", "fas": "persia", "per": "persia",
    "he": "heprea", "heb": "heprea",
    "tr": "turkki", "tur": "turkki",
    "ru": "venäjä", "rus": "venäjä",
    "uk": "ukraina", "ukr": "ukraina",
    "pl": "puola", "pol": "puola",
    "cs": "tšekki", "ces": "tšekki", "cze": "tšekki",
    "sk": "slovakki", "slk": "slovakki", "slo": "slovakki",
    "de": "saksa", "deu": "saksa", "ger": "saksa",
    "fr": "ranska", "fra": "ranska", "fre": "ranska",
    "it": "italia", "ita": "italia",
    "es": "espanja", "spa": "espanja",
    "pt": "portugali", "por": "portugali",
    "nl": "hollanti", "nld": "hollanti", "dut": "hollanti",
    "da": "tanska", "dan": "tanska",
    "no": "norja", "nor": "norja", "nb": "norja", "nob": "norja", "nn": "norja", "nno": "norja",
    "is": "islanti", "isl": "islanti", "ice": "islanti",
    "el": "kreikka", "ell": "kreikka", "gre": "kreikka",
    "hu": "unkari", "hun": "unkari",
    "ro": "romania", "ron": "romania", "rum": "romania",
    "bg": "bulgaria", "bul": "bulgaria",
    "hr": "kroatia", "hrv": "kroatia",
    "sr": "serbia", "srp": "serbia",
    "sl": "sloveeni", "slv": "sloveeni",
    "et": "viro", "est": "viro",
    "lv": "latvia", "lav": "latvia",
    "lt": "liettua", "lit": "liettua",
    "sw": "swahili", "swa": "swahili",
    # Ugandan languages and other languages widely used in Uganda.
    "lg": "luganda", "lug": "luganda",
    "ach": "acholi",
    "alz": "alurin kieli",
    "cgg": "kiga",
    "kdj": "karamojong",
    "laj": "lango",
    "lgg": "lugbara",
    "nyn": "nyankole",
    "nyo": "nyoro",
    "teo": "ateso",
    "xog": "soga",
    # Saami languages: preserve distinctions between the individual languages.
    "se": "pohjoissaame", "sme": "pohjoissaame",
    "sma": "eteläsaame",
    "smj": "luulajansaame",
    "smn": "inarinsaame",
    "sms": "koltansaame",
    "sje": "piitimensaame",
    "sjd": "kiltinänsaame",
    "sjt": "turjansaame",
    "sju": "uumajansaame",
    "am": "amhara", "amh": "amhara",
    "ne": "nepali", "nep": "nepali",
    "si": "sinhala", "sin": "sinhala",
    "my": "burma", "mya": "burma", "bur": "burma",
    "km": "khmer", "khm": "khmer",
    "mn": "mongoli", "mon": "mongoli",
    "yue": "kantoninkiina",
    "vi": "vietnam", "vie": "vietnam",
    "tl": "tagalog", "tgl": "tagalog",
    "fil": "filipino",
    "pa": "pandžabi", "pan": "pandžabi",
    "gu": "gudžarati", "guj": "gudžarati",
    "mr": "marathi", "mar": "marathi",
    "ml": "malajalam", "mal": "malajalam",
    "kn": "kannada", "kan": "kannada",
    "or": "odia", "ori": "odia",
    "as": "assami", "asm": "assami",
    "ps": "paštu", "pus": "paštu",
    "az": "azeri", "aze": "azeri",
    "ka": "georgia", "kat": "georgia", "geo": "georgia",
    "hy": "armenia", "hye": "armenia", "arm": "armenia",
    "sq": "albania", "sqi": "albania", "alb": "albania",
    "mk": "makedonia", "mkd": "makedonia", "mac": "makedonia",
    "bs": "bosnia", "bos": "bosnia",
    "eu": "baski", "eus": "baski", "baq": "baski",
    "ca": "katalaani", "cat": "katalaani",
    "gl": "galicia", "glg": "galicia",
    "cy": "kymri", "cym": "kymri", "wel": "kymri",
    "ga": "iiri", "gle": "iiri",
    "la": "latina", "lat": "latina",
}

def finnish_language_name(value):
    """Return a Finnish language name for a known ISO code, else preserve it."""
    code = str(value or "").strip()
    return LANGUAGE_NAMES.get(code.lower(), code)


def display_date(value):
    """Format ISO calendar dates for notification text, leaving other values intact."""
    if not isinstance(value, str):
        return value
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", value)
    if not match:
        return value
    year, month, day = match.groups()
    return "{}.{}.{}".format(int(day), int(month), year)


def _screening_values(payload):
    sc = payload.get("screening") or {}
    venue = payload.get("venue") or {}
    date = sc.get("date") or sc.get("starts_at") or sc.get("start_at") or sc.get("start_time") or ""
    clock = sc.get("time") or ""
    if not clock and isinstance(date, str) and "T" in date:
        date, clock = date.split("T", 1)
        clock = clock[:5]
    room = sc.get("room") or sc.get("hall") or sc.get("auditorium") or ""
    language = sc.get("language") or {}
    if isinstance(language, dict):
        dialogue_language = finnish_language_name(language.get("dialogue")) if language.get("dialogue") else ""
        subtitle_values = language.get("subtitles") or []
    else:
        dialogue_language = str(language) if language else ""
        subtitle_values = sc.get("subtitle_languages") or []
    if isinstance(subtitle_values, str):
        subtitle_values = [subtitle_values] if subtitle_values else []
    subtitle_languages = ", ".join(finnish_language_name(value) for value in subtitle_values if value)
    return {
        "date": display_date(date), "date_sort": date, "time": clock, "room": room,
        "dialogue_language": dialogue_language,
        "subtitle_languages": subtitle_languages,
        "venue_name": venue.get("name") or sc.get("venue_name") or sc.get("venue_id") or "",
        "city": venue.get("municipality") or venue.get("city") or sc.get("municipality") or sc.get("city") or "Paikkakunta tuntematon",
        "venue": venue, "screening": dict(sc, date=display_date(date)),
    }

def screening_context(payloads):
    films = {}
    for payload in payloads:
        film = film_reference_context(payload.get("film") or {})
        film_id = str(payload.get("film_id") or "")
        title = str(film.get("title") or film_id or "Elokuva")
        film_key = (title.casefold(), film_id)
        entry = films.setdefault(film_key, {"title": title, "film": film, "cities": {}})
        values = _screening_values(payload)
        city = str(values["city"] or "Paikkakunta tuntematon")
        city_entry = entry["cities"].setdefault(city, {"name": city, "screenings": []})
        city_entry["screenings"].append(values)
    movies = []
    for key in sorted(films):
        film = films[key]
        cities = []
        for city_name in sorted(film["cities"], key=lambda value: value.casefold()):
            city = film["cities"][city_name]
            city["screenings"].sort(key=lambda s: (str(s["date_sort"]), str(s["time"]), str(s["venue_name"])))
            cities.append(city)
        movies.append({"title": film["title"], "film": film["film"], "cities": cities})
    first = payloads[0] if payloads else {}
    return {
        "movies": movies,
        "count": sum(len(c["screenings"]) for m in movies for c in m["cities"]),
        "topic_id": first.get("topic_id", ""),
        "task_type_id": first.get("task_type_id", ""),
    }

def event_context(payload):
    context = dict(payload)
    fulfillment = context.get("fulfillment")
    if isinstance(fulfillment, dict):
        fulfillment = dict(fulfillment)
        fulfillment["occurred_at_display"] = notification_datetime(fulfillment.get("occurred_at"))
        fulfillment["sources"] = [
            dict(source, title=source.get("title") or source.get("url"))
            for source in (fulfillment.get("sources") or [])
            if isinstance(source, dict) and str(source.get("url") or "").startswith(("https://", "http://"))
        ]
        context["fulfillment"] = fulfillment
    context["film"] = film_reference_context(payload.get("film") or {})
    context.setdefault("title", context["film"].get("title") or payload.get("film_id") or "Aiheseurain")
    context.setdefault("link", "")
    broadcast = payload.get("broadcast")
    if isinstance(broadcast, dict):
        broadcast = dict(broadcast)
        raw = broadcast.get("starts_at") or ""
        try:
            start = parse_notification_datetime(raw)
            if start.tzinfo is not None:
                start = helsinki_datetime(start)
            broadcast["date"] = "{}.{}.{}".format(start.day, start.month, start.year)
            broadcast["time"] = start.strftime("%H:%M")
        except (ValueError, TypeError):
            broadcast["date"] = ""
            broadcast["time"] = ""
        context["broadcast"] = broadcast
    screening = payload.get("screening")
    if isinstance(screening, dict):
        screening = dict(screening)
        if "date" in screening:
            screening["date"] = display_date(screening["date"])
        context["screening"] = screening
    venue = payload.get("venue")
    if isinstance(venue, dict):
        venue = dict(venue)
        venue.setdefault("city", venue.get("municipality") or "")
        context["venue"] = venue
    return context

def load_templates(db):
    db.execute("""CREATE TABLE IF NOT EXISTS notification_templates (
        event_type TEXT PRIMARY KEY, template TEXT NOT NULL, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    stored = dict(db.execute("SELECT event_type, template FROM notification_templates").fetchall())
    # Upgrade the old static reader-home link while preserving other admin edits.
    if "publication-created" in stored:
        stored["publication-created"] = stored["publication-created"].replace(
            "[Avaa Lukija](https://aiheseurain.mikko.click/lukija/)",
            "{{#reader_url}}[Avaa julkaisu Lukijassa]({{reader_url}}){{/reader_url}}",
        )
    # Upgrade the previous built-in template without changing customized templates.
    previous_tv_default = DEFAULT_TEMPLATES["tv-broadcast-created"].replace(
        '{{#broadcast.language_display}} · {{broadcast.language_display}}{{/broadcast.language_display}}', ''
    ).replace('{{#streaming.language_display}} · {{streaming.language_display}}{{/streaming.language_display}}', '')
    if stored.get("tv-broadcast-created") == previous_tv_default:
        stored.pop("tv-broadcast-created", None)
    # Replace only the previous built-in TV defaults; preserve administrator edits.
    old_tv = "**Uusi TV-esitys: {{program.title}}**\n{{broadcast.date}}{{#broadcast.time}} klo {{broadcast.time}}{{/broadcast.time}}{{#channel.name}} – {{channel.name}}{{/channel.name}}\n{{#broadcast.episode}}Jakso: {{broadcast.episode}}\n{{/broadcast.episode}}{{#broadcast.urls.broadcast}}{{broadcast.urls.broadcast}}{{/broadcast.urls.broadcast}}"
    old_tv_defaults = (
        "**Uusia TV-esityksiä**\n{{#programs}}**{{title}}**\n"
        "{{#broadcasts}}- {{broadcast.date}}{{#broadcast.time}} klo {{broadcast.time}}{{/broadcast.time}}{{#channel.name}} – {{channel.name}}{{/channel.name}}"
        "{{#broadcast.episode}} · {{broadcast.episode}}{{/broadcast.episode}}"
        "{{#broadcast.urls.broadcast}} · {{broadcast.urls.broadcast}}{{/broadcast.urls.broadcast}}\n"
        "{{/broadcasts}}{{/programs}}"
    )
    old_tv_markdown_defaults = (
        "**Uusia TV-esityksiä**\n{{#programs}}**{{title}}**\n"
        "{{#broadcasts}}- {{broadcast.date}}{{#broadcast.time}} klo {{broadcast.time}}{{/broadcast.time}}{{#channel.name}} – *{{channel.name}}*{{/channel.name}}"
        "{{#broadcast.episode}} · {{broadcast.episode}}{{/broadcast.episode}}"
        "{{#broadcast.urls.broadcast}} · [Ohjelmatiedot]({{broadcast.urls.broadcast}}){{/broadcast.urls.broadcast}}\n"
        "{{/broadcasts}}{{/programs}}"
    )
    old_tv_combined_default = (
        "**TV-esitykset ja suoratoistosisällöt**\n"
        "{{#programs}}**{{title}}**\n"
        "{{#broadcasts}}- {{broadcast.date}}{{#broadcast.time}} klo {{broadcast.time}}{{/broadcast.time}}"
        "{{#channel.name}} – *{{channel.name}}*{{/channel.name}}"
        "{{#broadcast.episode}} · {{broadcast.episode}}{{/broadcast.episode}}"
        "{{#broadcast.urls.broadcast}} · [Ohjelmatiedot]({{broadcast.urls.broadcast}}){{/broadcast.urls.broadcast}}\n"
        "{{/broadcasts}}"
        "{{#streaming_items}}- *{{service.name}}*{{#streaming.episode}} · {{streaming.episode}}{{/streaming.episode}}"
        "{{#streaming.available_from_display}} · Saataville: {{streaming.available_from_display}}{{/streaming.available_from_display}}"
        "{{#streaming.available_until_display}} · Poistuu: {{streaming.available_until_display}}{{/streaming.available_until_display}}"
        "{{#streaming.urls.program}} · [Ohjelmasivu]({{streaming.urls.program}}){{/streaming.urls.program}}"
        "{{#streaming.urls.streaming}} · [Katso]({{streaming.urls.streaming}}){{/streaming.urls.streaming}}\n"
        "{{/streaming_items}}{{/programs}}"
    )
    old_streaming_defaults = (
        "**Uutta suoratoistossa**\n{{#programs}}**{{title}}**\n"
        "{{#items}}- {{service.name}}{{#streaming.episode}} · {{streaming.episode}}{{/streaming.episode}}"
        "{{#streaming.available_from_display}} · Saataville: {{streaming.available_from_display}}{{/streaming.available_from_display}}"
        "{{#streaming.available_until_display}} · Poistuu: {{streaming.available_until_display}}{{/streaming.available_until_display}}"
        "{{#streaming.urls.program}} · {{streaming.urls.program}}{{/streaming.urls.program}}"
        "{{#streaming.urls.streaming}} · {{streaming.urls.streaming}}{{/streaming.urls.streaming}}\n"
        "{{/items}}{{/programs}}"
    )
    old_tv_markdown_combined_default = (
        "# Uusia TV-esityksiä\n{{#programs}}## {{title}}\n"
        "{{#program.letterboxd_url}}[Letterboxd]({{program.letterboxd_url}}) · {{/program.letterboxd_url}}"
        "{{#program.tmdb_url}}[TMDB]({{program.tmdb_url}}) · {{/program.tmdb_url}}"
        "{{#program.imdb_url}}[IMDb]({{program.imdb_url}}){{/program.imdb_url}}\n"
        "{{#broadcasts}}- {{broadcast.date}}{{#broadcast.time}} klo {{broadcast.time}}{{/broadcast.time}}"
        "{{#channel.name}} – *{{channel.name}}*{{/channel.name}}{{#broadcast.episode}} · {{broadcast.episode}}{{/broadcast.episode}}"
        "{{#broadcast.urls.broadcast}} · [Ohjelmatiedot]({{broadcast.urls.broadcast}}){{/broadcast/urls.broadcast}}\n{{/broadcasts}}"
        "{{#streaming_items}}- *{{service.name}}*{{#streaming.episode}} · {{streaming.episode}}{{/streaming.episode}}"
        "{{#streaming.available_from_display}} · Saataville: {{streaming.available_from_display}}{{/streaming.available_from_display}}"
        "{{#streaming.available_until_display}} · Poistuu: {{streaming.available_until_display}}{{/streaming.available_until_display}}"
        "{{#streaming.urls.program}} · [Ohjelmasivu]({{streaming.urls.program}}){{/streaming.urls.program}}"
        "{{#streaming.urls.streaming}} · [Katso]({{streaming.urls.streaming}}){{/streaming.urls.streaming}}\n"
        "{{/streaming_items}}{{/programs}}"
    )
    if stored.get("tv-broadcast-created") in (old_tv, old_tv_defaults, old_tv_markdown_defaults, old_tv_combined_default, old_tv_markdown_combined_default):
        stored.pop("tv-broadcast-created", None)
    if stored.get("tv-streaming-created") == old_streaming_defaults:
        stored.pop("tv-streaming-created", None)
    # Upgrade only the untouched legacy default; preserve administrator edits.
    legacy_publication = "**{{title}}**\\nAihe: {{topic_id}}\\n{{link}}"
    if stored.get("publication-created") == legacy_publication:
        stored.pop("publication-created", None)
    return dict((kind, stored.get(kind, default)) for kind, default in DEFAULT_TEMPLATES.items())

def film_reference_context(film):
    """Expose verified film or TV-series reference URLs as optional template variables."""
    result = dict(film or {})
    tmdb_id = result.get("tmdb_id")
    imdb_id = result.get("imdb_id")
    media_type = str(result.get("media_type") or "movie").strip().lower()
    if tmdb_id is not None and str(tmdb_id).strip():
        tmdb_id = str(tmdb_id).strip()
        if media_type == "tv":
            result["tmdb_url"] = "https://www.themoviedb.org/tv/" + tmdb_id
            # Letterboxd does not provide TV-series pages.
            result["letterboxd_url"] = ""
        else:
            result["tmdb_url"] = "https://www.themoviedb.org/movie/" + tmdb_id
            result["letterboxd_url"] = "https://letterboxd.com/tmdb/" + tmdb_id
    else:
        result["letterboxd_url"] = ""
        result["tmdb_url"] = ""
    if imdb_id is not None and re.fullmatch(r"tt[0-9]+", str(imdb_id).strip(), flags=re.IGNORECASE):
        result["imdb_url"] = "https://www.imdb.com/title/" + str(imdb_id).strip() + "/"
    else:
        result["imdb_url"] = ""
    return result

def format_publication_date(value):
    if not value:
        return ""
    try:
        parsed = parsedate_to_datetime(value)
        timestamp = parsed.timestamp() if parsed.tzinfo else None
        if timestamp is not None:
            previous = os.environ.get("TZ")
            had_tz = "TZ" in os.environ
            try:
                os.environ["TZ"] = "Europe/Helsinki"
                time.tzset()
                return time.strftime("%d.%m.%Y klo %H.%M", time.localtime(timestamp))
            finally:
                if had_tz:
                    os.environ["TZ"] = previous
                else:
                    os.environ.pop("TZ", None)
                time.tzset()
        return parsed.strftime("%d.%m.%Y klo %H.%M")
    except (TypeError, ValueError, OverflowError):
        return str(value)


def publication_context(payloads):
    publications = []
    for payload in payloads:
        item = dict(payload)
        item["categories"] = item.get("categories") or []
        item["categories_text"] = ", ".join(str(value) for value in item["categories"])
        item["profiles"] = item.get("profiles") or []
        item["profiles_text"] = ", ".join(str(value) for value in item["profiles"])
        # Keep the complete semantic metadata available to custom templates, but
        # show only useful source/language fields in the default Discord message.
        source = item.get("dc_source") or item.get("source")
        language = item.get("dc_language") or item.get("language")
        item["source_text"] = str(source).strip() if source else ""
        language_text = str(language).strip() if language else ""
        if language_text.casefold() in ("fi", "fin", "finnish", "suomi"):
            language_text = ""
        item["language_text"] = language_text
        item["published_at_fi"] = format_publication_date(item.get("published_at"))
        guid = item.get("guid")
        if guid:
            reader_params = {
                "topic": str(item.get("topic_id") or ""),
                "type": str(item.get("task_type_id") or "rss"),
                "guid": str(guid),
            }
            item["reader_url"] = "https://aiheseurain.mikko.click/lukija/?" + urlencode(reader_params)
        else:
            item["reader_url"] = ""
        # Older editable templates use url; prefer the source URL, otherwise
        # open the exact publication in Lukija when a GUID is available.
        item["url"] = item.get("link") or item["reader_url"]
        if not item.get("link"):
            item["link"] = item["reader_url"]
        item["enclosures"] = item.get("enclosures") or []
        # Ignore full article-body fields from legacy/already queued RSS payloads.
        item["metadata_fields"] = [
            field for field in (item.get("metadata_fields") or [])
            if str(field.get("name") or "").lower() not in ("encoded", "content", "content_encoded")
            and not str(field.get("name") or "").lower().endswith(("_encoded", ":encoded"))
        ]
        publications.append(item)
    publications.sort(key=lambda item: (
        str(item.get("published_at") or ""),
        str(item.get("topic_id") or ""),
        str(item.get("title") or "").casefold()
    ), reverse=True)
    # Support both flat admin templates and the legacy publications section.
    context = dict(publications[0]) if len(publications) == 1 else {}
    context.update({"publications": publications, "count": len(publications)})
    return context


def tv_language_display(record):
    language = record.get("language") or {}
    if not isinstance(language, dict):
        return ""
    dialogue = language.get("dialogue")
    subtitles = language.get("subtitles") or []
    if isinstance(subtitles, str):
        subtitles = [subtitles]
    parts = []
    if dialogue:
        parts.append("Puhekieli: " + finnish_language_name(dialogue))
    if subtitles:
        parts.append("Tekstitys: " + ", ".join(finnish_language_name(v) for v in subtitles if v))
    return " · ".join(parts)


def broadcast_context(payloads):
    programs = {}
    for payload in payloads:
        item = event_context(payload)
        program = film_reference_context(item.get("program") or {})
        item["program"] = program
        streaming = item.get("streaming") or {}
        broadcast = item.get("broadcast") or {}
        title = str(program.get("title") or payload.get("program_id") or "Ohjelma")
        # Both event kinds carry the registry's canonical program_id in their record.
        key = str(payload.get("program_id") or broadcast.get("program_id") or
                  streaming.get("program_id") or program.get("id") or title)
        entry = programs.setdefault(key, {
            "title": title, "program": program, "broadcasts": [],
            "streaming_items": [], "episodes": []
        })
        if broadcast:
            broadcast = dict(broadcast)
            broadcast["language_display"] = tv_language_display(broadcast)
            item["broadcast"] = broadcast
        if streaming:
            streaming = dict(streaming)
            streaming["language_display"] = tv_language_display(streaming)
            streaming["available_from_display"] = notification_datetime(streaming.get("available_from"))
            streaming["available_until_display"] = notification_datetime(streaming.get("available_until"))
            item["streaming"] = streaming
            entry["streaming_items"].append(item)
            episode_item = dict(item)
            episode_item["_sort_at"] = str(streaming.get("available_from") or streaming.get("observed_at") or "")
        else:
            entry["broadcasts"].append(item)
            episode_item = dict(item)
            episode_item["_sort_at"] = str(broadcast.get("starts_at") or broadcast.get("observed_at") or "")
        entry["episodes"].append(episode_item)
    ordered = sorted(programs.values(), key=lambda p: p["title"].casefold())
    for program in ordered:
        program["broadcasts"].sort(key=lambda b: str((b.get("broadcast") or {}).get("starts_at") or ""))
        program["streaming_items"].sort(key=lambda x: str((x.get("streaming") or {}).get("available_from") or ""))
        program["episodes"].sort(key=lambda item: item.get("_sort_at", ""))
        for episode in program["episodes"]:
            episode.pop("_sort_at", None)
    first = payloads[0] if payloads else {}
    return {"programs": ordered, "count": len(payloads), "topic_id": first.get("topic_id", ""),
            "task_type_id": first.get("task_type_id", "")}


def notification_datetime(value):
    if not value:
        return ""
    try:
        parsed = parse_notification_datetime(value)
        if parsed.tzinfo is not None:
            parsed = helsinki_datetime(parsed)
        return "{}.{}.{} klo {}".format(parsed.day, parsed.month, parsed.year, parsed.strftime("%H:%M"))
    except (ValueError, TypeError):
        return str(value)


def streaming_context(payloads):
    return broadcast_context(payloads)

def render_notification(kind, payloads, templates):
    if kind in ("tv-broadcast-created", "tv-streaming-created"):
        return render_template(templates.get("tv-broadcast-created", DEFAULT_TEMPLATES["tv-broadcast-created"]), broadcast_context(payloads))
    if kind == "screening-created":
        context = screening_context(payloads)
        return render_template(templates.get(kind, DEFAULT_TEMPLATES[kind]), context)
    if kind == "publication-created":
        context = publication_context(payloads)
        return render_template(templates.get(kind, DEFAULT_TEMPLATES[kind]), context)

    context = event_context(payloads[0])
    return render_template(templates.get(kind, DEFAULT_TEMPLATES[kind]), context)

def send(channel, payload, config, test_dir, queue_id, content):
    name = channel.split(":", 1)[1] if channel.startswith("discord:") else None
    url = config.get("discord_webhooks", {}).get(name) if name else None
    if channel == "testi" or name == "testi" or url == "testi":
        test_dir.mkdir(parents=True, exist_ok=True)
        target = test_dir / ("notification-" + str(queue_id) + ".md")
        temporary = target.with_suffix(".tmp")
        temporary.write_text(content.rstrip() + "\n", encoding="utf-8")
        temporary.replace(target)
        return "test"
    if channel.startswith("discord:"):
        if not url:
            raise ValueError("Missing Discord webhook")
        data = json.dumps({"content": content, "allowed_mentions": {"parse": []}}).encode()
        request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "Aiheseurain/1.0"})
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
        return "sent"
    raise ValueError("Unknown notification channel")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    if not args.database.is_file():
        parser.error("Database must already exist")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    with sqlite3.connect(str(args.database), timeout=5) as db:
        db.execute("BEGIN IMMEDIATE")
        test_dir = args.config.parent.parent / "test-notifications"
        old_test_dir = args.config.parent.parent / "test_notifications"
        if old_test_dir.is_dir() and not test_dir.exists():
            old_test_dir.rename(test_dir)
        # Convert legacy JSON test records into plain Markdown message files.
        if test_dir.is_dir():
            for legacy in test_dir.glob("notification-*.json"):
                try:
                    record = json.loads(legacy.read_text(encoding="utf-8"))
                    message = record.get("content")
                    if isinstance(message, str):
                        markdown = legacy.with_suffix(".md")
                        markdown.write_text(message.rstrip() + "\n", encoding="utf-8")
                        legacy.unlink()
                except (OSError, ValueError, TypeError):
                    continue
        db.execute("CREATE TABLE IF NOT EXISTS notification_messages (id INTEGER PRIMARY KEY, message_key TEXT NOT NULL UNIQUE, event_type TEXT NOT NULL, channel TEXT NOT NULL, topic_id TEXT, content TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', queue_ids TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, sent_at TEXT, attempts INTEGER NOT NULL DEFAULT 0)")
        db.execute("UPDATE notification_queue SET status='pending' WHERE status='test'")
        db.execute("UPDATE notification_messages SET status='pending' WHERE status='test'")
        templates = load_templates(db)
        rows = db.execute("SELECT id,event_key,channel,payload FROM notification_queue WHERE status='pending' ORDER BY id").fetchall()
        groups = {}
        for ident, key, channel, raw in rows:
            payload = json.loads(raw)
            if key.startswith("tv-streaming-created:") or key.startswith("tv-broadcast-created:"):
                group = ("tv-broadcast-created", channel, payload.get("topic_id"))
            elif key.startswith("screening-created:"):
                group = ("screening-created", channel, payload.get("topic_id"))
            elif key.startswith("publication-created:"):
                group = ("publication-created", ident, channel)
            else:
                group = (key.split(":", 1)[0], ident, channel)
            groups.setdefault(group, []).append((ident, channel, payload))
        for group, items in groups.items():
            kind = group[0]
            chunks = []
            if kind == "publication-created":
                # Exactly one Discord message for each new publication.
                chunks = [[item] for item in items]
            elif kind == "tv-broadcast-created":
                programs = {}
                for item in items:
                    p = item[2]
                    program = p.get("program") or {}
                    streaming = p.get("streaming") or {}
                    key = str(p.get("program_id") or (p.get("broadcast") or {}).get("program_id") or streaming.get("program_id") or program.get("id") or program.get("title") or "")
                    programs.setdefault(key, []).append(item)
                current = []
                for key in sorted(programs, key=lambda k: str((programs[k][0][2].get("program") or {}).get("title") or k).casefold()):
                    part = programs[key]
                    if current and len(render_notification(kind, [x[2] for x in current + part], templates)) > 1900:
                        chunks.append(current)
                        current = []
                    for item in part:
                        if current and len(render_notification(kind, [x[2] for x in current + [item]], templates)) > 1900:
                            chunks.append(current)
                            current = []
                        current.append(item)
                if current:
                    chunks.append(current)
            elif kind == "screening-created":
                # Split only between films so a film's city/screening group stays intact.
                payloads = [item[2] for item in items]
                context = screening_context(payloads)
                movie_payloads = {}
                for item in items:
                    p = item[2]
                    fid = str(p.get("film_id") or "")
                    movie_payloads.setdefault(fid, []).append(item)
                current = []
                for fid in sorted(movie_payloads, key=lambda value: str(((movie_payloads[value][0][2].get("film") or {}).get("title") or value)).casefold()):
                    film_items = movie_payloads[fid]
                    candidate = current + film_items
                    if current and len(render_notification(kind, [x[2] for x in candidate], templates)) > 1900:
                        chunks.append(current)
                        current = []
                    if len(render_notification(kind, [x[2] for x in film_items], templates)) <= 1900:
                        current.extend(film_items)
                    else:
                        # An unusually large single film is split between screenings.
                        if current:
                            chunks.append(current)
                            current = []
                        subchunk = []
                        for item in film_items:
                            proposed = subchunk + [item]
                            if subchunk and len(render_notification(kind, [x[2] for x in proposed], templates)) > 1900:
                                chunks.append(subchunk)
                                subchunk = [item]
                            else:
                                subchunk = proposed
                        if subchunk:
                            chunks.append(subchunk)
                if current:
                    chunks.append(current)
            else:
                chunks = [[item] for item in items]
            for chunk in chunks:
                ident, channel, payload = chunk[0]
                message_id = None
                try:
                    content = render_notification(kind, [x[2] for x in chunk], templates)
                    if not content:
                        raise ValueError("Rendered notification is empty")
                    if len(content) > 1900:
                        content = content[:1897] + "…"
                    queue_ids = [x[0] for x in chunk]
                    message_key = kind + "|" + channel + "|" + ",".join(str(x) for x in queue_ids)
                    topic_id = payload.get("topic_id")
                    db.execute(
                        "INSERT OR IGNORE INTO notification_messages(message_key,event_type,channel,topic_id,content,status,queue_ids) VALUES (?,?,?,?,?,'pending',?)",
                        (message_key, kind, channel, topic_id, content, json.dumps(queue_ids)),
                    )
                    message_id = db.execute("SELECT id FROM notification_messages WHERE message_key=?", (message_key,)).fetchone()[0]
                    db.execute(
                        "UPDATE notification_messages SET content=?, status=CASE WHEN status='sent' THEN status ELSE 'pending' END WHERE id=?",
                        (content, message_id),
                    )
                    result = send(channel, payload, config, test_dir, ident, content)
                except Exception:
                    for row_id, _, _ in chunk:
                        db.execute("UPDATE notification_queue SET attempts=attempts+1, status=CASE WHEN attempts+1>=5 THEN 'failed' ELSE 'pending' END WHERE id=?", (row_id,))
                    if message_id is not None:
                        db.execute("UPDATE notification_messages SET attempts=attempts+1,status=CASE WHEN attempts+1>=5 THEN 'failed' ELSE 'pending' END WHERE id=?", (message_id,))
                else:
                    if result == "sent":
                        for row_id, _, _ in chunk:
                            db.execute("UPDATE notification_queue SET attempts=attempts+1,status='sent' WHERE id=?", (row_id,))
                        db.execute("UPDATE notification_messages SET status='sent',sent_at=CURRENT_TIMESTAMP,attempts=attempts+1 WHERE id=?", (message_id,))
                    elif result == "test":
                        db.execute("UPDATE notification_messages SET status='test',attempts=attempts+1 WHERE id=?", (message_id,))

if __name__ == "__main__":
    main()
