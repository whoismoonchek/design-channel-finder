"""The search itself: phrases first, then channels recommended by the ones already found."""

import threading
from collections import deque
from datetime import datetime, timedelta, timezone

from .countries import country_name
from .emails import choose_email, extract_emails
from .files import parse_countries
from .languages import detect_language, phrase_language
from .texts import t
from .youtube import ApiError, FatalApiError, QuotaExhausted, SearchQuotaOut, next_reset

CHAIN_MAX_DEPTH = 2   # "a friend of a friend" and no further, so the search stays on topic


class Finder:
    def __init__(self, cfg, api, table, state, log, on_progress=None, stop_event=None):
        self.cfg = cfg
        self.api = api
        self.table = table
        self.state = state
        self.log = log
        self.on_progress = on_progress or (lambda finder: None)
        self.stop = stop_event or threading.Event()
        self.found = self.checked = self.agency = 0
        self.chain_found = 0
        self.chain_seen = 0        # channels whose recommendations were opened
        self.chain_with = 0        # how many of them recommend anyone
        self.phase = "search"      # search | chain | done
        self.phrase_i = self.phrase_total = 0
        self.current = ""
        self.excluded = set(parse_countries(cfg["exclude_countries"]))
        self.seeds = deque()       # new channels whose recommendations are next
        self._queued = {x[0] for x in state.chain_queue}
        self._table_seeds = None
        self._date_row = False
        self.phrase_meta = {}

    def progress(self):
        self.on_progress(self)

    # ---------- main loop ----------
    def run(self, phrases):
        self.phrase_meta = {p: (lang, topic) for p, lang, topic in phrases}
        todo = [p for p, _, _ in phrases
                if not (self.cfg["skip_done_phrases"] and p in self.state.done_phrases)]
        if len(todo) < len(phrases):
            self.log(t("log_skip_done", n=len(phrases) - len(todo), left=len(todo)), "dim")
        self.phrase_total = len(todo)
        chain = bool(self.cfg["chain"])
        try:
            if phrases and not todo:
                self.log(t("log_all_done"), "warn")
            for i, phrase in enumerate(todo, 1):
                if self.stop.is_set():
                    break
                if not self.api.searches_left():
                    self.log(t("log_searches_out", time=next_reset()), "warn")
                    break
                self.phase, self.phrase_i, self.current = "search", i - 1, phrase
                self.progress()
                self.log(f"[{i}/{len(todo)}] {phrase}", "phrase")
                try:
                    n = self.process_phrase(phrase)
                except SearchQuotaOut:
                    self.log(t("log_searches_out", time=next_reset()), "warn")
                    break
                except FatalApiError:
                    raise
                except ApiError as e:
                    self.log(t("log_phrase_failed", e=e), "warn")
                    continue
                if self.stop.is_set():
                    break              # not finished: search this phrase again next time
                self.state.done_phrases.add(phrase)
                self.state.save()
                self._save_table()
                self.log(t("log_phrase_result", n=n), "dim")
                self.phrase_i = i
                self.progress()
                if chain:
                    self.run_chain(whole_table=False)
            if chain and not self.stop.is_set():
                self.log(t("log_chain_start"), "info")
                self.run_chain(whole_table=True)
        except QuotaExhausted:
            self.log(t("log_quota_out", time=next_reset()), "warn")
        except FatalApiError as e:
            self.log(str(e), "err")
        finally:
            if self.stop.is_set():
                self.log(t("log_stopped"), "warn")
            self.phase = "done"
            self.state.save()
            self._save_table(final=True)
            self.progress()

    def _save_table(self, final=False):
        if not self.found or self.table.save():
            return
        if not final:
            self.log(t("log_table_busy"), "warn")
            return
        copy = self.table.save_copy()
        self.log(t("log_table_copy", path=copy) if copy else t("log_table_failed"), "warn" if copy else "err")

    # ---------- search by phrase ----------
    def _is_new(self, cid):
        return cid not in self.table.channel_ids and not self.state.recently_rejected(cid, self.cfg)

    def process_phrase(self, phrase):
        """One search gives up to 50 videos. Their channels are then checked one by one."""
        since = datetime.now(timezone.utc) - timedelta(days=int(self.cfg["lookback_days"]))
        lang, topic = self.phrase_meta.get(phrase, (None, None))
        params = {"part": "snippet", "q": phrase, "type": "video", "maxResults": 50,
                  "publishedAfter": since.strftime("%Y-%m-%dT%H:%M:%SZ"), "order": "relevance"}
        lang = lang or phrase_language(phrase)
        if lang:
            params["relevanceLanguage"] = lang
        data = self.api.call("search", params) or {}
        ids = []
        for item in data.get("items", []):
            cid = (item.get("snippet") or {}).get("channelId")
            if cid and cid not in ids and self._is_new(cid):
                ids.append(cid)
        source = f"{phrase} · {topic}" if topic else phrase
        return self.check_channels({c: (source, 0) for c in ids})

    # ---------- checking channels ----------
    def check_channels(self, meta):
        ids, info, added = list(meta), {}, 0
        for i in range(0, len(ids), 50):
            data = self.api.call("channels", {"part": "snippet,statistics,contentDetails",
                                              "id": ",".join(ids[i:i + 50]), "maxResults": 50}) or {}
            info.update({ch["id"]: ch for ch in data.get("items", [])})
        for cid in ids:
            if self.stop.is_set():
                break
            if cid in self.table.channel_ids:
                continue
            try:
                added += self.evaluate(cid, info.get(cid), *meta[cid])
            except FatalApiError:
                raise
            except ApiError as e:
                self.log(t("log_channel_failed", e=e), "dim")
        return added

    def _videos_last_month(self, cid, uploads):
        since = datetime.now(timezone.utc) - timedelta(days=30)
        # The "UULF…" playlist has only regular videos, without Shorts and streams
        data = self.api.call("playlistItems", {"part": "contentDetails", "maxResults": 50,
                                               "playlistId": "UULF" + cid[2:]})
        if data is None and uploads:
            data = self.api.call("playlistItems", {"part": "contentDetails", "maxResults": 50,
                                                   "playlistId": uploads})
        count = 0
        for item in (data or {}).get("items", []):
            stamp = (item.get("contentDetails") or {}).get("videoPublishedAt") or ""
            try:
                when = datetime.strptime(stamp[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            count += when >= since
        return count

    def evaluate(self, cid, ch, source, depth):
        """Checks one channel, cheapest questions first. True if it went into the table."""
        cfg, reject = self.cfg, self.state.reject
        self.checked += 1
        if not ch:
            reject(cid, "gone")
            return False
        sn, st = ch.get("snippet") or {}, ch.get("statistics") or {}
        title, desc = sn.get("title", ""), sn.get("description", "")
        if st.get("hiddenSubscriberCount") or "subscriberCount" not in st:
            reject(cid, "hidden")
            return False
        subs = int(st["subscriberCount"])
        if subs < cfg["min_subs"] or 0 < cfg["max_subs"] < subs:
            reject(cid, "subs", subs)
            return False
        if title.endswith(" - Topic"):      # made by YouTube itself, nobody to write to
            reject(cid, "topic")
            return False
        emails = extract_emails(desc)
        fresh = [e for e in emails if e not in self.table.emails]
        if not fresh:
            reject(cid, "known_email" if emails else "no_email")
            return False
        lang = detect_language(title, desc, sn.get("defaultLanguage", ""))
        if lang not in cfg["langs"]:
            reject(cid, "lang", lang)
            return False
        country = (sn.get("country") or "").upper()
        if country in self.excluded:
            reject(cid, "country", country)
            return False
        uploads = ((ch.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        videos = self._videos_last_month(cid, uploads)
        if videos < cfg["min_videos_month"]:
            reject(cid, "videos", videos)
            return False

        email = choose_email(fresh, desc, self.table.is_agency)
        agency = self.table.is_agency(email)
        if not self._date_row:
            self.table.add_date_row()
            self._date_row = True
        self.table.add_channel(cid, title, country_name(country), t("lang_" + lang), subs, email, agency=agency,
                               others=[e for e in emails if e != email], source=source)
        self.state.rejected.pop(cid, None)
        self.found += 1
        self.agency += agency
        self.chain_found += depth > 0
        if cfg["chain"] and depth < CHAIN_MAX_DEPTH:
            self.seeds.append((cid, title, depth))
        self.log(t("log_found", title=title, subs=f"{subs:,}".replace(",", " "), n=videos, email=email)
                 + (" · " + t("agency_tag") if agency else ""), "agency" if agency else "ok")
        self.progress()
        return True

    # ---------- recommended channels ----------
    def _next_from_table(self):
        if self._table_seeds is None:
            fresh_first = list(reversed(self.table.table_ids))
            rest = sorted(self.table.channel_ids - set(fresh_first))
            self._table_seeds = iter(fresh_first + rest)
        for cid in self._table_seeds:
            if cid not in self.state.expanded:
                return cid, t("your_table"), 0
        return None

    def expand(self, cid, title, depth):
        """Who does this channel recommend on its page? Costs 1 unit."""
        self.state.expanded.add(cid)
        data = self.api.call("channelSections", {"part": "snippet,contentDetails", "channelId": cid}) or {}
        self.chain_seen += 1
        picks = [c for sec in data.get("items", [])
                 if (sec.get("snippet") or {}).get("type") == "multipleChannels"
                 for c in (sec.get("contentDetails") or {}).get("channels") or []]
        self.chain_with += bool(picks)
        added = 0
        for c in picks:
            if c != cid and c not in self._queued and self._is_new(c):
                self.state.chain_queue.append([c, t("chain_source", title=title), depth + 1])
                self._queued.add(c)
                added += 1
        return added

    def run_chain(self, whole_table):
        queue = self.state.chain_queue
        while not self.stop.is_set():
            if queue:
                self.phase = "chain"
                batch = queue[:50]
                del queue[:50]
                self._queued -= {x[0] for x in batch}
                meta = {c: (src, depth) for c, src, depth in batch if self._is_new(c)}
                if meta:
                    self.progress()
                    try:
                        self.check_channels(meta)
                    except (FatalApiError, QuotaExhausted):
                        queue[:0] = [[c, *meta[c]] for c in meta]
                        raise
                    except ApiError as e:
                        self.log(t("log_channel_failed", e=e), "dim")
                    if self.stop.is_set():     # return those not checked yet
                        queue[:0] = [[c, *meta[c]] for c in meta if self._is_new(c)]
                    self.state.save()
                    self._save_table()
                continue
            if self.seeds:
                cid, title, depth = self.seeds.popleft()
            elif whole_table:
                seed = self._next_from_table()
                if not seed:
                    self.log(t("log_chain_end"), "dim")
                    break
                cid, title, depth = seed
                self.phase = "chain"
            else:
                break
            if cid in self.state.expanded:
                continue
            try:
                n = self.expand(cid, title, depth)
            except (FatalApiError, QuotaExhausted):
                self.state.expanded.discard(cid)
                raise
            except ApiError:
                continue
            if n:
                self.log(t("log_chain_found", title=title, n=n), "dim")
            self.progress()
