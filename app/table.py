"""The table with found channels: .xlsx or .csv. New channels go to the end, old rows stay as they are."""

import csv
import os
from datetime import datetime

from .emails import AGENCY_SHARED_DOMAIN, extract_emails, is_agency_email, is_freemail
from .files import CHANNEL_ID_RE
from .texts import all_langs, t

FIELDS = ["num", "name", "country", "lang", "subs", "email", "agency", "other_emails", "source", "link"]
_WIDTHS = {"num": 7, "name": 34, "country": 16, "lang": 13, "subs": 13, "email": 36,
           "agency": 12, "other_emails": 36, "source": 30, "link": 58}
_EXTRA_NAMES = {"num": ["#", "no", "n"], "name": ["name"], "lang": ["lang"], "subs": ["subs"],
                "email": ["e-mail", "mail"], "country": ["region", "регион", "регіон"], "link": ["url"]}


def _field_of(header):
    h = str(header or "").strip().lower()
    if h:
        for f in FIELDS:
            if h in _EXTRA_NAMES.get(f, []) or h in {x.lower() for x in all_langs("col_" + f)}:
                return f
    return None


def _safe(value):
    """Text for a cell: no control characters that Excel refuses."""
    if isinstance(value, str):
        return "".join(ch for ch in value if ch in "\t\n" or ord(ch) >= 32)
    return value


