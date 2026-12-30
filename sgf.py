#!/usr/bin/env python3
"""SGF Agent checker: steps 2 to 5 of a DICT Startup Grant Fund (Track A) application.

Standard library only. Works on macOS, Windows and Linux with Python 3.9 or later.
It never contacts the internet, never submits anything and never writes interview answers.
"""
import argparse, csv, datetime as dt, hashlib, html, io, json, os, re, shutil, sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TPL = ROOT / "templates"
HOME = Path(os.environ.get("SGF_HOME", ROOT / "ventures"))
PLAN = json.loads((ROOT / "steps.json").read_text(encoding="utf-8"))
STEPS = {s["id"]: s for s in PLAN["steps"]}
CAP = 500_000
CATEGORIES = {1: "Personnel / Technical Honoraria", 2: "Customer Discovery and Travel", 3: "Prototype Supplies and Materials",
              4: "Cloud and Software Subscription", 5: "Business Registration and Legal Fees", 6: "Miscellaneous / Operations"}
MONTHS = 6
PII = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+|(?<!\d)(?:\+?63|0)[\s-]?9\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)")


class Stop(Exception):
    """A message for the user, not a crash."""


# ---------- files ----------
def read_text(p):
    raw = p.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", "replace")  # older Excel on Windows


def rows(p):
    text = read_text(p)
    first = text.split("\n", 1)[0]
    r = csv.DictReader(io.StringIO(text), delimiter=";" if first.count(";") > first.count(",") else ",")
    out = []
    for x in r:
        if any((v or "").strip() if not isinstance(v, list) else v for v in x.values()):
            extra = x.pop(None, None)
            row = {(k or "").strip(): (v or "").strip() for k, v in x.items()}
            if extra:
                row["_extra"] = "yes"
            out.append(row)
    return out, [(h or "").strip() for h in (r.fieldnames or [])]


def template_for(step):
    return TPL / step["file"]


def num(v):
    v = re.sub(r"[₱,\s]|php", "", str(v or ""), flags=re.I)
    try:
        return float(v)
    except ValueError:
        return None


def date(v):
    try:
        return dt.date.fromisoformat(v)
    except (ValueError, TypeError):
        return None


def norm(s):
    s = s.lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"[^\w']+", " ", s).strip()


def money(n):
    return f"₱{n:,.0f}" if float(n).is_integer() else f"₱{n:,.2f}"


def write_csv(p, header, data):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)


# ---------- venture ----------
def ventures():
    return sorted(p.parent for p in HOME.glob("*/venture.json")) if HOME.exists() else []


def find_venture(slug):
    vs = ventures()
    if slug:
        for v in vs:
            if v.name == slug:
                return v
        raise Stop(f"No venture called '{slug}'. Known: {', '.join(v.name for v in vs) or 'none'}.")
    if not vs:
        raise Stop('No venture yet. Start one with: python3 sgf.py new "Venture name"')
    if len(vs) > 1:
        raise Stop("More than one venture here. Add --venture and one of: " + ", ".join(v.name for v in vs))
    return vs[0]


class V:
    def __init__(self, path):
        self.dir = path
        try:
            self.info = json.loads(read_text(path / "venture.json"))
        except json.JSONDecodeError as e:
            raise Stop(f"venture.json has a typing error on line {e.lineno}: {e.msg}.")
        self.cache = {}

    def path(self, name):
        return self.dir / name

    def csv(self, name):
        """Rows of another step's table, or [] if it does not exist yet."""
        p = self.path(name)
        return rows(p)[0] if p.exists() else []

    def notes(self):
        d = self.path("notes")
        return {p.stem: read_text(p) for p in sorted(d.glob("*.md"))} if d.exists() else {}

    @property
    def planned(self):
        n = num(self.info.get("interviews_planned", 5))
        return int(n) if n and n >= 1 else 5


# ---------- checks ----------
class Report:
    def __init__(self):
        self.fails, self.warns = [], []

    def fail(self, m): self.fails.append(m)
    def warn(self, m): self.warns.append(m)


def need(r, where, row, *cols):
    miss = [c for c in cols if not row.get(c)]
    if miss:
        r.fail(f"{where}: fill in {', '.join(miss)}.")
    return not miss


def unique(r, data, col):
    seen = set()
    for x in data:
        v = x.get(col)
        if v and v in seen:
            r.fail(f"{col} '{v}' is used twice.")
        seen.add(v)
    return seen


def whole_month(r, where, x):
    a, b = num(x.get("month_start")), num(x.get("month_end"))
    if a is None or b is None or not (1 <= a <= b <= MONTHS):
        r.fail(f"{where}: months must run from 1 to {MONTHS}, start before end.")
        return None
    return a, b


def past_date(r, where, v, col):
    d = date(v)
    if not d:
        r.fail(f"{where}: write {col} as YYYY-MM-DD, for example 2027-01-02.")
    elif d > dt.date.today():
        r.fail(f"{where}: {col} is in the future.")
    return d


