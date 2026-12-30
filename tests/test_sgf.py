"""Builds a made-up venture in a temporary folder, then breaks it in specific ways.

Everything here is test data. None of it describes a real person or venture.
"""
import contextlib, csv, datetime as dt, io, json, os, re, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import sgf

TODAY = dt.date.today().isoformat()
SAID = "TEST DATA. I wrote it on paper and lost the page again number {n}. " + "It took the whole afternoon to fix the list and call people back about it. " * 6


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = sgf.main(list(args))
    return code, out.getvalue() + err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        sgf.HOME = Path(self.tmp.name)
        self.assertEqual(run("new", "Test Venture")[0], 0)
        self.d = sgf.HOME / "test-venture"
        i = json.loads((self.d / "venture.json").read_text(encoding="utf-8"))
        i["eligibility_checked"] = True
        for m, n in zip(i["team"], ("Tess", "Pat", "Olive")):
            m["name"] = n
        self.save(i)

    def tearDown(self):
        self.tmp.cleanup()

    def save(self, i):
        (self.d / "venture.json").write_text(json.dumps(i), encoding="utf-8")

    def table(self, name, *data):
        head = sgf.rows(sgf.TPL / name)[1]
        for x in data:
            self.assertEqual(len(x), len(head), (name, x))
        sgf.write_csv(self.d / name, head, data)

    def md(self, sid, **over):
        s = sgf.STEPS[sid]
        t = f"# {s['name']}\n\n"
        for h in s["headings"]:
            t += f"## {h}\n\n{self.body(over, h)}\n\n"
        (self.d / s["file"]).write_text(t, encoding="utf-8")

    @staticmethod
    def body(over, h):
        key = re.sub("[^a-z]+", "_", h.lower()).strip("_")
        return over.get(key, "Plain test text goes here.")

    def edit(self, name, a, b):
        p = self.d / name
        t = sgf.read_text(p)
        self.assertIn(a, t)
        p.write_text(t.replace(a, b, 1), encoding="utf-8")

    def ok(self, sid):
        r = sgf.check(sgf.V(self.d), sid)
        self.assertEqual(r.fails, [], sid)
        return r

    def bad(self, sid, words):
        r = sgf.check(sgf.V(self.d), sid)
        self.assertTrue(any(words in m for m in r.fails), (sid, words, r.fails))

    def approve(self, sid):
        code, out = run("approve", sid, "--by", "Tess", "--yes")
        self.assertEqual(code, 0, out)

    # ----- a complete venture -----
    def discovery(self, answers="supports supports supports supports unclear".split()):
        self.md("2.1")
        b = "- A test line [assumption]"
        canvas = {k: b for k in ("customer_jobs", "pains", "gains", "products_and_services", "pain_relievers", "gain_creators")}
        self.md("2.2", **canvas)
        self.md("2.3", **{"j": "When it rains, I want to know, so I can plan."})
        self.table("2.4-assumptions.csv", *[[f"A{n}", "Belief", "Matters", "Stops if few", 1, 4, 5] for n in (1, 2, 3)])
        self.md("2.5", success_threshold="A1, A2 and A3: 4 of 5", stop_result="A1, A2 and A3: 1 of 5")
        self.approve("2.5")
        self.md("2.6", questions="\n".join(f"{n}. Tell me about it" for n in range(1, 7)))
        self.table("2.7-outreach.csv", *[[f"P{n:02}", "yes", "SMS", TODAY, "yes"] for n in range(1, 16)])
        self.table("2.8-bookings.csv", *[[f"P{n:02}", "yes", TODAY, "10:00", "phone", "Tess"] for n in range(1, 6)])
        reg = []
        for n, a in enumerate(answers, 1):
            run("note", f"P{n:02}")
            (self.d / "notes" / f"P{n:02}.md").write_text(f"# Interview P{n:02}\n\n" + SAID.format(n=n), encoding="utf-8")
            reg.append([f"P{n:02}", TODAY, "phone", "Tess", "yes", "yes", "yes", "paper", f"lost the page again number {n}", f"notes/P{n:02}.md", a, "supports", "supports"])
        self.table("interview-register.csv", *reg)

    def report(self):
        rows = "| Assumption | Supports | Contradicts | Unclear | Verdict |\n| --- | --- | --- | --- | --- |\n" + "\n".join(
            f"| {a} | {n['supports']} | {n['contradicts']} | {n['unclear']} | {ver} |" for a, _, n, ver, *_ in sgf.verdicts(sgf.V(self.d)))
        self.md("2.11", results_against_the_stop_results=rows, persona="Keeps paper lists (P01, P02).", needs_assessment="Not losing the list (P01).",
                what_people_said="P01: “lost the page again number 1”")

    def everything(self):
        self.discovery()
        self.approve("2.10")
        self.report()
        c = {k: "- A test line (P01)" for k in ("customer_jobs", "pains", "gains", "products_and_services", "pain_relievers", "gain_creators")}
        self.md("2.12", **c)
        self.approve("2.12")
        self.md("2.13")
        src = ["https://example.com", TODAY]
        self.table("3.1-competitors.csv", *[[f"Alt {n}", "direct", "many", "cheap", "slow", "₱100"] + src for n in range(4)], ["Nothing", "doing nothing", "most", "free", "loses lists", "0", "", ""])
        self.table("3.2-market-size.csv", ["TAM", "10,000", 1000, 10000000, "count", "price"] + src, ["SAM", 1000, 1000, 1000000, "count", "price"] + src, ["SOM", 100, 1000, 100000, "count", "price"] + src)
        self.md("3.3")
        ids = ["start", "list", "done"]
        self.table("4.1-user-flow.csv", [1, "User", "opens", "start", 2, "retry"], [2, "User", "adds", "list", 3, "retry"], [3, "App", "saves", "list", 4, "keeps a copy"], [4, "User", "sees", "done", "end", "retry"])
        self.table("4.2-features.csv", ["List", "J1", "list", "yes", "needed"])
        for f in ("4.3-wireframes.html", "4.4-mockup.html"):
            body = "".join(f'<section class="screen" id="{x}"><h2>{x}</h2><a href="#{ids[(n+1)%3]}">Next</a></section>' for n, x in enumerate(ids))
            t = sgf.read_text(sgf.TPL / f)
            t = re.sub(r"<main.*</main>", f'<main class="board">{body}</main>', t, flags=re.S).replace("[FILL: Venture]", "Test")
            (self.d / f).write_text(t, encoding="utf-8")
        self.table("4.5-evidence-changes.csv", ["List", "Pages get lost", "P01; P02", "Keeps a copy", "done"])
        self.approve("4.5")
        self.table("4.6-build-plan.csv", *[[f"S{n}", n, n + 1, "work", "Pat", "laptop", "part", "validation" if n == 2 else ""] for n in range(1, 5)])
        self.md("5.1", schedule_by_month="| Month | Activity | Output |\n| --- | --- | --- |\n" + "\n".join(f"| {n} | Test | Notes |" for n in range(1, 7)), success_measures="Go at 12 of 20, stop at 5 of 20.")
        A = [("M1.1", 1, 1, 1, "Sign the grant agreement and open a bank account", "Signed SGA; bank account"), ("M1.2", 1, 1, 1, "Register with DTI", "DTI certificate"),
             ("M2.1", 2, 2, 2, "Final problem statement", "Problem statement; target user profile"), ("M2.2", 2, 2, 2, "Write the validation plan", "Discovery plan"),
             ("M3.1", 3, 3, 4, "Interviews", "Customer discovery report"), ("M3.2", 3, 3, 4, "Design", "Technical blueprints; UI/UX mock-ups"),
             ("M4.1", 4, 5, 6, "Build and demo", "Live prototype demo; roadmap"), ("M4.2", 4, 6, 6, "Close", "Competitive analysis; basic business plan; fund utilization report")]
        self.table("5.2-milestones.csv", *[list(a) + ["file"] for a in A])
        self.table("5.3-resources.csv", ["R1", "M3.1; M3.2; M4.1", 1, "Developer", 100, "day", "build"], ["R2", "M3.1", 2, "Participant fee", 20, "person", "thanks"])
        self.table("5.4-rates.csv", ["Q1", "R1", "published", "Site", "day", 1000, "q.pdf", TODAY], ["Q2", "R2", "published", "Site", "person", 200, "q.pdf", TODAY])
        (self.d / "quotes" / "q.pdf").write_bytes(b"x")
        self.table("5.5-budget.csv", ["B1", "R1", "Q1", 1, "Developer", 100, "day", 1000, 25000, 25000, 25000, 25000], ["B2", "R2", "Q2", 2, "Participant fee", 20, "person", 200, 0, 1000, 2000, 1000])
        self.assertEqual(run("tranches")[0], 0)
        self.approve("5.6")
        self.md("5.7", personnel_technical_services="B1 pays the developer.", validation_customer_discovery_activities="B2 thanks participants.")
        self.md("5.8")