class Table:
    def __init__(self, path):
        self.path = path
        self.kind = "csv" if path.lower().endswith(".csv") else "xlsx"
        self.channel_ids = set()    # everyone to skip: the table and "already-contacted"
        self.table_ids = []         # channels of the table itself, in order
        self.emails = set()
        self.domain_channels = {}   # company domain -> how many channels have it
        self.shared_domains = set()
        self.last_num = 0
        self.last_date_row = None
        self.col = {}               # field -> column index from 0
        self.pending_csv = []
        self.wb = self.ws = None
        self.delim = ","
        (self._open_xlsx if self.kind == "xlsx" else self._open_csv)()

    # ---------- agencies ----------
    def is_agency(self, email):
        return is_agency_email(email, self.shared_domains)

    def _count_domain(self, email):
        d = email.rpartition("@")[2]
        self.domain_channels[d] = n = self.domain_channels.get(d, 0) + 1
        if n >= AGENCY_SHARED_DOMAIN and not is_freemail(d):
            self.shared_domains.add(d)

    # ---------- reading ----------
    def _read_header(self, header):
        for i, v in enumerate(header):
            f = _field_of(v)
            if f and f not in self.col:
                self.col[f] = i
        if not {"link", "email", "name"} & set(self.col):
            raise ValueError(t("err_table_header"))

    def _read_rows(self, rows):
        prefixes = tuple(x.split("{")[0] for x in all_langs("table_date"))
        for row in rows:
            get = lambda f: row[self.col[f]] if f in self.col and self.col[f] < len(row) else None
            num, name = get("num"), get("name")
            if (num is None or not str(num).strip()) and name and str(name).startswith(prefixes):
                self.last_date_row = str(name)
                continue
            try:
                self.last_num = max(self.last_num, int(float(str(num).strip())))
            except (TypeError, ValueError):
                pass
            for cell in row:
                m = CHANNEL_ID_RE.search(str(cell)) if cell else None
                if m and m.group(1) not in self.channel_ids:
                    self.channel_ids.add(m.group(1))
                    self.table_ids.append(m.group(1))
            main = extract_emails(str(get("email") or ""))
            self.emails.update(main + extract_emails(str(get("other_emails") or "")))
            if main:
                self._count_domain(main[0])

    def _open_xlsx(self):
        import openpyxl
        if os.path.exists(self.path):
            self.wb = openpyxl.load_workbook(self.path)
            self.ws = self.wb.active
            header = [c.value for c in self.ws[1]]
            self._read_header(header)
            while header and header[-1] is None:
                header.pop()
            for f in FIELDS:              # missing columns go after the last one
                if f not in self.col:
                    self.col[f] = len(header)
                    header.append(f)
                    self._header_cell(f)
            self._read_rows(self.ws.iter_rows(min_row=2, values_only=True))
        else:
            self.wb = openpyxl.Workbook()
            self.ws = self.wb.active
            self.ws.title = "channels"
            for i, f in enumerate(FIELDS):
                self.col[f] = i
                self._header_cell(f)
            self.ws.freeze_panes = "A2"

    def _header_cell(self, field):
        from openpyxl.styles import Font, PatternFill
        c = self.ws.cell(row=1, column=self.col[field] + 1, value=t("col_" + field))
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="404040")
        self.ws.column_dimensions[c.column_letter].width = _WIDTHS[field]

    def _open_csv(self):
        if os.path.exists(self.path) and os.path.getsize(self.path) > 0:
            with open(self.path, "r", encoding="utf-8-sig", newline="") as f:
                first = f.readline()
                f.seek(0)
                self.delim = ";" if first.count(";") > first.count(",") else ","
                rows = list(csv.reader(f, delimiter=self.delim))
            self._read_header(rows[0])
            self._read_rows(rows[1:])
        else:
            self.col = {f: i for i, f in enumerate(FIELDS)}
            self.pending_csv.append(self._csv_header())

    @staticmethod
    def _csv_header():
        return [t("col_" + f) for f in FIELDS]

    # ---------- writing ----------
    def _append(self, values):
        row = [None] * (max(self.col.values()) + 1)
        for f, v in values.items():
            if f in self.col:
                row[self.col[f]] = _safe(v)
        if self.kind == "csv":
            # a channel can be called "=1+1": keep it as text, not as a formula
            self.pending_csv.append(["" if v is None else "'" + v if isinstance(v, str) and v[:1] in "=+-@"
                                     else v for v in row])
            return None
        self.ws.append(row)
        r = self.ws.max_row
        for cell in self.ws[r]:
            if isinstance(cell.value, str):
                cell.data_type = "s"
        return r

    def add_date_row(self):
        """One coloured row for each day, so new channels are easy to spot."""
        text = t("table_date", date=datetime.now().strftime("%d.%m.%Y"))
        if self.last_date_row == text:
            return
        self.last_date_row = text
        r = self._append({"name": text})
        if r:
            from openpyxl.styles import Font, PatternFill
            for i in range(len(self.col)):
                c = self.ws.cell(row=r, column=i + 1)
                c.fill = PatternFill("solid", fgColor="FFF2CC")
                c.font = Font(bold=True)

    def add_channel(self, cid, name, country, lang, subs, email, agency=False, others=(), source=""):
        self.last_num += 1
        link = "https://www.youtube.com/channel/" + cid
        r = self._append({"num": self.last_num, "name": name, "country": country, "lang": lang, "subs": subs,
                          "email": email, "agency": t("yes") if agency else None,
                          "other_emails": ", ".join(others) or None, "source": source or None, "link": link})
        if r:
            self.ws.cell(row=r, column=self.col["link"] + 1).hyperlink = link
            if agency:
                from openpyxl.styles import Font, PatternFill
                c = self.ws.cell(row=r, column=self.col["agency"] + 1)
                c.fill = PatternFill("solid", fgColor="E9E1FB")
                c.font = Font(color="5B3FB5", bold=True)
        self.channel_ids.add(cid)
        self.table_ids.append(cid)
        self.emails.add(email)
        self.emails.update(others)
        self._count_domain(email)

    def save(self):
        """False if the file is busy, for example open in Excel."""
        try:
            if self.kind == "xlsx":
                self.wb.save(self.path)
            elif self.pending_csv:
                new = not os.path.exists(self.path) or os.path.getsize(self.path) == 0
                with open(self.path, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as f:
                    csv.writer(f, delimiter=self.delim).writerows(self.pending_csv)
                self.pending_csv = []
            return True
        except PermissionError:
            return False

    def save_copy(self):
        """Saves next to the busy file. Returns the path of the copy or None."""
        base, ext = os.path.splitext(self.path)
        busy, self.path = self.path, f"{base}_copy_{datetime.now():%H%M%S}{ext}"
        try:
            if self.kind == "csv" and self.pending_csv and self.pending_csv[0] != self._csv_header():
                self.pending_csv.insert(0, self._csv_header())
            return self.path if self.save() else None
        finally:
            self.path = busy
