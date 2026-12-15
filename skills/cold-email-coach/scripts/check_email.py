#!/usr/bin/env python3
"""
Check cold email drafts against the skill's wording and deliverability rules.

Draft file format (one email per file):

    Subject: Payments copy

    Hi Dana,

    Body paragraphs...

    --
    Tom Reyes
    Partnerships Lead, Acme
    +1 555 010 2000
    acme [dot] com

The line that is exactly "--" separates the body from the signature. It exists
only so the checker can find the signature: drop it when you show the email.

Usage:

    python check_email.py draft_a.txt draft_b.txt draft_c.txt
    python check_email.py followup_1.txt --followup
    python check_email.py segment_template.txt --template

Options:
    --followup        a follow-up in the same thread (subject optional, the
                      "who's the right person?" ask is allowed)
    --template        {{snake_case}} placeholders are allowed and counted
    --allow-british   the sender writes in British English, so keep their spelling

Exit code 0 when every file is READY, otherwise 1.
"""

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scan  # noqa: E402  (bundled wording scanner)

# ---------------------------------------------------------------------------
# Rule lists. Lowercase. Matched on word boundaries, case-insensitive.
# ---------------------------------------------------------------------------
SPAM_MUST = [
    "free", "freebie", "for free", "guarantee", "guaranteed", "risk-free", "risk free",
    "no obligation", "no cost", "no catch", "act now", "limited time", "urgent", "winner",
    "click here", "buy now", "order now", "special offer", "exclusive deal",
    "earn money", "make money", "best price", "lowest price", "double your", "prize",
    "cheap", "100%", "$$$", "once in a lifetime", "while supplies last",
    "call now", "apply now", "sign up now",
]
SPAM_JUDGE = ["discount", "discounted", "% off", "promo", "sale", "trial", "cash", "bonus"]
TROPES_JUDGE = ["struggle with", "struggling with", "pain point", "pain points", "solution",
                "on autopilot", "great results", "amazing results"]

TROPES_MUST = [
    "quick question", "companies like yours", "businesses like yours", "teams like yours",
    "brands like yours", "agencies like yours", "are you struggling",
    "i hope this email finds you", "i hope this message finds you", "i hope this note finds you",
    "hope this finds you", "hope you're doing well", "hope you are doing well",
    "hope you're well", "hope you are well", "hope all is well", "hope you had a great",
    "i wanted to reach out", "i'm reaching out", "i am reaching out", "reaching out because",
    "just following up", "following up on my last", "following up on my previous",
    "just checking in", "checking in", "bumping this", "bump this", "touching base",
    "touch base", "circle back", "circling back", "pick your brain", "hop on a call",
    "jump on a call", "i came across your", "i'll keep this short", "i'll keep this brief",
    "i know you're busy", "i know you are busy", "we help companies like",
    "we help businesses like", "as per my last email", "to whom it may concern",
    "dear sir", "hey there", "hi there", "game-changer", "game changer", "revolutionize",
    "revolutionise", "synergy", "win-win", "low-hanging fruit", "would you be opposed",
    "worth a quick chat", "open to a quick", "quick call", "quick chat", "imagine if",
    "what if i told you", "as you know", "as we discussed", "great chatting",
    "long time no", "my friend", "buddy", "per our conversation", "i noticed you're the",
    "i see you're the", "in today's", "fast-paced", "i'd love to connect", "my name is",
]
# Allowed in follow-ups only (rule: ask "who is the right person?" when there are no replies).
FIRST_EMAIL_ONLY_MUST = [
    "not sure if you're the right person", "not sure you're the right person",
    "who is the right person", "who's the right person", "right person to talk to",
]
MEETING_MUST = [
    # A duration is a meeting ask only when the reader is asked for it. "Your customers
    # have 30 minutes to cancel" is a fact; any other duration question is a JUDGE item.
    r"\byou\s+(have|spare|got|find|give me)\s+(a\s+)?(few\s+|quick\s+|free\s+)?\d{1,2}[- ]?min(ute)?s?\b(?=[^.?!\n]*\?)",
    r"\b\d{1,2}[- ]?min(ute)?s?\s+of your time\b",
    r"\b\d{1,2}[- ]?min(ute)?s?\s+(this week|next week|to (talk|chat|connect|show))\b(?=[^.?!\n]*\?)",
    r"\b\d{1,2}[- ]?min(ute)? (call|chat|meeting|demo)\b", r"\bbook (a|some) (call|demo|meeting|time)\b",
    r"\bschedule (a|some) (call|demo|meeting|time)\b", r"\bset up (a|some) (call|demo|meeting|time)\b",
    r"\bgrab (a|some) (call|time)\b", r"\bfree (this|next) (week|tuesday|monday|wednesday|thursday|friday)\b",
    r"\b(call|meeting|demo) (this|next) week\b", r"\b(quick|short|live) demo\b",
]
MEETING_JUDGE = [r"\bdemo\b", r"\bcall\b", r"\bmeeting\b", r"\b\d{1,2}[- ]?min(ute)?s?\b(?=[^.?!\n]*\?)"]
ATTACH_MUST = [r"\battach(ed|ment|ments|ing)?\b", r"\benclosed\b", r"\bsee (the )?(image|screenshot|graphic) below\b"]

