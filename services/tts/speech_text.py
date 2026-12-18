"""Rewrite text into a form a voice can speak.

Piper voices read plain integers through espeak-ng, which inflects them, so
only what espeak misreads is rewritten: thousands separators, clock times,
money with cents, phone numbers and German days of the month. MMS voices were
trained on text without digits and drop or garble them, so for those every
number is spelled out, decimals with a point word. The Amharic
number words await review by a native speaker.
"""

import re

# Arabic-Indic and Persian digits, and the Arabic decimal and thousands signs.
_EASTERN_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")

_EURO = {
    "de": "Euro",
    "en": "euros",
    "tr": "avro",
    "ru": "евро",
    "uk": "євро",
    "ar": "يورو",
    "fa": "یورو",
    "am": "ዩሮ",
    "so": "yuuro",
    "bg": "евро",
    "el": "ευρώ",
    "fr": "euros",
    "es": "euros",
    "pt": "euros",
    "hu": "euró",
    "zh": "欧元",
    "hi": "यूरो",
}
# The decimal sign where the language has a settled one; the other sign groups
# thousands there. Elsewhere either sign may group ("0,125" stays a decimal).
_DECIMAL_SIGN = {
    **dict.fromkeys(
        ("de", "tr", "ru", "uk", "it", "ro", "pl", "bg", "el", "fr", "es", "pt", "sq", "hu"), ","
    ),
    **dict.fromkeys(("en", "zh", "hi", "so"), "."),
}

# Only where a time is clearly meant do clock words ("Uhr", "o'clock") get added;
# "Ergebnis 10:15" is a score.
_TIME_CONTEXT = {
    "so": (r"saacadd?[au]", r"saac\b"),
    "de": (r"um|ab|bis|gegen|von|vor|nach|seit|zwischen", r"Uhr\b"),
    "en": (r"at|from|until|till|to|by|before|after|around|between", r"[ap]\.?m\.?(?!\w)"),
}

