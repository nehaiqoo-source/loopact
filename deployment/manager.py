"""Project budgets, provider mandates and two-party delivery records."""

import datetime as dt
import hashlib
import io
import json
import re
import secrets
import zipfile
from skills import clean
from exchange import integer, require, utc_day

# Editable planning assumptions, not observed market rates.
CATALOG = [
    (
        "Landing page",
        r"landing page|website|web site|वेबसाइट",
        8,
        "zip",
        "Responsive landing page with a working contact link",
    ),
    (
        "Logo design",
        r"logos?|लोगो",
        3,
        "png",
        "Transparent logo, minimum 512 by 512 pixels",
    ),
    (
        "Digital marketing",
        r"(?:digital )?marketing|मार्केटिंग",
        5,
        "txt",
        "Launch plan with channels, audience and schedule",
    ),
    (
        "SEO",
        r"seo|search engine optimization",
        4,
        "txt",
        "Search audit and recommended changes",
    ),
    ("Photography", r"photography|product photos?", 4, "jpg", "Edited product photo"),
    ("Copywriting", r"copywriting|sales copy", 3, "txt", "Headline and sales copy"),
    ("Launch video", r"video(?: editing)?", 6, "mp4", "Edited launch video"),
    ("Illustration", r"illustration", 4, "png", "Final illustration"),
    (
        "Mobile app development",
        r"mobile app",
        16,
        "zip",
        "App source and setup instructions",
    ),
    (
        "UI/UX design",
        r"ui/ux|ui design|ux design",
        6,
        "pdf",
        "Screen designs and user flow",
    ),
    ("Podcast editing", r"podcast", 4, "mp3", "Edited episode"),
    ("Content writing", r"blog|content writing", 3, "txt", "Final article"),
]
FORMATS = ("txt", "zip", "png", "jpg", "pdf", "mp4", "mp3")


def short(v, n=220):
    require(
        isinstance(v, str) and 0 < len(v.strip()) <= n, "Enter a short description."
    )
    return v.strip()


def amount(v):
    return integer(v, 0, 10000000, "Amount in rupees")


def hours(v):
    return integer(v, 0, 168, "Hours")


def day(value):
    d = dt.date.fromisoformat(short(value, 10))
    require(
        utc_day() <= d <= utc_day() + dt.timedelta(days=365),
        "Choose a date within the next year.",
    )
    return d.isoformat()


def draft(text):
    text = short(text, 600)

    def number(pattern, default):
        match = re.search(pattern, text, re.I)
        return int(match[1].replace(",", "")) if match else default

    cash = amount(
        number(
            r"(?:₹|rs\.?|inr)\s*([0-9,]+)",
            number(r"([0-9,]+)\s*(?:rupees|inr|rs\b)", 0),
        )
    )
    time = hours(number(r"(\d+)\s*[- ]?(?:hours?|hrs?|ghante|घंटे|h\b)", 0))
    days = integer(number(r"(\d+)\s*[- ]?(?:days?|din|दिन)", 14), 1, 365, "Days")
    tasks = []
    wants = (
        re.split(
            r"\b(?:i (?:can offer|offer|have)|mere paas|mere pass|my budget)\b",
            text,
            flags=re.I,
        )[0]
        or text
    )
    for skill, pattern, effort, fmt, brief in CATALOG:
        if re.search(r"(?<!\w)(?:" + pattern + r")(?!\w)", wants, re.I):
            tasks.append(dict(skill=skill, effort=effort, fmt=fmt, brief=brief))
    offer = re.search(
        r"(?:hours?|hrs?|ghante|घंटे)\s+(?:of |ki )?([^.,!;\n]{2,56})", text, re.I
    )
    trade = ""
    if offer and time:
        try:
            trade = clean(
                re.split(r"\s+(?:in|for|and|ka|ki|kar|de)\s+", offer[1], flags=re.I)[0]
            )
        except ValueError:
            pass
    return dict(
        cash=cash,
        hours=time,
        days=days,
        offer=trade,
        deadline=(utc_day() + dt.timedelta(days=days)).isoformat(),
        tasks=tasks[:8],
    )


