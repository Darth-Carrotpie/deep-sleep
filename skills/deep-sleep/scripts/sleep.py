#!/usr/bin/env python3
"""Deep Sleep helper: measure recorded knowledge, stage and gate approved edits, compare runs.

Read-only on knowledge, except `apply`, which writes only approved, staged files.
Other writes: `init` (run directory), `scan`/`propose` (new files you name).
Python 3.9+ standard library only.

  init      create a run directory inside the Git dir (never tracked)
  scan      snapshot: inventory, links, anchors, lifecycle, logs, graph, memory, metrics
  show      print one snapshot section in bounded packets
  propose   freeze a drafted proposal: hash preconditions and staged files, print the checklist
  diff      unified diff of staged changes against the live files
  preflight check an approval binds the exact proposal and its sources are unchanged
  apply     preflight, then write the selected items (native wiki helpers for logs/indexes)
  compare   before/after: unexpected writes, log-entry preservation, seals, metric deltas
  vanished  lines a sleep branch removed that appear nowhere in its result (fidelity aid)
  logview   derived recent view of a wiki log (read-only)
"""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
import difflib
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

LOGS = ("wiki/log.md", "wiki/planning/log.md")
INDEXES = ("wiki/index.md", "wiki/planning/index.md")
SEGMENT = re.compile(r"^wiki/(?:planning/)?log-sealed-(\d{4}-\d{2}-\d{2})\.md$")
SKIP = {".git", "node_modules", "__pycache__", "dist", "build", ".venv"}
INLINE = re.compile(r"\[[^\]\n]*\]\(\s*(<[^>]+>|[^\s)]+)(?:\s+[^)]*)?\)")
REFDEF = re.compile(r"^ {0,3}\[[^\]]+\]:\s*(<[^>]+>|\S+)")
META = re.compile(r"^>\s*(Updated|Archived|Plan status|Retired|Audit|Raw|Sources|Approved|Closed):\s*(.*)$")
HEADING = re.compile(r"^(#{1,6}) +(.+?)(?: +#+)? *$")
ENTRY = re.compile(r"^## \[(\d{4}-\d{2}-\d{2})\] (\S+)(.*)$", re.M)
SEAL = re.compile(r"^- Sealed before (\d{4}-\d{2}-\d{2}): .*<!-- wiki-log-seal sha256:([0-9a-f]{64}) -->$", re.M)
RETIRED = re.compile(r"(?m)^> \*\*Status: Retired\*\*")
OUTDATED = re.compile(r"(?m)^> \*\*Status: (?:Outdated|Superseded)[^\n]*(?:\n>[^\n]*)*")
HISTORY_HEAD = re.compile(r"checkpoint|history|change record|^changes\b|superseded|outdated", re.I)
STALE = re.compile(r"\b(pending|awaiting|ready for (?:review|implementation|acceptance)|to be recorded|"
                   r"remains? to be|not yet|next session|placeholder|in progress|prepare the S\d+|start S\d+)\b", re.I)
HISTORICAL_LANE = re.compile(r"closed|report|histor|retired|archive", re.I)
PROMPT_NAME = re.compile(r"prompt|handoff|next-session", re.I)
CLOSED_PLAN = re.compile(r"(Implemented|Partially implemented|Dropped|Superseded)", re.I)
WORD = re.compile(r"[a-z][a-z-]{3,}[a-z]")
STOP = set("about above after again against because before being below between could doing during each "
           "further having itself other should their there these those through under until where which "
           "while would remain remains recorded current pending updated sources local exact explicit "
           "within without separate existing approved review".split())
MODES = {"replace", "create", "index", "append", "rotate", "native", "remove"}


# ---------------------------------------------------------------- utilities

def digest(data):
    return hashlib.sha256(data).hexdigest()


def lf_digest(data):
    return digest(data.replace(b"\r\n", b"\n"))


def inside(root, relative):
    """Reject absolute paths, traversal, and symlink/junction escapes."""
    relative = str(relative).replace("\\", "/")
    if not relative or relative == "." or PurePosixPath(relative).is_absolute() or any(c in relative for c in ":*?"):
        raise ValueError(f"not a project-relative path: {relative}")
    if ".." in PurePosixPath(relative).parts:
        raise ValueError(f"path traversal: {relative}")
    path = root / relative
    path.resolve().relative_to(root.resolve())
    return path


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write(value if isinstance(value, str) else json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def git(root, *args):
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True)
    except FileNotFoundError:
        return ""
    return result.stdout.decode("utf-8", errors="replace") if result.returncode == 0 else ""


def visible_lines(text):
    """(number, line) outside fenced code blocks."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            token, tail = marker.groups()
            if fence is None:
                fence = token
            elif token[0] == fence[0] and len(token) >= len(fence) and not tail.strip():
                fence = None
            continue
        if fence is None:
            yield number, line


def slug(text):
    """GitHub-style heading anchor."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def words(text):
    return len(text.split())


# ---------------------------------------------------------------- page analysis

