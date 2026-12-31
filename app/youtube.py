"""YouTube Data API v3 with a daily counter, and the memory of what has been checked."""

import hashlib
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from .files import STATE_PATH, load_json, parse_countries, save_json
from .texts import t

API_BASE = "https://www.googleapis.com/youtube/v3/"
# YouTube gives a project 100 searches a day and, separately, 10,000 units for everything else.
# channels, playlistItems and channelSections cost 1 unit each.
SEARCH_LIMIT = 100
RECHECK_DAYS = 30   # a rejected channel is checked again after a month


def pacific_day():
    """YouTube resets the quota at midnight Pacific Time."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m-%d")
    except Exception:  # no tzdata package: work out US daylight saving time here
        now = datetime.now(timezone.utc)
        march = datetime(now.year, 3, 8, 10, tzinfo=timezone.utc)
        start = march + timedelta(days=(6 - march.weekday()) % 7)
        nov = datetime(now.year, 11, 1, 9, tzinfo=timezone.utc)
        end = nov + timedelta(days=(6 - nov.weekday()) % 7)
        return (now - timedelta(hours=7 if start <= now < end else 8)).strftime("%Y-%m-%d")


def next_reset():
    """Local time of the next quota reset, such as "09:00"."""
    day = datetime.strptime(pacific_day(), "%Y-%m-%d") + timedelta(days=1)
    try:
        from zoneinfo import ZoneInfo
        moment = day.replace(tzinfo=ZoneInfo("America/Los_Angeles"))
    except Exception:
        moment = day.replace(tzinfo=timezone(timedelta(hours=-8)))
    return moment.astimezone().strftime("%H:%M")


class State:
    """Rejected channels, finished phrases, the queue of recommended channels, today's usage."""

    def __init__(self, path=STATE_PATH):
        self.path = path
        data = load_json(path, {})
        self.rejected = {c: v for c, v in data.get("rejected", {}).items() if self._fresh(v)}
        self.done_phrases = set(data.get("done_phrases", []))
        self.usage = data.get("usage", {})
        self.expanded = set(data.get("expanded", []))
        self.chain_queue = [list(x) for x in data.get("chain_queue", []) if len(x) == 3]

    @staticmethod
    def _fresh(v):
        try:
            return datetime.now() - datetime.strptime(v["d"], "%Y-%m-%d") < timedelta(days=RECHECK_DAYS)
        except (TypeError, KeyError, ValueError):
            return False

    def save(self):
        save_json(self.path, {"rejected": self.rejected, "done_phrases": sorted(self.done_phrases),
                              "usage": self.usage, "expanded": sorted(self.expanded),
                              "chain_queue": self.chain_queue})

    def reject(self, cid, reason, value=None):
        self.rejected[cid] = {"d": datetime.now().strftime("%Y-%m-%d"), "r": reason, "v": value}

    def recently_rejected(self, cid, cfg):
        """True if the channel would still be rejected. Changed filters give it another chance."""
        v = self.rejected.get(cid)
        if not v or not self._fresh(v):
            return False
        reason, val = v.get("r"), v.get("v")
        try:
            if reason == "subs":
                lo, hi = int(cfg["min_subs"]), int(cfg["max_subs"])
                return not (val >= lo and (hi <= 0 or val <= hi))
            if reason == "lang":
                return val not in cfg["langs"]
            if reason == "country":
                return val in parse_countries(cfg["exclude_countries"])
            if reason == "videos":
                return val < int(cfg["min_videos_month"])
        except (TypeError, ValueError, KeyError):
            pass
        return True

    def today(self, key):
        """Today's counters of a key. The file keeps a short hash, not the key itself."""
        kid = hashlib.sha256(key.encode()).hexdigest()[:10]
        u = self.usage.get(kid)
        if not isinstance(u, dict) or u.get("day") != pacific_day():
            u = {"day": pacific_day(), "searches": 0, "units": 0, "search_out": False, "units_out": False}
            self.usage = {k: v for k, v in self.usage.items() if isinstance(v, dict) and v.get("day") == u["day"]}
            self.usage[kid] = u
        return u


class QuotaExhausted(Exception):
    """No units left today."""


class SearchQuotaOut(Exception):
    """No searches left today. Recommendations can still work."""


class ApiError(Exception):
    """One request failed: skip it and go on."""


class FatalApiError(ApiError):
    """There's no point in going on: the key, the network, or the API isn't enabled."""


def _http_get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(body)
        except ValueError:
            return e.code, {"error": {"message": body[:300], "errors": []}}


class YouTubeAPI:
    def __init__(self, key, state, log, http_get=None, sleep=time.sleep):
        self.key = (key or "").strip()
        self.state = state
        self.log = log
        self.http_get = http_get or _http_get
        self.sleep = sleep

    def searches(self):
        return self.state.today(self.key)["searches"]

    def searches_left(self):
        return not self.state.today(self.key)["search_out"]

    def call(self, endpoint, params):
        search = endpoint == "search"
        net_fails = server_fails = rate_fails = 0
        while True:
            use = self.state.today(self.key)
            if use["search_out" if search else "units_out"]:
                raise SearchQuotaOut() if search else QuotaExhausted()
            url = API_BASE + endpoint + "?" + urllib.parse.urlencode(dict(params, key=self.key))
            try:
                status, data = self.http_get(url)
            except (urllib.error.URLError, OSError, ValueError) as e:
                net_fails += 1
                reason = str(getattr(e, "reason", None) or type(e).__name__)
                if net_fails >= 4:
                    raise FatalApiError(t("err_network", e=reason))
                self.log(t("log_network", e=reason, s=2 ** net_fails), "warn")
                self.sleep(2 ** net_fails)
                continue

            if status == 200:
                use["searches" if search else "units"] += 1
                return data

            err = (data or {}).get("error", {}) or {}
            reasons = {e.get("reason", "") for e in err.get("errors", []) or []}
            msg = (err.get("message", "") or "").replace(self.key, "***") if self.key else ""

            if reasons & {"rateLimitExceeded", "userRateLimitExceeded"}:   # too often, not the end of the quota
                rate_fails += 1
                if rate_fails >= 5:
                    raise ApiError(t("err_rate"))
                self.log(t("log_rate", s=2 ** rate_fails), "dim")
                self.sleep(2 ** rate_fails)
                continue
            if reasons & {"quotaExceeded", "dailyLimitExceeded"} or \
                    (status == 403 and not reasons and "quota" in msg.lower()):
                use["search_out" if search else "units_out"] = True
                self.state.save()
                continue
            if reasons & {"keyInvalid", "keyExpired"} or "API key not valid" in msg or "API key expired" in msg:
                raise FatalApiError(t("err_key"))
            if "accessNotConfigured" in reasons or "has not been used in project" in msg:
                raise FatalApiError(t("err_not_enabled"))
            if status == 404:
                return None
            if status in (500, 502, 503, 504):
                server_fails += 1
                if server_fails >= 4:
                    raise ApiError(t("err_server", status=status))
                self.sleep(2 * server_fails)
                continue
            raise ApiError(f"{status}: {msg or ', '.join(sorted(reasons)) or '?'}")
