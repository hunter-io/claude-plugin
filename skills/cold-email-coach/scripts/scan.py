#!/usr/bin/env python3
"""
Mechanical wording scanner used by check_email.py.

Word and phrase lists are read from the ```signals blocks in
references/signal-library.md. Sentence shapes live in SHAPES below. Prose in the
library is never read, so examples and recommended rewrites cannot become
search terms.

Typical use:

    # 1. scan, and write a decisions template for every flag
    python scripts/scan.py draft.md --format email --write-decisions decisions.json

    # 2. edit the text, fill in decisions.json, then verify the final text
    python scripts/scan.py draft.md --format email --decisions decisions.json --verify

Options:
    --format     social | ad | subject | email | landing | board | report |
                 blog | guide | article | reply | doc   (sets the scoring band)
    --audience   hunter (default) | none
    --include-quotes   also scan text inside double quotation marks
    --write-decisions PATH   write a decisions template for every current flag
    --decisions PATH         read decisions (cleared / kept, with reasons)
    --verify                 fail unless every flag has a decision, no hard rule
                             is kept, and the result meets --target
    --target     green (default) | yellow
    --export-spec PATH       write the compiled signals as JSON for the checker page

The last lines of output are a receipt to paste under the deliverable.
Exit code is 1 when --verify fails, otherwise 0.
"""

import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "references", "signal-library.md")
FLAGS = re.IGNORECASE | re.ASCII

# `*` in a term: one to four tokens, stopping at sentence punctuation.
WILD = r"[^\s.!?]+(?:\s+[^\s.!?]+){0,3}"

LABELS = ["🟢 Reads human", "🟡 AI-adjacent", "🟠 Clearly AI", "🔴 Full AI draft"]

# name, max words, [green, yellow, orange ceilings], (Tier 1 distinct -> orange, -> red)
BANDS = [
    ("social", 300, [1, 3, 6], (3, 5)),
    ("email", 400, [2, 4, 8], (3, 5)),
    ("mid-length (landing page, board pack section)", 900, [3, 7, 13], (4, 7)),
    ("blog and long-form", 2000, [5, 12, 22], (6, 10)),
    ("extended long-form", 10 ** 9, [12, 28, 50], (8, 14)),
]
FORMAT_FAMILY = {
    "social": 0, "ad": 0, "subject": 0,
    "email": 1,
    "landing": 2, "board": 2, "report": 2, "page": 2,
    "blog": 3, "guide": 3, "article": 3, "longform": 3,
    "reply": None, "doc": None,
}
NO_CONTRACTION_CHECK = {"board", "report"}

SUBORD = set("""if when whenever while because since after before once although though as so
but then yes no hi hey hello thanks ok okay also however still now today yesterday tomorrow in
on at by for during until unless with without from to of like sure well first second finally
instead otherwise meanwhile""".split())
PRONOUNS = {"i", "we", "you", "they", "he", "she", "it"}

# ---------------------------------------------------------------------------
# Shapes. cat, tier, label, regex, and options. These are code because a word
# list cannot express them. Each one is documented in signal-library.md.
#   ci       case-insensitive
#   hard     hard style rule
#   confirm  candidate, not scored until the reading pass confirms it
#   count    "instance" (each hit scores) or "rule" (one per label)
#   post     name of a post-filter applied to each match
# Keep every regex valid in both Python and JavaScript: fixed-width
# lookbehinds, no inline flags, no named groups.
# ---------------------------------------------------------------------------
BRITISH = (
    r"\b(?:humanis|prioritis|organis|optimis|recognis|summaris|categoris|personalis|customis|"
    r"maximis|minimis|utilis|realis|standardis|finalis|visualis|monetis|capitalis|emphasis|"
    r"apologis|criticis|normalis|specialis|centralis|synchronis|authoris|memoris|modernis|"
    r"mobilis|sanitis|digitalis|operationalis|strategis|incentivis|familiaris|theoris)"
    r"(?:e|es|ed|ing|ation|ations|er|ers)\b"
    r"|\b(?:analys|paralys|catalys)(?:e|es|ed|ing)\b"
    r"|\b(?:behavio|colo|favo|hono|labo|flavo|neighbo|humo|rumo|endeavo|harbo|vigo|savo|armo)"
    r"ur(?:s|ed|ing|ite|ites|able|al|ful|hood|less)?\b"
    r"|\b(?:centre|centres|theatre|theatres|programme|programmes|catalogue|catalogues|licence|"
    r"licences|defence|offence|whilst|amongst|cheque|cheques|enrolment|fulfil|fulfilment|"
    r"travelled|travelling|traveller|cancelled|cancelling|modelling|labelled|labelling|grey|"
    r"aluminium|tyre|tyres|storey|manoeuvre|judgement|ageing)\b"
)
HEDGE = r"(?:may|might|could|potentially|possibly|perhaps)"
ITEM = r"[\w'-]+(?: [\w'-]+){0,2}"

