"""Finds email addresses that are really written in a text. Nothing is guessed or made up."""

import re

_OBFUSCATIONS = [
    (re.compile(r"\s*[\[\(\{<]\s*(?:at|@|собака|małpa|malpa)\s*[\]\)\}>]\s*", re.I), "@"),
    (re.compile(r"\s*[\[\(\{<]\s*(?:dot|точка|крапка|kropka)\s*[\]\)\}>]\s*", re.I), "."),
]
_EMAIL_RE = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._%+\-]{0,63}@"
    r"(?:[A-Za-z0-9](?:[A-Za-z0-9\-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,24}"
)
_BAD_TLDS = {"png", "jpg", "jpeg", "gif", "webp", "svg", "mp4", "mov", "js", "css", "html"}
_PLACEHOLDER_DOMAINS = {"example.com", "example.org", "domain.com", "yourdomain.com",
                        "mail.com.com", "sentry.io"}
_PLACEHOLDER_LOCALS = {"yourname", "youremail", "your.email", "name", "email", "example",
                       "noreply", "no-reply", "donotreply"}
# Common typos in addresses, fixed so that a letter doesn't go nowhere
_DOMAIN_TYPOS = {
    "gmail.co": "gmail.com", "gmail.cm": "gmail.com", "gmail.om": "gmail.com",
    "gmail.comm": "gmail.com", "gmial.com": "gmail.com", "gmai.com": "gmail.com",
    "gmal.com": "gmail.com", "gamil.com": "gmail.com", "gnail.com": "gmail.com",
    "gmaill.com": "gmail.com", "hotmial.com": "hotmail.com", "hotmai.com": "hotmail.com",
    "yahooo.com": "yahoo.com", "outlok.com": "outlook.com", "yandex.ry": "yandex.ru",
    "mail.ry": "mail.ru",
}
_TLD_TYPOS = {"con": "com", "cmo": "com", "comm": "com"}
# Gmail addresses only have letters, digits and dots (plus "+" for labels)
_GMAIL_LOCAL_RE = re.compile(r"[a-z0-9.+]+")

# "Business" words next to an address. Whole words only, so "network" and "artwork" don't count
_BUSINESS_RE = re.compile(
    r"(?<![a-zа-яёіїєґąćęłńóśźż0-9])("
    r"business|biz|collab\w*|contact\w*|booking\w*|promo\w*|sponsor\w*|partner\w*|"
    r"inquir\w*|enquir\w*|manage\w*|cooperation|work|pr|ads|advert\w*|"
    r"reklam\w*|реклам\w*|сотруд\w*|співпрац\w*|współprac\w*|wspolprac\w*"
    r")(?![a-zа-яёіїєґąćęłńóśźż0-9])", re.I)

FREEMAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "ymail.com", "hotmail.com", "outlook.com",
    "live.com", "msn.com", "icloud.com", "me.com", "mac.com", "aol.com", "proton.me",
    "protonmail.com", "pm.me", "zoho.com", "gmx.com", "gmx.de", "gmx.net", "web.de",
    "mail.ru", "bk.ru", "list.ru", "inbox.ru", "internet.ru", "yandex.ru", "ya.ru",
    "yandex.com", "yandex.by", "yandex.kz", "yandex.ua", "rambler.ru", "ukr.net", "i.ua",
    "meta.ua", "wp.pl", "o2.pl", "onet.pl", "op.pl", "interia.pl", "interia.eu", "poczta.fm",
    "tlen.pl", "gazeta.pl", "seznam.cz", "libero.it", "orange.fr", "free.fr", "laposte.net",
    "t-online.de", "mail.com", "email.com", "tutanota.com", "tuta.io", "qq.com", "163.com",
}
_FREEMAIL_PREFIXES = ("gmail.", "yahoo.", "hotmail.", "outlook.", "live.", "gmx.", "yandex.")

# Companies that manage creators. A letter to them reaches a manager, not the author.
AGENCY_DOMAINS = {"thoughtleaders.io", "select.co", "night.co", "viralnation.com", "whalar.com",
                  "komi.group", "sandboxnetwork.net"}
_AGENCY_DOMAIN_RE = re.compile(r"agency|talent|mgmt|management|influenc", re.I)
AGENCY_SHARED_DOMAIN = 3   # the same company domain on 3+ channels means an agency


def is_freemail(domain):
    domain = domain.lower()
    return domain in FREEMAIL or domain.startswith(_FREEMAIL_PREFIXES)


def is_agency_email(email, shared_domains=()):
    domain = email.rpartition("@")[2].lower()
    if not domain or is_freemail(domain):
        return False
    return (domain in AGENCY_DOMAINS or domain in shared_domains
            or bool(_AGENCY_DOMAIN_RE.search(domain)))


def _deobfuscate(text):
    for rx, repl in _OBFUSCATIONS:
        text = rx.sub(repl, text)
    return text


def _clean_email(raw):
    email = raw.strip(".-_")
    local, _, domain = email.rpartition("@")
    labels = domain.split(".")
    tld = labels[-1]
    # "mail@gmail.comInstagram": cut where a capital letter follows small ones
    m = re.match(r"([a-z]{2,})[A-Z]", tld)
    if m:
        tld = m.group(1)
        labels[-1] = tld
    if tld.lower() in _TLD_TYPOS:
        labels[-1] = _TLD_TYPOS[tld.lower()]
    domain = ".".join(labels).lower()
    domain = _DOMAIN_TYPOS.get(domain, domain)
    if not local or ".." in local or local.endswith(".") or local.startswith("."):
        return None
    if labels[-1].lower() in _BAD_TLDS:
        return None
    local = local.lower()
    if domain in ("gmail.com", "googlemail.com") and not _GMAIL_LOCAL_RE.fullmatch(local):
        # A word often sticks to the address: "contact-notarealstudio@gmail.com" -> "notarealstudio@gmail.com"
        tail = re.split(r"[-_]", local)[-1]
        if not (_GMAIL_LOCAL_RE.fullmatch(tail) and len(tail) >= 6 and re.search(r"[a-z]", tail)):
            return None
        local = tail
    if domain in _PLACEHOLDER_DOMAINS or local in _PLACEHOLDER_LOCALS:
        return None
    return f"{local}@{domain}"


def extract_emails(text):
    """The addresses written in the text, in order, without repeats."""
    if not text:
        return []
    found = []
    for m in _EMAIL_RE.finditer(_deobfuscate(text)):
        e = _clean_email(m.group(0))
        if e and e not in found:
            found.append(e)
    return found


def choose_email(candidates, text, is_agency=lambda e: False):
    """One address out of several: the author's own first, then the one for business."""
    low = _deobfuscate(text or "").lower()

    def business(e):
        pos = low.find(e.split("@")[0])
        ctx = low[max(0, pos - 60):pos + len(e)] if pos >= 0 else e
        return bool(_BUSINESS_RE.search(ctx))

    return min(candidates, key=lambda e: (is_agency(e), not business(e), candidates.index(e)))
