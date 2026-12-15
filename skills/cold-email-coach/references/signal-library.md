# Signal Library

The full detection taxonomy. SKILL.md holds the workflow, the scoring bands, and the reporting rules. This file holds every word and phrase the scanner matches, plus the worked examples, human equivalents, tiers, and edge cases needed to judge a flag.

## Contents

1. How this file is read by the scanner
2. Tiers, confirmation, and counting
3. Category 1, Punctuation and typography
4. Category 2, Cliched framing phrases
5. Category 3, AI vocabulary (includes the banned words)
6. Category 4, Sentence structure patterns
7. Category 5, Structural and formatting tells
8. Category 6, Tone and affect patterns
9. Category 7, Corporate-heavy phrases
10. Category 8, Construction and attribution tells
11. Category 9, Format-specific tells
12. Audience allowlists
13. False-positive guardrails

**Read the false-positive guardrails at the end of this file before clearing or keeping any flag.** A word on a list is not automatically wrong. The test is always whether the writer reached for the generic version when a specific one was available.

---

## How this file is read by the scanner

`scripts/scan.py` reads only the fenced blocks marked `signals` and `allow`. Everything else in this file is prose for the reader, so explanations, examples, and human equivalents can be edited freely without changing what the scanner matches. That separation is deliberate: the old parser read prose lines and turned example sentences and recommended rewrites into search terms.

A `signals` block looks like this:

```text
cat: 3 | tier: 2 | label: performative verb | forms: yes
leverage
delve
```

The first line sets the options for every term below it:

- `cat`: the category number, 1-9.
- `tier`: 1, 2, or 3.
- `label`: the group name shown in the report next to each term.
- `forms: yes` matches the common forms of the first word as well, so "leverage" also catches leverages, leveraged, and leveraging. Nouns are not generated, so list them separately (transformation, empowerment).
- `confirm: yes` makes every term a candidate. Candidates are reported but do not count toward the score until the reading pass confirms them. Use it for words with a common literal meaning.
- `hard: yes` makes the terms hard style rules. Every instance is reported in the compliance count, each term counts once toward the score, and a hard-rule flag can only be removed or cleared as a false positive, never kept.

Terms are one per line. `*` stands for one to four words. Lines starting with `#` inside a block are comments. Matching ignores case, and curly quotes are converted to straight quotes before scanning.

Pattern-shaped signals (em dashes, "It's not X, it's Y", lists missing their final "and") need a regular expression rather than a word list, so they live in `scripts/scan.py` under SHAPES. Each one is documented in its category below and marked "(shape)".

This file and `scripts/scan.py` are copies from Hunter's internal writing rules. Do not edit them here. Edit the source, run its tests there, then copy both files here again.

---

## Tiers, confirmation, and counting

- Tier 1, fingerprint. A single clean instance is a strong tell.
- Tier 2, strong. One instance is worth noting. Several is a pattern.
- Tier 3, contextual. Often fine alone. Matters when stacked or when it replaced a more specific choice.

Counting follows one principle: a repeated word is one habit, and each rebuilt sentence is its own fingerprint. So a word or phrase counts once toward the score however many times it appears, and every instance still shows in the report. A sentence shape (Category 4 and most of Category 8) counts once per instance, because each one is a separate sentence to rebuild. Hard rules count once per rule.

---

## Category 1, Punctuation and typography