def analyse_page(name, text):
    lines = list(visible_lines(text))
    meta, headings, in_header = {}, [], True
    for number, line in lines:
        if line.strip() and not line.startswith((">", "# ")):
            in_header = False
        match = META.match(line)
        if in_header and match and match.group(1) not in meta:
            meta[match.group(1)] = match.group(2).strip()
        heading = HEADING.match(line)
        if heading:
            headings.append({"line": number, "level": len(heading.group(1)), "text": heading.group(2)})
    seen, anchors = Counter(), set(re.findall(r'<a\s+(?:id|name)="([^"]+)"', text))
    for heading in headings:
        base = slug(heading["text"])
        anchors.add(base if not seen[base] else f"{base}-{seen[base]}")
        seen[base] += 1
    body = text.splitlines()
    h2 = [h for h in headings if h["level"] == 2]
    sections = []
    for i, heading in enumerate(h2):
        end = h2[i + 1]["line"] - 1 if i + 1 < len(h2) else len(body)
        sections.append({"line": heading["line"], "end": end, "heading": heading["text"],
                         "words": words("\n".join(body[heading["line"] - 1:end])),
                         "history": bool(HISTORY_HEAD.search(heading["text"]))})
    outdated = 0
    for match in OUTDATED.finditer(text):
        line = text.count("\n", 0, match.start()) + 1
        if not any(s["history"] and s["line"] <= line <= s["end"] for s in sections):
            outdated += words(match.group(0))
    history_words = outdated + sum(s["words"] for s in sections if s["history"])
    first_current = next((s for s in sections if not s["history"]), None)
    opening_end = h2[0]["line"] - 1 if h2 else len(body)
    title = next((h["text"] for h in headings if h["level"] == 1), PurePosixPath(name).stem)
    stem = PurePosixPath(name).name
    if name in LOGS:
        kind = "log"
    elif SEGMENT.match(name):
        kind = "log-segment"
    elif name.startswith("wiki/sleep/"):
        kind = "sleep"
    elif stem == "index.md":
        kind = "index"
    elif "Retired" in meta or RETIRED.search("\n".join(body[:opening_end])):
        kind = "retired"
    elif "Plan status" in meta:
        kind = "plan-closed" if CLOSED_PLAN.match(meta["Plan status"]) else "plan-open"
    elif "Archived" in meta:
        kind = "archive"
    elif PROMPT_NAME.search(stem):
        kind = "prompt"
    else:
        kind = "article"
    return {
        "kind": kind, "title": title, "words": words(text), "lines": len(body), "metadata": meta,
        "updated": meta.get("Updated") or meta.get("Archived") or meta.get("Retired", "")[:10],
        "headings": headings, "anchors": sorted(anchors), "sections": sections,
        "history_words": history_words, "outdated_words": outdated,
        "history_first": bool(sections and sections[0]["history"] and first_current),
        "first_current_line": first_current["line"] if first_current else None,
        "opening": "\n".join(body[:opening_end] if kind != "prompt" else body),
        "status_blocks": text.count("**Status:"),
    }


def page_links(root, name, text):
    """Inline links and reference definitions outside code fences."""
    for number, line in visible_lines(text):
        targets = [m.group(1) for m in INLINE.finditer(line)]
        ref = REFDEF.match(line)
        if ref:
            targets.append(ref.group(1))
        for raw in targets:
            url = urlsplit(raw.strip("<>"))
            if url.scheme or url.netloc:
                continue
            if not url.path:
                if url.fragment:
                    yield {"source": name, "line": number, "target": name, "exists": True, "fragment": url.fragment}
                continue
            target = (root / name).parent / unquote(url.path)
            try:
                relative = target.resolve().relative_to(root.resolve()).as_posix()
                yield {"source": name, "line": number, "target": relative, "exists": target.exists(),
                       "fragment": url.fragment}
            except ValueError:
                yield {"source": name, "line": number, "target": url.path, "exists": False,
                       "outside_root": True, "fragment": url.fragment}


def index_rows(name, text):
    """Table rows of an index: (lane heading, link target, {column: value})."""
    lane, header = "", None
    for _, line in visible_lines(text):
        if line.startswith("## "):
            lane, header = line[3:].strip(), None
            continue
        if not line.startswith("|"):
            header = None if not line.strip() else header
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if header is None:
            header = cells
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        link = INLINE.search(cells[0])
        if link:
            yield lane, link.group(1).strip("<>"), dict(zip(header, cells))


# ---------------------------------------------------------------- logs

def log_entries(text):
    starts = list(ENTRY.finditer(text))
    for i, match in enumerate(starts):
        end = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        entry = text[match.start():end].rstrip("\n")
        yield {"date": match.group(1), "op": match.group(2), "heading": entry.split("\n", 1)[0],
               "text": entry, "has_id": "<!-- wiki-log-id:" in entry}


def analyse_logs(root, files, as_of, keep_days):
    result = {}
    cutoff_day = date.fromisoformat(as_of) - timedelta(days=keep_days)
    cutoff = cutoff_day.replace(day=1).isoformat()
    for live in LOGS:
        if live not in files:
            continue
        folder = live.rsplit("/", 1)[0]
        text = inside(root, live).read_text(encoding="utf-8-sig")
        entries = list(log_entries(text))
        seals = []
        for found in SEAL.finditer(text.split("\n## [", 1)[0]):
            segment = f"{folder}/log-sealed-{found.group(1)}.md"
            path = inside(root, segment)
            actual = lf_digest(path.read_bytes()) if path.is_file() else None
            seals.append({"cutoff": found.group(1), "segment": segment, "ok": actual == found.group(2)})
        sealed_entries = []
        for seal in seals:
            path = inside(root, seal["segment"])
            if path.is_file():
                sealed_entries += list(log_entries(path.read_text(encoding="utf-8-sig")))
        movable = [e for e in entries if e["date"] < cutoff]
        live_words = words(text)
        result[live] = {
            "entries": len(entries), "legacy_entries": sum(not e["has_id"] for e in entries),
            "words": live_words, "by_month": dict(sorted(Counter(e["date"][:7] for e in entries).items())),
            "by_operation": dict(Counter(e["op"] for e in entries).most_common()),
            "seals": seals, "sealed_entries": len(sealed_entries),
            "rotation": {"suggested_cutoff": cutoff, "would_move": len(movable),
                         "would_keep": len(entries) - len(movable),
                         "worthwhile": live_words > 5000 and len(movable) >= 20},
            # Fingerprints let `compare` prove no entry was lost across a rotation.
            "fingerprints": sorted(digest(e["text"].encode("utf-8")) for e in entries + sealed_entries),
        }
    return result


