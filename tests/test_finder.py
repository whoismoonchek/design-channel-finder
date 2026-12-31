"""Checks the search with a made-up YouTube, without a key and without the internet.

Run from the project folder: python -m unittest discover tests
"""

import os
import re
import sys
import tempfile
import unittest
import urllib.parse
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import texts                                                     # noqa: E402
from app.emails import choose_email, extract_emails, is_agency_email      # noqa: E402
from app.files import DEFAULT_CONFIG, load_contacted, load_phrases        # noqa: E402
from app.finder import Finder                                             # noqa: E402
from app.languages import CHANNEL_LANGS, detect_language, phrase_language  # noqa: E402
from app.table import Table                                               # noqa: E402
from app.youtube import State, YouTubeAPI                                 # noqa: E402


def cid(n):
    return "UC" + str(n).zfill(22)


def channel(n, title="Cooking at home", desc="", subs=20000, country="US", **stats):
    return {"id": cid(n), "snippet": {"title": title, "description": desc, "country": country},
            "statistics": {"subscriberCount": str(subs), **stats},
            "contentDetails": {"relatedPlaylists": {"uploads": "UU" + cid(n)[2:]}}}


EN = "This is the channel about food for you. Business: "


class FakeYouTube:
    def __init__(self, channels, searches=None, recommends=None, videos=None):
        self.channels = {c["id"]: c for c in channels}
        self.searches = searches or {}
        self.recommends = recommends or {}
        self.videos = videos or {}
        self.calls = []
        self.fail = {}

    def __call__(self, url):
        parts = urllib.parse.urlparse(url)
        what, q = parts.path.rsplit("/", 1)[1], dict(urllib.parse.parse_qsl(parts.query))
        self.calls.append((what, q))
        if self.fail.get(what):
            answer = self.fail[what].pop(0)
            if isinstance(answer, Exception):
                raise answer
            if answer:
                return answer
        if what == "search":
            return 200, {"items": [{"snippet": {"channelId": c}} for c in self.searches.get(q["q"], [])]}
        if what == "channels":
            return 200, {"items": [self.channels[c] for c in q["id"].split(",") if c in self.channels]}
        if what == "playlistItems":
            day = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
            n = self.videos.get("UC" + q["playlistId"][4:], 8)
            return 200, {"items": [{"contentDetails": {"videoPublishedAt": day}}] * n}
        picks = self.recommends.get(q["channelId"], [])
        return 200, {"items": [{"snippet": {"type": "multipleChannels"}, "contentDetails": {"channels": picks}}]}


def error(status, reason, message=""):
    return status, {"error": {"message": message, "errors": [{"reason": reason}]}}


class Base(unittest.TestCase):
    def setUp(self):
        texts.set_language("en")
        self.dir = tempfile.mkdtemp()
        self.logs = []

    def path(self, name):
        return os.path.join(self.dir, name)

    def search(self, youtube, phrases, name="t.xlsx", state=None, key="KEY", **cfg):
        cfg = {**DEFAULT_CONFIG, "langs": ["en"], **cfg}
        self.state = state or State(self.path("state.json"))
        self.table = Table(self.path(name))
        api = YouTubeAPI(key, self.state, lambda text, kind="": self.logs.append(text), youtube, lambda s: None)
        f = Finder(cfg, api, self.table, self.state, lambda text, kind="": self.logs.append(text))
        f.run([(p, None, None) for p in phrases])
        return f

    def rows(self, name="t.xlsx"):
        import openpyxl
        return [list(r) for r in openpyxl.load_workbook(self.path(name)).active.iter_rows(values_only=True)]


class Emails(unittest.TestCase):
    def test_written_in_different_ways(self):
        for text, want in {
            "Mail: An.Na@Gmail.com!": ["an.na@gmail.com"],
            "hello (at) studio (dot) example": ["hello@studio.example"],
            "me@gmail.comInstagram": ["me@gmail.com"],
            "me@gmial.con": ["me@gmail.com"],
            "contact-notarealstudio@gmail.com": ["notarealstudio@gmail.com"],
            "id-1234567890@gmail.com": [],
            "a_b@mail.example": ["a_b@mail.example"],
            "jo.e+yt@gmail.com": ["jo.e+yt@gmail.com"],
            "picture@2x.png, noreply@studio.example, you@example.com": [],
        }.items():
            self.assertEqual(extract_emails(text), want, text)

    def test_author_before_agency_and_business_before_personal(self):
        text = "fans: hello@mysite.example and manager: ads@big-talent.example, for business: work@mysite.example"
        self.assertEqual(choose_email(extract_emails(text), text, is_agency_email), "work@mysite.example")
        self.assertFalse(is_agency_email("talent@gmail.com"))


