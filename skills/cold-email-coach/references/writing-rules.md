# Writing rules

These rules apply to every email, subject line, follow-up, and voicemail script the skill writes. `scripts/check_email.py` checks most of them mechanically with the word lists in `signal-library.md`. The rest need a reading pass, listed at the end.

Use this file in three ways:

- Before drafting, so the first draft is already clean.
- When the checker flags something and you need to decide how to rebuild the sentence.
- As the full check when scripts can't run in the current environment. In that case, read this file and the email section of `signal-library.md`, then check each version line by line.

## Hard rules

A version that breaks one of these isn't finished.

- No em dashes, and no dash used in place of one (spaced en dash, double hyphen, spaced hyphen).
- Oxford comma always, and every list ends with "and" or "or": "cat, dog, and horse".
- Hyphenate numeric ranges: "50-100", never "50 to 100".
- No "actually".
- No "fix" in any form. Name the change: "remove the duplicates", "update the DNS record".
- No "probably" or "almost". Give the number, or say what it depends on.
- No "ship it".
- No "operators" as a label for people. Say marketers, sales reps, founders, or the people running outreach.
- American English. Exception: when the sender writes in British English, keep their spelling, because the email has to sound like them. Pass `--allow-british` to the checker.
- Never cram a sequence of steps into one comma-spliced sentence.
- Reference sources the way a person would in conversation. No timestamps, clip lengths, or channel-name citations.
- Use "vs." (with the period) for comparisons, never "against".
- No "handle" for something doing a job for the reader. "Let us handle it" becomes "We can help with it".
- No "teams" as a generic audience label. Name the persona.
- No "about", "around", "roughly", or "approximately" before a number. Write "~30%" or "30%".
- No abstract cost comparisons ("costs more than a missed reply"). Literal price comparisons are fine.
- No "earn the reply" or its family. Say "get a reply".
- "Manually", never "by hand".
- Don't repeat the same lead-in words on each list item.

## Fingerprints that make an email read as machine-written

Rebuild the sentence when you see one. Swapping a word leaves the shape, and the shape is the tell.

- Em dashes and dash substitutes.
- The "It's not X, it's Y" family: "Not just X, but Y", "No X. No Y. Just Z.", "The result? Y.", one- or two-word sentences stacked in threes.
- "[Subject] is the [thing / layer / key] that [verb]."
- The "layer" metaphor for adding a tool or step.
- Telegraphic fragments: noun phrase, comma, noun phrase, no verb. "Same list, 20% more contacts."
- Colon throat-clearing: "Why this matters:".
- Appended fragments for punch: "It works. Every time."
- Body-impact metaphors: resonate, lands, moves the needle, hits home.
- Era markers: in today's world, fast-paced, digital age.
- Conversational fillers: here's the deal, here's the kicker, picture this.
- Manufactured stakes ("the pressure is real") and adverb-amplified doom ("is quietly costing you").
- Abstract outcome metaphors: "wins the week", "carries the quarter".
- Email formulas: "I hope this email finds you well", "I wanted to reach out", "Please don't hesitate", "just circling back".

## How to rebuild a flagged line

1. Replace performative words with the literal one: use, build, smooth, reliable. If deleting the word loses no meaning, delete it.
2. Rebuild constructions from scratch. Say the plain thing the sentence meant.
3. Break symmetry. Real points come in uneven sizes, so three matching sentences or a rule of three is a tell.
4. Add a specific: a real number, a named customer, a dated event. Never invent one. A made-up figure is worse than none, and the recipient will check.
5. Vary sentence length for real, not as staccato rhythm.
6. Cut hedges where the point can be stated.
7. Take a position. A stance is the hardest thing to mistake for generated text.

Watch for trades. The most common failure is swapping one tell for another: an em dash becomes a colon-led list, "moves the needle" becomes "makes a real difference", or a rebuilt sentence picks up a rule of three. Run the checker again after every rewrite.

Never keep a phrase to preserve a rhythm or a punchline. If the rhythm was the tell, keeping it keeps the tell.

## The reading pass

The checker can't judge these, so read each version for them:

- More than one ask in the email.
- A rule of three or a tidy three-beat ending.
- No real stance, generic empathy ("I know how hard it is"), or zero specifics.
- A metaphor where a literal word was available.
- Flattery that would fit any company. A compliment has to be specific and true, or it's fake familiarity.
- Anything that sounds like a template with the blanks filled in. Read it aloud. If you could send it to a different company by changing the name, it isn't finished.