def all_log_events(root, files):
    events = []
    for name in sorted(files):
        if name in LOGS or SEGMENT.match(name):
            for entry in log_entries(inside(root, name).read_text(encoding="utf-8-sig")):
                entry["log"] = name
                events.append(entry)
    return events


# ---------------------------------------------------------------- graph and memory

def graph_audit(root, graph_path, wiki_pages):
    path = inside(root, graph_path)
    graph = read_json(path)
    nodes = graph.get("nodes", [])
    edges = graph.get("links", graph.get("edges", []))
    ids = [n["id"] for n in nodes]
    known, degree, dangling, loops, unlabeled = set(ids), Counter(), 0, 0, 0
    for edge in edges:
        source, target = edge.get("source"), edge.get("target")
        dangling += source not in known or target not in known
        degree.update([source, target])
        loops += source == target
        unlabeled += edge.get("confidence") not in {"EXTRACTED", "INFERRED", "AMBIGUOUS"}
    audit_path = path.parent / "handoff-audit.json"
    audit = read_json(audit_path) if audit_path.is_file() else {}
    hashes = audit.get("input_hashes", {})
    changed, missing = [], []
    for name, expected in sorted(hashes.items()):
        try:
            source = inside(root, name)
        except ValueError:
            missing.append(name)
            continue
        if not source.is_file():
            missing.append(name)
        elif digest(source.read_bytes()) != expected:
            changed.append(name)
    communities = {}
    for node in nodes:
        if node.get("community") is not None:
            communities.setdefault(node["community"], node.get("community_name") or "")
    labels = Counter(communities.values())
    output_dir = path.parent.relative_to(root.resolve()).as_posix()
    tracked = [n for n in git(root, "ls-files", "-z", "--", output_dir).split("\0") if n]
    return {
        "path": graph_path, "nodes": len(nodes), "edges": len(edges),
        "duplicate_ids": sum(c > 1 for c in Counter(ids).values()), "dangling_edges": dangling,
        "isolated_nodes": sum(not degree[n] for n in ids), "self_loops": loops,
        "edges_without_confidence": unlabeled, "source_less_nodes": sum(not n.get("source_file") for n in nodes),
        "node_types": dict(Counter(n.get("file_type", "unknown") for n in nodes)),
        "built_at": audit.get("built_at_utc"), "indexed_commit": audit.get("indexed_commit"),
        "hashed_inputs": len(hashes), "changed_inputs": changed, "missing_inputs": missing,
        "wiki_not_indexed": sorted(set(wiki_pages) - set(hashes)) if hashes else [],
        "freshness": "unknown" if not hashes else "stale" if changed or missing else "hashes match",
        "communities": len(communities),
        "duplicate_community_labels": {k: v for k, v in labels.items() if v > 1 and k},
        "tracked_output_files": len(tracked),
        "extraction_health": {k: v for k, v in audit.get("health", {}).items() if isinstance(v, (int, str))},
        "declared_scope": audit.get("scope", []), "declared_excludes": audit.get("excludes", []),
    }


def code_symbols(root, graphs):
    """Code-node labels that occur in at most two files: identifier -> files."""
    symbols = defaultdict(set)
    for name in graphs:
        try:
            nodes = read_json(inside(root, name)).get("nodes", [])
        except (ValueError, OSError, json.JSONDecodeError):
            continue
        for node in nodes:
            label = str(node.get("label", "")).strip().rstrip("()")
            if node.get("file_type") == "code" and node.get("source_file") and len(label) >= 6 \
                    and re.fullmatch(r"[A-Za-z_][\w.]*", label):
                symbols[label].add(node["source_file"].replace("\\", "/"))
    return {k: sorted(v) for k, v in symbols.items() if len(v) <= 2}


def memory_audit(folder):
    folder = Path(folder)
    if not folder.is_dir():
        return {"path": str(folder), "error": "not a directory"}
    index_path = folder / "MEMORY.md"
    index_text = index_path.read_text(encoding="utf-8-sig") if index_path.is_file() else ""
    pointers = dict((m.group(2), m.group(0)) for m in re.finditer(r"^- \[([^\]]+)\]\(([^)]+)\)(.*)$", index_text, re.M))
    files, names = {}, {}
    for path in sorted(folder.glob("*.md")):
        if path.name == "MEMORY.md":
            continue
        text = path.read_text(encoding="utf-8-sig")
        front = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        fields = dict(re.findall(r"^\s*(name|description|type):\s*(.*)$", front.group(1), re.M)) if front else {}
        names[fields.get("name", path.stem)] = path.name
        files[path.name] = {"bytes": len(text.encode("utf-8")), "name": fields.get("name"),
                            "description": fields.get("description", "").strip('"'), "type": fields.get("type"),
                            "index_line": pointers.get(path.name), "links": re.findall(r"\[\[([^\]]+)\]\]", text)}
    return {
        "path": str(folder), "files": files,
        "unindexed": sorted(n for n, f in files.items() if not f["index_line"]),
        "dangling_pointers": sorted(p for p in pointers if p not in files),
        "unknown_links": sorted({(n, l) for n, f in files.items() for l in f["links"] if l not in names}),
        "large_files": sorted(n for n, f in files.items() if f["bytes"] > 4000),
        "missing_frontmatter": sorted(n for n, f in files.items() if not f["name"] or not f["description"]),
    }


# ---------------------------------------------------------------- scan