TLDS = ("com|io|co|net|org|ai|app|dev|so|me|ly|xyz|tech|us|uk|ca|au|de|fr|es|it|nl|in|"
        "info|biz|tv|gg|eu|ie|nz|sg|br|mx|jp|ch|se|no|dk|fi|be|at|pl|pt|cz|ro|hu|gr|za|"
        "agency|studio|digital|cloud|online|site|store|shop|email|link|page|club|space")
URL_RX = re.compile(r"(https?://\S+|\bwww\.\S+|\b[a-z0-9][a-z0-9-]*(\.[a-z0-9-]+)*\.(%s)\b(/\S*)?)" % TLDS, re.I)
EMAIL_RX = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")
EMOJI_RX = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F900-\U0001F9FF\U00002190-\U000021FF"
    "\U00002B00-\U00002BFF\U0000FE0F\U0000200D\U00002300-\U000023FF]")
FORMAT_RX = [
    (re.compile(r"\*\*[^*]+\*\*|__[^_]+__"), "bold markup"),
    (re.compile(r"(?<![\w*])\*[^*\s][^*]*\*(?![\w*])"), "italic markup"),
    (re.compile(r"(?<![\w{])_[^_\s{}][^_{}]*_(?![\w}])"), "italic markup"),
    (re.compile(r"</?(b|i|u|strong|em|a|img|span|font)\b[^>]*>", re.I), "HTML formatting"),
    (re.compile(r"\[[^\]]+\]\([^)]+\)"), "markdown link"),
]
PLACEHOLDER_RX = re.compile(r"\{\{\s*([a-z0-9_]+)\s*\}\}")
LEFTOVER_RX = re.compile(r"\{\{|\}\}|\[(first ?name|name|company|company name|title|role|insert[^\]]*)\]", re.I)
PHONE_RX = re.compile(r"(\+?\d[\d\s().-]{7,}\d)")
NAME_PLACEHOLDERS = {"first_name", "firstname", "last_name", "full_name", "name",
                     "company", "company_name", "companyname", "company_domain", "domain"}


def phrase_rx(p):
    return re.compile(r"(?<![\w'])" + re.escape(p) + r"(?![\w'])", re.I)


def words(text):
    return [w for w in re.split(r"\s+", text.strip()) if re.search(r"[\w{}]", w)]


def parse(raw):
    lines = raw.replace("\r\n", "\n").split("\n")
    subject, i = None, 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and lines[i].lower().startswith("subject:"):
        subject = lines[i].split(":", 1)[1].strip()
        i += 1
    rest = lines[i:]
    sep = next((k for k, l in enumerate(rest) if l.strip() == "--"), None)
    if sep is None:
        body, sig = "\n".join(rest).strip(), None
    else:
        body = "\n".join(rest[:sep]).strip()
        sig = [l.strip() for l in rest[sep + 1:] if l.strip()]
    return subject, body, sig


def where(text, start):
    return text.count("\n", 0, start) + 1