SHAPES = [
    # Category 1
    dict(cat=1, tier=1, label="em dash", rx="\u2014", hard=True, count="rule"),
    dict(cat=1, tier=1, label="dash used as an em dash",
         rx=r"(?<=[\w,.)'\"])\s+(?:\u2013|--|-)\s+(?=[\w('\"])", hard=True, count="rule"),
    dict(cat=1, tier=1, label="missing Oxford comma",
         rx=r"(?<![\w'-])(" + ITEM + r"), (" + ITEM + r") (?:and|or) [\w'-]+",
         ci=True, hard=True, confirm=True, count="rule", post="oxford"),
    dict(cat=1, tier=1, label="list missing its final and/or",
         rx=r"(?<![\w'-])(?:" + ITEM + r", ){2,}" + ITEM + r"(?=\s*[.!?;)]|\s*$)",
         ci=True, hard=True, confirm=True, count="rule", post="final_conj"),
    dict(cat=1, tier=2, label='numeric range written as "to"',
         rx=r"(?<!from )(?<!fell )(?<!rose )(?<!went )(?<!grew )\b\d{1,3}(?:,\d{3})*%?\s+to\s+\d{1,3}(?:,\d{3})*%?\b",
         ci=True, hard=True, count="rule"),
    dict(cat=1, tier=1, label="British spelling", rx=BRITISH, ci=True, hard=True, count="rule"),
    dict(cat=1, tier=2, label="ellipsis for drama", rx=r"\.\.\.|\u2026", confirm=True, count="rule"),
    # Category 4
    dict(cat=4, tier=1, label='"It\'s not X, it\'s Y"',
         rx=r"\bit'?s not\b[^.!?]{0,60}[.,;]\s*it'?s\b", ci=True),
    dict(cat=4, tier=1, label='"That\'s not X, that\'s Y"',
         rx=r"\b(?:that'?s not|this isn'?t|that isn'?t)\b[^.!?]{0,60}[.,;]\s*(?:it|this|that)'?s\b", ci=True),
    dict(cat=4, tier=1, label='"Not just X, but Y"', rx=r"\bnot just\b[^.!?]{0,60}\bbut\b", ci=True),
    dict(cat=4, tier=1, label='"Not because X. But because Y"',
         rx=r"\bnot because\b[^.!?]{0,60}[.,;]\s*but because\b", ci=True),
    dict(cat=4, tier=1, label='"Not by X, but by Y"', rx=r"\bnot by\b[^.!?]{0,60}[.,;]?\s*but by\b", ci=True),
    dict(cat=4, tier=1, label='"No X. No Y. Just Z."', rx=r"\bNo [\w ]{1,20}\.\s*No [\w ]{1,20}\.\s*Just\b"),
    dict(cat=4, tier=1, label="stacked one- or two-word sentences",
         rx=r"(?:^|(?<=[.!?]\s))(?:[\w'-]+(?: [\w'-]+)?[.!]\s+){2}[\w'-]+(?: [\w'-]+)?[.!](?=\s|$)"),
    dict(cat=4, tier=1, label='"The result? Y"',
         rx=r"\b(?:the|and the) (?:result|answer|fix|kicker|catch|problem|truth|secret|twist|outcome|takeaway|best part|worst part)\?",
         ci=True),
    dict(cat=4, tier=1, label='"And the X? Y."', rx=r"\bAnd the [\w ]{1,20}\?\s"),
    dict(cat=4, tier=2, label="rhetorical question then short answer",
         rx=r"\?\s+[A-Z][\w' ]{1,28}[.!](?=\s|$)", confirm=True),
    # Category 6
    dict(cat=6, tier=2, label="stacked hedging",
         rx=r"\b" + HEDGE + r"\b[^.!?\n]{0,80}\b" + HEDGE + r"\b", ci=True, confirm=True),
    # Category 2
    dict(cat=2, tier=1, label="listicle header",
         rx=r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:things|reasons|ways|lessons|takeaways|mistakes|tips)\s+(?:worth knowing|to know|you need)\b",
         ci=True),
    # Category 8
    dict(cat=8, tier=1, label="load-bearing-noun copula",
         rx=r"\bis the (?:thing|layer|diagnostic|reframe|headline|key|move|shift|lever|unlock|difference|piece)\b[^.!?]{0,40}\bthat\b",
         ci=True),
    dict(cat=8, tier=1, label="telegraphic fragment", rx=r"\bSame [\w ]{1,30}, [\w%$+ ]{1,40}\.", confirm=True),
    dict(cat=8, tier=1, label="colon throat-clearing",
         rx=r"\b(?:why this matters|why it matters|the reason this matters|the takeaway(?: here)?|what this means|the short version|the bottom line|the upshot|the catch)\b[^:\n]{0,40}:",
         ci=True),
    dict(cat=8, tier=1, label="unnatural source attribution",
         rx=r"\b\d+:\d{2}\s*(?:-|minute |second )?clip\b|\bin a \d+:\d{2}\b|\b\d+-second clip\b", ci=True),
    dict(cat=8, tier=1, label="adverb-amplified doom",
         rx=r"\b(?:quietly|silently|slowly|secretly)\s+(?:destroy|kill|erod|tank|cost|compound|bleed|drain|sabotag|ruin)\w*",
         ci=True),
    dict(cat=8, tier=1, label="appended fragment for punch",
         rx=r"\u2014\s*(?:and|but|or|just|plus)\s+(?:the |a |an |its |your |their )?[\w-]+(?:\s+[\w-]+)?\.(?=\s|$)",
         ci=True),
    dict(cat=8, tier=1, label="appended fragment for punch",
         rx=r"\.\s+(?:And|But|Or|Just|Plus)\s+(?:the |a |an |its |your |their )?[\w-]+(?:\s+[\w-]+)?\.(?=\s|$)"),
    dict(cat=8, tier=1, label="appended fragment for punch",
         rx=r"(?<=[.!]\s)(?:Every|Each) (?:time|single time)\.", confirm=True),
    dict(cat=8, tier=1, label="fake weekday actionability",
         rx=r"\b(?:first thing you do on|before|by|start your|your first move on)\s+(?:monday|tuesday|wednesday|thursday|friday)(?: morning)?\b",
         ci=True, confirm=True),
    dict(cat=8, tier=2, label="fake-specific duration",
         rx=r"\b(?:about|roughly|around)\s+\w+\s+(?:weeks?|months?|days?)\s+in\b", ci=True, confirm=True),
    dict(cat=8, tier=2, label="over-broad audience claim",
         rx=r"\b(?:most|many) (?:founders|marketers|companies|people|businesses|salespeople|reps)\b",
         ci=True, confirm=True),
    dict(cat=8, tier=2, label='"teams" as a generic audience label',
         rx=r"\b(?:most|many|some|all|top|smart|successful|high-performing|winning|the best|the top|the strongest)\s+"
            r"(?:(?:sales|marketing|outbound|growth|revops|gtm|b2b)\s+)?teams\b|\bteams (?:that|who)\b",
         ci=True, hard=True, confirm=True, count="rule"),
    dict(cat=8, tier=1, label="abstract cost comparison",
         rx=r"\bcost(?:s|ing)?\s+(?:you\s+|them\s+|us\s+)?(?:far\s+|much\s+|a lot\s+)?(?:more|less)\s+than\b(?!\s*[$\d])",
         ci=True, hard=True, confirm=True, count="rule"),
    # House-style word rules for comparisons, approximations, and delegation
    dict(cat=3, tier=2, label='"against" in a comparison',
         rx=r"\d[^.!?]{0,80}?\bagainst\s+(?:(?:just|only|an?|the|average|of|roughly|around|about)\s+){0,3}[$~]?\d",
         ci=True, hard=True, count="rule"),
    dict(cat=1, tier=2, label="approximation word before a number",
         rx=r"\b(?:around|roughly|approximately)\s+(?!\d{1,2}(?::\d{2})?\s*(?:am|pm)\b)[$~]?\d",
         ci=True, hard=True, count="rule"),
    dict(cat=1, tier=2, label="approximation word before a number",
         rx=r"\babout\s+(?!(?:19|20)\d\d\b)(?!\d{1,2}(?::\d{2})?\s*(?:am|pm)\b)[$~]?\d",
         ci=True, hard=True, confirm=True, count="rule"),
    dict(cat=1, tier=2, label="approximation word before a number",
         rx=r"\b(?:around|roughly|approximately)\s+(?:twice|double|triple|half|a third|a quarter|two-thirds|three-quarters|(?:two|three|four|five|six|seven|eight|nine|ten)\s+times|(?:one|two|three|four|five|six|seven|eight|nine)\s+(?:in|out of)\s+(?:two|three|four|five|six|seven|eight|nine|ten))\b",
         ci=True, hard=True, count="rule"),
    dict(cat=1, tier=2, label="approximation word before a number",
         rx=r"\babout\s+(?:twice|double|triple|half|a third|a quarter|two-thirds|three-quarters|(?:two|three|four|five|six|seven|eight|nine|ten)\s+times|(?:one|two|three|four|five|six|seven|eight|nine)\s+(?:in|out of)\s+(?:two|three|four|five|six|seven|eight|nine|ten))\b",
         ci=True, hard=True, confirm=True, count="rule"),
    dict(cat=1, tier=2, label='"vs" without a period', rx=r"\bvs\b(?!\.)", hard=True, count="rule"),
    dict(cat=3, tier=2, label='"handle" as delegation',
         rx=r"\b(?:let|lets|letting|have|has)\s+(?!to\b)[\w'-]+(?:\s+(?!to\b)[\w'-]+)?\s+handle\w*"
            r"|\bhandles?\s+(?:it|them|this|that|everything|the rest)\s+for you\b",
         ci=True, hard=True, count="rule"),
    # Category 4, repeated words across list items: "a new boat, a new car"
    dict(cat=4, tier=2, label="repeated words across list items",
         rx=r"(?<![\w'-])((?:[\w'-]+\s+[\w'-]+|(?!(?:a|an|the|to|of|in|on|for|by|with|at|and|or|your|our|their|"
            r"my|his|her|its|this|that|these|those|is|are|was|it|you|we|they|i|be|no|not|as|from|so|if|but)\b)"
            r"[\w'-]+)\s+)[\w'-]+,\s+\1(?=[\w'-])",
         ci=True, hard=True, count="rule"),
    dict(cat=8, tier=2, label="unsubstantiated superlative",
         rx=r"\bthe (?:number[- ]one|single biggest|single most important|most important|biggest) (?:reason|thing|factor|mistake)\b",
         ci=True, confirm=True),
    # Category 9
    dict(cat=9, tier=1, label='"I used to X. Now I Y."', rx=r"\bI used to\b[^.!?]{0,80}[.!]\s+Now I\b", ci=True),
]
for s in SHAPES:
    s.setdefault("ci", False)
    s.setdefault("hard", False)
    s.setdefault("confirm", False)
    s.setdefault("count", "instance")
    s.setdefault("post", None)
    s["kind"] = "shape"
    s["group"] = "shape"