def task(row):
    require(
        isinstance(row, dict) and row.get("fmt") in FORMATS, "Choose a file format."
    )
    require(
        not row.get("check") or row["fmt"] in ("txt", "zip"),
        "Choose a text or ZIP file to specify a required phrase or file.",
    )
    return dict(
        id=secrets.token_hex(10),
        skill=clean(row.get("skill")),
        brief=short(row.get("brief")),
        effort=integer(row.get("effort"), 1, 168, "Estimated hours"),
        fmt=row["fmt"],
        status="open",
        check=short(row["check"], 80) if row.get("check") else "",
        files={},
    )


def plan(data):
    rows = data.get("tasks")
    require(isinstance(rows, list) and 1 <= len(rows) <= 8, "Add one to eight tasks.")
    h = hours(data.get("hours"))
    cash = amount(data.get("cash"))
    require(cash or h, "Add a cash or skill budget.")
    return dict(
        id=secrets.token_hex(12),
        title=short(data.get("title"), 80),
        cash=cash,
        hours=h,
        offer=clean(data.get("offer")) if h else "",
        deadline=day(data.get("deadline")),
        rate=integer(data.get("rate"), 1, 100000, "Planning rate"),
        tasks=list(map(task, rows)),
        rev=1,
    )


def service(data):
    cap = hours(data.get("cap"))
    credit = amount(data.get("credit")) if cap else 0
    require(not cap or credit > 0, "Enter the value of one trade hour.")
    require(data.get("fmt") in FORMATS or not cap, "Choose a return format.")
    return dict(
        id=secrets.token_hex(12),
        skill=clean(data.get("skill")),
        fee=integer(data.get("fee"), 1, 10000000, "Fee"),
        cap=cap,
        credit=credit,
        need=clean(data.get("need")) if cap else "",
        days=integer(data.get("days"), 1, 365, "Delivery days"),
        scope=short(data.get("scope")),
        fmt=data["fmt"] if data.get("fmt") in FORMATS else "txt",
    )


def remaining(p):
    held = [t for t in p["tasks"] if t["status"] != "open"]
    return p["cash"] - sum(t["cash"] for t in held), p["hours"] - sum(
        t["hours"] for t in held
    )


