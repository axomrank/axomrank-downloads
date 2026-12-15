#!/usr/bin/env python3
"""Build download.axomrank.com from data/files.json. Run: python3 build.py"""
import json, re, html, shutil
from pathlib import Path
from urllib.parse import quote
from collections import defaultdict, Counter

ROOT = Path(__file__).parent
SITE = "https://download.axomrank.com"
FILES = json.loads((ROOT / "data/files.json").read_text())

def prep(files):
    """Drop duplicate PDFs (same name and size) and give PYQ papers readable titles from assam-exam-pyq pipeline/checked_bank/papers.json."""
    cat = {(c["exam"], int(c["cycle"]), c["paper"]): c["title"] for c in json.loads((ROOT / "data/pyq-papers.json").read_text())}
    seen, out = set(), []
    for f in files:
        stem = f["path"].rsplit("/", 1)[-1].rsplit(".", 1)[0]
        if (stem, f["size"]) in seen: continue
        seen.add((stem, f["size"]))
        m = re.search(r"exams/([^/]+)/(\d{4})/", f["path"])
        if f["repo"] == "assam-exam-pyq" and m:
            exam, yr = re.sub(r"[-_]+", " ", m.group(1)), int(m.group(2))
            base = re.sub(r"[-_](answer[-_]?key|key|ans)$", "", stem, flags=re.I)
            name = cat.get((m.group(1), yr, base)) or re.sub(r"[-_]+", " ", stem)
            f["title"] = f"{exam} {yr} · {name}" + (" · Answer key" if f["kind"] == "answer-key" and "key" not in name.lower() else "")
        out.append(f)
    return out
FILES = prep(FILES)
KINDS = [("syllabus", "Syllabus"), ("question-paper", "Question papers"), ("answer-key", "Answer keys"), ("notice", "Notices and advertisements"), ("other", "Other documents")]
KIND_LABEL = dict(KINDS)
JSDELIVR_MAX = 20 * 1024 * 1024
e = html.escape

def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def size(b): return f"{b/1073741824:.1f} GB" if b >= 1073741824 else f"{b/1048576:.1f} MB" if b >= 1048576 else f"{max(1, round(b/1024))} KB"
def raw(f): return f"https://raw.githubusercontent.com/axomrank/{f['repo']}/HEAD/{quote(f['path'])}"
def view(f): return f"https://cdn.jsdelivr.net/gh/axomrank/{f['repo']}@HEAD/{quote(f['path'])}" if f["size"] < JSDELIVR_MAX else raw(f)

def page(title, desc, path, body, depth=0):
    up = "../" * depth
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title><meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}"><meta name="theme-color" content="#80151A">
<link rel="icon" href="{up}assets/brand/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="{up}assets/brand/apple-touch-icon.png">
<meta property="og:site_name" content="AxomRank"><meta property="og:type" content="website"><meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{SITE}{path}"><meta property="og:image" content="https://axomrank.com/og-home.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans:wght@400;600;700&family=Noto+Sans+Bengali:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{up}axr-site.css"><link rel="stylesheet" href="{up}dl.css">
</head><body>
<header class="topbar"><div class="wrap bar">
<a class="brand" href="{up or './'}"><picture><source srcset="{up}assets/brand/wordmark-ivory.svg" media="(prefers-color-scheme: dark)"><img src="{up}assets/brand/wordmark-maroon.svg" alt="AxomRank" width="155" height="28"></picture><span>Downloads</span></a>
<a class="btn small" href="https://app.axomrank.com/?utm_source=download&amp;utm_medium=nav">Open the app</a>
</div></header>
<main class="wrap">{body}</main>
<footer class="site"><div class="wrap">
<div class="links"><a href="https://axomrank.com/">AxomRank home</a><a href="https://app.axomrank.com/">App</a><a href="https://pyq.axomrank.com/practice/">PYQ practice</a><a href="https://mock.axomrank.com/">Mock tests</a><a href="https://blog.axomrank.com/">Blog</a></div>
<p>All files are copies of public documents released by the recruiting boards, kept for students' convenience. AxomRank is an independent project, not affiliated with SLRC, APSC, SLPRB or any government body. Always check the official website for the latest notice.</p>
<p lang="as">সকলো ফাইল বিনামূলীয়া। চৰকাৰী ৱেবছাইটত শেহতীয়া জাননী চাই লওক।</p>
</div></footer>
<script src="{up}dl.js" defer></script>
</body></html>"""

def row(f):
    yr = f'<span class="tag">{f["year"]}</span> ' if f.get("year") else ""
    practise = ' <a class="small" href="https://pyq.axomrank.com/practice/">Practise these questions</a>' if f["kind"] == "question-paper" else ""
    hay = e(f'{f["title"]} {f["board"]} {f.get("year") or ""} {KIND_LABEL[f["kind"]]}'.lower())
    return f"""<li class="file" data-q="{hay}" data-kind="{f['kind']}"><div class="meta"><p class="t">{e(f['title'])}</p><p class="small muted">{yr}{KIND_LABEL[f['kind']]} · PDF · {size(f['size'])}{practise}</p></div>