def check(path, followup=False, template=False, allow_british=False):
    # Curly quotes become straight ones, so "I’m reaching out" matches the phrase lists.
    raw = scan.normalize(open(path, encoding="utf-8").read())
    subject, body, sig = parse(raw)
    must, judge = [], []

    # ---- structure and length ------------------------------------------------
    body_words = len(words(body))
    if not followup:
        if not subject:
            must.append(("length", "No subject line. Add 'Subject:' with 1-2 words."))
        else:
            n = len(words(subject))
            if n > 2:
                must.append(("length", "Subject is %d words (\"%s\"). Use 1-2 words." % (n, subject)))
            if re.match(r"(re|fwd?)\s*:", subject, re.I):
                must.append(("familiarity", "Subject starts with Re:/Fwd: on a first email. That fakes a past conversation."))
    elif subject and not re.match(r"re\s*:", subject, re.I):
        judge.append(("thread", "Follow-ups go in the same thread. Don't give this one a new subject (\"%s\")." % subject))
    if body_words < 50:
        must.append(("length", "Body is %d words. Keep it 50-150." % body_words))
    elif body_words > 150:
        must.append(("length", "Body is %d words. Keep it 50-150." % body_words))
    paras = [p for p in re.split(r"\n\s*\n", body) if p.strip()]
    if len(paras) > 5:
        judge.append(("structure", "%d paragraphs including the greeting. The first email is three moves: fact, gap, small ask." % len(paras)))

    # ---- signature --------------------------------------------------------------
    if sig is None:
        must.append(("signature", "No signature found. Put a line with only '--' above it (for checking only)."))
    else:
        if len(sig) < 3:
            judge.append(("signature", "Signature has %d line(s). Include name, job title, company, and cell phone if available." % len(sig)))
        if not any(PHONE_RX.search(l) for l in sig):
            judge.append(("signature", "No phone number in the signature. Add a cell phone if the sender has one."))
        if not any("[dot]" in l.lower() for l in sig):
            judge.append(("signature", "No website line. Write it as 'company [dot] com' so it can't turn into a link."))

    full = "\n".join([subject or "", body, "\n".join(sig or [])])

    # ---- links, emoji, formatting, attachments --------------------------------
    for m in URL_RX.finditer(full):
        must.append(("link", "\"%s\" will turn into a link. Remove it, or write the site as 'name [dot] tld'." % m.group(0)))
    for m in EMAIL_RX.finditer(full):
        must.append(("link", "Email address \"%s\" will turn into a link. The From line already carries it." % m.group(0)))
    for m in EMOJI_RX.finditer(full):
        must.append(("emoji", "Emoji or symbol character found (L%d). Remove it." % where(full, m.start())))
    scrubbed = PLACEHOLDER_RX.sub("x", full)
    for rx, name in FORMAT_RX:
        for m in rx.finditer(scrubbed):
            must.append(("formatting", "%s: \"%s\". Send plain text only." % (name.capitalize(), m.group(0)[:40])))
    for pat in ATTACH_MUST:
        for m in re.finditer(pat, body, re.I):
            must.append(("attachment", "\"%s\": no attachments in a cold email. Offer to send it instead." % m.group(0)))

    # ---- placeholders -----------------------------------------------------------
    holders = PLACEHOLDER_RX.findall(full)
    if template:
        extra = sorted({h for h in holders if h not in NAME_PLACEHOLDERS})
        if len(extra) < 2:
            judge.append(("personalization", "Only %d placeholder(s) beyond name and company (%s). Each segment needs 2-3 personal details." % (len(extra), ", ".join(extra) or "none")))
        for m in re.finditer(r"\[(first ?name|name|company|company name|title|role|insert[^\]]*)\]", full, re.I):
            must.append(("leftover", "Unfilled placeholder \"%s\". Use {{snake_case}} or fill it in." % m.group(0)))
    else:
        for m in LEFTOVER_RX.finditer(full):
            must.append(("leftover", "Unfilled placeholder \"%s\" (L%d)." % (m.group(0), where(full, m.start()))))

    # ---- spam words, tropes, asks -----------------------------------------------
    low = (subject or "") + "\n" + body
    for p in SPAM_MUST:
        for m in phrase_rx(p).finditer(low):
            must.append(("spam word", "\"%s\" (L%d) is a spam-filter word. Say it another way." % (m.group(0), where(low, m.start()))))
    for p in SPAM_JUDGE:
        for m in phrase_rx(p).finditer(low):
            judge.append(("spam word", "\"%s\" (L%d) can trip spam filters. Rephrase if you can." % (m.group(0), where(low, m.start()))))
    for p in TROPES_JUDGE:
        for m in phrase_rx(p).finditer(low):
            judge.append(("trope", "\"%s\" (L%d) reads like a generic pitch. Name the specific problem instead." % (m.group(0), where(low, m.start()))))
    tropes = TROPES_MUST + ([] if followup else FIRST_EMAIL_ONLY_MUST)
    for p in tropes:
        for m in phrase_rx(p).finditer(low):
            must.append(("trope", "\"%s\" (L%d) is a stock cold-email line. Replace it with something only this reader would get." % (m.group(0), where(low, m.start()))))
    for pat in MEETING_MUST:
        for m in re.finditer(pat, body, re.I):
            if followup:
                judge.append(("ask", "\"%s\" asks for a meeting. A follow-up's ask must take less effort than every earlier ask in the thread." % m.group(0)))
            else:
                must.append(("ask", "\"%s\" asks for a meeting. Make the first ask smaller (\"Can I send it over?\")." % m.group(0)))
    if not any(i[0] == "ask" for i in must + judge):
        for pat in MEETING_JUDGE:
            for m in re.finditer(pat, body, re.I):
                judge.append(("ask", "\"%s\": if this asks for a meeting, make the ask smaller." % m.group(0)))
    q = body.count("?")
    one_letter = re.search(r"\breply\s+(with\s+)?[\"']?(y|yes|1)\b", body, re.I)
    if q == 0 and not one_letter:
        judge.append(("ask", "No question in the body. End on one small ask the reader can answer in a word."))
    elif q > 1:
        judge.append(("ask", "%d question marks. Keep one ask." % q))
    if body.count("!") >= 2:
        judge.append(("tone", "%d exclamation marks. Cut to one at most." % body.count("!")))

    # ---- wording scan (bundled library) -----------------------------------------
    text_for_scan = ("Subject: %s\n\n" % subject if subject else "") + body
    result = scan.scan_text(text_for_scan, "email", "hunter", False, SPEC)
    sc = scan.score(result, {})
    for h in sc["active"]:
        if allow_british and "british" in h["label"].lower():
            continue
        item = ("wording", "L%d %s: ...%s..." % (h["line"], scan.describe(h), h["excerpt"]))
        if h["hard"] or h["tier"] in (1, 2):
            must.append(item)
        else:
            judge.append(item)
    for h in sc["candidates"]:
        if allow_british and "british" in h["label"].lower():
            continue
        judge.append(("wording", "L%d %s (check if it's used literally): ...%s..." % (h["line"], scan.describe(h), h["excerpt"])))

    # de-duplicate, keep order
    def uniq(items):
        seen, out = set(), []
        for it in items:
            if it not in seen:
                seen.add(it)
                out.append(it)
        return out

    must, judge = uniq(must), uniq(judge)
    kind = "follow-up" if followup else "first email"
    out = ["EMAIL CHECK: %s (%s%s)" % (os.path.basename(path), kind, ", template" if template else ""),
           "Subject: %s | Body: %d words | Signature: %s" % (
               ("%d words" % len(words(subject))) if subject else "none", body_words,
               ("%d lines" % len(sig)) if sig else "missing")]
    out.append("")
    out.append("MUST CHANGE (%d)" % len(must))
    out.extend("  - [%s] %s" % it for it in must)
    out.append("JUDGE (%d)" % len(judge))
    out.extend("  - [%s] %s" % it for it in judge)
    out.append("RESULT: %s" % ("READY" if not must else "REVISE"))
    return not must, "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check cold email drafts.")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--followup", action="store_true")
    ap.add_argument("--template", action="store_true")
    ap.add_argument("--allow-british", action="store_true")
    a = ap.parse_args(argv)
    ok_all = True
    for f in a.files:
        ok, text = check(f, a.followup, a.template, a.allow_british)
        ok_all = ok_all and ok
        print(text)
        print()
    return 0 if ok_all else 1


SPEC = scan.compile_spec()

if __name__ == "__main__":
    sys.exit(main())
