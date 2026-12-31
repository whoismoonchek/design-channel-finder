"""Works out the language of a channel or a search phrase from its text. No outside services."""

import re

# Languages the filter knows. "other" is everything else.
CHANNEL_LANGS = ["en", "pl", "uk", "ru", "es", "de", "fr", "it", "pt", "other"]

_UK_LETTERS = set("іїєґІЇЄҐ")
_RU_LETTERS = set("ыэъёЫЭЪЁ")
_CYR_RE = re.compile(r"[А-Яа-яЁёІіЇїЄєҐґ]")
_LAT_RE = re.compile(r"[A-Za-z]")
_OTHER_SCRIPT_RE = re.compile(
    "[\u0370-\u03ff\u0590-\u05ff\u0600-\u06ff\u0900-\u097f\u0980-\u09ff\u0b80-\u0bff"
    "\u0c00-\u0c7f\u0e00-\u0e7f\u3040-\u30ff\u4e00-\u9fff\uac00-\ud7af]")

_WORD_RE = re.compile(r"[a-ząćęłńóśźżñáéíúüãõçàâêîôûèëïäöß]+")
_STOPWORDS = {
    "en": set("the and to of you is in for this my with on it your that are we be our new "
              "video videos subscribe channel how what about from all here every".split()),
    "es": set("el la de que y en los las del para con por una un es mi tu su más nuevo nuevos "
              "canal suscríbete suscribete se al lo como pero también todos aquí cada".split()),
    "pl": set("i w na się jest nie z do to że jak po o dla mój moje kanał kanale filmy nowe "
              "oraz przez co tutaj każdy także jestem współpraca wspolpraca zapraszam".split()),
    "pt": set("o a de que e do da em um uma para com não os no na meu seu inscreva canal "
              "vídeos são também aqui".split()),
    "de": set("der die und das ist nicht ich mit auf für ein eine zu den von kanal neue "
              "abonniert hier jeden".split()),
    "fr": set("le la les et des est une pour dans du sur pas avec mon vous abonnez chaîne "
              "vidéos ici chaque".split()),
    "it": set("il di che e la per un una non sono con del della canale iscriviti video "
              "nuovi gli qui ogni".split()),
}
_STRONG_LETTERS = {"es": set("ñ¿¡"), "pt": set("ãõ"), "de": set("äöüß"), "fr": set("èêëœ"),
                   "pl": set("ąćęłńśźż")}


def _latin_language(text):
    low = text.lower()
    words = _WORD_RE.findall(low)
    if len(words) < 3:
        return None
    scores = {lang: sum(w in sw for w in words) for lang, sw in _STOPWORDS.items()}
    for lang, letters in _STRONG_LETTERS.items():
        scores[lang] += 3 * sum(ch in letters for ch in low)
    best = max(scores, key=scores.get)
    return best if scores[best] >= 2 else None


def detect_language(title, description, default_language=""):
    text = f"{title}\n{description}"
    cyr = len(_CYR_RE.findall(text))
    lat = len(_LAT_RE.findall(text))
    if len(_OTHER_SCRIPT_RE.findall(text)) > max(15, (cyr + lat) * 0.2):
        return "other"
    if cyr >= 10 and cyr > lat * 0.25:
        uk = sum(ch in _UK_LETTERS for ch in text)
        ru = sum(ch in _RU_LETTERS for ch in text)
        return "uk" if uk >= 2 and uk > ru else "ru"
    if cyr >= 3 and lat < 20:
        return "ru"
    code = _latin_language(text) or (default_language or "").split("-")[0].lower() or "en"
    return code if code in CHANNEL_LANGS else "other"


def phrase_language(phrase):
    """A hint for YouTube (relevanceLanguage) when the phrases file has no language."""
    low = phrase.lower()
    if any(ch in _UK_LETTERS for ch in phrase):
        return "uk"
    if _CYR_RE.search(phrase):
        return "ru"
    if any(ch in _STRONG_LETTERS["pl"] for ch in low):
        return "pl"
    if any(ch in "ñ¿¡áéíú" for ch in low):
        return "es"
    return _latin_language(phrase) or ("en" if _LAT_RE.search(phrase) else None)


LANG_ALIASES = {
    "en": "en", "eng": "en", "english": "en", "angielski": "en", "англійська": "en", "английский": "en",
    "pl": "pl", "pol": "pl", "polish": "pl", "polski": "pl", "польська": "pl", "польский": "pl",
    "uk": "uk", "ua": "uk", "ukr": "uk", "ukrainian": "uk", "ukraiński": "uk", "українська": "uk",
    "український": "uk", "украинский": "uk",
    "ru": "ru", "rus": "ru", "russian": "ru", "rosyjski": "ru", "російська": "ru", "русский": "ru",
    "es": "es", "esp": "es", "spa": "es", "spanish": "es", "español": "es", "hiszpański": "es",
    "іспанська": "es", "испанский": "es",
    "de": "de", "ger": "de", "german": "de", "deutsch": "de", "niemiecki": "de", "німецька": "de",
    "немецкий": "de",
    "fr": "fr", "french": "fr", "français": "fr", "francuski": "fr", "французька": "fr", "французский": "fr",
    "it": "it", "italian": "it", "italiano": "it", "włoski": "it", "італійська": "it", "итальянский": "it",
    "pt": "pt", "portuguese": "pt", "português": "pt", "portugalski": "pt", "португальська": "pt",
    "португальский": "pt",
}