def scan(root, as_of, excludes=(), graph_paths=(), memory=None, since=None, keep_days=30):
    root = root.resolve()
    today = date.fromisoformat(as_of)
    tracked = set(filter(None, git(root, "ls-files", "-z").split("\0")))
    names = set()
    for folder in ("wiki", "raw"):
        if (root / folder).is_dir():
            names.update(p.relative_to(root).as_posix() for p in (root / folder).rglob("*") if p.is_file())
    graphs = set(graph_paths)
    graphs.update(n for n in tracked if n.endswith("/graph.json") and "graphify" in n)
    if (root / "graphify-out/graph.json").is_file():
        graphs.add("graphify-out/graph.json")
    for name in graphs:
        names.update(p.relative_to(root).as_posix() for p in inside(root, name).parent.iterdir() if p.is_file())

    def excluded(name):
        parts = PurePosixPath(name).parts
        return any(p in SKIP or p.startswith(".env") for p in parts) or \
            any(name == ex or name.startswith(ex.rstrip("/") + "/") for ex in excludes)

    names = sorted(n for n in names if not excluded(n))
    files, pages, links = {}, {}, []
    for name in names:
        data = inside(root, name).read_bytes()
        files[name] = {"sha256": lf_digest(data), "bytes": len(data)}
        if name.startswith("wiki/") and name.endswith(".md"):
            text = data.decode("utf-8-sig")
            pages[name] = analyse_page(name, text)
            pages[name]["sha256"] = files[name]["sha256"]
            links.extend(page_links(root, name, text))

    # lanes and index membership
    indexed = defaultdict(list)
    drift = []
    for name, page in pages.items():
        if page["kind"] != "index":
            continue
        text = inside(root, name).read_text(encoding="utf-8-sig")
        for lane, target, row in index_rows(name, text):
            if urlsplit(target).scheme:
                continue
            target_name = ((root / name).parent / unquote(urlsplit(target).path)).resolve()
            try:
                target_name = target_name.relative_to(root).as_posix()
            except ValueError:
                continue
            indexed[target_name].append({"index": name, "lane": lane})
            other = pages.get(target_name)
            if not other:
                continue
            updated = row.get("Updated") or row.get("Closed")
            if updated and other["updated"] and updated != other["updated"] and "Updated" in row:
                drift.append({"index": name, "page": target_name, "column": "Updated",
                              "index_value": updated, "page_value": other["updated"]})
            status = row.get("Status")
            plan_status = other["metadata"].get("Plan status")
            if status and plan_status and status.split()[0].lower() != plan_status.split()[0].lower():
                drift.append({"index": name, "page": target_name, "column": "Status",
                              "index_value": status, "page_value": plan_status})
    for name, page in pages.items():
        page["lanes"] = indexed.get(name, [])
        page["historical"] = page["kind"] in {"plan-closed", "archive", "retired", "log", "log-segment"} or \
            any(HISTORICAL_LANE.search(lane["lane"]) for lane in page["lanes"])

    # inbound links, anchors, reachability
    inbound, content_inbound, broken, broken_anchor = defaultdict(set), defaultdict(set), [], []
    adjacency = defaultdict(set)
    for link in links:
        source, target = link["source"], link["target"]
        if not link["exists"]:
            broken.append(link)
            continue
        if target in pages:
            adjacency[source].add(target)
            if link["fragment"] and link["fragment"] not in pages[target]["anchors"]:
                broken_anchor.append(link)
            if source != target:
                inbound[target].add(source)
                if pages[source]["kind"] not in {"index", "log", "log-segment", "sleep"}:
                    content_inbound[target].add(source)
    reachable, pending = set(), ["wiki/index.md"] if "wiki/index.md" in pages else []
    while pending:
        current = pending.pop()
        if current not in reachable:
            reachable.add(current)
            pending.extend(adjacency[current] - reachable)
    for name, page in pages.items():
        page["inbound"] = sorted(inbound[name])
        page["content_inbound"] = sorted(content_inbound[name])

    content = {n: p for n, p in pages.items() if p["kind"] not in {"index", "log", "log-segment", "sleep"}}
    changed_since = set()
    if since:
        changed_since = {n for n in git(root, "log", f"--since={since}", "--name-only", "--format=",
                                        "--", "wiki", "raw").split("\n") if n}
        changed_since |= {line[3:] for line in git(root, "status", "--porcelain", "--", "wiki", "raw").splitlines()}
    for name, page in pages.items():
        page["changed_since"] = name in changed_since

    # prune-stale: status phrases in openings contradicted by later log events
    events = all_log_events(root, files)
    stale = []
    for name, page in content.items():
        # Lanes are invisible on the page itself, so only self-declared history is exempt.
        if page["kind"] in {"plan-closed", "archive", "retired"}:
            continue
        phrases = sorted({m.group(0).lower() for m in STALE.finditer(page["opening"])})
        base = PurePosixPath(name).name
        # A prompt or handoff is one-shot: any later activity may have consumed it.
        later = [{"log": e["log"], "date": e["date"], "heading": e["heading"]} for e in events
                 if e["date"] > (page["updated"] or "0000") and (page["kind"] == "prompt" or base in e["text"]
                 or (len(page["title"]) >= 12 and page["title"] in e["text"]))]
        if later and (phrases or page["kind"] == "prompt"):
            newer = sorted(n for n, p in content.items() if p["kind"] == "prompt" and n != name
                           and p["updated"] > (page["updated"] or "9999"))
            stale.append({"page": name, "kind": page["kind"], "updated": page["updated"], "phrases": phrases,
                          "newer_prompts": newer, "later_events": later[-5:], "later_event_count": len(later)})

    # consolidate: history-first and history-heavy pages
    history = []
    for name, page in content.items():
        share = page["history_words"] / page["words"] if page["words"] else 0
        if page["history_first"] or share > 0.25 or page["words"] > 5000:
            history.append({"page": name, "kind": page["kind"], "words": page["words"],
                            "history_words": page["history_words"], "history_share": round(share, 2),
                            "history_first": page["history_first"], "first_current_line": page["first_current_line"],
                            "sections": [{k: s[k] for k in ("line", "heading", "words", "history")}
                                         for s in page["sections"]]})
    history.sort(key=lambda h: -h["history_words"])

    # repair-references
    unindexed = sorted(n for n, p in content.items() if not p["lanes"])
    refs = {"broken_links": broken, "broken_anchors": broken_anchor, "index_drift": drift, "unindexed": unindexed}

    # make-connections
    def expected(page):
        return 1 if page["historical"] or page["kind"].startswith("plan") else 2
    below = [{"page": n, "kind": p["kind"], "content_inbound": len(p["content_inbound"]),
              "inbound": len(p["inbound"]), "expected_content_inbound": expected(p)}
             for n, p in content.items() if len(p["content_inbound"]) < expected(p) and not p["historical"]]
    terms = {}
    texts = {n: inside(root, n).read_text(encoding="utf-8-sig").lower() for n, p in content.items()}
    df = Counter()
    for name, text in texts.items():
        counts = Counter(w for w in WORD.findall(text) if w not in STOP)
        terms[name] = counts
        df.update(counts.keys())
    top = {}
    for name, counts in terms.items():
        scored = sorted(counts, key=lambda w: -counts[w] * math.log(len(terms) / df[w]) if df[w] < len(terms) else 0)
        top[name] = set(scored[:40])
    related = []
    ordered = sorted(top)
    for i, left in enumerate(ordered):
        for right in ordered[i + 1:]:
            if right in adjacency[left] or left in adjacency[right]:
                continue
            union = top[left] | top[right]
            score = len(top[left] & top[right]) / len(union) if union else 0
            if score >= 0.1:
                related.append({"pages": [left, right], "similarity": round(score, 2),
                                "shared_terms": sorted(top[left] & top[right])[:12]})
    related.sort(key=lambda r: -r["similarity"])
    symbols = code_symbols(root, graphs)
    mentions = []
    for name in texts:
        linked = {l["target"] for l in links if l["source"] == name}
        found = {}
        for span in set(re.findall(r"`([A-Za-z_][\w.]*)(?:\(\))?`", inside(root, name).read_text(encoding="utf-8-sig"))):
            for candidate in (span, span.rsplit(".", 1)[-1]):
                if candidate in symbols and not set(symbols[candidate]) & linked:
                    found[candidate] = symbols[candidate]
        if found:
            mentions.append({"page": name, "unlinked_code_symbols": dict(sorted(found.items())[:15]),
                             "count": len(found)})
    mentions.sort(key=lambda m: -m["count"])
    connect = {"below_expected": below, "orphans": sorted(n for n, p in content.items() if not p["inbound"]),
               "unreachable_from_index": sorted(set(content) - reachable) if "wiki/index.md" in pages else None,
               "related_unlinked": related[:25], "code_mentions": mentions[:25]}

    logs = analyse_logs(root, files, as_of, keep_days)
    graph_results = []
    for name in sorted(graphs):
        try:
            graph_results.append(graph_audit(root, name, [n for n in pages if pages[n]["kind"] != "sleep"]))
        except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
            graph_results.append({"path": name, "error": str(exc), "freshness": "unknown"})
    memory_result = memory_audit(memory) if memory else None

    total = sum(p["words"] for p in pages.values() if p["kind"] != "sleep")
    current = sum(p["words"] - p["history_words"] for p in pages.values()
                  if p["kind"] not in {"sleep", "log", "log-segment"} and not p["historical"])
    metrics = {
        "wiki_pages": sum(p["kind"] != "sleep" for p in pages.values()),
        "wiki_words": total, "current_truth_words": current,
        "current_truth_share": round(current / total, 3) if total else None,
        "marked_history_words_in_current_pages": sum(p["history_words"] for p in content.values() if not p["historical"]),
        "historical_page_words": sum(p["words"] for p in pages.values() if p["historical"] and p["kind"] != "sleep"),
        "stale_candidates": len(stale), "history_first_pages": sum(h["history_first"] for h in history),
        "broken_links": len(broken), "broken_anchors": len(broken_anchor), "index_drift": len(drift),
        "unindexed_pages": len(unindexed), "orphans": len(connect["orphans"]),
        "below_expected_links": len(below), "live_log_words": sum(l["words"] for l in logs.values()),
        "bad_seals": sum(not s["ok"] for l in logs.values() for s in l["seals"]),
        "graph_changed_inputs": sum(len(g.get("changed_inputs", [])) for g in graph_results),
        "graph_wiki_not_indexed": sum(len(g.get("wiki_not_indexed", [])) for g in graph_results),
        "raw_files": sum(n.startswith("raw/") for n in files),
    }
    pressure = None
    if since:
        new_entries = sum(1 for e in events if e["date"] >= since and (e["log"] in LOGS))
        reasons = []
        if new_entries >= 15:
            reasons.append(f"{new_entries} log entries since {since}")
        if len(changed_since) >= 10:
            reasons.append(f"{len(changed_since)} wiki/raw files changed since {since}")
        if metrics["graph_changed_inputs"]:
            reasons.append("graph is stale")
        pressure = {"since": since, "log_entries_since": new_entries, "files_changed_since": len(changed_since),
                    "graph_changed_inputs": metrics["graph_changed_inputs"], "sleep_recommended": bool(reasons),
                    "reasons": reasons}
    other = Counter(n.split("/")[0] for n in tracked if n.endswith((".md", ".drawio"))
                    and not n.startswith(("wiki/", "raw/")) and not excluded(n))
    return {
        "schema": "deep-sleep/snapshot@1", "as_of": as_of, "since": since, "git_head": git(root, "rev-parse", "HEAD").strip(),
        "exclusions": list(excludes), "files": files, "pages": pages, "links": links, "logs": logs,
        "graphs": graph_results, "memory": memory_result, "other_knowledge": dict(other.most_common()),
        "findings": {"stale": stale, "history": history, "refs": refs, "connect": connect},
        "metrics": metrics, "pressure": pressure,
        "limitations": [
            "Phrase, size, similarity and link-count signals nominate review; they never prove obsolescence.",
            "Anchors use GitHub-style slugs; other renderers may differ.",
            "Other tracked knowledge is counted, not audited; ignored private runtime data is outside scope.",
            "Hashes prove bytes only; matching graph inputs do not prove correct relationships.",
            "current_truth_share = words of non-historical pages minus their marked history, over all wiki words.",
        ],
    }