| Signal | Tier | Why it flags | Human equivalent |
|--------|------|--------------|------------------|
| Em dash, any use (shape, hard) | 1 | The single most reliable typographic tell of unedited model output. Hunter's house style bans it outright. | Period, comma, parentheses, or recast the sentence. Check what the dash is holding up first. When it introduces an appended fragment (8j), swapping in a period keeps the tell. Rebuild the sentence. |
| Dash used as an em dash: spaced en dash, double hyphen, spaced hyphen (shape, hard) | 1 | The same habit with a different character. | As above. |
| Missing Oxford comma, "A, B and C" (shape, hard, confirm) | 1 | Reads clipped. Hunter's house style requires the comma before the final "and" or "or". | "A, B, and C". |
| List missing its final "and" or "or", "cat, dog, horse" (shape, hard, confirm) | 1 | A list that stops without a conjunction reads like a machine dumping items. House-style addition. | "cat, dog, and horse", or "cat, dog, or horse". |
| Colon-to-list abuse, "Here's what you need:" then bullets (shape, confirm) | 2 | Models default to colon-then-list to organize any idea. | Fold the list into a sentence, or state the points. |
| Numeric range written as "to" (shape, hard) | 2 | "50 to 100" instead of "50-100" reads padded. | "50-100", "500-5,000". |
| Zero contractions in casual copy (shape, confirm) | 2 | "Do not", "it is", "you are" throughout reads stilted. | "Don't", "it's", "you're". |
| Forced contractions | 3 | Over-contracting to sound casual reads as performed. Reading pass only. | Contract only where a person naturally would. |
| Ellipsis for drama (shape, confirm) | 2 | Manufactured suspense before a reveal. | Deliver the line. |
| British spelling (shape, hard) | 1 | Hunter's house style is American English. | humanize, prioritize, organize, optimize, analyze, behavior, license, catalog. |
| Approximation word before a number: "about 30%", "around 200 contacts", "roughly 5x", and spelled-out amounts like "about twice", "about half", "around a third", "roughly one in seven" (shape, hard) | 2 | Reads loose and unprofessional next to a figure. "About" is a candidate because "a report about 2026 trends" is literal. Times of day ("around 9am") and years are skipped. | "~30% of the time", or "30% of the time". "About twice the replies" becomes "~2× the replies". "About half" becomes "~50%" or the real figure. |
| "vs" without a period (shape, hard) | 2 | House style is "vs." with the period. Lowercase only, so "VS Code" isn't flagged. | "2.1% vs. 3.0%". |

The British spelling check uses a list of word stems in `scan.py`, so American words that share letters (analysis, analyst, optimistic, organism) no longer match.

Edge cases. Technical and legal writing legitimately drops contractions, and the contraction check does not run for board packs and reports. The Oxford comma and final-conjunction checks are candidates because an introductory phrase ("In March, sales and marketing met") looks like a list to a pattern. Confirm or clear each one.

---

## Category 2, Cliched framing phrases

Opening and closing formulas that signal a template was filled in.

```signals
cat: 2 | tier: 1 | label: template opener or closer
in today's fast-paced world
in a world where
the landscape of * is changing
as we navigate
it's more important than ever
now more than ever
in an increasingly
in conclusion
final thoughts
at the end of the day
```

```signals
cat: 2 | tier: 1 | label: template closer (literal in finance) | confirm: yes
the bottom line
```

```signals
cat: 2 | tier: 1 | label: filler framing
here's the fix
here's the deal
here's the truth
here's the kicker
the kicker
```

```signals
cat: 2 | tier: 1 | label: value assertion
worth the time
worth catching
worth knowing
```

```signals
cat: 2 | tier: 1 | label: listicle header
what you need to know about
```

Listicle headers with a count ("3 things worth knowing") are a shape in `scan.py`.

```signals
cat: 2 | tier: 1 | label: deflected claim
your own research
do your own research
your own data will tell you
as your own research shows
```

Human equivalent. Open on the point or a concrete detail. Close by finishing the argument, not by announcing that you are closing. If the first sentence could sit on top of any article on the topic, it is a template opener.

- "Worth catching" and "worth the time" assert value instead of showing it. Cut the phrase and say what the thing does.
- Listicle headers hide the claim behind a count. Name the point in the header.
- Deflected claims hand the work back to the reader. Answer it, or cite the source that does.

Edge case. "The bottom line" in a finance or P&L discussion is literal, which is why it is a candidate. A listicle header is fine when the count is the substance ("The 4 record types Hunter returns").

---

## Category 3, AI vocabulary

Blocks with `forms: yes` match the common forms of the first word, so "elevate" also catches elevates, elevated, and elevating.

### Performative action verbs, Tier 2