# ---------------------------------------------------------------------------
# Library parsing
# ---------------------------------------------------------------------------
def inflect(word):
    """Regex for the common forms of one lowercase word."""
    w = word.lower()
    if len(w) < 3 or not re.fullmatch(r"[a-z]+(?:-[a-z]+)*", w):
        return re.escape(word)
    if w.endswith("e") and not w.endswith("ee"):
        return re.escape(w[:-1]) + r"(?:e|es|ed|ing|ely)"
    if re.search(r"[^aeiou]y$", w):
        return re.escape(w[:-1]) + r"(?:y|ies|ied|ying)"
    if re.search(r"(?:s|sh|ch|x|z)$", w):
        return re.escape(w) + r"(?:es|ed|ing|ly)?"
    if len(w) <= 4 and re.fullmatch(r"[^aeiou]*[aeiou][bdgklmnprtvz]", w):
        c = w[-1]
        return re.escape(w) + r"(?:s|" + c + "ed|" + c + "ing|" + c + "er)?"
    return re.escape(w) + r"(?:s|ed|ing|ly)?"


def term_regex(term, forms):
    parts = []
    for i, tok in enumerate(term.split()):
        if tok.startswith("*"):
            parts.append(WILD + re.escape(tok[1:]))
        elif forms and i == 0:
            parts.append(inflect(tok))
        else:
            parts.append(re.escape(tok))
    return r"(?<![\w-])" + r"\s+".join(parts) + r"(?![\w-])"