class Languages(unittest.TestCase):
    def test_channels(self):
        for text, want in {"This is the channel about food for you": "en", "Zapraszam na mój kanał o grach": "pl",
                           "Це мій канал про їжу та подорожі": "uk", "Это мой канал про еду и путешествия": "ru",
                           "Bienvenidos a mi canal para todos": "es", "Willkommen auf meinem Kanal für dich": "de",
                           "यह मेरा चैनल है और आप सभी का स्वागत है": "other"}.items():
            self.assertEqual(detect_language("", text), want, text)

    def test_phrases(self):
        self.assertEqual([phrase_language(p) for p in ("рецепти їжі", "рецепты", "żółta łódź", "cooking")],
                         ["uk", "ru", "pl", "en"])


class Files(Base):
    def test_phrases_and_contacted(self):
        with open(self.path("p.csv"), "w", encoding="utf-8-sig") as f:
            f.write("phrase;lang;topic\ncooking;en;food\nCooking;en;food\nprzepisy;polski;\n")
        self.assertEqual(load_phrases(self.path("p.csv")), [("cooking", "en", "food"), ("przepisy", "pl", None)])
        with open(self.path("c.txt"), "w", encoding="utf-8") as f:
            f.write(f"someone@studio.example\nhttps://www.youtube.com/channel/{cid(7)}\n")
        self.assertEqual(load_contacted(self.path("c.txt")), ({"someone@studio.example"}, {cid(7)}))


class Search(Base):
    def test_filters(self):
        yt = FakeYouTube([
            channel(1, desc=EN + "one@studio.example"),
            channel(2, desc=EN + "two@studio.example", subs=100),
            channel(3, desc=EN + "three@studio.example", subs=5000000),
            channel(4, desc="This is the channel for you, no address"),
            channel(5, desc="Zapraszam na mój kanał, współpraca: five@studio.example"),
            channel(6, desc=EN + "six@studio.example", country="CA"),
            channel(7, desc=EN + "seven@studio.example"),
            channel(8, desc=EN + "one@studio.example"),
            channel(9, desc=EN + "nine@studio.example", hiddenSubscriberCount=True),
        ], {"food": [cid(n) for n in range(1, 11)]}, videos={cid(7): 1})
        f = self.search(yt, ["food"], exclude_countries=["CA"], chain=False)
        self.assertEqual((f.found, f.checked), (1, 10))
        self.assertEqual({c: v["r"] for c, v in self.state.rejected.items()}, {
            cid(2): "subs", cid(3): "subs", cid(4): "no_email", cid(5): "lang", cid(6): "country",
            cid(7): "videos", cid(8): "known_email", cid(9): "hidden", cid(10): "gone"})
        rows = self.rows()
        self.assertEqual(rows[0][:3], ["№", "Channel", "Country"])
        self.assertTrue(rows[1][1].startswith("Found "))
        self.assertEqual(rows[2][:6], [1, "Cooking at home", "United States", "English", 20000, "one@studio.example"])

    def test_nobody_twice(self):
        yt = FakeYouTube([channel(1, desc=EN + "one@studio.example"), channel(2, desc=EN + "two@studio.example")],
                         {"a": [cid(1)], "b": [cid(1), cid(2)]})
        self.search(yt, ["a"], chain=False)
        texts.set_language("pl")        # the same table opened in another language
        f = self.search(yt, ["a", "b"], chain=False)
        self.assertEqual(f.found, 1)
        self.assertEqual([r[0] for r in self.rows()[1:] if r[0]], [1, 2])
        self.assertEqual(len(self.rows()[0]), 10)
        self.assertEqual(sum(1 for w, _ in yt.calls if w == "search"), 2)

    def test_changed_filter_gives_another_chance(self):
        yt = FakeYouTube([channel(1, desc=EN + "one@studio.example", subs=1000)], {"a": [cid(1)], "b": [cid(1)]})
        self.assertEqual(self.search(yt, ["a"], chain=False).found, 0)
        self.assertEqual(self.search(yt, ["b"], chain=False, min_subs=500).found, 1)

    def test_recommendations(self):
        yt = FakeYouTube([channel(n, desc=f"{EN}n{n}@studio{n}.example") for n in (1, 2, 3, 4)], {"a": [cid(1)]},
                         recommends={cid(1): [cid(2)], cid(2): [cid(3)], cid(3): [cid(4)]})
        f = self.search(yt, ["a"])
        # 4 is reached only from the table on the second round, everyone is in the table once
        self.assertEqual((f.found, f.chain_found), (4, 3))
        self.assertEqual(len(set(self.table.table_ids)), 4)

    def test_agencies(self):
        yt = FakeYouTube([channel(1, desc=EN + "x@big-talent.example")]
                         + [channel(n, desc=f"{EN}n{n}@samecompany.example") for n in (2, 3, 4, 5)],
                         {"a": [cid(n) for n in range(1, 6)]})
        f = self.search(yt, ["a"], chain=False)
        self.assertEqual((f.found, f.agency), (5, 2))

    def test_strange_names_are_only_text(self):
        yt = FakeYouTube([channel(1, title='=HYPERLINK("http://x")\x07', desc=EN + "one@studio.example")], {"a": [cid(1)]})
        self.search(yt, ["a"], chain=False)
        import openpyxl
        c = openpyxl.load_workbook(self.path("t.xlsx")).active["B3"]
        self.assertEqual((c.data_type, c.value), ("s", '=HYPERLINK("http://x")'))
        self.search(yt, ["a"], name="t.csv", chain=False, state=State(self.path("s2.json")))
        with open(self.path("t.csv"), encoding="utf-8-sig") as f:
            self.assertIn("'=HYPERLINK", f.read())