def sections(text):
    out, cur = {}, None
    for line in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        m = re.match(r"##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = ""
        elif cur:
            out[cur] += line + "\n"
    return out


def check_md(v, step, r):
    text = read_text(v.path(step["file"]))
    sec = sections(text)
    for h in step.get("headings", []):
        body = sec.get(h)
        if body is None:
            r.fail(f"The heading '## {h}' is missing.")
        elif len(re.findall(r"\w+", body)) < 3:
            r.fail(f"'{h}' is empty.")
    n = len(re.findall(r"\w+", text))
    if step.get("max_words") and n > step["max_words"]:
        r.warn(f"{n} words; aim for {step['max_words']} or fewer.")
    return text, sec


def cited(text):
    return set(re.findall(r"\bP\d{2,3}\b", text))


def check_citations(v, text, r, quotes=True):
    known = {x["code"] for x in v.csv("interview-register.csv") if x.get("code")}
    for c in sorted(cited(text) - known):
        r.fail(f"{c} is cited but is not in the interview register.")
    if quotes:
        said = norm(" ".join(v.notes().values()))
        for q in re.findall(r"[“\"]([^”\"\n]+)[”\"]", text):
            if len(q.split()) >= 4 and norm(q) not in said:
                r.fail(f'This quote is not in notes/ word for word: "{q[:90]}"')


def c_21(v, r, t, s):
    if "\n\n" in s.get("Problem", "").strip():
        r.warn("Keep the problem to one paragraph.")


def bullets(body):
    return [m.group(1) for m in re.finditer(r"^\s*[-*]\s+(.+)$", body, re.M)]


def c_22(v, r, t, s):
    for h in STEPS["2.2"]["headings"]:
        for b in bullets(s.get(h, "")):
            if "[assumption]" not in b.lower() and not cited(b):
                r.fail(f"{h}: tag this line [assumption], or cite an interview: '{b[:60]}'")
        if not bullets(s.get(h, "")):
            r.fail(f"{h}: write at least one bullet.")


def c_23(v, r, t, s):
    for j in ("J1", "J2", "J3"):
        b = s.get(j, "").lower()
        if not ("when" in b and "want" in b and "so " in b):
            r.fail(f"{j}: use 'When …, I want to …, so I can …'.")


def c_24(v, r, data, _):
    if len(data) < 3:
        r.fail("List at least three assumptions.")
    unique(r, data, "id")
    ids = [x.get("id") for x in data]
    if ids[:3] != ["A1", "A2", "A3"][:len(ids[:3])] or len(ids) > 3:
        r.fail("Use exactly A1, A2 and A3, riskiest first. Keep the rest for later tests.")
    for x in data:
        w = x.get("id") or "A row"
        if not need(r, w, x, "assumption", "why_it_matters", "falsifier", "stop_if_at_most", "go_if_at_least", "sample"):
            continue
        a, b, n = num(x["stop_if_at_most"]), num(x["go_if_at_least"]), num(x["sample"])
        if None in (a, b, n):
            r.fail(f"{w}: stop_if_at_most, go_if_at_least and sample must be numbers.")
        elif not 0 <= a < b <= n:
            r.fail(f"{w}: the numbers must run 0 ≤ stop < go ≤ sample.")
        elif b - a < 2:
            r.fail(f"{w}: leave a gap between stop and go, so a middle result can mean 'narrow it'.")


def c_25(v, r, t, s):
    for x in v.csv("2.4-assumptions.csv"):
        for h in ("Success threshold", "Stop result"):
            if x.get("id") and x["id"] not in s.get(h, ""):
                r.fail(f"{h}: say what the result is for {x['id']}.")


def c_26(v, r, t, s):
    q = len(re.findall(r"^\s*\d+[.)]\s+\S", s.get("Questions", ""), re.M))
    if not 5 <= q <= 10:
        r.fail(f"Write 5 to 10 numbered questions; there are {q}.")
    if re.search(r"^\s*\d+[.)].*\b(would you (use|buy|pay|like)|do you like)\b", s.get("Questions", ""), re.M | re.I):
        r.warn("A question asks what people would do. Ask what they did last time instead.")


def c_27(v, r, data, _):
    unique(r, data, "code")
    sent = 0
    for x in data:
        if need(r, x.get("code") or "A row", x, "code", "segment_fit", "channel"):
            if not re.fullmatch(r"P\d{2,3}", x["code"]):
                r.fail(f"{x['code']}: use codes such as P01. Names go in private/contacts.csv.")
            if x.get("contacted_on") and past_date(r, x["code"], x["contacted_on"], "contacted_on"):
                sent += 1
    if sent < 15:
        r.fail(f"{sent} of at least 15 people contacted.")


def c_28(v, r, data, _):
    unique(r, data, "code")
    known = {x.get("code") for x in v.csv("2.7-outreach.csv")}
    ok = 0
    for x in data:
        w = x.get("code") or "A row"
        if need(r, w, x, "code", "screener_passed", "date", "time", "mode", "interviewer"):
            if not date(x["date"]):
                r.fail(f"{w}: write date as YYYY-MM-DD.")
            elif x["screener_passed"].lower() == "yes":
                ok += 1
            if known and x["code"] not in known:
                r.warn(f"{w} is not in the outreach list.")
    if ok < v.planned:
        r.fail(f"{ok} of {v.planned} interviews booked with people who passed the screener.")


ANSWERS = {"supports", "contradicts", "unclear"}


def register(v, r, minimum):
    data = v.csv("interview-register.csv")
    notes = v.notes()
    unique(r, data, "code")
    quotes = {}
    approved = approvals(v).get("2.5", {}).get("on", "")[:10]
    valid = 0
    for x in data:
        w = x.get("code") or "A row"
        before = len(r.fails)
        need(r, w, x, "code", "date", "mode", "interviewer", "segment_fit", "consent", "has_problem", "key_quote", "notes_file", "A1", "A2", "A3")
        if x.get("code") and not re.fullmatch(r"P\d{2,3}", x["code"]):
            r.fail(f"{w}: use a code such as P01, not a name.")
        d = past_date(r, w, x.get("date"), "date") if x.get("date") else None
        if d and approved and d < date(approved):
            r.warn(f"{w} took place before the stop results were approved. Say so in the validation report.")
        if x.get("consent") and x["consent"].lower() != "yes":
            r.fail(f"{w}: no consent, so this interview cannot be used. Remove the row and its notes.")
        for a in ("A1", "A2", "A3"):
            if x.get(a) and x[a].lower() not in ANSWERS:
                r.fail(f"{w}: {a} must be supports, contradicts or unclear.")
        text = notes.get(Path(x.get("notes_file", "").replace("\\", "/")).stem)
        if x.get("notes_file"):
            if text is None:
                r.fail(f"{w}: {x['notes_file']} was not found in notes/.")
            else:
                if "[FILL" in text:
                    r.fail(f"{w}: the notes still have [FILL] in them.")
                if len(norm(re.sub(r"^(#.*|- (Date|Interviewer|Mode|Consent given|Recorded by):.*)$", "", text, flags=re.M)).split()) < 80:
                    r.fail(f"{w}: the notes are too short to be evidence. Add what the person said (80 words or more).")
                if x.get("key_quote") and norm(x["key_quote"]) not in norm(text):
                    r.fail(f"{w}: key_quote is not in the notes word for word.")
                if PII.search(text):
                    r.fail(f"{w}: the notes hold an email address or phone number. Move it to private/contacts.csv.")
        k = norm(x.get("key_quote", ""))
        if k and k in quotes:
            r.fail(f"{w} and {quotes[k]} have the same quote.")
        quotes[k] = w
        valid += len(r.fails) == before
    if valid < minimum:
        r.fail(f"{valid} of {minimum} interviews logged in full.")
        if data and minimum == v.planned:
            r.fail("If you have run out of time, lower interviews_planned in venture.json to the real number. "
                   "The report will then say INCOMPLETE, which is honest.")
    return data


def c_29(v, r, data, _): register(v, r, min(3, v.planned))
def c_210(v, r, data, _): register(v, r, v.planned)


def verdicts(v):
    reg = v.csv("interview-register.csv")
    out = []
    for x in v.csv("2.4-assumptions.csv"):
        a = x.get("id")
        n = {k: sum(1 for y in reg if (y.get(a) or "").lower() == k) for k in ("supports", "contradicts", "unclear")}
        stop, go, sample = (num(x.get(k)) for k in ("stop_if_at_most", "go_if_at_least", "sample"))
        if None in (stop, go, sample) or len(reg) < sample:
            ver = "INCOMPLETE"
        else:
            ver = "GO" if n["supports"] >= go else "STOP" if n["supports"] <= stop else "NARROW"
        out.append((a, x.get("assumption", ""), n, ver, len(reg), sample))
    return out


def c_211(v, r, t, s):
    if not cited(s.get("Persona", "")):
        r.fail("Persona: cite the interviews it is built from, for example P01.")
    if not cited(s.get("Needs assessment", "")):
        r.fail("Needs assessment: cite the interviews behind each need.")
    if not re.search(r"[“\"].+[”\"]", s.get("What people said", "")):
        r.fail("What people said: include real quotes, in quotation marks.")
    body = s.get("Results against the stop results", "")
    for a, _, n, ver, *_ in verdicts(v):
        line = next((l for l in body.splitlines() if re.search(rf"\b{a}\b", l)), "")
        if not re.search(rf"\b{ver}\b", line, re.I):
            r.fail(f"{a}: the register says {ver} ({n['supports']} support, {n['contradicts']} contradict, {n['unclear']} unclear). The report must say the same.")
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[1:4] != [str(n[k]) for k in ("supports", "contradicts", "unclear")]:
            r.fail(f"{a}: the counts in the report do not match the register. Run: python3 sgf.py evidence")


    stops = [a for a, _, _, ver, *_ in verdicts(v) if ver == "STOP"]
    if stops:
        r.warn(f"{', '.join(stops)} hit the stop result you set. Decide whether to stop or change the idea before writing more of the application.")


def c_212(v, r, t, s):
    for h in STEPS["2.2"]["headings"]:
        bs = bullets(s.get(h, ""))
        if not bs:
            r.fail(f"{h}: write at least one bullet.")
        for b in bs:
            if not cited(b) and "[assumption]" not in b.lower():
                r.fail(f"{h}: cite an interview or tag [assumption]: '{b[:60]}'")
    for h in ("Customer jobs", "Pains"):
        if not cited(s.get(h, "")):
            r.fail(f"{h}: at least one line must rest on an interview.")


def source_ok(r, where, x, col="source", d="checked_on"):
    if need(r, where, x, col, d):
        past_date(r, where, x[d], d)
        if not re.search(r"https?://|^P\d|\.(pdf|png|jpg|jpeg|docx|xlsx)$", x[col], re.I):
            r.fail(f"{where}: source must be a web address, a saved file or an interview code.")


def c_31(v, r, data, _):
    if len(data) < 5:
        r.fail(f"{len(data)} of at least five alternatives.")
    types = " ".join(x.get("type", "").lower() for x in data)
    if "nothing" not in types:
        r.fail("Include 'doing nothing' as a type. It is usually the strongest competitor.")
    for x in data:
        w = x.get("name") or "A row"
        need(r, w, x, "name", "type", "who_uses_it", "strength", "gap", "price")
        if "nothing" not in x.get("type", "").lower():
            source_ok(r, w, x)


def c_32(v, r, data, _):
    lv = {x.get("level", "").upper(): x for x in data}
    tot = {}
    for k in ("TAM", "SAM", "SOM"):
        x = lv.get(k)
        if not x:
            r.fail(f"The {k} row is missing.")
            continue
        if not need(r, k, x, "customers", "annual_value_per_customer", "total", "customers_basis", "value_basis"):
            continue
        a, b, c = num(x["customers"]), num(x["annual_value_per_customer"]), num(x["total"])
        if None in (a, b, c):
            r.fail(f"{k}: customers, value and total must be numbers.")
            continue
        if abs(a * b - c) > max(1, abs(c) * .001):
            r.fail(f"{k}: {a:,.0f} × {b:,.0f} is {a*b:,.0f}, not {c:,.0f}.")
        tot[k] = c
        source_ok(r, k, x)
    if len(tot) == 3 and not tot["TAM"] >= tot["SAM"] >= tot["SOM"] > 0:
        r.fail("TAM must be the largest and SOM the smallest.")
    if len(tot) == 3 and tot["TAM"] == tot["SAM"]:
        r.warn("TAM and SAM are the same. Say what you cannot serve yet.")


def c_33(v, r, t, s): check_citations(v, t, r, quotes=False)


def c_41(v, r, data, _):
    ids = unique(r, data, "step")
    if len(data) < 4:
        r.fail("The main flow needs at least four steps.")
    for x in data:
        w = f"Step {x.get('step') or '?'}"
        if need(r, w, x, "step", "actor", "action", "screen", "next", "if_it_fails") and x["next"].lower() != "end" and x["next"] not in ids:
            r.fail(f"{w}: next points to '{x['next']}', which does not exist. Use a step or 'end'.")
    if data and not any(x.get("next", "").lower() == "end" for x in data):
        r.fail("One step must lead to 'end'.")


def c_42(v, r, data, _):
    must = 0
    for x in data:
        w = x.get("feature") or "A row"
        if need(r, w, x, "feature", "job", "screen", "must_have", "why"):
            must += x["must_have"].lower() == "yes"
            if not re.search(r"\bJ[123]\b", x["job"]):
                r.fail(f"{w}: name the job it serves, J1, J2 or J3.")
    if not must:
        r.fail("Mark at least one feature must_have = yes.")
    if must > 7:
        r.warn(f"{must} must-have features is a lot for six months. Aim for seven or fewer.")


class Screens(HTMLParser):
    def __init__(self):
        super().__init__()
        self.screens, self.cur, self.outside = {}, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and "screen" in (a.get("class") or "").split():
            self.cur = a.get("id") or f"(no id {len(self.screens)+1})"
            self.screens[self.cur] = []
        if tag == "a" and self.cur and a.get("href", "").startswith("#"):
            self.screens[self.cur].append(a["href"][1:])
        for k in ("src", "href"):
            if re.match(r"(https?:)?//", a.get(k) or ""):
                self.outside.append(a[k])

    def handle_endtag(self, tag):
        if tag == "section":
            self.cur = None


def screens(v, name):
    p = v.path(name)
    if not p.exists():
        return Screens()
    s = Screens()
    s.feed(re.sub(r"<!--.*?-->", "", read_text(p), flags=re.S))
    return s


def c_43(v, r, t, s):
    sc = screens(v, "4.3-wireframes.html")
    if not 3 <= len(sc.screens) <= 5:
        r.fail(f"Draw three to five screens; there are {len(sc.screens)}.")
    for u in sc.outside:
        r.fail(f"Loads something from the internet, so it may not open for DICT: {u}")
    flow = {x["screen"] for x in v.csv("4.1-user-flow.csv") if x.get("screen")}
    for x in sorted(set(sc.screens) - flow):
        r.fail(f"Screen '{x}' is not in the user flow.")
    for x in sorted(flow - set(sc.screens)):
        r.warn(f"The user flow uses screen '{x}', which has no wireframe.")


def c_44(v, r, t, s):
    sc = screens(v, "4.4-mockup.html")
    ids = list(sc.screens)
    if len(ids) < 3:
        r.fail(f"The mock-up needs at least three screens; there are {len(ids)}.")
    for a, links in sc.screens.items():
        for l in links:
            if l not in sc.screens:
                r.fail(f"'{a}' links to '{l}', which does not exist.")
    if ids:
        seen, todo = set(), [ids[0]]
        while todo:
            x = todo.pop()
            if x not in seen and x in sc.screens:
                seen.add(x)
                todo += sc.screens[x]
        for x in ids:
            if x not in seen:
                r.fail(f"Screen '{x}' cannot be reached from the first screen.")
    for x in sorted(set(screens(v, "4.3-wireframes.html").screens) - set(ids)):
        r.fail(f"Wireframe '{x}' is missing from the mock-up.")
    for u in sc.outside:
        r.fail(f"Loads something from the internet, so it may not open for DICT: {u}")


def c_45(v, r, data, _):
    if not data:
        r.fail("List what the evidence changed. If nothing changed, write one row that says why.")
    for x in data:
        w = x.get("item") or "A row"
        if need(r, w, x, "item", "finding", "participants", "change", "status"):
            if x["status"].lower() not in ("done", "no change"):
                r.fail(f"{w}: still open. Set status to 'done' or 'no change'.")
            if not cited(x["participants"]):
                r.fail(f"{w}: cite the interviews behind it.")
    check_citations(v, " ".join(x.get("participants", "") for x in data), r, quotes=False)


def c_46(v, r, data, _):
    if len(data) < 4:
        r.fail("List at least four build steps.")
    ids = unique(r, data, "step")
    for x in data:
        w = f"Step {x.get('step') or '?'}"
        if need(r, w, x, "step", "work", "owner", "tools", "output"):
            whole_month(r, w, x)
            for d in re.split(r"[;,\s]+", x.get("waits_for", "")):
                if d and d not in ids and d.lower() != "validation":
                    r.fail(f"{w}: waits for '{d}', which does not exist.")
    if data and not any("validation" in x.get("waits_for", "").lower() for x in data):
        r.warn("No step waits for validation. DICT scores building the prototype after validation.")


def c_51(v, r, t, s):
    months = {int(m) for m in re.findall(r"^\|\s*([1-6])\s*\|\s*\S", s.get("Schedule by month", ""), re.M)}
    if months != set(range(1, 7)):
        r.fail("Schedule by month: fill in an activity for each month, 1 to 6.")
    if len(re.findall(r"\d", s.get("Success measures", ""))) < 2:
        r.fail("Success measures: give a number to continue and a number to stop.")
    check_citations(v, t, r)


def c_52(v, r, data, _):
    ids = unique(r, data, "activity_id")
    last = {}
    for m in "1234":
        n = [x for x in data if x.get("milestone", "").upper().strip("M") == m]
        if len(n) < 2:
            r.fail(f"Milestone {m} has {len(n)} of at least two activities.")
        ends = [num(x.get("month_end")) for x in n if num(x.get("month_end"))]
        if ends:
            last[m] = max(ends)
    for x in data:
        w = x.get("activity_id") or "A row"
        if need(r, w, x, "activity_id", "milestone", "activity", "deliverable", "proof"):
            whole_month(r, w, x)
    seq = [last[m] for m in "1234" if m in last]
    if seq != sorted(seq):
        r.fail("A later milestone ends before an earlier one.")
    text = {m: " ".join(x.get("activity", "") + " " + x.get("deliverable", "") + " " + x.get("proof", "")
            for x in data if x.get("milestone", "").upper().strip("M") == m).lower() for m in "1234"}
    for m, name, pat in (("1", "the signed grant agreement", r"agreement|sga"), ("1", "a dedicated bank account", r"bank"),
                         ("1", "DTI or SEC registration", r"dti|sec\b"), ("2", "the problem statement", r"problem statement"),
                         ("2", "the target user profile", r"user profile|persona"), ("2", "the discovery and validation plan", r"plan"),
                         ("3", "the customer discovery report", r"discovery report"), ("3", "technical blueprints", r"blueprint|architecture"),
                         ("3", "UI/UX mock-ups or prototype design", r"mock-?up|prototype design|ui/ux"),
                         ("4", "the live prototype demo", r"demo"), ("4", "the competitive analysis", r"competiti"),
                         ("4", "the basic business plan", r"business plan"), ("4", "the fund utilization report", r"utili[sz]ation"),
                         ("4", "the roadmap", r"roadmap")):
        if text[m] and not re.search(pat, text[m]):
            r.fail(f"Milestone {m} does not mention {name}, which DICT requires for Track A.")


def category(r, w, x):
    c = num(x.get("category"))
    if c not in CATEGORIES:
        r.fail(f"{w}: category must be a number from 1 to 6.")
    return c


def c_53(v, r, data, _):
    unique(r, data, "resource_id")
    acts = {x.get("activity_id") for x in v.csv("5.2-milestones.csv")}
    used = set()
    for x in data:
        w = x.get("resource_id") or "A row"
        if need(r, w, x, "resource_id", "activity_id", "category", "item", "qty", "unit", "purpose"):
            category(r, w, x)
            if not (num(x["qty"]) or 0) > 0:
                r.fail(f"{w}: qty must be a number above zero.")
            for a in re.split(r"[;,\s]+", x["activity_id"]):
                used.add(a)
                if a not in acts:
                    r.fail(f"{w}: activity '{a}' is not in 5.2.")
    for a in sorted(acts - used - {None, ""}):
        r.warn(f"Activity {a} uses no resources. That is fine if it costs nothing.")
    if not data:
        r.fail("List the people, tools and materials.")


def c_54(v, r, data, _):
    unique(r, data, "rate_id")
    res = {x.get("resource_id") for x in v.csv("5.3-resources.csv")}
    have = set()
    for x in data:
        w = x.get("rate_id") or "A row"
        if need(r, w, x, "rate_id", "resource_id", "basis", "supplier", "unit", "unit_price"):
            have.add(x["resource_id"])
            if x["resource_id"] not in res:
                r.fail(f"{w}: resource '{x['resource_id']}' is not in 5.3.")
            if not (num(x["unit_price"]) or 0) > 0:
                r.fail(f"{w}: unit_price must be a number above zero.")
            source_ok(r, w, x)
            src = x.get("source", "")
            if src and not src.lower().startswith("http") and not (v.path(src).exists() or v.path("quotes/" + src).exists()):
                r.fail(f"{w}: the file '{src}' is not in quotes/.")
            elif src.lower().startswith("http"):
                r.warn(f"{w}: save the page as a PDF in quotes/, because prices change.")
    for x in sorted(res - have - {None, ""}):
        r.fail(f"Resource {x} has no rate yet.")
    if not data:
        r.fail("Give a rate for every resource.")


def budget_sums(data):
    return [sum(num(x.get(f"m{i}")) or 0 for x in data) for i in (1, 2, 3, 4)]


def c_55(v, r, data, _):
    unique(r, data, "line_id")
    rates = {x.get("rate_id"): x for x in v.csv("5.4-rates.csv")}
    res = {x.get("resource_id"): x for x in v.csv("5.3-resources.csv")}
    planned = {}
    for x in data:
        w = x.get("line_id") or "A row"
        if not need(r, w, x, "line_id", "resource_id", "rate_id", "category", "item", "qty", "unit", "unit_cost"):
            continue
        cat = category(r, w, x)
        q, u = num(x["qty"]), num(x["unit_cost"])
        if q is None or u is None:
            r.fail(f"{w}: qty and unit_cost must be numbers.")
            continue
        ms = [num(x.get(f"m{i}")) if x.get(f"m{i}") else 0 for i in (1, 2, 3, 4)]
        if None in ms or min(ms) < 0:
            r.fail(f"{w}: m1 to m4 must be amounts in pesos.")
            continue
        if abs(sum(ms) - q * u) > .5:
            r.fail(f"{w}: {q:g} × {u:,.2f} is {money(q*u)}, but m1 to m4 add up to {money(sum(ms))}.")
        a = rates.get(x["rate_id"])
        if not a:
            r.fail(f"{w}: rate '{x['rate_id']}' is not in 5.4.")
        else:
            if num(a.get("unit_price")) is not None and u > num(a["unit_price"]) + .005:
                r.fail(f"{w}: unit cost {money(u)} is above the saved rate of {money(num(a['unit_price']))}.")
            if a.get("resource_id") != x["resource_id"]:
                r.fail(f"{w}: rate {x['rate_id']} is for another resource.")
        b = res.get(x["resource_id"])
        if not b:
            r.fail(f"{w}: resource '{x['resource_id']}' is not in 5.3.")
        else:
            planned[x["resource_id"]] = planned.get(x["resource_id"], 0) + q
            if num(b.get("category")) != cat:
                r.fail(f"{w}: the category differs from 5.3.")
    for k, q in planned.items():
        if num(res[k].get("qty")) != q:
            r.fail(f"{k}: the budget buys {q:g}, but 5.3 plans {res[k].get('qty')}.")
    for k in sorted(set(res) - {x.get("resource_id") for x in data} - {None, ""}):
        r.warn(f"Resource {k} is not in the budget. Say in 5.7 who pays for it.")
    m = budget_sums(data)
    total = sum(m)
    if not data or total <= 0:
        r.fail("The budget is empty.")
        return
    if total > CAP:
        r.fail(f"The total is {money(total)}, which is {money(total-CAP)} over the Track A ceiling of {money(CAP)}.")
    if total % 4:
        r.warn(f"The total {money(total)} does not split into four equal whole-peso tranches.")
    run = 0
    for i, x in enumerate(m, 1):
        run += x
        if run > total * i / 4 + .5:
            r.warn(f"By milestone {i} you plan to spend {money(run)}, but only {money(total*i/4)} will have been released. Move costs later or say who covers the gap.")
    misc = sum((num(x.get("qty")) or 0) * (num(x.get("unit_cost")) or 0) for x in data if num(x.get("category")) == 6)
    if misc > total * .1:
        r.warn(f"Miscellaneous is {misc/total:.0%} of the budget. Name those costs where you can.")


def tranche_rows(v):
    data = v.csv("5.5-budget.csv")
    total = round(sum(budget_sums(data)))
    each = total // 4
    amounts = [each, each, each, total - 3 * each]
    out = []
    for i, amt in enumerate(amounts, 1):
        acts = [x for x in v.csv("5.2-milestones.csv") if x.get("milestone", "").upper().strip("M") == str(i)]
        ends = [num(x.get("month_end")) for x in acts if num(x.get("month_end"))]
        out.append([i, 25, amt, int(max(ends)) if ends else "", "; ".join(x.get("deliverable", "") for x in acts)])
    return out


def c_56(v, r, data, _):
    want = [[str(c) for c in x] for x in tranche_rows(v)]
    got = [[x.get(c, "") for c in ("tranche", "percent", "amount", "month_due", "milestone_and_deliverables")] for x in data]
    if len(got) != 4:
        r.fail("There must be four tranches. Run: python3 sgf.py tranches")
        return
    for a, b in zip(want, got):
        if num(b[1]) != 25 or num(b[2]) != num(a[2]):
            r.fail(f"Tranche {a[0]} should be 25% and {money(num(a[2]))}. Run: python3 sgf.py tranches")
        if b[3] != a[3] or not b[4]:
            r.fail(f"Tranche {a[0]}: the month or deliverables do not match 5.2. Run: python3 sgf.py tranches")


def c_57(v, r, t, s):
    ids = {x["line_id"] for x in v.csv("5.5-budget.csv") if x.get("line_id")}
    for i in sorted(ids):
        if not re.search(rf"\b{re.escape(i)}\b", t):
            r.fail(f"Budget line {i} is not justified.")
    for i in sorted(set(re.findall(r"\bB\d+\b", t)) - ids):
        r.fail(f"{i} is justified but is not in the budget.")


def c_58(v, r, t, s): check_citations(v, t, r)


CHECKS = {"2.1": c_21, "2.2": c_22, "2.3": c_23, "2.4": c_24, "2.5": c_25, "2.6": c_26, "2.7": c_27, "2.8": c_28, "2.9": c_29,
          "2.10": c_210, "2.11": c_211, "2.12": c_212, "2.13": lambda *a: None, "3.1": c_31, "3.2": c_32, "3.3": c_33, "4.1": c_41, "4.2": c_42,
          "4.3": c_43, "4.4": c_44, "4.5": c_45, "4.6": c_46, "5.1": c_51, "5.2": c_52, "5.3": c_53, "5.4": c_54, "5.5": c_55,
          "5.6": c_56, "5.7": c_57, "5.8": c_58}


def check_setup(v):
    r = Report()
    i = v.info
    if not i.get("venture"):
        r.fail("venture.json: fill in venture.")
    if i.get("track") != "A":
        r.fail("venture.json: this agent covers Track A only. Tracks B and C need different documents.")
    team = i.get("team") or []
    for k in ("Lead", "Product", "Operations"):
        if not any(k in (m.get("roles") or []) and m.get("name") for m in team if isinstance(m, dict)):
            r.fail(f"venture.json: name the {k}. One person can hold more than one role.")
    if i.get("eligibility_checked") is not True:
        r.fail("venture.json: read 'Who can apply' in reference/dict-rules.md, then set eligibility_checked to true.")
    return r


def check(v, sid):
    if sid in v.cache:
        return v.cache[sid]
    if sid == "setup":
        v.cache[sid] = check_setup(v)
        return v.cache[sid]
    step = STEPS[sid]
    p = v.path(step["file"])
    r = Report()
    if p.exists():
        text = read_text(p)
        if "[FILL" in text:
            r.fail(f"{text.count('[FILL')} [FILL] gap(s) left.")
        if PII.search(text) and sid.startswith("2"):
            r.fail("It holds an email address or phone number. Keep contact details in private/contacts.csv.")
        if p.suffix == ".csv":
            data, head = rows(p)
            want = rows(template_for(step))[1]
            miss = [h for h in want if h not in head]
            if miss:
                r.fail("Missing column(s): " + ", ".join(miss))
            else:
                for n, x in enumerate(data, 2):
                    if x.get("_extra"):
                        r.fail(f"Row {n} has too many cells. Put quotation marks around text that has a comma in it.")
                CHECKS[sid](v, r, data, None)
        elif p.suffix == ".md":
            t, s = check_md(v, step, r)
            CHECKS[sid](v, r, t, s)
            if sid in ("2.11", "2.12", "2.13"):
                check_citations(v, t, r)
        else:
            CHECKS[sid](v, r, text, None)
    else:
        r.fail("Not started.")
    v.cache[sid] = r
    return r


# ---------- approvals ----------
def approvals(v):
    p = v.path("approvals.json")
    return json.loads(read_text(p)) if p.exists() else {}


def lock_hash(v, step):
    h = hashlib.sha256()
    for name in step["gate"]["locks"]:
        p = v.path(name)
        for f in sorted(p.glob("*.md")) if name.endswith("/") else [p]:
            if f.exists():
                h.update(f.name.encode() + b"\0" + read_text(f).replace("\r\n", "\n").encode() + b"\0")
    return h.hexdigest()


def state(v, sid):
    if sid == "setup":
        return "ready" if not check(v, sid).fails else "draft"
    step = STEPS[sid]
    if not v.path(step["file"]).exists():
        return "to do"
    if check(v, sid).fails:
        return "draft"
    if "gate" not in step:
        return "ready"
    a = approvals(v).get(sid)
    if not a:
        return "needs approval"
    return "approved" if a["hash"] == lock_hash(v, step) else "changed since approval"


def finished(v, sid):
    return state(v, sid) in ("ready", "approved")


def blockers(v, sid):
    """Unfinished prerequisites, followed all the way back so a later change upstream shows up."""
    out, seen, todo = [], set(), list(STEPS[sid]["needs"])
    while todo:
        x = todo.pop(0)
        if x in seen:
            continue
        seen.add(x)
        if not finished(v, x):
            out.append(x)
        if x != "setup":
            todo += STEPS[x]["needs"]
    return out


# ---------- commands ----------
def cmd_new(a):
    slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-") or "venture"
    d = HOME / slug
    if d.exists():
        raise Stop(f"{d} already exists.")
    for x in ("notes", "private", "quotes"):
        (d / x).mkdir(parents=True)
    write_csv(d / "private" / "contacts.csv", ["code", "name", "contact", "consent_form"], [])
    (d / "venture.json").write_text(json.dumps({
        "venture": a.name, "track": "A", "applicant": "", "registered": False, "eligibility_checked": False,
        "team": [{"name": "", "roles": ["Lead"]}, {"name": "", "roles": ["Product"]}, {"name": "", "roles": ["Operations"]}],
        "interviews_planned": 5, "deadline": a.deadline}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Created {d}\nNext: fill in venture.json, then run: python3 sgf.py next")


def cmd_status(a):
    v = V(find_venture(a.venture))
    print(f"{v.info.get('venture')} — Track {v.info.get('track')}")
    try:
        end = dt.datetime.fromisoformat(v.info.get("deadline") or "")
        now = dt.datetime.now(end.tzinfo)
        left = (end - now).total_seconds() / 3600
        print(f"Deadline {end:%a %d %b %Y, %H:%M}: " + (f"{left/24:.1f} days left" if left > 0 else "passed"))
    except ValueError:
        pass
    print(f"\nSetup: {state(v,'setup')}")
    done = 0
    for ph, name in PLAN["phases"].items():
        ids = [i for i in STEPS if i.split(".")[0] == ph]
        print(f"\n{ph}. {name}")
        for i in ids:
            st = state(v, i)
            b = blockers(v, i)
            done += finished(v, i) and not b
            extra = f"  (waits for {', '.join(b[:3])}{' …' if len(b) > 3 else ''})" if b else ""
            print(f"  {i:<5} {st:<23} {STEPS[i]['name']}{extra}")
    left = sum(s["hours"] for i, s in STEPS.items() if not finished(v, i))
    print(f"\n{done} of {len(STEPS)} steps finished; about {left:g} working hours left.")


def cmd_next(a):
    v = V(find_venture(a.venture))
    if not finished(v, "setup"):
        print("setup  Fill in venture.json")
        for m in check(v, "setup").fails:
            print("   -", m)
        return
    ready = [i for i in STEPS if not finished(v, i) and not blockers(v, i)]
    if not ready:
        print("Steps 2 to 5 are finished. Run: python3 sgf.py pack")
    for i in ready:
        s = STEPS[i]
        print(f"{i:<5} {s['name']}  [{s['role']}, about {s['hours']:g} h, {state(v,i)}]\n      Done when: {s['done']}\n      File: {s['file']}   Skill: {s['skill']}")


def cmd_start(a):
    v = V(find_venture(a.venture))
    step = get_step(a.step)
    b = blockers(v, step["id"])
    if b and not a.early:
        raise Stop(f"{step['id']} waits for {', '.join(b)}. To draft it anyway, add --early.")
    p = v.path(step["file"])
    if p.exists():
        print(f"{p} already exists; nothing was overwritten.")
    else:
        shutil.copyfile(template_for(step), p)
        print(f"Created {p}")


def cmd_note(a):
    v = V(find_venture(a.venture))
    if not re.fullmatch(r"P\d{2,3}", a.code):
        raise Stop("Use a code such as P01, never a name.")
    p = v.path("notes") / f"{a.code}.md"
    if p.exists():
        raise Stop(f"{p} already exists; nothing was overwritten.")
    p.write_text(read_text(TPL / "notes.md").replace("CODE", a.code), encoding="utf-8")
    print(f"Created {p}")


def get_step(i):
    if i not in STEPS:
        raise Stop(f"No step '{i}'. Steps run from 2.1 to 5.8.")
    return STEPS[i]


def cmd_check(a):
    v = V(find_venture(a.venture))
    ids = [get_step(a.step)["id"]] if a.step else [i for i in STEPS if v.path(STEPS[i]["file"]).exists()]
    bad = 0
    if not ids:
        print("Nothing to check yet. Run: python3 sgf.py next")
    for i in ids:
        r = check(v, i)
        bad += bool(r.fails)
        print(f"{i:<5} {state(v, i).upper():<23} {STEPS[i]['name']}")
        for m in r.fails:
            print("   FIX  ", m)
        for m in r.warns:
            print("   LOOK ", m)
    return 1 if bad else 0


def cmd_evidence(a):
    v = V(find_venture(a.venture))
    vs = verdicts(v)
    if not vs:
        raise Stop("Write 2.4-assumptions.csv first.")
    print("| Assumption | Supports | Contradicts | Unclear | Verdict |\n| --- | --- | --- | --- | --- |")
    for x, text, n, ver, _, _ in vs:
        print(f"| {x}: {text} | {n['supports']} | {n['contradicts']} | {n['unclear']} | {ver} |")
    print(f"\n{vs[0][4]} interviews logged; the design calls for {vs[0][5]:g}." if vs[0][5] else "")


def cmd_tranches(a):
    v = V(find_venture(a.venture))
    if check(v, "5.5").fails:
        raise Stop("Fix the budget first: python3 sgf.py check 5.5")
    data = tranche_rows(v)
    write_csv(v.path("5.6-tranches.csv"), rows(TPL / "5.6-tranches.csv")[1], data)
    for x in data:
        print(f"Tranche {x[0]}: 25%, {money(x[2])}, month {x[3]}")


def cmd_approve(a):
    v = V(find_venture(a.venture))
    step = get_step(a.step)
    if "gate" not in step:
        raise Stop(f"{step['id']} does not need approval. Steps that do: " + ", ".join(i for i in STEPS if "gate" in STEPS[i]))
    names = {m.get("name", "").strip().lower() for m in v.info.get("team", []) if isinstance(m, dict)} - {""}
    if a.by.strip().lower() not in names:
        raise Stop(f"'{a.by}' is not on the team in venture.json.")
    if check(v, step["id"]).fails:
        raise Stop(f"{step['id']} still has problems. Run: python3 sgf.py check {step['id']}")
    b = blockers(v, step["id"])
    if b:
        raise Stop(f"Finish {', '.join(b)} first.")
    print(f"{step['id']} {step['name']}\n{a.by} confirms: \"{step['gate']['statement']}\"")
    if not a.yes:
        if not sys.stdin.isatty():
            raise Stop("Nothing was approved. The person named must agree to that statement; then add --yes.")
        if input("Type yes to approve: ").strip().lower() != "yes":
            raise Stop("Nothing was approved.")
    d = approvals(v)
    d[step["id"]] = {"by": a.by, "on": dt.datetime.now().isoformat(timespec="minutes"), "statement": step["gate"]["statement"], "hash": lock_hash(v, step)}
    v.path("approvals.json").write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Approved. If these files change, the approval lapses.")


# ---------- pack ----------
def inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return re.sub(r'(?<!["\w>])(https?://[^\s<]+)', r'<a href="\1">\1</a>', s)


MONEY = r"(₱?[\d,.]+|\d{4}-\d\d-\d\d)$"
NOWRAP = ' class="n"'


def table(head, body):
    return ("<table><thead><tr>" + "".join(f"<th>{inline(str(h))}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td{NOWRAP if re.match(MONEY, str(c)) else str()}>{inline(str(c))}</td>" for c in r) + "</tr>" for r in body) + "</tbody></table>")


def md_html(text):
    out, para, items, tab = [], [], [], []
    kind = "ul"

    def flush():
        nonlocal para, items, tab
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
        if items:
            out.append(f"<{kind}>" + "".join(f"<li>{inline(i)}</li>" for i in items) + f"</{kind}>")
        if tab:
            cells = [[c.strip() for c in l.strip().strip("|").split("|")] for l in tab]
            out.append(table(cells[0], [c for c in cells[1:] if not all(re.fullmatch(r":?-+:?", x) for x in c)]))
        para, items, tab = [], [], []
    for l in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        h, b = re.match(r"(#{1,4})\s+(.+)", l), re.match(r"\s*([-*]|\d+[.)])\s+(.+)", l)
        if h:
            flush()
            n = len(h.group(1)) + 1
            out.append(f"<h{n}>{inline(h.group(2))}</h{n}>")
        elif l.lstrip().startswith("|"):
            if para or items:
                flush()
            tab.append(l)
        elif b:
            k = "ul" if b.group(1) in "-*" else "ol"
            if para or tab or (items and k != kind):
                flush()
            kind = k
            items.append(b.group(2))
        elif not l.strip():
            flush()
        elif items:
            items[-1] += " " + l.strip()
        else:
            if tab:
                flush()
            para.append(l.strip())
    flush()
    return "\n".join(out)


LABEL = {"interview-register.csv": ["code", "date", "mode", "segment_fit", "has_problem", "workaround_today", "key_quote", "A1", "A2", "A3"]}
CSS = """@page{size:A4;margin:18mm}body{font:11pt/1.45 Arial,sans-serif;color:#111;max-width:190mm;margin:auto;padding:12px}
section.doc{break-before:page}section.doc:first-of-type{break-before:auto}h1{font-size:20pt}h2{font-size:15pt}h3{font-size:12pt;margin-bottom:4px}
table{border-collapse:collapse;width:100%;margin:10px 0;font-size:9.5pt}th,td{border:1px solid #999;padding:5px;text-align:left;vertical-align:top;overflow-wrap:break-word}td.n{white-space:nowrap}td a{overflow-wrap:anywhere}
th{background:#eee}tr{break-inside:avoid}.flow{display:flex;flex-direction:column;align-items:flex-start}.flow div{border:1px solid #333;border-radius:6px;padding:8px 12px;width:75%}
.flow span{padding-left:40px}"""


def doc_html(v, sid):
    step = STEPS[sid]
    p = v.path(step["file"])
    if p.suffix == ".md":
        return md_html(read_text(p))
    data, head = rows(p)
    h = LABEL.get(p.name, head)
    if sid == "4.1":
        return "<h2>User flow</h2>" + '<div class="flow">' + "<span>↓</span>".join(
            f"<div><strong>{html.escape(x['step'])}. {html.escape(x['actor'])}</strong>: {html.escape(x['action'])}<br><small>Screen: {html.escape(x['screen'])} · If it fails: {html.escape(x['if_it_fails'])}</small></div>" for x in data) + "</div>"
    title = {"2.10": "Customer interview register", "4.5": "What the evidence changed"}.get(sid, step["name"])
    return f"<h2>{html.escape(title)}</h2>" + table([c.replace("_", " ").capitalize() for c in h], [[x.get(c, "") for c in h] for x in data])


def page(title, body):
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>{CSS}</style></head><body>{body}</body></html>'


def cmd_pack(a):
    v = V(find_venture(a.venture))
    open_ = [i for i in STEPS if not finished(v, i)]
    if open_ and not a.draft:
        raise Stop(f"{len(open_)} step(s) are not finished: {', '.join(open_)}.\nTo see a marked draft anyway, add --draft.")
    n_int = len(v.csv("interview-register.csv"))
    have = lambda i: v.path(STEPS[i]["file"]).exists()
    out = v.path("pack")
    out.mkdir(exist_ok=True)
    name = v.info.get("venture", "")
    mark = "<p><strong>DRAFT. Not ready to submit. Unfinished: " + ", ".join(open_) + ".</strong></p>" if open_ else ""
    order = ["2.13", "2.12", "3.3", "2.11", "2.10", "2.5", "3.1", "3.2", "4.1", "4.2", "4.5", "4.6", "5.1", "5.2"]
    ev = f"<h1>{html.escape(name)}: Track A stage proof</h1>{mark}<p>Interviews use participant codes. Names and contact details are kept privately by the team.</p>"
    ev += "".join(f'<section class="doc">{doc_html(v,i)}</section>' for i in order if have(i))
    (out / "stage-proof.html").write_text(page(f"{name} stage proof", ev), encoding="utf-8")
    p = f"<h1>{html.escape(name)}: text for the DICT Track A proposal</h1>{mark}<p>Copy each part into the same section of DICT's template 4.1.</p>"
    if have("5.8"):
        p += "<h2>Justification for applying for Track A</h2>" + md_html("\n".join(read_text(v.path(STEPS["5.8"]["file"])).splitlines()[1:]))
    p += "<h2>Supporting documentation and stage proof</h2>" + table(["Document / asset type", "Description and attachment", "Stage indicator"], [
        ["Current stage", "Concept note; business model canvas; value proposition canvas; problem validation report (stage-proof PDF)", f"Idea, with {n_int} interviews completed"],
        ["Technical / design proof", "User flow (stage-proof PDF); wireframes; clickable mock-up", "Design and mock-up; no working product yet"],
        ["Market user discovery", f"{n_int} customer interviews; needs assessment (stage-proof PDF)", f"{n_int} of {v.planned} planned interviews completed"]])
    b = v.csv("5.5-budget.csv")
    total = sum(budget_sums(b))
    p += f"<h2>Proposed fund utilization</h2>" + table(["Startup name", "Total grant requested", "Implementation period"], [[name, money(total), f"{MONTHS} months"]])
    p += "<h3>I. Tranche release and milestones</h3>" + table(["Tranche", "Percentage", "Amount", "Target completion", "Milestone and deliverables"],
        [[x["tranche"], x["percent"] + "%", money(num(x["amount"]) or 0), "Month " + x["month_due"], x["milestone_and_deliverables"]] for x in v.csv("5.6-tranches.csv")] + [["Total", "100%", money(total), "", ""]])
    lines = []
    for c, label in CATEGORIES.items():
        m = budget_sums([x for x in b if num(x.get("category")) == c])
        lines.append([f"{c}. {label}"] + [money(x) for x in m] + [money(sum(m))])
    lines.append(["TOTAL PROPOSED BUDGET"] + [money(x) for x in budget_sums(b)] + [money(total)])
    p += "<h3>II. Line-item budget</h3>" + table(["Expense category", "Milestone 1", "Milestone 2", "Milestone 3", "Milestone 4", "Total"], lines)
    p += "<h3>Budget lines</h3>" + table(["Line", "Item", "Quantity", "Unit cost", "Total"], [[x["line_id"], x["item"], f"{x['qty']} {x['unit']}", money(num(x["unit_cost"]) or 0), money(sum(budget_sums([x])))] for x in b])
    if have("5.7"):
        p += "<h3>III. Narrative justification of expenditures</h3>" + md_html("\n".join(read_text(v.path(STEPS["5.7"]["file"])).splitlines()[1:]))
    (out / "proposal-text.html").write_text(page(f"{name} proposal text", p), encoding="utf-8")
    for i in ("4.3", "4.4"):
        if have(i):
            shutil.copyfile(v.path(STEPS[i]["file"]), out / STEPS[i]["file"].split("-", 1)[1])
    print(f"Wrote {out}")
    for f in sorted(out.iterdir()):
        print("  ", f.name)
    print("Open each file in a browser and print it to PDF. A person must read it before it goes to DICT.")


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="sgf.py", description="Steps 2 to 5 of a DICT SGF Track A application.")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="command")

    def add(name, fn, help_, step=None):
        q = sub.add_parser(name, help=help_)
        q.set_defaults(fn=fn)
        if step:
            q.add_argument("step", nargs="?" if step == "optional" else None, help="for example 2.4")
        if name != "new":
            q.add_argument("--venture", help="folder name, if there is more than one")
        return q
    q = add("new", cmd_new, "start a venture")
    q.add_argument("name")
    q.add_argument("--deadline", default="2027-01-04T23:59+08:00", help="default: %(default)s")
    add("status", cmd_status, "show every step")
    add("next", cmd_next, "show what can be worked on now")
    add("start", cmd_start, "copy the blank template for a step", True).add_argument("--early", action="store_true", help="draft before its prerequisites are finished")
    add("note", cmd_note, "create a blank interview note").add_argument("code", help="for example P01")
    add("check", cmd_check, "check one step, or everything", "optional")
    add("evidence", cmd_evidence, "count the interview register against the stop results")
    add("tranches", cmd_tranches, "write the tranche table from the budget")
    q = add("approve", cmd_approve, "record a person's approval", True)
    q.add_argument("--by", required=True, help="name of the team member approving")
    q.add_argument("--yes", action="store_true", help="the person has agreed to the statement")
    add("pack", cmd_pack, "build the files for the proposal").add_argument("--draft", action="store_true", help="build even if steps are unfinished")
    a = ap.parse_args(argv)
    try:
        return a.fn(a) or 0
    except Stop as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except BrokenPipeError:  # output cut short, for example by "| head"
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