def phrase_regex(phrase):
    return r"(?<![\w-])" + r"\s+".join(re.escape(t) for t in phrase.split()) + r"(?![\w-])"


class LibraryError(Exception):
    pass


def parse_library(path=LIB):
    """Return (signals, allow) from the fenced blocks in the library."""
    text = open(path, encoding="utf-8").read()
    signals, allow = [], {}
    blocks = re.findall(r"^```(signals|allow)[ \t]*\n(.*?)^```", text, re.M | re.S)
    if not blocks:
        raise LibraryError("no ```signals blocks found in " + path)
    for kind, body in blocks:
        lines = [ln.strip() for ln in body.split("\n")]
        lines = [ln for ln in lines if ln and not ln.startswith("#")]
        if not lines:
            continue
        if kind == "allow":
            m = re.fullmatch(r"audience:\s*(\S+)", lines[0])
            if not m:
                raise LibraryError("allow block must start with 'audience: name': " + lines[0])
            allow.setdefault(m.group(1).lower(), []).extend(lines[1:])
            continue
        opts = {}
        for part in lines[0].split("|"):
            if ":" not in part:
                raise LibraryError("bad signals header: " + lines[0])
            k, v = part.split(":", 1)
            opts[k.strip().lower()] = v.strip()
        for req in ("cat", "tier", "label"):
            if req not in opts:
                raise LibraryError("signals header missing '%s': %s" % (req, lines[0]))
        cat, tier = int(opts["cat"]), int(opts["tier"])
        yes = lambda k: opts.get(k, "no").lower() == "yes"
        for term in lines[1:]:
            signals.append(dict(
                kind="term", cat=cat, tier=tier, label=term.lower(), group=opts["label"],
                rx=term_regex(term, yes("forms")), ci=True, hard=yes("hard"),
                confirm=yes("confirm"), count="rule" if yes("hard") else "term", post=None,
            ))
    # One entry per term: keep the strongest version if a term is listed twice.
    best = {}
    for s in signals:
        k = s["label"]
        if k not in best or (s["hard"], -s["tier"], not s["confirm"]) > (
                best[k]["hard"], -best[k]["tier"], not best[k]["confirm"]):
            best[k] = s
    return list(best.values()), allow