<div class="acts"><a class="btn small plain" href="{view(f)}" target="_blank" rel="noopener">View</a><a class="btn small" href="{raw(f)}" download>Download</a></div></li>"""

def filterbar(kinds):
    chips = '<button class="chip" aria-pressed="true" data-kind="">All</button>' + "".join(f'<button class="chip" aria-pressed="false" data-kind="{k}">{KIND_LABEL[k]}</button>' for k, _ in KINDS if k in kinds)
    return f'<div class="filter"><input type="search" id="q" placeholder="Search: ADRE syllabus, 2023, answer key…" aria-label="Search files"><div class="chips" role="group" aria-label="Type">{chips}</div><p class="small muted" id="count" aria-live="polite"></p></div>'

def sortkey(f): return (-(f.get("year") or 0), f["title"])

import md
FOLDER_BOARD = {"01_APSC": "APSC", "02_ADRE_SLRC": "ADRE / SLRC", "03_Assam_Police_SLPRB": "Assam Police (SLPRB)", "04_Health_DME_DHS_NHM": "Health (DME/DHS/NHM)",
  "05_Education_TET_Faculty": "Education (TET)", "06_Judiciary_Gauhati_HC": "Gauhati High Court", "07_Power_Sector_APDCL": "APDCL", "08_PnRD_Rural_Development": "PnRD",
  "09_Transport_IWT_ASTC": "Transport (IWT/ASTC)", "10_Corporations_Cooperatives_Boards": "Corporations & Boards", "11_Revenue_Disaster_Management": "Revenue & Disaster Mgmt",
  "12_Legislative_Assembly_Secretariat": "Assembly Secretariat"}
posts = defaultdict(list)  # board -> [(slug, title, html)]
for d in sorted({p.parent for p in (ROOT / "data/md").rglob("*.md")}):
    board = FOLDER_BOARD[d.relative_to(ROOT / "data/md").parts[0]]
    parts = [(ROOT / "data/md" / d / n) for n in ("EXAM_PATTERN.md", "SYLLABUS.md")]
    texts = [x.read_text() for x in parts if x.exists()]
    m = re.search(r"^#\s+(.+)$", texts[-1], re.M)
    title = re.sub(r"\s*[-–:]\s*((Official|Detailed|Complete|Full)\s+)*Syllabus.*$", "", m.group(1), flags=re.I).strip() if m else d.name.replace("_", " ")
    posts[board].append((slug(d.name), title, "\n".join(md.render(t) for t in texts)))

boards = defaultdict(list)
for f in FILES: boards[f["board"]].append(f)
for b in posts: boards.setdefault(b, [])
PRIORITY = ["ADRE / SLRC", "APSC", "Education (TET)", "Assam Police (SLPRB)"]
order = sorted(boards, key=lambda b: (PRIORITY.index(b) if b in PRIORITY else 9, -len(boards[b])))
out = ROOT / "dist"
shutil.rmtree(out, ignore_errors=True); (out).mkdir()

# board pages
for b in order:
    fs = sorted(boards[b], key=sortkey); s = slug(b)
    kinds = Counter(f["kind"] for f in fs)
    (out / s).mkdir()
    for ps, pt, ph in posts.get(b, []):
        (out / s / ps).mkdir()
        pb = f"""<nav class="crumb small"><a href="../../">All downloads</a> / <a href="../">{e(b)}</a></nav>
<section class="hero"><p class="eyebrow">{e(b)} · Syllabus and exam pattern</p><h1>{e(pt)} syllabus and exam pattern</h1>
<p class="note small">A study summary prepared by AxomRank from the board's notices. Marks, timing and topics can change with each advertisement: always confirm with the official notice.</p>
<p class="noprint"><button class="btn" onclick="print()">Save as PDF</button> <a class="btn plain" href="https://app.axomrank.com/?utm_source=download&amp;utm_medium=syllabus">Study it in the app</a></p></section>
<article class="doc">{ph}</article>"""
        (out / s / ps / "index.html").write_text(page(f"{pt} syllabus and exam pattern PDF | AxomRank", f"{pt}: exam pattern, marks and full syllabus, free to read and save as PDF.", f"/{s}/{ps}/", pb, 2))
    postcards = "".join(f'<a class="card board" href="{ps}/"><h3>{e(pt)}</h3><p class="small muted">Exam pattern and syllabus · Save as PDF</p></a>' for ps, pt, _ in posts.get(b, []))
    postsec = f'<section><h2>Syllabus and exam pattern</h2><div class="grid two three boards">{postcards}</div></section>' if postcards else ""
    filesec = (f'<section><h2>Papers, answer keys and notices</h2>{filterbar(kinds)}<ul class="files" id="files">{"".join(row(f) for f in fs)}</ul><p class="empty muted" hidden>No file matches. Try fewer words.</p></section>') if fs else ""
    body = f"""<nav class="crumb small"><a href="../">All downloads</a> / {e(b)}</nav>
