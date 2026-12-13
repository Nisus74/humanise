# Positive patterns

The rest of this skill is mostly negative: what to avoid, what to cut, what flags as AI. This file is the opposite. These are the moves that characterise good writing: the specific habits that signal a particular human wrote something, not a language model.

Use these patterns to diagnose anonymous writing, not as features to install. A draft may need none of
them. Adding two or three on purpose can create a new template that performs humanity instead of
expressing a real decision.

**How to use a move.** Each move is paired with a self-check question. Use it only when the content,
reader and direct voice evidence support it. Four families map to advisory signals in the checker:

- specificity moves map to `specificity_density`
- opinion moves map to `stance_signal`
- story-before-lesson maps to `generic_to_specific`
- plain verbs over fancy copulas map to `copula_ratio`

These signals flag where a draft may be thin; they never fail it. The self-check decides whether a
human judgement is genuinely missing or whether the piece is appropriately short, neutral or formal.

---

## Specificity moves

### Concrete numbers beat adjectives

"We reduced latency from 840ms to 120ms" beats "We dramatically reduced latency." The number does the work.

When you don't have a number, use a specific example instead. "The deploy takes the time it takes to make a coffee" beats "The deploy is quick."

Self-check: does every claim carry a number, a name, or a concrete example, or is it an abstraction with nothing to hold? Signal: `specificity_density` (advisory). Do not pad with fake numbers to clear it; that is the manufactured-precision tell.

### Named things beat generic things

"We shipped the Larkspur Council pilot" beats "We shipped our first pilot." "My colleague Priya" beats "a senior colleague." Names carry weight.

Exception: use names only when you'd say them out loud. If the user wouldn't mention the person by name in conversation, don't force it in writing.

### One specific example beats three abstract ones

If you're illustrating a claim with examples, one well-developed example is more convincing than three half-sketched ones. The three-example cadence reads as AI (see structural-tells: triples).

---

## Opinion moves

### Editorialising beats describing

"The data shows X" is weaker than "The data shows X, and it's worse than I expected." The editorial word ("worse", "better", "surprising", "obvious") signals there's a human making judgements.

Self-check: is there a word in here that shows a person reached a judgement, or is it a neutral readout anyone could have written? Signal: `stance_signal` (advisory; suppressed for status updates and board papers, where neutral is correct).

### Disagreeing in print beats hedged agreement

If the user disagrees with a source, a claim, or a prevailing view, the writing should say so. "The standard advice is X; I think that's wrong because Y" beats "While some suggest X, alternative views also have merit."

### A taste claim beats a market claim

"I like when product docs state the problem in the first line" beats "Users appreciate clear problem statements." The first is the user's view; the second is a market claim dressed up as insight.

### Admitting uncertainty beats fake certainty

"I'm not sure this will work" is stronger than "It might potentially not fully succeed." Name the uncertainty directly.

---

## Rhythm moves

### Short sentence after long sentence, for punch

"We'd been running the pipeline in staging for three weeks, checking numbers, fixing edge cases, waiting for the call. Nothing broke."

The short sentence lands because the long sentence set it up. If every sentence is short, none of them punch.

### Unexpected break in a paragraph

A one-sentence paragraph placed at a rhetorical peak works. Don't overuse. Maybe once per piece.

### Parenthetical aside in the user's voice

"We'd built this in three weeks (which is roughly three weeks longer than we'd planned) and the tests were passing." The aside adds texture, and it's a move people make when they talk.

### Dropped subjects and implied connectives in casual contexts

Slack, internal email: "Think we should push to Monday" (not "I think we should push to Monday"). Works in low-register channels; doesn't work in board papers.

---

## Opening moves that work

### Specific moment

"Last Friday the Brisbane depot asked if our routing service could handle 400 deliveries an hour. We said yes. Then we hung up the phone and started building."

### Direct claim

"The standard advice on startup hiring is wrong. Here's what I've seen actually work."

(Note: "Here's what I've seen actually work" is borderline because "Here's what" is a throat-clearer pattern. The user's version works because it's tied to specific experience; the abstract version is what to avoid.)

### Observation from the inside

"At six months in, we still hadn't hired a full-time designer, and I was starting to regret it."

### Question that forces a specific answer

"How do you get an accounting firm to adopt new software when the office manager has been using the same spreadsheet template for 15 years?"

Not: "Have you ever wondered about adoption challenges?"

---

## Closing moves that work

### Specific forward-looking claim

"Next quarter we'll know whether the checkout-service split was worth it. If latency goes below 200ms end-to-end, yes. If not, we roll back."

### Concrete ask

"If you know anyone running a dental clinic group in Ohio with more than 500 appointments a day, I'd love an intro."

### Landing on a number or fact

"Three years in, we're at 12 stores, 1.8M orders processed, and zero payment incidents. That's the base we build on."

### Honest uncertainty

"I don't know if this will work. But I think the downside is bounded and the upside is large, so we're going to try."

---

## Structural moves

### State, then qualify, not qualify then state

"The migration is done. A few edge cases remain."

Not: "Although there are still some edge cases that need attention, I can report that the migration has been largely completed."

### Short punchy list over flowing prose, when the items are discrete

If you're naming three distinct things, a list works. If you're developing one argument, prose works. Pick based on what the content actually is, not based on formatting aesthetic.

### Story → lesson, not lesson → story

Lead with the specific story or example. Let the reader extract the lesson. Then confirm the lesson briefly at the end.

Don't start with "The lesson here is X. Here's a story that illustrates X." That's AI template shape.

Self-check: does the piece open on an abstract general claim and then reach for a specific to prop it up? Lead with the specific instead. Signal: `generic_to_specific` (advisory).

### Plain verbs beat fancy copulas

"The audit layer is the bottleneck" beats "The audit layer constitutes the bottleneck." "X is Y" and "X has Y" are not too plain; reaching for "serves as", "represents", "constitutes" is dissertation register dressed as precision.

Self-check: would a plain "is" or "has" carry this sentence? Then use it. Signal: `copula_ratio` (advisory).

### What reads as human, by the evidence

Wikipedia's "Signs of AI writing" (December 2026) lists features that are more common in human prose than in AI prose. They are useful as a check against over-correcting:

- Simple "is" and "has" ("there is a", "it has a").
- Plain verbs: wrote, moved, used, tried, died, rather than authored, relocated, utilised, attempted, passed away.
- Definitive claims and superlatives the writer can back: "the only", "the first", "one of the best". AI text tends to avoid them.
- Ordinary qualifiers and intensifiers: "very", "perhaps", "tends to".
- The odd wordy phrase: "as a result of", "in order to", "the fact that".

humanizer v4 adds the details a model wouldn't invent: an oddly specific aside, a feeling left unresolved, slang tied to a time and place, a self-correction mid-thought.

Self-check: has the edit stripped out one of these to make the draft "cleaner"? Put it back if the user wrote it.

---

## Using this file

When a draft feels anonymous, use this file to name the missing decision. Do not add a move solely
because it is listed here.

Moves that belong to one writer do not live in this file. They live in `profile/voice-fingerprint.md`, built from that person's own samples. A generic "specific numbers beat adjectives" is true for everyone, so it is here. "Opens investor updates with the biggest number from the quarter" is one person's habit, so it goes in their fingerprint.

Combine with `profile/voice-fingerprint.md` and the raw `profile/sample-*.md` files for maximum effect.