class Trouble(Base):
    def yt(self):
        return FakeYouTube([channel(1, desc=EN + "one@studio.example"), channel(2, desc=EN + "two@studio.example")],
                           {"a": [cid(1)], "b": [cid(2)]})

    def test_searches_run_out(self):
        yt = self.yt()
        yt.fail["search"] = [None, error(403, "quotaExceeded")]
        self.assertEqual(self.search(yt, ["a", "b"], chain=False).found, 1)
        self.assertEqual(self.state.done_phrases, {"a"})
        n = len(yt.calls)
        self.search(yt, ["b"], chain=False)           # the same day: doesn't even ask
        self.assertEqual(len(yt.calls), n)

    def test_bad_key_is_never_shown_or_kept(self):
        yt = self.yt()
        yt.fail["search"] = [error(400, "badRequest", "API key not valid: SECRET123")]
        self.search(yt, ["a"], key="SECRET123", chain=False)
        yt.fail["search"] = [error(400, "badRequest", "wrong request SECRET123")]
        self.search(yt, ["a"], key="SECRET123", chain=False)
        with open(self.path("state.json"), encoding="utf-8") as f:
            self.assertNotIn("SECRET123", f.read() + "".join(self.logs))
        self.assertFalse(os.path.exists(self.path("t.xlsx")))

    def test_short_troubles(self):
        yt = self.yt()
        yt.fail["search"] = [OSError("offline"), error(429, "rateLimitExceeded"), (503, {})]
        self.assertEqual(self.search(yt, ["a"], chain=False).found, 1)

    def test_table_open_in_excel(self):
        yt, real = self.yt(), Table.save
        Table.save = lambda s: real(s) if "_copy_" in s.path else False
        try:
            self.search(yt, ["a"], chain=False)
        finally:
            Table.save = real
        self.assertEqual(len([f for f in os.listdir(self.dir) if re.match(r"t_copy_\d+\.xlsx", f)]), 1)

    def test_stop_keeps_the_phrase(self):
        yt = self.yt()
        cfg = {**DEFAULT_CONFIG, "langs": ["en"], "chain": False}
        state = State(self.path("state.json"))
        f = Finder(cfg, YouTubeAPI("K", state, print, yt), Table(self.path("t.xlsx")), state, lambda *a: None)
        f.on_progress = lambda x: x.found and x.stop.set()
        f.run([("a", None, None), ("b", None, None)])
        self.assertEqual((f.found, state.done_phrases), (1, set()))


class Translations(unittest.TestCase):
    def test_every_text_has_four_languages_and_the_same_values(self):
        for key, values in texts._T.items():
            self.assertEqual(len(values), len(texts.LANGS), key)
            names = [sorted(set(re.findall(r"{(\w+)}", v))) for v in values]
            self.assertTrue(all(n == names[0] for n in names), key)
        for code in CHANNEL_LANGS:
            self.assertIn("lang_" + code, texts._T)


if __name__ == "__main__":
    unittest.main()