<section class="hero"><p class="eyebrow">{e(b)}</p><h1>{e(b)} syllabus, previous papers and notices</h1>
<p class="lede">{len(posts.get(b, []))} syllabus guides and {len(fs)} free PDFs. Tap Download to save, or View to read in the browser.</p></section>
{postsec}{filesec}"""
    (out / s / "index.html").write_text(page(f"{b} syllabus and previous year papers PDF download | AxomRank", f"Free PDF downloads for {b} exams in Assam: syllabus, previous year question papers, answer keys and official notices.", f"/{s}/", body, 1))

# home
total = sum(f["size"] for f in FILES); kc = Counter(f["kind"] for f in FILES)
cards = "".join(f"""<a class="card board" href="{slug(b)}/"><h3>{e(b)}</h3><p class="small muted">{len(posts.get(b, []))} syllabus guides · {len(boards[b])} PDFs</p></a>""" for b in order)
allrows = "".join(row(f) for f in sorted(FILES, key=sortkey))
home = f"""<section class="hero"><p class="eyebrow">Free · No sign-up</p>
<h1>Assam exam PDFs, all in one place</h1>
<p class="lede" lang="as">অসমৰ চৰকাৰী পৰীক্ষাৰ পাঠ্যক্ৰম, পূৰ্বৰ প্ৰশ্নকাকত আৰু জাননী — বিনামূলীয়া ডাউনলোড।</p>
<p class="lede">Syllabus, previous-year question papers, answer keys and official notices for ADRE, APSC CCE, Assam TET, Assam Police and {len(boards)} recruiting boards. {len(FILES)} files, {size(total)} in all.</p>
<dl class="facts"><div><dt>{sum(map(len, posts.values())) + kc.get("syllabus",0)}</dt><dd>Syllabus guides and PDFs</dd></div><div><dt>{kc.get("question-paper",0)}</dt><dd>Question papers</dd></div><div><dt>{kc.get("notice",0)}</dt><dd>Notices</dd></div><div><dt>{len(boards)}</dt><dd>Boards</dd></div></dl></section>
<section class="cta card"><p class="eyebrow">New · Free</p><h2>Solved Papers ebooks</h2><p>ADRE, APSC CCE, TET, Assam Police and DME papers with answer keys and explanations, plus an Assam history timeline poster.</p><p><a class="btn" href="ebooks/">Get the free ebooks</a></p></section>
<section><h2>Choose your board</h2><div class="grid two three boards">{cards}</div></section>
<section class="cta card"><h2>Downloaded the paper? Now practise it.</h2><p>Every previous-year question is in the AxomRank app with answers and explanations, in English and Assamese. Free, and it works offline.</p>
<p><a class="btn" href="https://app.axomrank.com/?utm_source=download&amp;utm_medium=cta">Open the free app</a> <a class="btn plain" href="https://mock.axomrank.com/">Take a mock test</a></p></section>
<section><h2>Search every file</h2>{filterbar(kc)}<ul class="files" id="files">{allrows}</ul><p class="empty muted" hidden>No file matches. Try fewer words.</p></section>"""
(out / "index.html").write_text(page("Assam govt exam syllabus and previous year papers PDF download | AxomRank", "Free PDF downloads for Assam government exams: ADRE, APSC CCE, Assam TET, Assam Police. Syllabus, previous year question papers, answer keys and notices.", "/", home))

# free ebooks page
REL = "https://github.com/axomrank/axomrank-downloads/releases/download/ebooks-2026-12/"
EBOOKS = [("adre-solved-papers", "ADRE Solved Papers", "SLRC Grade III and IV, 2022 and 2024", "10 papers · 1,290 questions · 105 pages", 2.3),
  ("apsc-cce-prelims-solved-papers", "APSC CCE Prelims Solved Papers", "General Studies I and II, 2023 to 2025", "6 papers · 534 questions · 97 pages", 3.0),
  ("assam-tet-solved-papers", "Assam TET Solved Papers", "TET and HS TET, 2021", "3 papers · 320 questions · 36 pages", 0.5),
  ("assam-police-solved-papers", "Assam Police Solved Papers", "SI and Constable written tests, 2025", "2 papers · 200 questions · 19 pages", 0.5),
  ("assam-health-dme-solved-papers", "Assam Health (DME) Solved Papers", "Grade III Technical and Non-Technical, 2025", "2 papers · 96 questions · 12 pages", 0.3)]
CA = [("November", 18, 15, 13), ("October", 18, 19, 15), ("September", 20, 10, 14), ("August", 29, 20, 16), ("July", 18, 17, 15)]
def bookcard(slug_, title, sub, facts, mb, href=None, label="Download PDF"):
    return f"""<article class="card book"><img src="../assets/ebooks/{slug_}.jpg" alt="Cover of {e(title)}" width="238" height="337" loading="lazy">