```signals
cat: 3 | tier: 2 | label: performative verb | forms: yes
delve
leverage
unlock
elevate
transform
transformation
transformative
harness
foster
empower
empowerment
embark
employ
engage
enhance
enhancement
entrust
captivate
catapult
craft
hone
supercharge
turbocharge
revolutionize
revolutionary
skyrocket
surge
unleash
unveil
uncover
tackle
tailor
whip
sift
nail
nail down
convey
incorporate
necessitate
```

These have a common literal meaning, so they are candidates:

```signals
cat: 3 | tier: 2 | label: performative verb (often literal) | forms: yes | confirm: yes
navigate
capture
tap
determine
```

Human equivalents: leverage to use, foster to build or grow, empower to let or help, harness to use, enhance to improve, employ to use, navigate (as a metaphor) to work through, craft to write or make, hone to sharpen, transform to change, necessitate to need, incorporate to add or include. "Navigate to Settings" and "lead capture" are literal and should be cleared.

### Hyperbolic descriptors, Tier 2

```signals
cat: 3 | tier: 2 | label: hyperbolic descriptor | forms: yes
robust
holistic
innovative
seamless
formidable
compelling
fantastic
marvelous
mind-blowing
stellar
imaginative
paramount
crucial
cutting-edge
scrappy
nimble
curated
game-changer
game-changing
powerful tool
real deal
```

```signals
cat: 3 | tier: 2 | label: hyperbolic descriptor (often literal) | forms: yes | confirm: yes
critical
magic
gold
```

Human equivalents: robust to reliable, seamless to smooth, holistic to complete, innovative to new, compelling to convincing, crucial or critical to important, cutting-edge to current, curated to chosen, game-changer to the actual change. "Critical error", "magic link", and "Gold plan" are literal.

### Tired metaphors, Tier 2

```signals
cat: 3 | tier: 2 | label: tired metaphor | forms: yes
deep dive
dive
drown
elephant in the room
perfect storm
secret sauce
secret weapon
save the day
come to the rescue
tightrope
trailblazer
cornerstone
arena
arsenal
sea of
juggle
bombard
bloated
boost
breeze
buzz
chaos into clarity
despair
hiccup
nugget
nutshell
punchline
realm
quiet acceptance
scream into the void
```

```signals
cat: 3 | tier: 2 | label: tired metaphor (often literal) | forms: yes | confirm: yes
compound
cadence
void
wedge
```

"Compound" is literal in finance and chemistry. "Sending cadence" is literal in outreach, and the Hunter allowlist clears it. "Void" is literal in legal writing.

Human equivalent: say the literal thing. "Deep dive into X" to "look closely at X". "Math that compounds" to "math that adds up over time".

### Body-impact metaphors, Tier 1

```signals
cat: 3 | tier: 1 | label: body-impact metaphor | forms: yes
hit home
hits different
hit a wall
land well
fall flat
fell flat
move the needle
scroll stopper
scroll-stopper
eye roll
roll your eyes
brain dump
break the bank
hard truth
here's the truth
content is landing
messaging is landing
resonate
resonance
grab people's attention
miss the mark
didn't land
gaslight
```

```signals
cat: 3 | tier: 1 | label: body-impact metaphor (often literal) | confirm: yes
land
lands
landed
raves
bear
```

Why Tier 1: "resonate", "lands", and "moves the needle" cluster in marketing AI output at a rate that makes them near-certain tells. Bare "land" is a candidate because "the email lands in spam" and "land a meeting" are literal. The Hunter allowlist clears the inbox and spam phrases.

Human equivalents: resonate to connect or ring true, moves the needle to makes a measurable difference (then give the number), lands to works or gets the point across, hard truth to the truth stated plainly.

### Time and era markers, Tier 1

```signals
cat: 3 | tier: 1 | label: era marker
digital age
digital world
fast-paced
in a world
in the era of
in today's era
in today's modern age
in today's world
in the world of
welcome to the world
ever wondered
```

Human equivalent: delete. These add no information.

### Conversational fillers, Tier 1

```signals
cat: 3 | tier: 1 | label: conversational filler
let's dive in
picture this
stay tuned
sneak peek
is all about
it is like
```

"Here's the deal", "here's the truth", "here's the kicker", "here's the fix", and "worth the time" are in Category 2.

### Abstract outcome metaphors, Tier 1

