# Structural AI Tells

Individual word choices are the most obvious AI tells, but structural patterns are harder to catch and often more damaging. A piece of writing can avoid every word on the slop list and still read as AI-generated because of how it's built.

These patterns aren't bad writing per se. Each one works because it mimics effective human rhetoric. The problem is that AI reaches for them constantly, so they've become signatures.

---

## Table of Contents

1. [The binary contrast](#the-binary-contrast)
2. [The triple](#the-triple)
3. [The balanced pair / mirror](#the-balanced-pair)
4. [Dramatic fragmentation](#dramatic-fragmentation)
5. [The fragment-colon drumbeat](#the-fragment-colon-drumbeat)
6. [The ladder of escalation](#the-ladder-of-escalation)
7. [False agency](#false-agency)
8. [Generic-to-specific](#generic-to-specific)
9. [Transition slop](#transition-slop)
10. [The qualifier sandwich](#the-qualifier-sandwich)
11. [Closer slop](#closer-slop)
12. [Sentence templates](#sentence-templates)
13. [The summary sentence](#the-summary-sentence)
14. [Question restating](#question-restating)
15. [Newer and subtler tells (2026)](#newer-and-subtler-tells-2026)
16. [Newer tells (late 2026)](#newer-tells-late-2026)
17. [Historical tells](#historical-tells)
18. [Detection heuristic](#detection-heuristic)

---

## The binary contrast

One of the most overused AI writing structures. Set up what something ISN'T, then reveal what it IS. Creates the illusion of insight through contrast.

The pattern is a detection tell at the syntactic level. Detection tools flag the shape regardless of substance. Most instances need rewriting. The carve-out below covers the narrow case where the contrast is doing real analytical work.

### Two forms

**Empty form (rewrite every time).** Both halves are abstract. The "not X" could be any plausible claim and the "but Y" restates the main point. The contrast is rhetorical balance, not argument. Examples:

- "It's not about the product, it's about the customer."
- "The problem isn't technology, it's people."
- "This isn't just a feature, it's a platform."
- "Not just X, but Y." / "Not only X, but also Y."
- Inline: "decisions based on evidence, not opinion"

For empty contrasts, state the positive claim and drop the negation. "Put the customer first" does the same work as "It's not about the product, it's about the customer."

**Load-bearing form (allow when earned).** The contrast names what actually mattered by rejecting a plausible-but-wrong alternative a reader would reasonably assume. The "not X" is a specific candidate, not an abstraction; the "but Y" is the specific thing that was true instead. Examples of the move working:

- "That's what convinced seven organisations across four sectors, not the accuracy figure." (The reader would reasonably assume accuracy was the sell. Naming what actually closed the deal is the whole point of the sentence.)
- "That governance challenge, not the model itself, is what attracted me to Provation's Mira iPro Insights." (Reframes the candidate's apparent interest away from the obvious technical hook toward the harder, more specific problem.)
- "The harder problem was audit traceability. That governance layer took longer to get right than the models did." (Two-sentence form doing the same reframe work.)

### Surface variants the script catches

The same negate-then-reveal move wears several surfaces: classic ("it's not X, it's Y"), inline ("X, not Y"), not-just ("not just X, but Y"), negated-copula ("isn't X, it's Y"), and the **negation pivot** ("less about X, more about Y"). `writing_checks.py` flags all of these (the last as `negation_pivot`). A close relative is the **audience-pander opener** ("whether you're X or Y..."), which performs balance while addressing no one; pick one reader and write to them. (Variants surfaced via the impeccable.design STYLE.md denylist.)

### How to judge

If you remove the negation, does the remaining sentence still say the same thing? If yes, the contrast was empty and the rewrite was already there in the positive half. If removing the negation collapses a real reframe, the contrast was load-bearing and naming the plausible-wrong alternative is the argument.

### Repetition

The problem is accumulation, not a universal allowance. If the same contrast shape keeps returning,
the reader starts seeing the template instead of the argument. Review density across a long document,
but do not rewrite an earned contrast merely to satisfy a number.

### Why this matters

The skill's purpose is to strip AI tells, not to strip moves that happen to share a shape with AI writing. The load-bearing carve-out protects a specific, opinionated analytical move used in well-written cover letters, investor updates, and board papers. Blanket ban flattens the prose into something correct but tonally neutered.

### Detection-tool risk

Even a load-bearing contrast can trigger syntactic detectors. If the piece is going somewhere that will be scanned (sales copy going through a buyer's AI detection workflow, academic or regulatory submission, published journalism), drop the load-bearing form too. The carve-out applies to ordinary professional writing where the reader is a human making a judgement about voice and argument, not a machine matching patterns.

---

## The triple

Three items in a row with identical grammatical structure. Often formatted as a list or a comma-separated series.

**Patterns:**

- "Ship things that matter, cut the ones that don't, stay close to users throughout."
- "We need speed, quality, and reliability."
- "Build faster. Ship smarter. Scale bigger."
- Any three-part list where each item has the same verb-noun-modifier rhythm.

**Why it's a tell:** The "rule of three" is a real rhetorical device, but AI applies it mechanically. When every list has exactly three items with parallel grammar, it reads like a template. Real people sometimes list two things, sometimes four, and don't maintain perfect parallel structure.

**Fix:** Break the parallelism. Make one item longer than the others. Use two items instead of three. Or collapse the list into a sentence: "We need to ship things that matter and stay close to users while we do it."

---

## The balanced pair

Two clauses with perfectly mirrored structure, one positive and one negative (or one showing success and one failure).

**Patterns:**

- "When these elements align, teams ship great products. When they don't, teams build features no one uses."
- "If A, then B. If not A, then C."
- "The companies that do X will thrive. The companies that don't will be left behind."
- "Where there's clarity, there's progress. Where there's confusion, there's waste."

**Why it's a tell:** Humans rarely write with this much symmetry. The perfectly balanced "When X / When not-X" or "If A / If not A" structure is mechanical. Real people give more weight to one side or break the pattern.

**Fix:** Give the two halves different weight or rhythm. Make one longer than the other. Or just state the positive case and let the reader infer the negative: "Teams ship great products when these elements align." The failure case is obvious; you don't need to spell it out.

`writing_checks.py` (`balanced_pairs`) flags this as **advisory** when two or more mirrored pairs cluster (three or more consecutive sentences opening on the same subordinator at near-equal length), the anaphora drumbeat ("When X... When A... When we stop..."). A single balanced pair is common and human, so it stays quiet; the detector only fires on the repetition that turns symmetry into a tic. Use the re-read for the single-pair case the script leaves alone.

---

## Dramatic fragmentation

Short. Sentences. For. Effect. Using sentence fragments to create artificial gravitas or emphasis.

**Patterns:**

- "One word. Execution."
- "The result? Silence."
- "Full stop."
- Starting paragraphs with sentence fragments for drama.
- One-word paragraphs.

**Why it's a tell:** Humans use fragments occasionally and naturally. AI uses them rhythmically, often in sequences, and always to manufacture drama. The pattern is especially common in LinkedIn-style content.

**Fix:** If you need emphasis, use a short full sentence. "Execution was the only thing that mattered" is stronger than "One word. Execution." because it doesn't perform its own importance.

---

## The fragment-colon drumbeat

A close cousin of dramatic fragmentation, specific to documents. A short label-fragment opens a section, then the real sentence follows: "The recommendation. Adopt Price Book." / "The ask. The cash inputs come first." / "The key finding:" / "The constraint is cash." One is a clean, punchy beat. The tell is the repetition: the same shape opening section after section, which turns a stylistic choice into a template.

**Patterns:**

- "The recommendation." / "The ask." / "The upshot." opening consecutive sections
- "The X:" label-then-colon used as a recurring section header
- A noun-phrase fragment standing in for a topic sentence, three or more times in a document

**Why it's a tell:** A model writing a long document reaches for the same emphatic opener every time it starts a new section, because the shape feels authoritative. A person varies it: some sections open with the fragment, most just start with the sentence. `writing_checks.py` (`fragment_colon_headers`) flags a cluster of three or more; below that it stays quiet, because the single deliberate beat is fine.

**Fix:** Keep at most one or two across a document. For the rest, fold the label into the first sentence ("Adopt Price Book as the standard offer") or just start with the sentence. The information survives; only the drumbeat goes.

---

## The ladder of escalation

Each line slightly bigger than the last, building manufactured momentum toward a conclusion.

**Patterns:**

- "First, we improved our process. Then, we transformed our approach. Finally, we revolutionised the industry."
- "It started as a project. It became a movement. It changed everything."
- Any sequence where each step uses a grander verb or claim than the previous one.

**Why it's a tell:** This is narrative structure as a formula. The escalation is predictable after the first line. Real narrative tension comes from specificity and surprise, not from ratcheting up the adjectives.

**Fix:** State the most important thing first. If there was a progression, describe it with specifics rather than escalating abstractions.

---

## False agency

Giving inanimate things human powers to avoid naming who actually did something.

**Patterns:**

- "The data tells us..."
- "The report highlights..."
- "The technology enables..."
- "The market demands..."
- "The platform delivers..."
- "The numbers speak for themselves."
- "This approach unlocks..."

**Why it's a tell:** AI defaults to this because it doesn't know who the actual actors are. But it reads as evasive. Data doesn't tell anyone anything; someone analysed data and drew a conclusion.

**Fix:** Name the actor. "We found that..." or "The analysis showed..." or even "Looking at the data, it's clear that..." is more human because it acknowledges someone did the looking.

---

## Generic-to-specific

A broad, abstract claim followed by a narrow example. AI loves this pattern because it can generate grand claims easily, then bolt on a specific to seem grounded.

**Patterns:**

- "Great products require great teams. At [Company], we built a cross-functional squad that..."
- "The future of work is changing. For instance, remote-first companies are..."
- "Innovation comes from unexpected places. Take [Example]..."

**Why it's a tell:** Humans tend to work the other way. They start with something specific they've seen or experienced and generalise from there. The generic-to-specific direction feels like a thesis statement followed by a supporting paragraph, which is how AI structures arguments.

**Fix:** Reverse it. Start with the specific observation, let the reader generalise: "We built a cross-functional squad at [Company] and shipped in half the time. Turns out the team structure mattered more than the process."

---

## Transition slop

How AI moves between paragraphs when it has no actual connective logic. These phrases create the illusion of narrative flow without adding information.

**Patterns:**

- "But here's where it gets interesting:"
- "And here's the kicker:"
- "But that's not even the best part."
- "Wait, it gets better."
- "But here's what really stood out:"
- "Now here's the thing:"
- "And that's just the beginning."
- "But wait, there's more." (literally an infomercial line)
- "The plot thickens."
- "Enter: [X]."

**Fix:** If the next paragraph is genuinely interesting, its content will show that. You don't need to announce interest. If you need a transition, use the actual logical connection: "That created a new problem:", "Which is why...", or simply start the next paragraph.

**The discourse-marker pileup.** A quieter version: every other sentence opens on a formal connective (Moreover, Furthermore, Additionally, Consequently, Notably, Importantly). One is a normal hinge; two or more in a piece is the essay-bot drumbeat, a five-paragraph-essay reflex that real writers in a direct register almost never produce. `writing_checks.py` (`transition_pileup`) flags two or more sentence-initial openers from that set. Fix: delete the connective and let the sentences sit next to each other, or replace it with the actual logical link.

---

## The qualifier sandwich

Hedging before and after every claim to avoid being wrong about anything. AI does this because it's trained to be cautious.

**Patterns:**

- "While it's true that X, it's also important to consider Y, though of course Z."
- "This is arguably one of the most significant, though certainly not the only, factors."
- Starting with "To be fair..." and ending with "...but of course, it depends."
- Any sentence with both a hedge at the start and a qualification at the end.

**Fix:** Pick a side. State the claim, then qualify if needed. One qualifier per claim, maximum. "X is the biggest factor, though Y matters too" is fine. "While it could be argued that X is perhaps one of the more significant factors, it's important to note that Y also plays a role" is a sandwich.

---

## Closer slop

### Fake philosophical closers

Ending with a profound-sounding sentence that says nothing.

- "And that's what it's really all about."
- "The future belongs to those who..."
- "At the end of the day, it all comes down to..."
- "Perhaps the real X was the Y we made along the way."
- "And isn't that what [X] is really about?"
- "Time will tell."
- "The question isn't whether, but when."
- "And that changes everything."

### Performative mic drops

Ending with manufactured gravitas.

- "Read that again."
- "Let that sink in."
- "Full stop."
- "Game-changer."
- "Groundbreaking."
- "This is just the beginning."

**Fix:** End with something specific: a question you'd actually want answered, a concrete next step, or just stop when you've made your point. The best closers leave the reader thinking about the content, not about the closer.

---

## Sentence templates

Fill-in-the-blank structures that AI reaches for constantly. Swap the nouns and you could generate content about anything, which is exactly why they read as generic.

- "[X] isn't just [obvious thing]. It's [grander reframe]."
- "The best [role] don't [common action]. They [elevated action]."
- "In [year], [X] won't be optional. It'll be table stakes."
- "I stopped [common approach] and started [better approach]. The results speak for themselves."
- "[X] is the new [Y]."
- "If you're still [old method], you're already behind."
- "[X] did in [short time] what used to take [long time]."
- "The [role] of 2026 will look nothing like the [role] of 2024."
- "[X] that [verb] will thrive. [X] that don't will be left behind."
- "Your [X] is only as good as your [Y]."

`writing_checks.py` catches two of these automatically: the "The best [role] don't [X]. They [Y]." form (`sentence_template`) and the cross-sentence reframe "[X] isn't [obvious]. It's [reframe]." (`sentence_reframe`), where the reveal is a copula so a plain continuation does not false-fire. The rest ("[X] is the new [Y]", "If you're still [old method]") are too noun-dependent to match precisely, so they stay a manual catch on the re-read.

**Fix:** Don't fill in templates. Start with what you actually want to say and find the words for that specific thing. If you notice your sentence would work with different nouns swapped in, it's probably a template.

---

## Copula avoidance

AI substitutes elaborate constructions for simple "is"/"are"/"has" statements. This makes prose sound like marketing copy.

**Patterns:**

- "serves as" → "is"
- "stands as" → "is"
- "functions as" → "is"
- "represents" (when meaning "is") → "is"
- "boasts" → "has"
- "features" (when meaning "has") → "has"
- "offers" (when meaning "has") → "has"
- "operates as", "maintains", "holds the distinction of being" → "is" / "has"
- "ventured into politics as a candidate", "began her career as" → "was a candidate", "was"

**Before:** "Gallery 825 serves as LAAA's exhibition space. The gallery features four rooms and boasts over 3,000 square feet."
**After:** "Gallery 825 is LAAA's exhibition space. The gallery has four rooms totaling 3,000 square feet."

**Fix:** When you catch yourself writing "serves as", "stands as", or "functions as", try "is". If "is" works, use it. Simpler is more human.

---

## Superficial -ing analyses

AI tacks present participle phrases onto sentences to add fake depth and significance. These phrases sound analytical but add no information.

**Patterns:**

- "highlighting/underscoring/emphasising..."
- "ensuring..."
- "reflecting/symbolising..."
- "contributing to..."
- "cultivating/fostering..."
- "encompassing..."
- "showcasing..."

**Before:** "The temple's colour palette resonates with the region's natural beauty, symbolising local bluebonnets, reflecting the community's deep connection to the land."
**After:** "The temple uses blue, green, and gold. The architect said these were chosen to reference local bluebonnets and the Gulf coast."

**Fix:** If the -ing phrase adds real information, rewrite it as its own sentence with a source or specific detail. If it doesn't add information, delete it. Pinning the tail to a named source ("the reviewer highlighted its lasting influence") doesn't make it true; check that the source said it.

---

## Significance inflation

AI puffs up the importance of mundane things by adding claims about how they "mark", "shape", or "represent" broader trends.

**Patterns:**

- "marking a pivotal moment in..."
- "setting the stage for..."
- "representing a shift in..."
- "shaping the future of..."
- "a key turning point in..."
- "an indelible mark on..."
- "deeply rooted in..."
- "has shaped conversations about...", "prompted broader reflection on..."
- A hedging preamble that concedes the subject is minor, then claims importance anyway: "Though it saw only limited use, the tool marked a shift in..."

The root habit is regression to the mean: a specific, unusual fact gets replaced with a generic, important-sounding one. "Built the first freight-coupling device" becomes "a revolutionary figure in industry". The subject gets vaguer and bigger at once.

**Fix:** State the fact without the significance claim. Let the reader judge importance. "The company was founded in 2019" is better than "The company was founded in 2019, marking a pivotal moment in the evolution of climate technology."

---

## Formatting tells

### Boldface overuse

AI mechanically bolds key terms, especially in explanatory or technical writing. Real writers use bold sparingly for genuine emphasis, not as a highlighting tool.

**Before:** "It blends **OKRs**, **KPIs**, and visual strategy tools such as the **Business Model Canvas** and **Balanced Scorecard**."
**After:** "It blends OKRs, KPIs, and visual strategy tools like the Business Model Canvas and Balanced Scorecard."

### Inline-header lists

AI outputs lists where items start with bolded headers followed by colons, then repeat the header word in the content.

**Before:**

- **Performance:** Performance has been significantly improved...
- **Security:** Security has been strengthened with...

**After:** "The update speeds up load times through optimised algorithms and adds end-to-end encryption."

**Fix:** Convert to prose unless the content genuinely benefits from list format.

### Curly quotation marks

ChatGPT uses curly/smart quotes (" " ' ') instead of straight quotes (" '). This is a subtle but detectable tell in contexts where straight quotes are standard.

**Fix:** Match the medium and the user's confirmed preference. Plain text commonly uses straight quotes;
typeset documents commonly use curly quotes. Never mix styles accidentally.

---

## Hyphenated word pair overuse

AI hyphenates common compound modifiers with perfect consistency. Humans are inconsistent about this, and many common compounds don't need hyphens.

**Words to watch:** cross-functional, data-driven, client-facing, decision-making, well-known, high-quality, real-time, long-term, end-to-end, detail-oriented

**Fix:** Drop hyphens on very common word pairs where meaning is clear without them. Keep hyphens on less common or ambiguous compounds.

---

## The summary sentence

Ending a paragraph by restating its main point. AI does this because its training rewards completeness and clarity, but in practice it makes every paragraph feel like it's talking to a slow reader.

**Pattern:** A paragraph that makes a point, gives evidence, and then says "In other words, [restatement of the point]" or "This shows that [restatement]" or "The takeaway is [restatement]."

**Fix:** Trust the reader. If the paragraph made its point, stop. The last sentence of a paragraph should add information or lead to the next idea, not summarise what just happened.

---

## Question restating

Rephrasing the user's question before answering it. AI does this to "show understanding" but it wastes the reader's time.

**Pattern:** User asks "How do I deploy to staging?" and AI responds "When it comes to deploying to staging, there are several approaches..."

**Fix:** Just answer the question. The reader knows what they asked.

The longer version shows up in replies where the reader already has the context: restate the problem, walk through the diagnosis, paste the numbers as proof, and reach the decision in the last line. It survives sentence-level cleanup because every sentence is fine on its own. Lead with the decision, keep the one fact the reader lacks and any link they need, and move the proof to the ticket or doc.

---

## Newer and subtler tells (2026)

As the obvious tells (delve, em dashes, "it's not X it's Y") became widely known, the models and the people prompting them adapted, and a second generation of subtler tells took their place. These are harder to catch because they read as competent writing. They're worth a specific pass because a piece can be clean of every pattern above and still trip these.

### The concessive pivot

A softer cousin of the binary contrast. The writing grants a point, then pivots to the "real" one with a stock connector: "To be fair, X. That said, Y." / "Sure, X. But the deeper truth is Y." / "Yes, X matters. The bigger question is Y." It performs balance, then reveals the writer's "actual" view as if it were hard-won. One is fine and human. A piece that pivots this way three times is running a template. Fix: state your view directly; concede only where you genuinely give ground, and don't signpost the concession with a stock phrase.

### Manufactured precision

Fake specificity that sounds concrete but says nothing: "roughly 3x more effective", "in about 80% of cases", "the vast majority of teams", numbers with no source pulled in to feel grounded. A real number has a provenance you could name. An invented one is generic-to-specific dressed as data. Fix: use a number only when you know where it came from; otherwise describe the thing.

### The em dash substitutes

When em dashes became a known tell, the models moved the same rhythm onto other marks. Watch for the spaced hyphen used as a dash ("the result - a cleaner pipeline - shipped"), the colon-for-drama ("And then it happened: everything changed"), and the comma splice doing dash work. The underlying habit is the dramatic mid-sentence break. Don't just swap the punctuation; if the sentence is built around a theatrical pause, rewrite the sentence.

### Listicle creep

Prose that quietly reorganises itself into a list even when the content is an argument: every paragraph opens with a bolded mini-header, or the piece becomes "Here are the three things". Real argument flows; it doesn't pre-chunk itself into scannable units. Fix: if the items are a genuine discrete set, a list is honest. If it's one argument wearing a list costume, write the prose.

### Hedged confidence

The model states a view, then immediately insures it: "This is likely the most important factor, though of course context matters." / "I'd argue X, but reasonable people disagree." The hedge isn't humility; it's risk-aversion, and it drains the conviction that makes writing sound human. Fix: make the claim, and qualify only with a specific, real caveat, not a blanket "it depends".

### The "what this means" coda

A paragraph that ends by explaining its own significance to the reader: "What this means for you is...", "The implication here is...", "Why does this matter?". It's the summary sentence wearing a forward-looking mask. Trust the reader to draw the implication, or make the point inside the argument rather than appended to it.

### Symmetry in paragraph openings

Subtler than the triple: three or four consecutive paragraphs that open with the same grammatical shape (all subject-verb, all with a participle, all with "When you..."). Individually invisible, collectively a metronome. Fix: vary how paragraphs start as deliberately as you vary sentence length.

### Over-fluent transitions

Every paragraph connected to the last with a smooth logical hinge ("Building on this,", "This is where it gets important,", "With that in mind,"). Real writing sometimes just starts the next thought. Wall-to-wall smoothness is a tell because human writing has small discontinuities. Fix: cut half the transitions and let the juxtaposition do the work.

---

## Newer tells (late 2026)

Drawn from Wikipedia's "Signs of AI writing" (December 2026 revision), blader/humanizer v4 and Microsoft's wikipedia-human-style-writing skill. Some started in encyclopaedia articles; each note says how far it carries into ordinary professional prose. Act on clusters. One instance rarely justifies a rewrite, except the leftovers in the first section.

### Chatbot residue and placeholders

Text that exists only because a chat assistant produced it: unfilled placeholders ("[Your Name]", "[Insert metric]", "2026-XX-XX", INSERT_SOURCE_URL_HERE), leaked citation markup (contentReference[oaicite:1], utm_source=chatgpt.com in a link), and the assistant talking about itself ("As an AI language model, I...", "as of my last training update"). These are always fixes, unless the user asked for a template. `writing_checks.py` flags them as `ai_artefacts`, a hard check. Bracketed labels people use on purpose ("[Client A]" for redaction, "[Enter]" for a key) are left alone.

The conversational cousins are softer, because people write them too: "I hope this helps", "Would you like me to...", "Is there anything else...", "You're absolutely right", a leading "Certainly!" or "Great question", and references to material the reader never saw ("in the provided sources"). In a draft the user will send as their own, they usually mean the model's half of a conversation leaked into the deliverable. `chatbot_residue` flags them as advisory. A plain "let me know" in an email predates chatbots; leave it.

### Borrowed authority

Opinions pinned to people nobody names ("experts argue", "observers have noted", "industry reports suggest", "studies show"), and importance proved by listing where the subject was covered ("has been featured in", "independent coverage", "an active social media presence"). A 2026 variant reports what a source "identifies" or "records" instead of stating the fact: "Her company profile identifies her as the founder." Fix: name the source and what it said, or cut the claim. Don't imply "many" when you have one. A missing citation alone is not a tell. `borrowed_authority` (advisory) flags each instance.

### Staged framing

The run-up that announces a point instead of making it: "The hard part is...", "The part that matters is...", "The real question is...", "That distinction matters.", "Here's why this matters.", "Here's what you need to know:", "Without further ado", "That's the real win." It reads as the writer pointing at their own insight. Fix: state the point; if it is hard or important, the content will show it.

A related 2026 habit is corrective framing: "treat the figure as a signal rather than a forecast", "this does not by itself establish...", "should not be confused with...". It heads off a misreading the reader wasn't about to make. Keep it when a real, likely confusion exists. `staged_framing` (advisory) flags two or more.

### Arguing with no one

Rebutting an objection or option that appears nowhere else: "I'm not saying...", "Don't get me wrong", "This is not to say...", "Some might say...", "You might think...", "It would be easy to just...". One deliberate concession is fine. Several unrelated rebuttals in one piece are a template. Keep objections the reader actually holds, or that the text attributes to someone. `phantom_objection` (advisory) flags two or more.

### Vague association

"Associated with", "in connection with" or "connected to" standing in for the actual relationship: "She was associated with the product team" when she led it. Wikipedia lists it among the most common signs in late-2026 text. Fix: name the relationship if you know it. If you don't, the vague wording is honest, so keep it. `vague_association` (advisory) flags three or more.

### The "Despite challenges" formula

"Despite its strong growth, the company faces several challenges, including...", followed by a vague upbeat close. Also stock headings like "Challenges and Future Outlook". The tell is the rigid formula, not any mention of a problem. Fix: name the specific problem and what is being done about it, or drop the paragraph. `structural_tell_count` catches the sentence form.

### Writing about the document

Sentences about the text instead of its subject: what it replaced ("This section was added to replace..."), how it was put together ("compiled from the board papers", "anything unconfirmed is flagged rather than guessed"), or a layout the reader can already see ("The table below compares..."). Keep source credits and caveats that change what the reader does; cut the rest. Talk about previous versions belongs in changelogs and migration notes.

### Heading echoed in the first sentence

A section headed "Performance" that opens "Performance matters because..." or "Speed matters." The heading already said it. Start with the first piece of information.

### Decorative headings

Headings built for effect rather than navigation: Title Case On Every Word, an emoji or arrow leading each heading or list item, a horizontal rule between every section, a top heading that repeats the document title, or a teaser heading ("The decision, on one screen"). Use sentence case and name the content. `heading_title_case` and `emoji_markers` flag these as advisory.

### One-line closers

A one-sentence paragraph that restates the paragraph before it, often the same closer after every section: "That is the real win.", "That distinction matters.", "The message was clear." Also a sentence that names what an example showed ("This shows the importance of..."). Fold the point into the paragraph, or stop one sentence earlier. This is closer slop at paragraph level; see [Closer slop](#closer-slop).

### The reversed contrast: "Y rather than X"

Wikipedia flags the reversed negative parallelism as common in recent output: "a bridge between teams rather than a replacement", "Rather than introducing a new tool, the change...". It is the binary contrast with the halves swapped. "Rather than" is ordinary English, so the script doesn't count it. Judge it on the re-read with the binary-contrast test: drop the negated half and see whether anything was lost.

### Dash-suppression rhythm

Models tuned to avoid em dashes tend to avoid other punctuation too, leaving prose that runs on commas and full stops in a narrow band of 8 to 20 words per sentence. Wikipedia reports this with an "unreliable source" tag, so treat it as a hypothesis. The existing rhythm checks (`sentence_profile`, `burstiness`) already flag uniform length. The fix is the usual one: let the content set the sentence length.

---

## Historical tells

Patterns this file used to list as live tells. Wikipedia and humanizer v4 now treat them as habits of older models, or as things people do too. Don't rewrite them on sight.

- **Synonym cycling** (elegant variation). Older models carried a repetition penalty and renamed the subject every sentence ("the protagonist... the main character... the hero"). Current models rarely do it, and non-native writers avoid repetition for their own reasons. Still fix it when it confuses: pick the clearest term and repeat it.
- **False ranges** ("from the Big Bang to the cosmic web"). humanizer dropped it in v3 and Wikipedia no longer lists it. Fix only when a plain list would say the same thing.
- **Em dashes as a single-sighting tell.** Wikipedia files em-dash overuse under historical indicators (2022 to September 2026), though a July 2026 study it cites found Claude still uses them more than professional writers. Overuse is the signal. `writing_checks.py` reports dash counts as advisory and flags overuse; a profile whose absolute rules ban dashes runs the checker with `--dashes=ban`, which makes any dash a hard failure.
- **Knowledge-cutoff lines and refusals** ("as of my last knowledge update", "as an AI language model"). Rare in current output but unmistakable, so the script still hard-fails them under `ai_artefacts`.

Wikipedia also lists indicators that don't work: perfect grammar, formal or "bland" prose, a mix of casual and formal registers, transition words in isolation, and unsourced claims. None is evidence of AI on its own.

---

## Detection heuristic

When reviewing a piece of writing, check for these in order:

1. **Leftovers:** Placeholders, leaked citation markup, the assistant talking about itself or about sources the reader never saw? Always fix.
2. **Characters:** Dash overuse (or any dash, if the profile bans them)? Curly quotes mixed with straight?
3. **Words:** Any Severity 1 red-flag words? More than two Severity 2 words in a paragraph? Copula avoidance ("serves as", "boasts")? Borrowed authority ("experts argue")?
4. **Phrases:** -ing phrase chains? Significance inflation? Staged framing? Vague association?
5. **Sentences:** Binary contrasts, in either direction? Sentence templates? Dramatic fragmentation? Arguing with no one?
6. **Paragraphs:** Generic-to-specific flow? Summary sentences and one-line closers? Escalation ladders?
7. **Sections:** Transition slop? Inline-header lists? Boldface overuse? Decorative headings? A heading echoed in the first sentence?
8. **Document:** Fake philosophical closer? "Despite challenges" ending? Question restating? Writing about the document? Hyphenated word pair overuse? Too-even paragraph lengths?

If you find hits at multiple levels, the piece needs a structural rewrite, not a word swap. Fixing the vocabulary without fixing the structure still reads as AI.

After fixing all of the above, do a final gut-check: read it once more and ask "What still makes this obviously AI-generated?" This catches the subtle patterns that checklists miss: overly tidy structure, bland neutrality, the "assembled from parts" feeling. Fix those too.