_GERMAN_MONTHS = (
    "Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember"
)
_GERMAN_ORDINAL_STEMS = [
    "",
    "ers",
    "zwei",
    "drit",
    "vier",
    "fünf",
    "sechs",
    "sieb",
    "ach",
    "neun",
    "zehn",
    "elf",
    "zwölf",
    "dreizehn",
    "vierzehn",
    "fünfzehn",
    "sechzehn",
    "siebzehn",
    "achtzehn",
    "neunzehn",
]
_GERMAN_UNITS = ["", "ein", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun"]

_ETHIOPIC = {
    "am": {
        "zero": "ዜሮ",
        "units": ["", "አንድ", "ሁለት", "ሶስት", "አራት", "አምስት", "ስድስት", "ሰባት", "ስምንት", "ዘጠኝ"],
        "ten": "አስር",
        "teen": "አስራ",
        "tens": ["", "", "ሃያ", "ሰላሳ", "አርባ", "ሃምሳ", "ስልሳ", "ሰባ", "ሰማንያ", "ዘጠና"],
        "hundred": "መቶ",
        "thousand": "ሺህ",
        "million": "ሚሊዮን",
        "point": "ነጥብ",
    },
}


class UnspeakableTextError(ValueError):
    """The text contains nothing the voice can pronounce."""


def normalize_for_speech(text: str, lang: str, *, spell_numbers: bool) -> str:
    text = text.translate(_EASTERN_DIGITS)
    text = _rewrite_times(text, lang)
    text = _drop_group_separators(text, lang)
    text = _rewrite_money(text, lang)
    text = _rewrite_digit_sequences(text)
    if lang == "de":
        text = _rewrite_german_days(text)
    if spell_numbers and lang in _ETHIOPIC:
        text = _spell_ethiopic_numbers(text, lang)
    if spell_numbers and lang == "so":
        text = re.sub(r"\d+(?:[.,]\d+)*", _spell_somali_number, text)
    return " ".join(text.split())


def _drop_group_separators(text: str, lang: str) -> str:
    """Remove thousands separators: a sign followed by exactly three digits."""
    decimal = _DECIMAL_SIGN.get(lang)
    if decimal is None:
        sign = "[.,]"
    else:
        sign = re.escape("," if decimal == "." else ".")
    grouped = rf"(?<![\d.,])[1-9]\d{{0,2}}({sign})\d{{3}}(?:\1\d{{3}})*(?!\d)(?!\1\d)"
    return re.sub(grouped, lambda match: re.sub(r"[.,]", "", match.group()), text)


def _spoken_time(hour: int, minute: int, lang: str, timed: bool) -> str:
    if timed and lang == "de":
        return f"{hour} Uhr {minute}" if minute else f"{hour} Uhr"
    if timed and lang == "en":
        if not minute:
            return f"{hour} o'clock"
        return f"{hour} oh {minute}" if minute < 10 else f"{hour} {minute}"
    if lang in _TIME_CONTEXT or minute:
        return f"{hour} {minute}"
    return str(hour)


def _rewrite_times(text: str, lang: str) -> str:
    before, after = _TIME_CONTEXT.get(lang, (r"(?!)", r"(?!)"))
    pattern = (
        rf"(?P<before>\b(?:{before})\s+)?(?<!\d)(?P<hour>\d{{1,2}}):(?P<minute>\d{{2}})(?!\d)"
        rf"(?P<after>\s*(?:{after}))?"
    )

    def replace(match: re.Match[str]) -> str:
        hour, minute = int(match["hour"]), int(match["minute"])
        if minute > 59 or (hour > 23 and not (hour == 24 and minute == 0)):
            return match.group()
        # ":00" after an hour is a time even without a preposition; scores
        # almost never end in it.
        timed = bool(match["before"] or match["after"]) or minute == 0
        if lang == "so":
            hour_text = str(hour) if match["before"] else f"{hour} saac"
            spoken = f"{hour_text} iyo {minute} daqiiqo" if minute else hour_text
        else:
            spoken = _spoken_time(hour, minute, lang, timed)
        # "Uhr" is part of the spoken German time; "am"/"pm" stay.
        trailing = match["after"] if match["after"] and lang not in {"de", "so"} else ""
        return f"{match['before'] or ''}{spoken}{trailing}"

    return re.sub(pattern, replace, text, flags=re.IGNORECASE)


def _rewrite_money(text: str, lang: str) -> str:
    word = _EURO.get(lang, "euro")

    def spoken(match: re.Match[str]) -> str:
        units, cents = re.sub(r"[.,]", "", match.group(1)), match.group(2)
        if cents and cents != "00":
            if lang == "so":
                return f"{units} {word} iyo {int(cents)} senti"
            return f"{units} {word} {cents}"
        return f"{units} {word}"

    # Anchored to the start of a digit run and possessive: unanchored, a long
    # run of digits is retried from every position (30 s for 40 000 digits).
    # Money never has three decimal places, so a three-digit group is thousands
    # whatever the language's decimal sign ("€1,000" in Russian).
    amount = r"(?<![\d.,])(\d{1,3}(?:[.,]\d{3})+(?!\d)|\d++)(?:[.,](\d{2}))?(?!\d)"
    text = re.sub(rf"€\s?{amount}", spoken, text)
    text = re.sub(rf"{amount}\s?€", spoken, text)
    return re.sub(rf"(?<![\d.,])(\d++)[.,](\d{{2}})(?!\d)\s+{re.escape(word)}\b", spoken, text)


def _rewrite_digit_sequences(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        groups = re.split(r"[ /-]", match.group())
        return ", ".join(" ".join(group) for group in groups)

    # "-" and "/" join any group; a space only joins a group of three or more
    # digits, so "PLZ 01067 25 Personen" keeps its 25.
    return re.sub(r"(?<![\d.,])0\d{2,}+(?:[/-]\d{2,}+| \d{3,}+)*(?![\d.,]\d)", replace, text)


def _rewrite_german_days(text: str) -> str:
    def replace(match: re.Match[str]) -> str:
        day = int(match["day"])
        if not 1 <= day <= 31:
            return match.group()
        # "der 1. Mai" is nominative (erste); "am", "vom", "den" take -ten.
        ordinal = _german_ordinal(day, "te" if match["article"] else "ten")
        return f"{match['article'] or ''}{ordinal} {match['month']}"

    return re.sub(
        rf"(?P<article>\b[Dd]er\s+)?(?<!\d)(?P<day>\d{{1,2}})\.\s*(?P<month>{_GERMAN_MONTHS})\b",
        replace,
        text,
    )


def _german_ordinal(day: int, suffix: str) -> str:
    if day < 20:
        return f"{_GERMAN_ORDINAL_STEMS[day]}{suffix}"
    tens = "zwanzigs" if day < 30 else "dreißigs"
    unit = day % 10
    return f"{_GERMAN_UNITS[unit]}und{tens}{suffix}" if unit else f"{tens}{suffix}"


_SOMALI_DIGITS = (
    "eber",
    "kow",
    "laba",
    "saddex",
    "afar",
    "shan",
    "lix",
    "toddoba",
    "siddeed",
    "sagaal",
)
_SOMALI_TENS = (
    "",
    "toban",
    "labaatan",
    "soddon",
    "afartan",
    "konton",
    "lixdan",
    "toddobaatan",
    "siddeetan",
    "sagaashan",
)


def _somali_cardinal(number: int) -> str:
    for scale, word in (
        (1_000_000_000, "bilyan"),
        (1_000_000, "milyan"),
        (1_000, "kun"),
        (100, "boqol"),
    ):
        if number >= scale:
            count, rest = divmod(number, scale)
            prefix = word if count == 1 and scale <= 1_000 else f"{_somali_cardinal(count)} {word}"
            return f"{prefix} iyo {_somali_cardinal(rest)}" if rest else prefix
    tens, units = divmod(number, 10)
    if not tens:
        return _SOMALI_DIGITS[units]
    return f"{_SOMALI_DIGITS[units]} iyo {_SOMALI_TENS[tens]}" if units else _SOMALI_TENS[tens]


def _somali_whole_number(digits: str) -> str:
    if len(digits) > 12 or (len(digits) > 1 and int(digits[0]) == 0):
        return " ".join(_SOMALI_DIGITS[int(digit)] for digit in digits)
    return _somali_cardinal(int(digits))


def _spell_somali_number(match: re.Match[str]) -> str:
    parts = re.split(r"[.,]", match.group())
    if len(parts) == 2:
        fraction = " ".join(_SOMALI_DIGITS[int(digit)] for digit in parts[1])
        return f"{_somali_whole_number(parts[0])} dhibic {fraction}"
    return " ".join(_somali_whole_number(part) for part in parts)


def _spell_ethiopic_numbers(text: str, lang: str) -> str:
    point = _ETHIOPIC[lang]["point"]

    def spell(match: re.Match[str]) -> str:
        parts = re.split(r"[.,]", match.group())
        if len(parts) == 2:
            fraction = " ".join(_spell_ethiopic(digit, lang) for digit in parts[1])
            return f"{_spell_ethiopic(parts[0], lang)} {point} {fraction}"
        return " ".join(_spell_ethiopic(part, lang) for part in parts)

    return re.sub(r"\d+(?:[.,]\d+)*", spell, text)


def _spell_ethiopic(digits: str, lang: str) -> str:
    words = _ETHIOPIC[lang]
    # Checked on the string: int() refuses more than 4300 digits.
    if len(digits.lstrip("0")) > 9:
        return " ".join(words["units"][int(d)] if d != "0" else words["zero"] for d in digits)
    number = int(digits)
    if number == 0:
        return words["zero"]
    parts = []
    for scale, name in ((1_000_000, "million"), (1_000, "thousand")):
        count, number = divmod(number, scale)
        if count:
            parts.append(
                words[name] if count == 1 else f"{_below_1000(count, words)} {words[name]}"
            )
    if number:
        parts.append(_below_1000(number, words))
    return " ".join(parts)


def _below_1000(number: int, words: dict) -> str:
    hundreds, rest = divmod(number, 100)
    parts = []
    if hundreds:
        hundred = words["hundred"]
        parts.append(hundred if hundreds == 1 else f"{words['units'][hundreds]} {hundred}")
    if rest:
        parts.append(_below_100(rest, words))
    return " ".join(parts)


def _below_100(number: int, words: dict) -> str:
    if number < 10:
        return words["units"][number]
    if number == 10:
        return words["ten"]
    if number < 20:
        return f"{words['teen']} {words['units'][number - 10]}"
    tens, unit = divmod(number, 10)
    return f"{words['tens'][tens]} {words['units'][unit]}" if unit else words["tens"][tens]


# Chinese runs sentences together with no space after the full-width stop.
_SENTENCE_END = re.compile(r"(?<=[.!?…።؟।])\s+|(?<=[。！？])\s*")


def split_for_synthesis(text: str, max_chars: int = 400) -> list[str]:
    """Cut text into sentence-sized pieces of at most max_chars.

    Synthesis runs one piece at a time on the GPU, so a long message cannot
    hold the card while other languages wait, and MMS stays within the input
    lengths it handles well. Sentences are packed together up to the limit; a
    longer sentence is cut between words, a longer word hard.
    """
    chunks: list[str] = []
    current = ""
    for piece in (p for s in _SENTENCE_END.split(text) for p in _fit(s, max_chars)):
        if current and len(current) + 1 + len(piece) <= max_chars:
            current = f"{current} {piece}"
            continue
        if current:
            chunks.append(current)
        current = piece
    if current:
        chunks.append(current)
    return chunks


def _fit(sentence: str, max_chars: int) -> list[str]:
    pieces: list[str] = []
    current = ""
    for word in sentence.split():
        while len(word) > max_chars:
            if current:
                pieces.append(current)
                current = ""
            pieces.append(word[:max_chars])
            word = word[max_chars:]
        if current and len(current) + 1 + len(word) > max_chars:
            pieces.append(current)
            current = word
        else:
            current = f"{current} {word}" if current else word
    if current:
        pieces.append(current)
    return pieces