def compile_spec(path=LIB):
    terms, allow = parse_library(path)
    sigs = []
    for i, s in enumerate(SHAPES + terms):
        d = dict(s)
        d["id"] = i
        sigs.append(d)
    return {"signals": sigs, "allow": {k: [phrase_regex(p) for p in v] for k, v in allow.items()},
            "bands": BANDS, "labels": LABELS, "format_family": FORMAT_FAMILY,
            "no_contraction_check": sorted(NO_CONTRACTION_CHECK),
            "subord": sorted(SUBORD), "pronouns": sorted(PRONOUNS), "item": ITEM}


# ---------------------------------------------------------------------------
# Text preparation
# ---------------------------------------------------------------------------
def normalize(text):
    text = text.replace("\r\n", "\n")
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u201e", '"'),
                 ("\u00a0", " ")):
        text = text.replace(a, b)
    return text


def _blank(m):
    return re.sub(r"[^\n]", " ", m.group(0))


def mask(text, include_quotes=False):
    """Blank out code, URLs, and quoted spans, keeping every position intact."""
    text = re.sub(r"^```.*?^```", _blank, text, flags=re.M | re.S)
    text = re.sub(r"`[^`\n]+`", _blank, text)
    text = re.sub(r"https?://[^\s)\]>]+", _blank, text)
    quoted = 0
    if not include_quotes:
        quoted = len(re.findall(r'"[^"\n]{1,300}"', text))
        text = re.sub(r'"[^"\n]{1,300}"', _blank, text)
    return text, quoted


def apply_allow(text, patterns):
    for p in patterns:
        text = re.sub(p, _blank, text, flags=FLAGS)
    return text


# ---------------------------------------------------------------------------
# Post-filters. Mirrored in engine.js.
# ---------------------------------------------------------------------------
def _first_word_of_sentence(line, start):
    prefix = line[:start]
    cut = max(prefix.rfind(c) for c in ".!?:;")
    head = (prefix[cut + 1:] + line[start:]).strip().lstrip("-*#>0123456789. ").lower()
    m = re.match(r"[\w']+", head)
    return m.group(0) if m else ""


def post_oxford(line, start, end, text):
    if _first_word_of_sentence(line, start) in SUBORD:
        return False
    # "the first and last few words, and a short hash": the list goes on with
    # an Oxford comma, so the "and" matched here sits inside one item.
    if re.match(r"[\w' -]{0,30}, (?:and|or) ", line[end:], re.I):
        return False
    m = re.match(r"(?:" + ITEM + r"), (" + ITEM + r") (?:and|or) ", text, re.I)
    if m and m.group(1).split()[0].lower() in PRONOUNS:
        return False
    return True


def post_final_conj(line, start, end, text):
    items = [i.strip() for i in text.split(",")]
    if len(items) < 3:
        return False
    for it in items:
        words = it.lower().split()
        if not words:
            return False
        if words[0] in ("and", "or", "but", "nor", "then") or "and" in words or "or" in words:
            return False
    if re.search(r"\d", items[-1]) or items[-1].lower().rstrip(".") == "etc":
        return False
    if _first_word_of_sentence(line, start) in SUBORD:
        return False
    return True


POST = {"oxford": post_oxford, "final_conj": post_final_conj}


# ---------------------------------------------------------------------------
# Structural checks (Category 5 and friends). Mirrored in engine.js.
# ---------------------------------------------------------------------------
LIST_RX = re.compile(r"^(\s*)(?:[-*\u2022]|\d+[.)])\s+(.*)$")
HEADER_RX = re.compile(r"^#{1,6}\s")


def _list_blocks(lines):
    blocks, cur, gap = [], [], 0
    for i, ln in enumerate(lines, 1):
        m = LIST_RX.match(ln)
        if m and len(m.group(1).replace("\t", "  ")) < 2:
            cur.append((i, m.group(2)))
            gap = 0
        elif m:
            continue  # nested item, ignored
        elif not ln.strip() and cur and gap == 0:
            gap = 1
        else:
            if cur:
                blocks.append(cur)
            cur, gap = [], 0
    if cur:
        blocks.append(cur)
    return blocks


def _snip(s, n=40):
    return re.sub(r"\s+", " ", s.strip().lower())[:n]