<div><h3>{e(title)}</h3><p class="small">{e(sub)}</p><p class="small muted">{e(facts)} · {mb} MB</p><a class="btn small" href="{href or REL + slug_ + '.pdf'}">{label}</a></div></article>"""
eb = f"""<nav class="crumb small"><a href="../">All downloads</a> / Free ebooks</nav>
<section class="hero"><p class="eyebrow">Free · No sign-up</p><h1>Free ebooks for Assam exams</h1>
<p class="lede" lang="as">অসমৰ পৰীক্ষাৰ বাবে বিনামূলীয়া ই-বুক।</p>
<p class="lede">Real previous-year papers printed in full, each followed by its answer key and explanations. Every answer says whether it comes from the board's official key or from AxomRank. Download, print, share.</p></section>
<section><h2>New this month</h2><div class="grid two books">{bookcard("assistant-professor-six-subject-pyq-book", "Assistant Professor: Six-Subject PYQ Book", "History, geography, polity, maths, reasoning and English. Made for ACSRB aspirants; useful for ADRE, DME, APSC Prelims, TET and all", "4,352 questions · 370 pages", 3.0)}{bookcard("where-the-marks-are-pyq-analysis", "Where the Marks Are: PYQ Analysis", "What 12,867 real questions say about 13 subjects, and in what order to study them", "52 pages", 0.5)}</div></section>
<section><h2>Monthly current affairs</h2><p>Assam first, then India, then the world. Each issue has ten things to remember, quick lists and 25 questions with answers.</p><div class="grid two books">{"".join(bookcard(f"current-affairs-{m.lower()}-2026", f"{m} 2026", f"Current affairs: {a} Assam events, {b} from India and the world", f"25 questions · {p} pages", .3) for m, a, b, p in CA)}</div></section>
<section><h2>Solved Papers</h2><div class="grid two books">{"".join(bookcard(*b) for b in EBOOKS)}</div></section>
<section><h2>Practice books</h2><div class="grid two books">{bookcard("assam-gk-pyq-book", "Assam GK: Previous Year Questions", "Every Assam question from ADRE, APSC, Police, TET and more, by subject", "1,248 questions · 9 chapters · 124 pages", 1.2)}{bookcard("assam-flashcards", "Assam GK flashcards", "Districts, national parks, refineries, temples, Ahom kings and key dates", "186 fold-and-cut cards · 29 pages", 0.8)}</div></section>
<section><h2>Poster</h2><div class="grid two books">{bookcard("assam-through-the-ages", "Assam Through the Ages", "59 key dates from c. 350 CE to today, in English and Assamese", "A2 poster for your study wall", 0.2, REL + "assam-through-the-ages-A2.pdf", "Download print PDF")}</div>
<p class="small"><a href="{REL}assam-through-the-ages.png">Download as an image (PNG, 1 MB)</a> for your phone.</p></section>
<section class="cta card"><h2>Rather sit the paper against the clock?</h2><p>The same papers are free timed mock tests, with negative marking and a subject-wise report.</p><p><a class="btn" href="https://mock.axomrank.com/">Take a mock test</a></p></section>"""
(out / "ebooks").mkdir(); (out / "ebooks/index.html").write_text(page("Free Assam exam ebooks: ADRE, APSC, TET, Police solved papers PDF | AxomRank", "Free PDF ebooks of solved previous-year papers for ADRE, APSC CCE Prelims, Assam TET, Assam Police and DME, with answer keys and explanations, plus an Assam history timeline poster.", "/ebooks/", eb, 1))
urls_extra = ["/ebooks/"]

# static extras
for name in ["dl.css", "dl.js", "CNAME", "robots.txt", "404.html", "axr-site.css"]:
    shutil.copy(ROOT / "static" / name, out / name)
shutil.copytree(ROOT / "assets", out / "assets")
(out / ".nojekyll").write_text("")
urls = ["/"] + urls_extra + [f"/{slug(b)}/" for b in order] + [f"/{slug(b)}/{ps}/" for b in order for ps, _, _ in posts.get(b, [])]
(out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(f"<url><loc>{SITE}{u}</loc></url>" for u in urls) + "</urlset>\n")
print(f"built {len(FILES)} files, {len(boards)} boards -> dist/")