```signals
cat: 3 | tier: 1 | label: abstract outcome metaphor | forms: yes
carry the month
carry the quarter
carry the year
make the quarter
made the quarter
win the week
won the week
make or break the month
makes or breaks the month
```

Why it flags: a vague verb doing the work a number should do. "One good week of outreach carries the month" sounds like a claim without making one.

Human equivalent: state the mechanism and the figure. "Two good sending weeks put you at your monthly target."

### Empty intensifiers, Tier 2

```signals
cat: 3 | tier: 2 | label: empty intensifier
really
truly
genuinely
simply
literally
just
```

Why it flags: these amplify without adding information. Test: delete the word. If the sentence means the same thing, it was filler.

Guardrail: "just" as a quantity ("just two steps") is literal. Clear it with that reason.

### Banned words, hard rules (house-style additions)

```signals
cat: 3 | tier: 2 | label: banned word, filler or imprecise | forms: yes | hard: yes
actually
fix
probably
almost
```

- "actually" adds emphasis without information. Delete it. If the sentence corrects an expectation, state the correction directly: "Verification speeds sending up" rather than "it actually speeds sending up".
- "fix" (fixes, fixed, fixing) is vague about what changed. Name the change: "remove the duplicates", "update the DNS record", "rewrite the subject line".
- "probably" is imprecise. State what you know, give the number, or say what it depends on.
- "almost" is imprecise. Give the figure: "92% of the list" rather than "almost all of the list".

### Banned terminology, hard rules

```signals
cat: 3 | tier: 1 | label: banned terminology | hard: yes
ship it
```

```signals
cat: 3 | tier: 2 | label: audience-label jargon | forms: yes | hard: yes
operator
```

- "ship it" reads as marketing fluff for engineers.
- "operator" or "operators" as a label for people: name them plainly. Marketers, sales reps, founders, the people running outreach. "Search operators" and "boolean operators" are literal and the Hunter allowlist clears them.

### Comparison, delegation, and phrasing rules, hard rules (house-style additions, December 2026)

```signals
cat: 3 | tier: 2 | label: "against" in a comparison | forms: yes | hard: yes
compare against
measure against
benchmark against
stack up against
pit against
```

- "against" in a comparison: use "vs." instead. "They get 13.4 replies per 100 people, against 0.6 for the other 90%" becomes "They get 13.4% replies vs. 0.6% for the other 90%". A shape in `scan.py` catches "against" between two numbers. The terms above catch the comparison verbs. "Fought against" and other literal uses don't match.

```signals
cat: 3 | tier: 2 | label: "handle" as delegation | forms: yes | hard: yes | confirm: yes
handle
```

- "handle" for something doing a job instead of you: say "help with". "Let Claude handle your webinars" becomes "Let Claude help with your webinars". A shape in `scan.py` scores "let/have X handle" and "handles it for you" directly. Every other "handle" is a candidate: clear it when it's literal ("how to handle a bounce", "handle objections" in a sales context), and rewrite it when something is taking the work off the reader. The `all` allowlist clears social handles and door handles.

```signals
cat: 3 | tier: 1 | label: earn-the-X metaphor | forms: yes | hard: yes
earn * reply
earn * replies
earn replies
earn * response
earn * responses
earn * open
earn * click
earn * meeting
earn * meetings
earn the right
earn attention
earn * attention
```

- "earn the reply" and its family read as a slogan. A person writes "deserve a reply", or says what makes the email worth answering. The `*` covers whatever sits between "earn" and the noun, so "earn one reply from every seven recipients" is caught as well as "earn the reply". For a reply rate, write "get a reply from one in every seven recipients".

```signals
cat: 3 | tier: 2 | label: "by hand" or "hand edit" | hard: yes
by hand
hand edit
hand edits
hand edited
hand editing
hand-edit
hand-edits
hand-edited
hand-editing
hand-check
hand-checked
hand-checking
```

- "by hand" and "hand edit": a person writes "manually". "Top senders edit the first email by hand" becomes "Top senders manually edit the first email". Clear it only when it's literally about a pen.

---

## Category 4, Sentence structure patterns

### General structural tells, Tier 2