def structural(lines, masked_lines, fmt, words):
    hits = []

    def add(cat, tier, label, line, key, confirm=False, excerpt=""):
        hits.append(dict(cat=cat, tier=tier, label=label, group="structure", line=line, start=-1,
                         end=-1, hard=False, confirm=confirm, count="instance",
                         key=label + "::" + key, excerpt=excerpt))

    blocks = _list_blocks(lines)
    for b in blocks:
        first = b[0][0]
        texts = [t for _, t in b]
        if len(b) >= 3:
            bold = sum(1 for t in texts if t.startswith("**"))
            if bold >= 3 and bold >= 0.8 * len(b):
                add(5, 2, "bold opener on every list item", first, _snip(texts[0]), excerpt=texts[0][:60])
        counts = [len(t.split()) for t in texts]
        if len(b) >= 4 and min(counts) >= 4 and (max(counts) - min(counts)) <= 0.25 * max(counts):
            add(5, 2, "bullet symmetry", first, _snip(texts[0]), confirm=True, excerpt=texts[0][:60])
        j = first - 2
        while j >= 0 and not lines[j].strip():
            j -= 1
        if j >= 0:
            prev = lines[j].rstrip()
            if prev.endswith(":") and not HEADER_RX.match(prev) and not LIST_RX.match(prev):
                add(1, 2, "colon-to-list", j + 1, _snip(prev), confirm=True, excerpt=prev[-60:])
    if len(blocks) >= 2 and all(len(b) == 3 for b in blocks):
        add(5, 2, "every list exactly three items", blocks[0][0][0], "doc")

    headers = [i for i, ln in enumerate(lines, 1) if HEADER_RX.match(ln)]
    if len(headers) >= 3 and words / len(headers) < 70:
        add(5, 2, "header overuse", headers[0], "doc")
    if len(headers) >= 3:
        bounds = headers + [len(lines) + 1]
        sizes = [len(" ".join(lines[bounds[k]:bounds[k + 1] - 1]).split()) for k in range(len(headers))]
        sizes = [s for s in sizes if s >= 40]
        if len(sizes) >= 3:
            mean = sum(sizes) / len(sizes)
            sd = (sum((s - mean) ** 2 for s in sizes) / len(sizes)) ** 0.5
            if mean and sd / mean < 0.15:
                add(9, 2, "uniform section lengths", headers[0], "doc", confirm=True)

    if fmt == "social":
        paras, cur = [], []
        for ln in lines:
            if ln.strip() and not LIST_RX.match(ln) and not HEADER_RX.match(ln):
                cur.append(ln)
            elif cur:
                paras.append(" ".join(cur))
                cur = []
        if cur:
            paras.append(" ".join(cur))
        if len(paras) >= 6:
            single = sum(1 for p in paras if len(re.findall(r"[.!?](?:\s|$)", p)) <= 1)
            if single >= 0.8 * len(paras):
                add(9, 1, "one-line-per-paragraph staccato", 1, "doc", confirm=True)

    if fmt not in NO_CONTRACTION_CHECK:
        body = "\n".join(masked_lines)
        un = len(re.findall(r"\b(?:do not|does not|did not|is not|are not|it is|you are|we are|they are|cannot|will not|that is|there is|i am|you will|we will|should not|would not)\b", body, FLAGS))
        con = len(re.findall(r"\b\w+'(?:s|re|ll|ve|d|t|m)\b", body, FLAGS))
        if un >= 4 and con < 0.25 * (un + con):
            add(1, 2, "zero contractions", 1, "doc", confirm=True)
    return hits


# ---------------------------------------------------------------------------
# Scanning and scoring
# ---------------------------------------------------------------------------
def band_for(words, fmt):
    fam = FORMAT_FAMILY.get(fmt)
    if fam is None:
        return next(i for i, b in enumerate(BANDS) if words <= b[1])
    idx = fam
    while words > BANDS[idx][1]:
        idx += 1
    if fam == 3 and words < 900:
        idx = 2
    return idx


def canonical_hash(raw):
    t = raw.replace("\r\n", "\n").rstrip()
    return hashlib.sha256(t.encode("utf-8")).hexdigest()[:12]