# ---------------------------------------------------------------- proposals and the gate

def staged_path(run, item_id, name):
    return Path(run) / "staged" / item_id / name


def freeze(root, run, draft):
    """Validate a drafted proposal and bind it to current bytes."""
    if not isinstance(draft.get("items"), list) or not draft["items"]:
        raise ValueError("proposal needs items")
    seen = set()
    for item in draft["items"]:
        item_id = item.get("id", "")
        if not re.fullmatch(r"DS-\d{2,}", item_id) or item_id in seen:
            raise ValueError(f"bad or duplicate id: {item_id!r}")
        seen.add(item_id)
        for key in ("module", "state", "title", "reason", "change", "validation", "rollback"):
            if not item.get(key):
                raise ValueError(f"{item_id}: missing {key}")
        if item["state"] not in {"ready", "candidate"}:
            raise ValueError(f"{item_id}: state is ready or candidate")
        writes = item.get("writes") or {}
        if item["state"] == "ready" and not writes and not item.get("outside_repo"):
            raise ValueError(f"{item_id}: a ready item names its exact writes (or is outside_repo)")
        item["preconditions"], item["staged"] = {}, {}
        for name, mode in writes.items():
            if mode not in MODES:
                raise ValueError(f"{item_id}: unknown write mode {mode}")
            if mode == "native":
                # A native builder (e.g. a graph refresh) owns this folder; its command is the change.
                if not item.get("command") or name.split("/")[0] in {"raw", "wiki", ".git"}:
                    raise ValueError(f"{item_id}: native writes need a command and a non-knowledge folder")
                inside(root, name.rstrip("/"))
                continue
            path = inside(root, name)
            if name.split("/")[0] in {"raw", ".git"} or SEGMENT.match(name) and mode != "rotate":
                raise ValueError(f"{item_id}: protected path {name}")
            if mode in {"append", "rotate"} and name not in LOGS and not SEGMENT.match(name):
                raise ValueError(f"{item_id}: {mode} applies to canonical logs only")
            if name in LOGS and mode not in {"append", "rotate"}:
                raise ValueError(f"{item_id}: canonical logs change only by append or rotate")
            if mode == "rotate" and name in LOGS and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", item.get("rotate_before", "")):
                raise ValueError(f"{item_id}: rotate needs rotate_before YYYY-MM-DD")
            item["preconditions"][name] = lf_digest(path.read_bytes()) if path.is_file() else None
            if mode == "remove" and (name in LOGS or name in INDEXES):
                raise ValueError(f"{item_id}: canonical logs and indexes are never removed")
            if mode == "create" or (mode == "rotate" and SEGMENT.match(name)):
                if path.exists():
                    raise ValueError(f"{item_id}: {name} already exists")
            elif not path.is_file():
                raise ValueError(f"{item_id}: {name} does not exist")
            if mode in {"replace", "create", "index", "append"} and item["state"] == "ready":
                staged = staged_path(run, item_id, name)
                if not staged.is_file():
                    raise ValueError(f"{item_id}: stage the new content at {staged}")
                item["staged"][name] = lf_digest(staged.read_bytes())
            if mode == "index" and item["state"] == "ready":
                base = Path(run) / "base" / item_id / name
                base.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, base)
        for name in item.get("evidence_files", []):
            item["preconditions"].setdefault(name, lf_digest(inside(root, name).read_bytes()))
    return draft


