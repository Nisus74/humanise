# Google Developer Documentation Style Guide

This file paraphrases guidance from Google's Developer Documentation Style Guide
(developers.google.com/style, CC BY 4.0) for use inside humanise. It doesn't
reproduce the guide's text; it restates the rules that matter for this skill's
work in humanise's own voice, and only the parts relevant to engineering
documentation. For anything not covered here, read the source directly.

## When this applies

Use this file for **documentation deliverables**: READMEs, API and reference
docs, user or product documentation, help articles, runbooks and operational
docs, and RFCs/PRDs when the user specifically wants Google-style formatting.

It does **not** apply to commit messages, PR descriptions, or ADRs. Those have
their own established conventions in `technical-writing.md`, and that file's
precedence rule still holds: the technical convention wins. Google's guide is a
documentation style guide; it isn't a universal override of every other
convention in this skill.

## What's enforced vs what's editorial

A curated set of the guide's clearest, lowest-risk rules are checked
automatically when the checker runs with the `google` style argument (see the
mapping table at the end of this file). Everything else in this file is
judgement the drafting agent applies directly. There's no regex for whether a
heading is task-based or conceptual, and pretending otherwise would either miss
real violations or false-flag correct prose. Read this file when drafting;
don't expect the checker to catch what's described here.

---

## Word choice

**Prefer the closed or split form the guide specifies**, even where it looks
inconsistent at a glance: `backend`, `frontend`, `codebase`, `filename`,
`file system`, `endpoint`, `namespace`, `datastore`, `data source`, `hostname`,
`timestamp`, `time to live` (abbreviate `TTL` after first use), `read-only`
(always hyphenated), `on-premises` (never "on-prem" or "on premise"),
`long-running operation` (`LRO` after first use). Verb/noun pairs split by part
of speech: `set up` (verb) vs `setup` (noun/adjective), `log in` (verb) vs
`login` (noun/adjective). Prefer **"sign in"** over "log in" as the verb,
unless the product's own UI says "log in." The same split applies to
`sign in`/`sign-in`, `sign out`/`sign-out`, `start up`/`startup`,
`time out`/`timeout` and `fail over`/`failover`.

**Precision over vague umbrella terms.** `regex` → "regular expression."
`repo` → "repository." `k8s` → "Kubernetes." `config` → spell out
"configuration" unless it's a literal code item's name. `execute` → "run"
when they mean the same thing. `boolean` gets code font and exact
capitalisation only when it's a literal keyword; lowercase for the abstract
type. `deprecate` means "recommend against use." It doesn't mean removed,
deleted, or shut down; keep those distinct.

**Abbreviations:** spell out on first reference with the abbreviation in
parentheses immediately after ("Border Gateway Protocol (BGP)"), then use the
abbreviation alone. No periods on acronyms or initialisms. Don't verb an
abbreviation: "use SSH to log in," never "ssh into." AI, API, HTML, PDF, URL,
USB and unit abbreviations (MB, GiB) rarely need spelling out.

**Numbers:** spell out zero through nine in general prose ("two-day total"),
except in technical contexts: HTTP status codes, port numbers, step counts
and exit codes all use numerals regardless of size. Numerals for 10 and up, and
always for version numbers, prices, measurements and anything in a
mathematical expression. Percentages: numeral plus `%`, no space ("40%"),
except spelled out at the start of a sentence. Dimensions: lowercase `x`, no
spaces ("192x192"). This nuance is exactly why numeral-vs-spelled-out isn't a
detector (see the rejected-candidates note in `writing_checks.py`): the
"technical context" exception swallows most of this skill's own engineering
corpus.

**Timeless documentation, the part the checker doesn't catch.** The full
Google word list bans `now`, `new`/`newer`, `old`/`older` and `existing`
alongside the words `google_timeless_words` already flags
(`currently`, `soon`, `latest`, `eventually`, `in the future`, `does not yet`,
`presently`/`at present`, `as of this writing`). Those four are deliberately
absent from the mechanical check. They're among the most common words in
English, and their timelessness-anchoring sense ("the new dashboard") can't be
told apart from an ordinary sense ("create a new branch") without reading the
sentence. Watch for them anchoring a claim to "now" in reference material that
will be read long after it's written; leave them alone everywhere else.