def scan_text(raw, fmt=None, audience="hunter", include_quotes=False, spec=None):
    spec = spec or compile_spec()
    text = normalize(raw)
    lines = text.split("\n")
    masked, quoted = mask(text, include_quotes)
    patterns = list(spec["allow"].get("all", []))
    if audience and audience != "none":
        patterns += spec["allow"].get(audience, [])
    masked = apply_allow(masked, patterns)
    mlines = masked.split("\n")
    words = len(raw.split())

    hits = []
    for s in spec["signals"]:
        rx = re.compile(s["rx"], FLAGS if s["ci"] else re.ASCII)
        for i, ln in enumerate(mlines, 1):
            for m in rx.finditer(ln):
                if m.end() == m.start():
                    continue
                txt = lines[i - 1][m.start():m.end()]
                if s["post"] and not POST[s["post"]](lines[i - 1], m.start(), m.end(), txt):
                    continue
                lo = max(0, m.start() - 30)
                hits.append(dict(cat=s["cat"], tier=s["tier"], label=s["label"], group=s["group"],
                                 line=i, start=m.start(), end=m.end(), hard=s["hard"],
                                 confirm=s["confirm"], count=s["count"],
                                 key=s["label"] + "::" + _snip(txt),
                                 excerpt=lines[i - 1][lo:m.end() + 30].strip()))

    # Collapse overlaps on a line. Hard and soft flags measure different things,
    # so they never cancel each other. Otherwise keep confirmed over candidate,
    # then the stronger tier, then the wider match.
    hits.sort(key=lambda h: (h["line"], h["start"], -(h["end"] - h["start"])))
    rank = lambda x: (not x["confirm"], -x["tier"], x["end"] - x["start"])
    kept = []
    for h in hits:
        clash = None
        for k in kept:
            if (k["line"] == h["line"] and k["hard"] == h["hard"]
                    and h["start"] < k["end"] and k["start"] < h["end"]):
                clash = k
                break
        if clash is None:
            kept.append(h)
        elif rank(h) > rank(clash):
            kept[kept.index(clash)] = h
    kept += structural(lines, mlines, fmt, words)
    kept.sort(key=lambda h: (h["line"], h["start"]))
    return dict(words=words, quoted=quoted, band=band_for(words, fmt), hits=kept,
                hash=canonical_hash(raw), fmt=fmt or "not given", audience=audience or "none")


def score(result, decisions=None):
    decisions = decisions or {}
    active, candidates = [], []
    for h in result["hits"]:
        dec = (decisions.get(h["key"], {}).get("decision") or "").lower()
        if dec == "cleared":
            continue
        if h["confirm"] and dec != "kept":
            candidates.append(h)
            continue
        active.append(h)
    groups = {}
    for h in active:
        if h["hard"] or h["count"] in ("rule", "term"):
            gk = h["label"]
        else:
            gk = "%s@%d:%d" % (h["key"], h["line"], h["start"])
        groups.setdefault(gk, h)
    scored = list(groups.values())
    t = [sum(1 for h in scored if h["tier"] == n) for n in (1, 2, 3)]
    t1_distinct = len({h["label"] for h in scored if h["tier"] == 1})
    name, _, ceil, (to_o, to_r) = BANDS[result["band"]]
    n = len(scored)
    base = 0 if n <= ceil[0] else 1 if n <= ceil[1] else 2 if n <= ceil[2] else 3
    final, overridden = base, False
    if t1_distinct >= to_r and base < 3:
        final, overridden = 3, True
    elif t1_distinct >= to_o and base < 2:
        final, overridden = 2, True
    hard = [h for h in active if h["hard"]]
    return dict(active=active, candidates=candidates, scored=scored, n=n, tiers=t,
                t1_distinct=t1_distinct, label_idx=final, label=LABELS[final], overridden=overridden,
                band_name=name, hard=hard, hard_rules=sorted({h["label"] for h in hard}))


def verify(result, sc, decisions, target):
    problems = []
    for h in result["hits"]:
        d = decisions.get(h["key"]) or {}
        dec = (d.get("decision") or "").lower()
        if dec not in ("cleared", "kept") or not (d.get("reason") or "").strip():
            problems.append("no decision with a reason: L%d %s" % (h["line"], h["key"]))
        elif h["hard"] and dec == "kept":
            problems.append("hard rule kept (remove it, or clear it if it is a false positive): L%d %s"
                            % (h["line"], h["key"]))
    limit = 0 if target == "green" else 1
    if sc["label_idx"] > limit:
        problems.append("result is %s, target is %s" % (sc["label"], target))
    return problems


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def receipt(raw, result, sc, verify_state):
    toks = raw.replace("\r\n", "\n").rstrip().split()
    return [
        "---",
        "Scan receipt: %d words | sha256 %s | band: %s (format: %s) | audience: %s | %s, %d scored (%d Tier 1) | hard-rule violations: %d | verify: %s"
        % (result["words"], result["hash"], sc["band_name"], result["fmt"], result["audience"],
           sc["label"], sc["n"], sc["t1_distinct"], len(sc["hard"]), verify_state),
        'Starts "%s" and ends "%s"' % (" ".join(toks[:6]), " ".join(toks[-6:])),
    ]


def describe(h):
    if h["group"] in ("shape", "structure"):
        return h["label"]
    return '"%s" (%s)' % (h["label"], h["group"])