def checklist(proposal):
    rows = ["| Approve | ID | Module | Item | Writes | State |", "|---|---|---|---|---|---|"]
    for item in proposal["items"]:
        writes = ", ".join(f"`{n}` ({m})" for n, m in (item.get("writes") or {}).items()) or "none"
        box = "[ ]" if item["state"] == "ready" else "n/a"
        rows.append(f"| {box} | {item['id']} | {item['module']} | {item['title']} | {writes} | {item['state']} |")
    return "\n".join(rows)


def gate(root, proposal_path, approval_path, selected):
    proposal, approval = read_json(proposal_path), read_json(approval_path)
    if approval.get("proposal_sha256") != digest(Path(proposal_path).read_bytes()):
        raise ValueError("approval does not bind this exact proposal")
    if not approval.get("human_message", "").strip() or not approval.get("recorded_at", "").strip():
        raise ValueError("record the human's actual approval and time")
    if not selected or len(selected) != len(set(selected)):
        raise ValueError("select unique explicit item IDs")
    if not set(selected) <= set(approval.get("approved_ids", [])):
        raise ValueError("selection includes an unapproved item")
    items = {item["id"]: item for item in proposal["items"]}
    if not set(selected) <= set(items):
        raise ValueError("unknown proposal IDs")
    run = Path(proposal_path).parent
    exclusive = {}
    for item_id in selected:
        item = items[item_id]
        if item.get("state") != "ready":
            raise ValueError(f"{item_id}: a candidate needs a concrete revision and new approval")
        if not set(item.get("depends_on", [])) <= set(selected):
            raise ValueError(f"{item_id}: select and approve its dependencies too")
        for name, mode in item["writes"].items():
            if mode == "native":
                continue
            path = inside(root, name)
            expected = item["preconditions"].get(name)
            actual = lf_digest(path.read_bytes()) if path.is_file() else None
            if mode in {"replace", "create", "remove"} and actual != expected:
                raise ValueError(f"{item_id}: changed since review: {name}")
            if mode in {"replace", "create", "remove"}:
                if name in exclusive:
                    raise ValueError(f"{item_id}: {name} is also written by {exclusive[name]}; combine them")
                exclusive[name] = item_id
            if mode == "rotate" and SEGMENT.match(name) and path.exists():
                raise ValueError(f"{item_id}: {name} already exists")
            staged = item.get("staged", {}).get(name)
            if staged and lf_digest(staged_path(run, item_id, name).read_bytes()) != staged:
                raise ValueError(f"{item_id}: staged content changed after the proposal was frozen")
            if (root / ".git").exists() and git(root, "status", "--porcelain", "--", name).strip() \
                    and mode != "create":
                raise ValueError(f"{item_id}: {name} has uncommitted changes; settle them outside the sleep")
        for name, expected in item["preconditions"].items():
            if name not in item["writes"]:
                path = inside(root, name)
                if (lf_digest(path.read_bytes()) if path.is_file() else None) != expected:
                    raise ValueError(f"{item_id}: evidence changed since review: {name}")
    return {"selected": selected, "notice": "Consistency only: check in the conversation that a human sent the approval."}