**"master" used alone.** Google's guidance here is "use with caution," which
sits well short of the flat ban on `master`+`slave` together or `slave` alone
(`inclusive_language_count` already hard-fails both of those in google mode).
A git branch, a database replication node, a degree, a key: all legitimate.
Replace it where a more specific term reads better (`primary`, `main`,
`controller`, `leader`), but don't treat a lone "master" as an automatic
violation.

## Grammar and voice

**Second person, active voice and present tense.** Address the reader as "you,"
not "the user" or "we." Make the actor explicit ("Send a query to the
service") rather than passive ("The service is queried"), with the usual
allowances for de-emphasising the actor or when the actor doesn't matter. Use
present tense for anything timeless ("The server sends an acknowledgment");
reserve future tense for something that happens later or asynchronously.

**Gender-neutral by default.** Singular "they," never "he/she" or "(s)he."

**Say what a pronoun points to.** "If you type text in the field, the text
doesn't change" beats "...it doesn't change." Don't make the reader resolve an
ambiguous "it." Keep the optional "that"/"which" in a sentence rather than
dropping it for brevity; it's one of the small habits that makes prose easier
to machine-translate, which matters more in reference docs than in a Slack
message.

**Condition before instruction.** "To delete the entire document, click
Delete" beats "Click Delete if you want to delete the entire document." The
reader who doesn't need the instruction can skip it as soon as the condition
doesn't apply to them.

## Headings and titles

Sentence case always, no ending period. Two shapes, matched to content:
**task-based** headings open with a bare infinitive ("Create an instance," not
"Creating an instance"); **conceptual** headings are noun phrases ("Migration
to Google Cloud," not "Migrating to Google Cloud"). A document can mix both,
matched section by section to what that section actually does. One `h1` per
page, no skipped levels, no links or inline code inside a heading. Prefix an
optional section with "Optional:" A small closed set of words
(`google_heading_title_case`) is checked automatically for accidental Title
Case. Everything else is a judgement call each time: whether a heading is
task-based or conceptual, and whether an abbreviation is common enough to skip
spelling out.

## Lists and tables

Numbered lists for anything order-dependent (steps, ranked priorities).
Bulleted lists for everything else. Description lists for term/definition
pairs. Keep every item in a list the same grammatical shape; don't mix
fragments and full sentences in one list. Tables are for multi-property data
(three or more related fields per row); don't reach for a table to lay out a
page, and don't use one for a single column, which is just a list wearing a
table's clothes.

## Procedures

Numbered steps, each opening with an imperative verb. State where the action
happens before the action itself ("In Google Docs, click File > New >
Document," not the reverse). State the purpose before the action when it
helps ("To start a new document, click..."). Chain small consecutive menu
clicks with `>` ("Click File > New > Document"). Mark an optional step
"Optional:" not "(Optional)." Avoid directional language ("above," "the panel
on the left"): it breaks for screen readers and for anyone whose layout
doesn't match the screenshot. Name the element by its label instead. A single
step becomes a bulleted list instead of a numbered one.

## Notices

Four types, in order of how much they should interrupt the reader: **Note**
(useful but not required), **Caution** (proceed carefully), **Warning**
(don't do this, or the action is destructive/irreversible). Use a notice only
when the information sits outside the main text flow. It's the wrong tool for
a prerequisite or for a step that belongs in the procedure itself. Don't stack
two or three notices in a row; by the third one, readers stop reading any of
them.

## Code samples and code-in-text

Code font (`` ` ``/```` ``` ````) for anything that's a literal code
reference: filenames, paths, commands, flags, HTTP verbs and status codes
(call them "status codes," never "response codes" or "error codes"),
environment variables, class and method names, placeholders, package names,
and literal string values. Not for product names, domain names meant as prose
references, or a URL that should just be a link.

**Placeholders** are `UPPERCASE_WITH_UNDERSCORES`, never a bare "x" (except
where a repeated "x" is itself the convention, like an HTTP status code
range), and never possessive ("MY_API_NAME," "YOUR_PROJECT_ID"). Explain a
single placeholder inline ("Replace `PROJECT_ID` with your project's ID");
introduce a list of them with "Replace the following:".

**Command-line syntax:** square brackets around an optional argument, curly
braces with pipes for a mutually-exclusive choice, three literal dots (not the
ellipsis glyph; `google_ellipsis_count` already catches that one) for a
repeatable argument. Keep anything meant to be click-to-copy free of those
symbols; if a command needs optional flags shown, link to the full reference
instead of cramming brackets into the copyable block.

**API reference comments:** present tense throughout ("Returns," not "Will
return"), first sentence states the method's purpose without repeating its
name, "for example" instead of "e.g." Method descriptions in reference docs
use the third-person `-s` form: "Creates a new task." That's the reverse of a
procedure step, which uses the bare imperative: "Create a new task."

## UI elements and interaction

Bold a UI element's name; never quote it, never use code font for it (except
literal text the reader types into a field). Match the on-screen label's
casing but convert ALL-CAPS labels to sentence case. Precise container words,
and they aren't interchangeable: **window** for a self-contained openable
surface, **page** for a web page or console sub-page,
<!--sweep-ignore-->**dialog**<!--/sweep-ignore--> for a
detached surface in front of the main window (Google's own UI term, kept as-is
rather than "dialogue" since it names a screen element rather than a spelling
choice), **pane**/**panel** for a
rectangular region inside a window, **section** for a labelled grouping of
options. "Select" and "clear" for a checkbox, never "check"/"uncheck." Never
use "toggle" as a verb; describe the action and the resulting state instead.
Format a keyboard shortcut as `Modifier+Key` with the modifier spelled out
(Control, Command, Shift), not the symbol.

## Links and cross-references

Descriptive link text that stands on its own, never "click here" or "this
document." The standard lead-in is "For more information, see X" (or "For
more information about X, see Y"), always with "about" rather than "on." Don't
wrap a linked cross-reference in quotation marks. Keep punctuation outside the
link markup. Don't reuse identical link text for two different targets in the
same document.

## Numbers, units and dates

A nonbreaking space between a number and its unit (`64 GB`, never `64GB` or a
breakable space before the unit). No space at all for currency, percentages or
angle degrees. Match decimal or binary byte semantics to what the system
actually uses (`GB` for 10⁹ bytes, `GiB` for 2³⁰); don't write `MB` when the
system means `MiB`. Full dates spell out the month ("January 19, 2017"); avoid
a slash-based date format entirely. Prefer the 12-hour clock outside contexts
that require 24-hour, and drop `:00` on the hour ("3 PM," not "3:00 PM"). Avoid
naming a time zone unless it's necessary; when you do, spell out the region
rather than abbreviating it.

## Accessibility and inclusive language

Every image needs `alt` text (empty `alt=""` only for purely decorative
images). Keep heading levels strictly hierarchical. Screen readers navigate by
them. Avoid directional language for orienting the reader ("the panel on the
right," "the diagram above"); name the element instead. Avoid figurative and
idiomatic language generally: it's harder to translate and can carry ableist
or unnecessarily violent connotations without anyone intending it ("sanity
check," "crazy outliers," "hangs," "kill the process" in prose rather than a
literal signal name). Prefer "older adults" to "the elderly," and person-first
language by default ("person with a disability"), while respecting that some
communities (autistic, blind, Deaf) prefer identity-first phrasing. The right
call depends on which community is being described; there's no fixed house
rule that covers every case.

---

## Enforced vs editorial: the mapping table

| Rule | Enforced by (`writing_checks.py`, `style_guide="google"`) | Notes |
|---|---|---|
| No i.e./e.g./etc. | `google_eg_ie_etc_count` | hard |
| Timeless-word clusters (currently/soon/latest/...) | `google_timeless_words` | advisory; `now`/`new`/`old`/`existing` not included, see above |
| No "please" in instructions | `google_please_count` | hard |
| "click," not "click on" | `google_click_on_count` | hard |
| whitelist/blacklist/slave | `inclusive_language_count` | advisory by default engine-wide, hard in google mode; solo "master" is out of scope, see above |
| No exclamation marks | `google_exclamation_count` | hard; excludes markdown images and `[!NOTE]`-style admonitions |
| No optional-plural `(s)` | `google_optional_plural_parens_count` | hard |
| Spaced "&" as "and" | `google_ampersand_count` | advisory |
| Ellipsis glyph vs. three periods | `google_ellipsis_count` | hard |
| Three-word contractions | `google_three_word_contraction_count` | hard |
| No "and/or" | `google_and_or_count` | hard |
| Sentence-case headings | `google_heading_title_case` | advisory; narrow function-word heuristic, see above |
| Em dash: unspaced allowed, spaced banned | `em_dash` (spaced_count) | hard, google mode only |
| En dash never (not even in ranges) | `en_dash_non_range` | hard, google mode only |
| Em-dash overuse | `google_em_dash_density` | advisory |
| Everything else in this file | n/a | editorial only; apply by reading, no regex for it |