def report(raw, result, sc, decisions, verify_state, problems):
    out = ["MECHANICAL SCAN, %d words, band: %s (format: %s, audience: %s)"
           % (result["words"], sc["band_name"], result["fmt"], result["audience"])]
    if result["fmt"] == "not given":
        out.append("WARNING: --format not given, band chosen from length alone.")
    out.append("AI signals (scored): %d  (Tier 1: %d, Tier 2: %d, Tier 3: %d; distinct Tier 1: %d)"
               % (sc["n"], sc["tiers"][0], sc["tiers"][1], sc["tiers"][2], sc["t1_distinct"]))
    out.append("Score: %s%s" % (sc["label"], "  [Tier 1 override applied]" if sc["overridden"] else ""))
    out.append("Style compliance: %d violations across %d hard rules" % (len(sc["hard"]), len(sc["hard_rules"])))
    for rule in sc["hard_rules"]:
        rows = [h for h in sc["hard"] if h["label"] == rule]
        out.append("    %3dx %s  (%s)" % (len(rows), rule, ", ".join("L%d" % r["line"] for r in rows[:14])))
    if result["quoted"]:
        out.append("Skipped %d quoted span(s). Use --include-quotes to scan them." % result["quoted"])
    out.append("")
    for tier in (1, 2, 3):
        rows = [h for h in sc["active"] if h["tier"] == tier]
        if not rows:
            continue
        out.append("--- TIER %d (%d) ---" % (tier, len(rows)))
        for h in sorted(rows, key=lambda r: (r["cat"], r["line"])):
            dec = decisions.get(h["key"], {}).get("decision", "")
            out.append("  [Cat %d] L%-4d %s%s%s" % (h["cat"], h["line"], describe(h),
                                                   "  HARD" if h["hard"] else "",
                                                   "  [kept]" if dec == "kept" else ""))
            if h["excerpt"]:
                out.append("        ...%s..." % h["excerpt"])
            out.append("        key: %s" % h["key"])
        out.append("")
    if sc["candidates"]:
        out.append("--- CANDIDATES (%d). Not scored until confirmed. Decide each: cleared or kept. ---"
                   % len(sc["candidates"]))
        for h in sorted(sc["candidates"], key=lambda r: r["line"]):
            out.append("  [Cat %d] L%-4d Tier %d %s%s" % (h["cat"], h["line"], h["tier"], describe(h),
                                                       "  HARD" if h["hard"] else ""))
            if h["excerpt"]:
                out.append("        ...%s..." % h["excerpt"])
            out.append("        key: %s" % h["key"])
        out.append("")
    out.append("--- STILL REQUIRES A READING PASS ---")
    for line in (
        "Category 3: metaphor vs literal use of listed words the script confirmed",
        "Category 4: rule of three, tricolon endings",
        "Category 6: no real stance, generic empathy, completeness theatre, zero specifics",
        "Category 8: telegraphic fragments not shaped 'Same X, Y.', stacked comma action-chains",
        "Category 9: format fit, more than one ask in an email, a story with a tidy lesson and no detail",
    ):
        out.append("  " + line)
    out.append("")
    if verify_state != "not run":
        out.append("VERIFY: %s" % verify_state)
        out.extend("  - " + p for p in problems)
        out.append("")
    out.extend(receipt(raw, result, sc, verify_state))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="mechanical wording scan")
    ap.add_argument("file", nargs="?")
    ap.add_argument("--format", dest="fmt", choices=sorted(FORMAT_FAMILY))
    ap.add_argument("--audience", default="hunter")
    ap.add_argument("--include-quotes", action="store_true")
    ap.add_argument("--write-decisions")
    ap.add_argument("--decisions")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--target", choices=["green", "yellow"], default="green")
    ap.add_argument("--export-spec")
    a = ap.parse_args(argv)

    try:
        spec = compile_spec()
    except LibraryError as e:
        sys.exit("LIBRARY ERROR: %s" % e)
    if a.export_spec:
        with open(a.export_spec, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False)
        print("wrote %s (%d signals)" % (a.export_spec, len(spec["signals"])))
        if not a.file:
            return 0
    if not a.file:
        ap.error("a file is required")
    raw = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8").read()
    if a.audience != "none" and a.audience not in spec["allow"]:
        sys.exit("unknown audience '%s'. Known: %s, none" % (a.audience, ", ".join(sorted(spec["allow"]))))

    result = scan_text(raw, a.fmt, a.audience, a.include_quotes, spec)
    decisions = {}
    if a.decisions and os.path.exists(a.decisions):
        decisions = json.load(open(a.decisions, encoding="utf-8"))
    sc = score(result, decisions)
    problems, state = [], "not run"
    if a.verify:
        problems = verify(result, sc, decisions, a.target)
        state = "PASS" if not problems else "FAIL"
    if a.write_decisions:
        tmpl = dict(decisions)
        for h in result["hits"]:
            tmpl.setdefault(h["key"], {"decision": "", "reason": "",
                                       "flag": "L%d %s%s" % (h["line"], describe(h),
                                                             " (hard rule)" if h["hard"] else "")})
        with open(a.write_decisions, "w", encoding="utf-8") as f:
            json.dump(tmpl, f, indent=2, ensure_ascii=False)
    print(report(raw, result, sc, decisions, state, problems))
    if a.write_decisions:
        print("\nDecisions template written to %s. Set each decision to cleared or kept, with a reason."
              % a.write_decisions)
    return 1 if state == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