def replace_file(target, data):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".deep-sleep-", delete=False) as out:
        out.write(data)
        temporary = Path(out.name)
    os.replace(temporary, target)


def apply(root, proposal_path, approval_path, selected, wiki_scripts=None):
    gate(root, proposal_path, approval_path, selected)
    proposal = read_json(proposal_path)
    items = {item["id"]: item for item in proposal["items"]}
    run, report = Path(proposal_path).parent, []
    for item_id in selected:
        item, done, manual = items[item_id], [], []
        if item.get("outside_repo"):
            manual.append(f"outside the repository, by hand: {item['change']}")
        for name, mode in item["writes"].items():
            planning = ["--planning"] if name.startswith("wiki/planning/") else []
            if mode in {"replace", "create"}:
                replace_file(inside(root, name), staged_path(run, item_id, name).read_bytes())
                done.append(name)
                continue
            if mode == "rotate" and SEGMENT.match(name):
                continue  # created by the log rotation below
            if mode == "native":
                manual.append(item["command"])
                continue
            if mode == "remove":
                inside(root, name).unlink()
                done.append(name)
                continue
            script = {"index": "wiki_index.py", "append": "wiki_log.py", "rotate": "wiki_log.py"}[mode]
            args = {"index": ["--base-file", str(run / "base" / item_id / name),
                              "--updated-file", str(staged_path(run, item_id, name))],
                    "append": ["--entry-file", str(staged_path(run, item_id, name))],
                    "rotate": ["--rotate", item.get("rotate_before", "")]}[mode]
            command = [sys.executable, "-X", "utf8", "-B", str(Path(wiki_scripts or "<wiki-skill>/scripts") / script),
                       str(root), *planning, *args]
            if not wiki_scripts:
                manual.append(" ".join(command))
                continue
            result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
            if result.returncode:
                raise ValueError(f"{item_id}: {script} failed: {result.stderr.strip() or result.stdout.strip()}")
            done.append(name)
            if mode == "rotate":
                done += [n for n in item["writes"] if SEGMENT.match(n)]
        paths = " ".join(done)
        report.append({"id": item_id, "written": done, "run_yourself": manual,
                       "commit": f'git add -- {paths} && git commit -m "sleep({item_id}): {item["title"]}" -- {paths}'
                       if done else None})
    return report


def compare(before, after, allowed=()):
    left, right = before["files"], after["files"]
    changed = sorted(n for n in left.keys() | right.keys() if left.get(n) != right.get(n))
    def permitted(name):
        return any(name == a or (a.endswith("/") and name.startswith(a)) for a in allowed)
    unexpected = [n for n in changed if not permitted(n) or n.startswith("raw/")]
    lost = {}
    for name, info in before.get("logs", {}).items():
        later = set(after.get("logs", {}).get(name, {}).get("fingerprints", []))
        missing = [f for f in info.get("fingerprints", []) if f not in later]
        if missing:
            lost[name] = len(missing)
    bad_seals = [s for l in after.get("logs", {}).values() for s in l.get("seals", []) if not s["ok"]]
    deltas = {}
    for key, value in after.get("metrics", {}).items():
        old = before.get("metrics", {}).get(key)
        if isinstance(value, (int, float)) and isinstance(old, (int, float)):
            deltas[key] = {"before": old, "after": value, "delta": round(value - old, 3)}
    return {"changed": changed, "unexpected": sorted(set(unexpected)), "lost_log_entries": lost,
            "bad_seals": bad_seals, "scope_matches": before["exclusions"] == after["exclusions"],
            "metrics": deltas}


def vanished(root, base, head):
    """Removed non-blank lines of changed Markdown that occur in no changed file of the head."""
    names = [n for n in git(root, "diff", "--name-only", f"{base}..{head}").splitlines() if n.endswith(".md")]
    after = "\n".join(git(root, "show", f"{head}:{n}") for n in names)
    present = {line.strip() for line in after.splitlines()}
    result = {}
    for name in names:
        removed = [line[1:].strip() for line in git(root, "diff", "-U0", f"{base}..{head}", "--", name).splitlines()
                   if line.startswith("-") and not line.startswith("---") and line[1:].strip()]
        missing = [line for line in removed if line not in present]
        if missing:
            result[name] = missing
    return {"base": base, "head": head, "changed_markdown": names, "vanished_lines": result}