class Whole(Base):
    def test_complete_venture_packs(self):
        self.everything()
        for s in sgf.STEPS:
            self.ok(s)
        code, out = run("status")
        self.assertIn("30 of 30 steps finished", out)
        code, out = run("pack")
        self.assertEqual(code, 0, out)
        t = (self.d / "pack" / "proposal-text.html").read_text(encoding="utf-8")
        self.assertIn("₱104,000", t)
        self.assertIn("₱26,000", t)
        self.assertNotIn("DRAFT", t)

    def test_blank_templates_all_fail(self):
        for s, step in sgf.STEPS.items():
            p = self.d / step["file"]
            p.write_text(sgf.read_text(sgf.template_for(step)), encoding="utf-8")
            self.assertTrue(sgf.check(sgf.V(self.d), s).fails, s)


class Evidence(Base):
    def test_invented_quote_is_caught(self):
        self.discovery(); self.report()
        self.edit("2.11-validation-report.md", "lost the page again number 1", "I would pay a thousand pesos today")
        self.bad("2.11", "not in notes/ word for word")

    def test_register_quote_must_be_in_notes(self):
        self.discovery()
        self.edit("interview-register.csv", "again number 1", "and cried")
        self.bad("2.10", "key_quote is not in the notes")

    def test_row_without_notes(self):
        self.discovery()
        (self.d / "notes" / "P03.md").unlink()
        self.bad("2.10", "was not found in notes/")

    def test_future_interview(self):
        self.discovery()
        self.edit("interview-register.csv", TODAY, "2099-01-01")
        self.bad("2.10", "in the future")

    def test_no_consent(self):
        self.discovery()
        self.edit("interview-register.csv", "Tess,yes,yes", "Tess,yes,no")
        self.bad("2.10", "no consent")

    def test_phone_number_in_notes(self):
        self.discovery()
        with open(self.d / "notes" / "P01.md", "a", encoding="utf-8") as f:
            f.write("Call 0917 123 4567")
        self.bad("2.10", "phone number")

    def test_unknown_participant(self):
        self.discovery(); self.report()
        self.edit("2.11-validation-report.md", "P02", "P77")
        self.bad("2.11", "P77 is cited")

    def test_verdicts(self):
        for answers, want in ((["supports"] * 4 + ["unclear"], "GO"), (["supports"] * 3 + ["contradicts"] * 2, "NARROW"), (["supports"] + ["contradicts"] * 4, "STOP"), (["supports"] * 3, "INCOMPLETE")):
            for p in (self.d / "notes").glob("*.md"):
                p.unlink()
            for p in self.d.glob("approvals.json"):
                p.unlink()
            self.discovery(answers)
            self.assertEqual(sgf.verdicts(sgf.V(self.d))[0][3], want)

    def test_report_must_match_register(self):
        self.discovery(["contradicts"] * 5); self.report()
        self.edit("2.11-validation-report.md", "| A1 | 0 | 5 | 0 | STOP |", "| A1 | 5 | 0 | 0 | GO |")
        self.bad("2.11", "the register says STOP")

    def test_fewer_interviews_is_allowed_when_declared(self):
        self.discovery(["supports"] * 3)
        self.bad("2.10", "3 of 5")
        i = json.loads((self.d / "venture.json").read_text(encoding="utf-8")); i["interviews_planned"] = 3; self.save(i)
        self.ok("2.10")

    def test_no_gap_between_stop_and_go(self):
        self.discovery()
        self.edit("2.4-assumptions.csv", ",1,4,5", ",3,4,5")
        self.bad("2.4", "leave a gap")