def bid(p, t, s):
    if t["skill"].casefold() != s["skill"].casefold():
        return
    cash, h = remaining(p)
    if (dt.date.fromisoformat(p["deadline"]) - utc_day()).days < s["days"]:
        return
    cap = min(h, s["cap"]) if p["offer"].casefold() == s["need"].casefold() else 0
    use = min(cap, (s["fee"] + s["credit"] - 1) // s["credit"]) if cap else 0
    due = max(0, s["fee"] - use * s["credit"])
    if due <= cash:
        return dict(cash=due, hours=use, value=due + use * p["rate"])


def inspect_file(raw, fmt, check, skill):
    require(
        isinstance(raw, bytes) and 0 < len(raw) <= 3 * 1024**2,
        "Choose a file up to 3 MB.",
    )
    facts = [fmt.upper(), str(len(raw)) + " bytes"]
    if fmt == "txt":
        text = raw.decode("utf-8-sig")
        require(text.strip() and "\0" not in text, "Upload readable plain text.")
        require(check.casefold() in text.casefold(), "Missing required text: " + check)
        facts.append(str(len(text.split())) + " words")
        if check:
            facts.append("Required text found")
    elif fmt == "zip":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                names = [n for n in z.namelist() if not n.endswith("/")]
                require(0 < len(names) <= 1000, "Use a ZIP with 1–1,000 files.")
                if skill == "Landing page":
                    require(
                        any(n.lower().endswith(".html") for n in names),
                        "Include an HTML page.",
                    )
                require(
                    not check
                    or any(n.casefold().endswith(check.casefold()) for n in names),
                    "Missing file: " + check,
                )
                facts.append(str(len(names)) + " file entries")
        except zipfile.BadZipFile:
            raise ValueError("Invalid ZIP.")
    elif fmt in ("jpg", "png"):
        from PIL import Image

        try:
            with Image.open(
                io.BytesIO(raw), formats=["JPEG" if fmt == "jpg" else "PNG"]
            ) as img:
                w, h = img.size
                require(w * h <= 16000000, "Use an image under 16 megapixels.")
                if skill == "Logo design":
                    require(
                        min(w, h) >= 512
                        and ("A" in img.getbands() or "transparency" in img.info),
                        "Use a 512px or larger logo with transparency.",
                    )
                    require(
                        img.convert("RGBA").getchannel("A").getextrema()[0] < 255,
                        "The logo needs a transparent background.",
                    )
                else:
                    img.verify()
                facts.append(f"{w} × {h} px")
        except (OSError, Image.DecompressionBombError):
            raise ValueError("Unreadable image.")
    else:
        require(
            {
                "pdf": raw.startswith(b"%PDF-") and b"%%EOF" in raw[-1024:],
                "mp4": raw[4:8] == b"ftyp" and b"moov" in raw,
                "mp3": raw.startswith(b"ID3")
                or (len(raw) > 1 and raw[0] == 255 and raw[1] & 224 == 224),
            }[fmt],
            "File signature does not match the requested format.",
        )
        facts.append("Header checked")
    return dict(facts=facts, sha256=hashlib.sha256(raw).hexdigest(), fmt=fmt)


def load(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS manager (id TEXT PRIMARY KEY,kind TEXT,owner TEXT,alias TEXT,body TEXT)"
    )
    return [
        (kind, uid, name, json.loads(body))
        for kind, uid, name, body in db.execute(
            "SELECT kind,owner,alias,body FROM manager"
        )
    ]


def save(db, kind, uid, name, body):
    db.execute(
        "INSERT OR REPLACE INTO manager VALUES(?,?,?,?,?)",
        (body["id"], kind, uid, name, json.dumps(body)),
    )


def preferences(uid, data):
    from urllib.parse import urlsplit

    portfolio = short(data["portfolio"], 240) if data.get("portfolio") else ""
    if portfolio:
        link = urlsplit(portfolio)
        require(
            link.scheme == "https"
            and link.hostname
            and not link.username
            and not link.password
            and not any(c.isspace() for c in portfolio),
            "Use an HTTPS portfolio URL.",
        )
    return dict(
        id="profile-" + uid,
        bio=short(data["bio"], 180) if data.get("bio") else "",
        portfolio=portfolio,
        skill=clean(data["skill"]) if data.get("skill") else "",
        rate=integer(data.get("rate", 500), 1, 100000, "Rate"),
        priority=data.get("priority")
        if data.get("priority") in ("cash", "hours", "days", "value")
        else "value",
    )


def quotes(p, t, listings, priority="value"):
    out = []
    for uid, name, s, profile in listings:
        offer = bid(p, t, s)
        if offer:
            out.append(
                dict(
                    **offer,
                    alias=name,
                    service=s["id"],
                    bio=profile.get("bio", ""),
                    portfolio=profile.get("portfolio", ""),
                    scope=s["scope"],
                    days=s["days"],
                    fmt=s["fmt"],
                    fee=s["fee"],
                )
            )
    return sorted(out, key=lambda q: (q[priority], q["value"], q["days"], q["cash"]))[
        :10
    ]


def dashboard(rows, uid, name):
    mine = []
    inbox = []
    services = []
    profiles = {u: o for k, u, n, o in rows if k == "profile"}
    prefs = profiles.get(uid, {})
    listings = [
        (u, n, o, profiles.get(u, {}))
        for k, u, n, o in rows
        if k == "service" and u != uid
    ]
    for k, u, n, p in rows:
        if k == "profile":
            continue
        if k == "service":
            if u == uid:
                services.append(p)
            continue
        own = u == uid
        if own:
            cash, h = remaining(p)
            mine.append(dict(p, leftCash=cash, leftHours=h, tasks=[]))
        for t in p["tasks"]:
            if not own and t.get("provider") != uid:
                continue
            item = {key: v for key, v in t.items() if key != "provider"}
            item["files"] = {
                side: {k: v for k, v in f.items() if k != "key"}
                for side, f in t["files"].items()
            }
            item.update(
                project=p["id"],
                rev=p["rev"],
                client=own,
                deadline=p["deadline"],
                offer=p["offer"],
            )
            if own:
                if t["status"] == "open":
                    item["quotes"] = quotes(
                        p, t, listings, prefs.get("priority", "value")
                    )
                mine[-1]["tasks"].append(item)
            else:
                item["alias"] = n
                inbox.append(item)
    return dict(projects=mine, inbox=inbox, services=services, name=name, profile=prefs)


def perform(db, user, d, raw, transfer):
    uid, name = user
    rows = load(db)
    action = d.get("action", "view")
    if action == "view":
        return dashboard(rows, uid, name)
    if action == "profile":
        save(db, "profile", uid, name, preferences(uid, d))
    elif action == "edit":
        entry = next(
            (
                r
                for r in rows
                if r[0] == "project" and r[1] == uid and r[3]["id"] == d.get("id")
            ),
            None,
        )
        require(entry, "Project unavailable.")
        old = entry[3]
        require(
            old["rev"] == d.get("rev")
            and all(t["status"] == "open" for t in old["tasks"]),
            "Review existing proposals before editing.",
        )
        new = plan(d)
        new.update(id=old["id"], rev=old["rev"] + 1)
        save(db, "project", uid, name, new)
    elif action in ("create", "list"):
        kind = "project" if action == "create" else "service"
        require(
            sum(1 for k, u, n, b in rows if k == kind and u == uid) < 30,
            "Archive an old entry first.",
        )
        save(db, kind, uid, name, plan(d) if kind == "project" else service(d))
    elif action == "remove":
        kind, u, n, p = next(
            (r for r in rows if r[1] == uid and r[3]["id"] == d.get("id")),
            (None, None, None, None),
        )
        require(
            kind in ("project", "service")
            and (
                kind == "service"
                or all(t["status"] in ("open", "complete") for t in p["tasks"])
            ),
            "Finish active tasks first.",
        )
        if kind == "project":
            require(
                all(t["status"] == "open" for t in p["tasks"]),
                "Completed agreements stay in the log.",
            )
        db.execute("DELETE FROM manager WHERE id=?", (p["id"],))
    else:
        project = next(
            (r for r in rows if r[0] == "project" and r[3]["id"] == d.get("project")),
            None,
        )
        require(project, "Project unavailable.")
        _, owner, alias, p = project
        t = next((x for x in p["tasks"] if x["id"] == d.get("task")), None)
        client = uid == owner
        require(t and (client or t.get("provider") == uid), "Task unavailable.")
        role = "client" if client else "provider"
        other = "provider" if client else "client"
        status = t["status"]
        if action == "download":
            f = t["files"].get(other)
            require(f, "No delivery yet.")
            content, _ = transfer(f["key"])
            require(
                content and hashlib.sha256(content).hexdigest() == f["sha256"],
                "File check failed.",
            )
            return ("delivery." + f["fmt"], content)
        require(
            str(p["rev"]) == str(d.get("rev")),
            "This project changed. Refresh and review the latest terms.",
        )
        if action == "invite":
            require(client and status == "open", "This task is already reserved.")
            row = next(
                (
                    r
                    for r in rows
                    if r[0] == "service"
                    and r[1] != owner
                    and r[3]["id"] == d.get("service")
                ),
                None,
            )
            require(row, "Listing no longer available.")
            _, worker, person, s = row
            q = bid(p, t, s)
            require(
                q and (q["hours"], q["cash"]) == (d.get("hours"), d.get("cash")),
                "Quote changed. Refresh first.",
            )
            from broker import confirm

            confirm(p, s, q)
            t.update(
                status="pending",
                provider=worker,
                alias=person,
                scope=s["scope"],
                hours=q["hours"],
                cash=q["cash"],
                turn="provider",
                returnFmt=s["fmt"],
                credit=s["credit"],
                cap=s["cap"] if p["offer"].casefold() == s["need"].casefold() else 0,
            )
        elif action == "cancel":
            require(status == "pending", "Only pending terms can be withdrawn.")
            t.update(status="open")
            for key in (
                "provider",
                "alias",
                "scope",
                "hours",
                "cash",
                "turn",
                "returnFmt",
                "credit",
                "cap",
            ):
                t.pop(key, None)
        elif action in ("approve", "counter"):
            require(
                status == "pending" and t["turn"] == role,
                "Wait for the other participant.",
            )
            require(
                p["deadline"] >= utc_day().isoformat(),
                "Deadline passed. Withdraw this proposal.",
            )
            if action == "approve":
                t.update(status="active", turn="")
            else:
                cash, h = remaining(p)
                cost = amount(d.get("cash"))
                count = hours(d.get("hours"))
                require(
                    cost + count
                    and cost <= cash + t["cash"]
                    and count <= min(t["cap"], h + t["hours"]),
                    "Outside remaining project or skill limits.",
                )
                require(
                    (cost, count) != (t["cash"], t["hours"]),
                    "Change the amount or approve the current terms.",
                )
                t.update(cash=cost, hours=count, turn=other)
        elif action == "deliver":
            require(
                status == "active"
                and role not in t["files"]
                and (not client or t["hours"]),
                "No file expected.",
            )
            fmt = t["returnFmt"] if client else t["fmt"]
            report = inspect_file(
                raw,
                fmt,
                "" if client else t["check"],
                p["offer"] if client else t["skill"],
            )
            report.update(key="deals/" + secrets.token_hex(24), accepted=False)
            transfer(report["key"], raw)
            t["files"][role] = report
            t.pop(role + "Fix", None)
        elif action in ("accept", "fix"):
            f = t["files"].get(other)
            require(status == "active" and f and not f["accepted"], "No pending file.")
            if action == "fix":
                t[other + "Fix"] = short(d.get("reason"))
                del t["files"][other]
            else:
                f["accepted"] = True
                if all(
                    t["files"].get(side, {}).get("accepted")
                    for side in (["provider", "client"] if t["hours"] else ["provider"])
                ):
                    t["status"] = "complete"
        else:
            raise ValueError("Unknown action.")
        p["rev"] += 1
        save(db, "project", owner, alias, p)
    return dashboard(load(db), uid, name)


def simulate(data):
    """Choose an affordable basket using three explicit, fictional vendor policies."""
    p = plan(data)
    # Each entry tracks rupees, hours and a row per task. Eight tasks at most.
    paths = [(0, 0, [])]
    for t in p["tasks"]:
        base = t["effort"] * p["rate"]
        choices = []
        for name, fee, cap, days in [
            ("Asha", base, 0, 3),
            ("Ravi", base + 200, 4, 6),
            ("Noor", base, 12, 9),
        ]:
            if (dt.date.fromisoformat(p["deadline"]) - utc_day()).days < days:
                continue
            use = min(p["hours"], cap, (fee + p["rate"] - 1) // p["rate"])
            choices.append(
                dict(
                    skill=t["skill"],
                    name=name,
                    days=days,
                    cash=max(0, fee - use * p["rate"]),
                    hours=use,
                )
            )
        paths = [
            (cash + q["cash"], h + q["hours"], rows + [q])
            for cash, h, rows in paths
            for q in choices
            if cash + q["cash"] <= p["cash"] and h + q["hours"] <= p["hours"]
        ]
        if not paths:
            return dict(fits=False)

    def rank(path):
        cash, h, rows = path
        return (
            cash if data.get("prefer") == "cash" else h,
            cash + h * p["rate"],
            max(q["days"] for q in rows),
        )

    cash, h, rows = min(paths, key=rank)
    return dict(fits=True, cash=cash, hours=h, rows=rows, options=len(paths))