```signals
cat: 4 | tier: 2 | label: structural filler
here's the thing
think about it
simply put
at its core
```

Rule of three and tricolon endings are reading-pass items. A rhetorical question followed immediately by a short answer is a shape (Tier 2, confirm), and "The result? [answer]" is a Tier 1 shape.

### The "It's not X, it's Y" family, Tier 1, the strongest tell in 2026 B2B writing

All shapes in `scan.py`, counted once per instance.

| Pattern | Example |
|---------|---------|
| "It's not about X, it's about Y." | "It's not about posting more. It's about posting smarter." |
| "It's not just X. It's Y." | "It's not just speed. It's consistency." |
| "That's not X, that's Y." / "This isn't X. It's Y." | "That's not marketing. That's noise." |
| "Not just X, but Y." | "Not just faster, but cheaper." |
| "Not because X. But because Y." | "Not because it's easy. But because it works." |
| "Not by doing X, but by doing Y." | "Not by selling harder, but by educating." |
| "No X. No Y. Just Z." | "No theory. No fluff. Just execution." |
| Three one- or two-word sentences in a row | "Focused. Aligned. Measurable." |
| "And the X? Y." / "The result? Y." | "And the answer? Better briefs." |

Flag every instance. A single instance can be kept when the contrast is the point of the sentence, with the reason recorded in the decisions file. Three or more in one piece is a rhythm, and it belongs in the Top 3 whatever the score says.

Human equivalent. State the positive claim directly and support it. Delete the negation half and the sentence usually survives intact.

### Repeated words across list items, Tier 2 (shape, hard)

A list that repeats the same lead-in words on each item: "a new boat, a new car, a new jacket", "more replies, more meetings, and more revenue". It reads like a chant, not a sentence.

Human equivalent. Say the shared words once: "a new boat, car, and jacket", "more replies, meetings, and revenue". A single repeated article ("a dog, a cat, and a horse") is normal English and isn't flagged.

---

## Category 5, Structural and formatting tells, Tier 2

Most of these are now shapes in `scan.py`:

- Bold word at the start of every list item (shape).
- Bullet symmetry, every bullet the same length (shape, confirm).
- Every list exactly three items long (shape).
- Header overuse, a heading every couple of sentences (shape).
- "Key Takeaways" and "TL;DR" on short content (terms in Category 9).
- Header, three points, conclusion as the whole skeleton (reading pass).

Human equivalent. Let structure follow the content. Real points come in uneven sizes.

---

## Category 6, Tone and affect patterns

```signals
cat: 6 | tier: 1 | label: manufactured stakes
the pressure is real
the stakes are real
the struggle is real
it's brutal
that's a lot to carry
we get it
```

```signals
cat: 6 | tier: 2 | label: false enthusiasm
absolutely!
great question
i'd be happy to
```

Manufactured stakes assert that a feeling exists instead of describing what causes it. Human equivalent: name the pressure. "The pressure is real" becomes "you have a number to hit and six weeks left." False enthusiasm counts as Tier 1 in customer-facing copy, so raise it in the report when it appears there.

Stacked hedging (two or more of may, might, could, potentially, possibly, or perhaps in one sentence) is a shape (Tier 2, confirm). These stay in the reading pass:

- Hyper-balanced, no real stance (Tier 2).
- Generic empathy with no specifics (Tier 2).
- Completeness theatre, exhaustive coverage that never commits to a claim (Tier 2).
- Zero personal specifics, with no names, numbers, dates, or lived detail (Tier 2).

Human equivalent. Take a position. Cut the hedge when the point can be made plainly. Add one real number or named example per few hundred words.

---

## Category 7, Corporate-heavy phrases, Tier 1

Phrases lifted from enterprise decks and consultant reports. Hunter's audience reads them as inauthentic.

```signals
cat: 7 | tier: 1 | label: corporate-heavy phrase
continuous improvement
solution development
strategic alignment
operational excellence
organizational efficiency
strategic initiative
value chain
stakeholder alignment
mission-critical
paradigm shift
core competency
synergy
synergies
end-to-end
holistic approach
best-in-class
```

Human equivalent. Say what happens. "Strategic alignment" becomes "everyone is working toward the same goal". "End-to-end" becomes the named start and end.