class Approval(Base):
    def test_change_lapses_and_blocks(self):
        self.discovery()
        v = sgf.V(self.d)
        self.assertEqual(sgf.state(v, "2.5"), "approved")
        self.edit("2.4-assumptions.csv", ",1,4,5", ",0,4,5")
        v = sgf.V(self.d)
        self.assertEqual(sgf.state(v, "2.5"), "changed since approval")
        self.assertIn("2.5", sgf.blockers(v, "2.11"))

    def test_only_team_members(self):
        self.discovery()
        self.assertEqual(run("approve", "2.10", "--by", "Claude", "--yes")[0], 2)

    def test_needs_yes(self):
        self.discovery()
        self.assertEqual(run("approve", "2.10", "--by", "Tess")[0], 2)
        self.assertNotEqual(sgf.state(sgf.V(self.d), "2.10"), "approved")

    def test_blocked_step_does_not_start(self):
        self.assertEqual(run("start", "2.6")[0], 2)


class Money(Base):
    def setUp(self):
        super().setUp(); self.everything()

    def test_over_the_ceiling(self):
        self.edit("5.5-budget.csv", "100,day,1000,25000,25000,25000,25000", "600,day,1000,150000,150000,150000,150000")
        self.bad("5.5", "over the Track A ceiling")

    def test_wrong_sum(self):
        self.edit("5.5-budget.csv", "25000,25000,25000,25000", "25000,25000,25000,20000")
        self.bad("5.5", "add up to")

    def test_cost_above_quote(self):
        self.edit("5.4-rates.csv", ",1000,", ",900,")
        self.bad("5.5", "above the saved rate")

    def test_spending_ahead_warns(self):
        self.edit("5.5-budget.csv", "25000,25000,25000,25000", "100000,0,0,0")
        self.assertTrue(any("will have been released" in m for m in self.ok("5.5").warns))

    def test_budget_change_breaks_tranches(self):
        self.edit("5.6-tranches.csv", "26000", "30000")
        self.bad("5.6", "should be 25%")

    def test_line_not_justified(self):
        self.edit("5.7-cost-justification.md", "B2", "That")
        self.bad("5.7", "B2 is not justified")

    def test_missing_dict_deliverable(self):
        self.edit("5.2-milestones.csv", "fund utilization report", "report")
        self.bad("5.2", "fund utilization report")

    def test_market_arithmetic(self):
        self.edit("3.2-market-size.csv", "10000000", "90000000")
        self.bad("3.2", "not 90,000,000")

    def test_dead_link_in_mockup(self):
        self.edit("4.4-mockup.html", '"#done"', '"#gone"')
        self.bad("4.4", "does not exist")

    def test_excel_windows_file(self):
        p = self.d / "3.1-competitors.csv"
        p.write_bytes(sgf.read_text(p).replace("₱", "P").replace("cheap", "caf\u00e9").encode("cp1252"))
        self.ok("3.1")

    def test_unquoted_comma(self):
        with open(self.d / "4.2-features.csv", "a", encoding="utf-8") as f:
            f.write("Alerts,J1,list,no,helps, a lot\n")
        self.bad("4.2", "too many cells")


if __name__ == "__main__":
    unittest.main()