# ---------------------------------------------------------------- CLI

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    init = sub.add_parser("init")
    init.add_argument("--root", type=Path, required=True)
    init.add_argument("--as-of", required=True)
    s = sub.add_parser("scan")
    s.add_argument("--root", type=Path, required=True)
    s.add_argument("--as-of", required=True, help="human-local YYYY-MM-DD")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--exclude", action="append", default=[])
    s.add_argument("--graph", action="append", default=[])
    s.add_argument("--memory", type=Path, help="auto-memory folder to audit")
    s.add_argument("--since", help="last sleep date: enables pressure and changed-first packets")
    s.add_argument("--keep-days", type=int, default=30)
    show = sub.add_parser("show")
    show.add_argument("--snapshot", type=Path, required=True)
    show.add_argument("--section", required=True,
                      choices=["metrics", "pressure", "stale", "history", "refs", "connect", "logs", "graphs",
                               "memory", "pages", "other_knowledge", "limitations"])
    show.add_argument("--offset", type=int, default=0)
    show.add_argument("--limit", type=int, default=10)
    p = sub.add_parser("propose")
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--draft", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True, help="frozen proposal, inside the run directory")
    d = sub.add_parser("diff")
    d.add_argument("--root", type=Path, required=True)
    d.add_argument("--proposal", type=Path, required=True)
    d.add_argument("--id", action="append")
    for name in ("preflight", "apply"):
        g = sub.add_parser(name)
        g.add_argument("--root", type=Path, required=True)
        g.add_argument("--proposal", type=Path, required=True)
        g.add_argument("--approval", type=Path, required=True)
        g.add_argument("--select", nargs="+", required=True)
        if name == "apply":
            g.add_argument("--wiki-scripts", type=Path, help="installed karpathy-llm-wiki scripts folder")
    c = sub.add_parser("compare")
    c.add_argument("--before", type=Path, required=True)
    c.add_argument("--after", type=Path, required=True)
    c.add_argument("--allow", nargs="*", default=[])
    v = sub.add_parser("vanished")
    v.add_argument("--root", type=Path, required=True)
    v.add_argument("--base", required=True, help="revision before the sleep")
    v.add_argument("--head", required=True, help="the sleep branch")
    lv = sub.add_parser("logview")
    lv.add_argument("--root", type=Path, required=True)
    lv.add_argument("--log", choices=LOGS, required=True)
    lv.add_argument("--since", required=True)
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        if args.command == "init":
            date.fromisoformat(args.as_of)
            root = args.root.resolve()
            git_dir = git(root, "rev-parse", "--absolute-git-dir").strip()
            base = Path(git_dir) / "deep-sleep" if git_dir else root.parent / f".{root.name}-deep-sleep"
            run, n = base / args.as_of, 1
            while run.exists():
                n += 1
                run = base / f"{args.as_of}-{n}"
            dirty = [l[3:] for l in git(root, "status", "--porcelain", "--", "wiki", "raw").splitlines()]
            write_new(run / "run.json", {"as_of": args.as_of, "root": str(root),
                                         "head": git(root, "rev-parse", "HEAD").strip(),
                                         "branch": git(root, "branch", "--show-current").strip(),
                                         "dirty_knowledge": dirty})
            print(run)
        elif args.command == "scan":
            root = args.root.resolve()
            out = args.out.resolve()
            if any(out.is_relative_to(root / p) for p in ("wiki", "raw", "graphify-out")):
                raise ValueError("write snapshots to the run directory, not into knowledge folders")
            result = scan(root, args.as_of, args.exclude, args.graph, args.memory, args.since, args.keep_days)
            write_new(out, result)
            print(json.dumps({"metrics": result["metrics"], "pressure": result["pressure"]}, indent=2))
        elif args.command == "show":
            data = read_json(args.snapshot)
            if args.section == "pages":
                pages = data["pages"]
                order = sorted(pages, key=lambda n: (not pages[n]["changed_since"], -pages[n]["words"], n))
                chunk = {n: {k: v for k, v in pages[n].items() if k not in {"opening", "anchors", "headings"}}
                         for n in order[args.offset:args.offset + args.limit]}
                value = {"total": len(order), "offset": args.offset, "pages": chunk}
            else:
                value = data["findings"].get(args.section, data.get(args.section))
                if isinstance(value, list):
                    value = {"total": len(value), "offset": args.offset,
                             "items": value[args.offset:args.offset + args.limit]}
            print(json.dumps(value, indent=2, ensure_ascii=False))
        elif args.command == "propose":
            out = args.out.resolve()
            proposal = freeze(args.root.resolve(), out.parent, read_json(args.draft))
            write_new(out, proposal)
            print(f"proposal sha256: {digest(out.read_bytes())}\n")
            print(checklist(proposal))
        elif args.command == "diff":
            proposal = read_json(args.proposal)
            run = args.proposal.resolve().parent
            for item in proposal["items"]:
                if args.id and item["id"] not in args.id:
                    continue
                for name in item.get("staged", {}):
                    path = inside(args.root.resolve(), name)
                    old = path.read_text(encoding="utf-8-sig").splitlines(True) if path.is_file() else []
                    new = staged_path(run, item["id"], name).read_text(encoding="utf-8-sig").splitlines(True)
                    if item["writes"][name] == "append":
                        old, new = [], ["(appended through the wiki log helper)\n"] + new
                    sys.stdout.writelines(difflib.unified_diff(old, new, f"a/{name}", f"b/{name} [{item['id']}]"))
        elif args.command == "preflight":
            print(json.dumps(gate(args.root.resolve(), args.proposal, args.approval, args.select), indent=2))
        elif args.command == "apply":
            print(json.dumps(apply(args.root.resolve(), args.proposal, args.approval, args.select,
                                   args.wiki_scripts), indent=2))
        elif args.command == "compare":
            result = compare(read_json(args.before), read_json(args.after), args.allow)
            print(json.dumps(result, indent=2))
            return int(bool(result["unexpected"] or result["lost_log_entries"] or result["bad_seals"])
                       or not result["scope_matches"])
        elif args.command == "vanished":
            print(json.dumps(vanished(args.root.resolve(), args.base, args.head), indent=2, ensure_ascii=False))
        else:
            date.fromisoformat(args.since)
            text = inside(args.root.resolve(), args.log).read_text(encoding="utf-8-sig")
            print(f"# Derived recent view of {args.log} (canonical history unchanged)\n")
            for entry in log_entries(text):
                if entry["date"] >= args.since:
                    print(entry["text"] + "\n")
        return 0
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