Edge case. Continuous improvement and operational excellence are also the names of real methodologies. When a piece names one as the methodology it describes, clear the flag with that reason. Flag it whenever it stands in for a plain description.

---

## Category 8, Construction and attribution tells

The shape is the tell, so the remedy is to rebuild the sentence rather than swap a word. Worked rewrites are in rewrite-principles.md.

### 8a. The load-bearing-noun copula, Tier 1 (shape)
"[Subject] is the [abstract noun] that [verb]." An abstract noun (thing, layer, diagnostic, reframe, headline, key) is asserted as the pivotal element.

Flagged examples:
- "X is the thing that proves it."
- "The monthly view in the Hunter Outreach Planner is the layer that actually changes the weekly cadence."

Human equivalent. Say what it does for the reader. Drop "the thing that", "the layer that", "the diagnostic that".

### 8b. The "layer" metaphor, Tier 1

```signals
cat: 8 | tier: 1 | label: layer metaphor | forms: yes
layer in
the verification layer
as the * layer
```

```signals
cat: 8 | tier: 1 | label: layer metaphor (check) | forms: yes | confirm: yes
layer
```

Flagged example: "They plugged Hunter in as the verification layer."

Human equivalent. "Hunter was added to verify the data from Apollo, adding 20% more contacts." A bare "layer" is a candidate because design tools have literal layers.

### 8c. Telegraphic fragments, Tier 1
Noun phrase, comma, noun phrase, no verb. "Same prospect list, 20% more reachable contacts." The "Same X, Y." form is a shape (confirm). Other forms are a reading-pass item.

Human equivalent. Restore the verb and the subject: "The process stays the same, and you get 20% more contacts to reach."

### 8d. Colon throat-clearing, Tier 1 (shape)
"Why this matters:", "The reason this matters for X:", "The takeaway here:".

Human equivalent. State the point as a normal sentence.

### 8e. Stacked comma action-chains, Tier 2
A sequence of steps crammed into one comma-spliced sentence: "Run the audit, find the problem, initiate the solution, measure the result." The list-missing-its-final-"and" shape catches many of these. The rest is a reading-pass item.

Human equivalent. Use a real list, or write it as a person would say it: "Run the audit to find the problem, then measure whether your change worked."

### 8f. Unnatural source attribution, Tier 1 (shape, plus terms)

```signals
cat: 8 | tier: 1 | label: unnatural source attribution
that's the headline from
that's the reframe from
```

Clip timestamps and durations are a shape. People reference sources conversationally, not like a citation manager.

Human equivalents:
- "That's the way Adam Goldfarb put it in his episode of the Outfoxed podcast."
- "Risotto's co-founder, Aron Solberg, shared that in our latest customer story."

### 8g. Over-broad and fake-specific claims, Tier 2 (shapes, confirm)
"Many founders", "about six months in", "the number-one reason". These are candidates because survey data can support them. Keep them only when the source is named in the text.

### 8k. "Teams" as a generic audience label, Tier 2 (shape, hard, confirm)
"Most teams do this", "the best sales teams", "built for teams that send cold email". Hunter's buyer is often one person, so "teams" is the wrong label unless the sentence is about an actual team.

Human equivalent. Name the persona and say what they typically do: "Founders typically do this", "Sales reps typically send three follow-ups". Clear the flag only when the text is about a real team ("our sales team", "a team of five SDRs").

### 8l. Abstract cost comparison, Tier 1 (shape, hard, confirm)
"A generic email costs more than a missed reply." The sentence compares two harms as if they had prices, and it reads unnatural. It's a candidate because "Pro costs more than Starter" is a literal price comparison. Matches followed by a figure ("costs more than $49") are skipped.

Human equivalent. Say what the harm does: "A generic email hurts your replies more than a missed one", or name the cost in numbers.

Human equivalent. Back the claim with the source, or describe the mechanism instead of inventing a number: "Results often slow down after the first few months, once the prospects most likely to reply have done so."

### 8h. Adverb-amplified doom, Tier 1 (shape)
"quietly destroys", "silently tanks", "is quietly costing you".

Human equivalent. Name the mechanism and the number. "Every bounce above 2% tells the mailbox provider your list is stale, and deliverability drops from there."

### 8i. Fake weekday actionability, Tier 1 (shape, confirm)
"the first thing you do on Tuesday", "before Monday morning". A candidate because "send it by Friday" is often a real deadline.

Human equivalent. Give the step and drop the day, unless send-day timing is the subject.

### 8j. Appended fragment for punch, Tier 1 (shape)
A short clause with no verb, tacked onto a sentence after a dash or period to land a beat: "The MCP brings the facts. And the brakes." The fragment is the tell, not the punctuation in front of it.

Human equivalent. Rebuild the sentence around what the thing does for the reader: "The MCP gives you the information and control you need." Never suggest a rewrite whose purpose is to preserve the beat.

---

## Category 9, Format-specific tells, Tier 1 unless noted

### Emails

```signals
cat: 9 | tier: 1 | label: email formula
i hope this email finds you well
i wanted to reach out
please don't hesitate
just circling back
as per my last email
your inbox is sacred
attention is currency
```

```signals
cat: 9 | tier: 1 | label: subject-line formula | confirm: yes
quick question
```

More than one ask in a single email (Tier 2) is a reading-pass item.

### Marketing copy and landing pages

```signals
cat: 9 | tier: 1 | label: marketing formula
join * others
trusted by thousands
what if i told you
imagine a world where
stop *, start
```

Power-word stacking, alliterative three-word CTAs, and benefit lists made of abstractions are reading-pass items.

### LinkedIn and social

```signals
cat: 9 | tier: 1 | label: social formula
here's what most people get wrong
drop a comment
agree?
follow for more
```

"I used to X. Now I Y." is a shape. One-line-per-paragraph staccato is a shape that runs only with `--format social` (confirm). A humble-brag story with a tidy lesson and no detail (Tier 2) is a reading-pass item.

### Long-form, blog, and guides

```signals
cat: 9 | tier: 1 | label: long-form formula
key takeaways
tl;dr
in this article we'll cover
in this article, we'll
```

Uniform section lengths (Tier 2) are a shape (confirm). A conclusion that summarizes instead of finishing the argument is a reading-pass item.

### Reports and board packs

```signals
cat: 9 | tier: 1 | label: report filler
continued strong performance
areas of opportunity
headwinds
```

Numbers presented without a read on what they mean is a reading-pass item.

---

## Audience allowlists

Phrases in an `allow` block are hidden from the scanner for that audience, because they are the precise term for the thing. Pass the audience with `--audience`. The default is `hunter`, and `none` turns the allowlist off. A block marked `all` applies whatever the audience.

```allow
audience: hunter
engagement rate
engagement metrics
email engagement
engaged contacts
engaged leads
engaged subscribers
sending cadence
email cadence
follow-up cadence
sequence cadence
lead capture
email capture
capture form
capture forms
lands in spam
land in spam
landed in spam
lands in the inbox
land in the inbox
landed in the inbox
lands in the spam folder
search operator
search operators
boolean operator
boolean operators
```

---

```allow
audience: all
twitter handle
twitter handles
linkedin handle
linkedin handles
instagram handle
instagram handles
social handle
social handles
social media handle
social media handles
user handle
user handles
door handle
door handles
```

## False-positive guardrails

Clear a flag (record it as cleared, with the reason) when:

- A listed word is the precise, literal term with no generic alternative ("navigate to Settings", "critical error", "the email lands in spam").
- It is a single contrast, a single rhetorical question, or one telegraphic fragment used deliberately. Record it as kept, not cleared, because it is a real instance.
- It is domain vocabulary ("bottom line" in finance, "void" in legal, "compound" in chemistry or finance, "engagement" as a deliverability metric, "capture" as form capture).
- It is quoted material or a name the writer did not author. The scanner skips text inside double quotation marks by default, so this mostly takes care of itself.

Hard-rule flags can be cleared only when the match is not the banned thing (a product name, a quotation the writer did not author). They cannot be kept.

Always ask: did the writer reach for the generic version when a specific one was available? If yes, it stands. If the generic version is the accurate one, clear it.
