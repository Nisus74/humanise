"""Objective assertion functions for humanise eval harness.

Each function takes a draft string (and optional audience_tag) and returns a dict
with a score and diagnostic details. Used by run_all.py to grade outputs, and by
the live workflow (SKILL.md Step 3) as the automated mechanical sweep, pass one.

June 2026 revisions:
- 'endeavour' removed from the AusE marker list (it's severity-1 slop; being
  Australian doesn't rescue it).
- severity-2/3 pass threshold tightened to <= 2 (the engine's default budget).
- curly-quote check is medium-aware: in docx, curly is the human default and
  only mixing curly with straight fails.
- New checks: I/This sentence openers (advisory; hard only when a profile bans them),
  sentence-length profile (runs of 3 similar-length sentences), paragraph-shape
  variance (advisory), and the spaced-hyphen dash substitute.
"""

import re
from collections import Counter
from functools import lru_cache


# Spans wrapped in <!--sweep-ignore--> ... <!--/sweep-ignore--> are exempt from
# every check. Use for quoted material, "before" examples, and banned words named
# for teaching, so legitimately-present slop doesn't produce false positives.
SWEEP_IGNORE_RE = re.compile(
    r"<!--\s*sweep-ignore\s*-->.*?<!--\s*/\s*sweep-ignore\s*-->",
    re.DOTALL | re.IGNORECASE,
)


def strip_sweep_ignore(draft):
    """Remove sweep-exempt spans before any check runs."""
    return SWEEP_IGNORE_RE.sub(" ", draft)


# Fenced code blocks (``` or ~~~, backreferenced so the closing fence must
# match the opener) and inline `code` spans. Every word/pattern scan below
# runs on stripped text so identifiers, CLI commands and code samples in
# technical drafts never trip prose-word, dialect or inclusive-language
# checks. Deliberately does NOT handle 4-space-indented code blocks (collides
# too easily with nested-list continuation text) or inline spans that cross a
# newline.
FENCED_CODE_RE = re.compile(
    r"^[ \t]{0,3}(`{3,}|~{3,})[^\n]*\n.*?^[ \t]{0,3}\1[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def _strip_code_spans(text):
    """Blank fenced code blocks and inline code spans. Fenced blocks strip
    first so their own backtick/tilde runs aren't misread as inline
    delimiters on the second pass."""
    text = FENCED_CODE_RE.sub(" ", text)
    text = INLINE_CODE_RE.sub(" ", text)
    return text


SEVERITY_1_SLOP = [
    "delve",
    "tapestry",
    "multifaceted",
    "nuanced",
    "realm",
    "embark",
    "endeavour",
    "endeavor",
    "intricate",
    "intricacies",
    "pivotal",
    "meticulous",
    "meticulously",
    "testament",
    "interplay",
]

# "landscape" is severity 1 only when metaphorical: an abstract-domain modifier
# precedes it ("competitive/regulatory/AI landscape"). Literal uses ("landscape
# photography", "a landscape of rolling hills") are left alone. Compiled once.
LANDSCAPE_METAPHOR_RE = re.compile(
    r"\b(?:competitive|business|market|funding|regulatory|threat|media|"
    r"political|economic|technological|technology|tech|digital|cultural|"
    r"legal|financial|investment|startup|vendor|product|industry|innovation|"
    r"security|data|current|evolving|changing|shifting|broader|wider|global|"
    r"modern|emerging|ai)\s+landscape\b",
    re.IGNORECASE,
)

SEVERITY_2_3_SLOP = [
    "leverage",
    "utilise",
    "utilize",
    "facilitate",
    "robust",
    "seamless",
    "seamlessly",
    "foster",
    "transformative",
    "comprehensive",
    "holistic",
    "garner",
    "bolster",
    "harness",
    "spearhead",
    "catalyse",
    "catalyze",
    "streamline",
    "empower",
    "enhance",
    "fundamentally",
    "incredibly",
    "genuinely",
    "essentially",
    "ultimately",
    "undeniably",
    "remarkably",
    # newer 2026 tells (see ai-slop-dictionary Severity 2.5)
    "underpin",
    "underpinned",
    "crucially",
    "resonate",
    "resonates",
    # impeccable.design STYLE.md additions (stolen-engineer diction + marketing 2025)
    "load-bearing",
    "highest-leverage",
    "biggest unlock",
    "data-driven",
    "elevate",
    "elevates",
    "underscore",
    "underscores",
    # Travel-brochure / profile-puff register. _term_re matches whole words only
    # and does no stemming, so every inflection is listed on its own. "showcase"
    # and "showcases" stay out (a sprint showcase, a Showcase tab), as do
    # "quietly", "in the heart of" and "valuable insights", which have common
    # literal uses; ai-slop-dictionary.md covers them for the manual read.
    "showcasing",
    "showcased",
    "vibrant",
    "nestled",
    "breathtaking",
    "renowned",
    "exemplifies",
    "bolstered",
    "diverse array",
    "must-visit",
]

# Academic / register-paper verbs. The fancier cousins of copula avoidance
# (serves as / functions as). They swap the user's crisp first person for a
# dissertation register. Single words go here; multiword phrases in
# ACADEMIC_PHRASES below. Mapped to plain verbs in ai-slop-dictionary.md.
ACADEMIC_VERBS = [
    "operationalise",
    "operationalised",
    "operationalises",
    "operationalising",
    "operationalize",
    "operationalized",
    "operationalizes",
    "constitute",
    "constitutes",
    "constituted",
    "constituting",
    "encompass",
    "encompasses",
    "encompassed",
    "encompassing",
    "elucidate",
    "elucidates",
    "elucidated",
    "evince",
    "evinces",
    "instantiate",
    "instantiates",
    "necessitate",
    "necessitates",
    "necessitated",
    "necessitating",
    "delineate",
    "delineates",
    "delineated",
]

ACADEMIC_PHRASES = [
    "stem from",
    "stems from",
    "stemmed from",
    "stemming from",
    "predicated on",
    "predicated upon",
    "contingent upon",
    "contingent on",
    "illustrative of",
    "indicative of",
    "reflective of",
    "germane to",
    "by virtue of",
    "in light of the fact",
    "serves to",
    "serve to",
]

# Verbs and phrases scanned together by academic_register; joined once at import.
ACADEMIC_REGISTER = ACADEMIC_VERBS + ACADEMIC_PHRASES

# Self-narrated honesty / meta-candour. The writing announces its own candour
# instead of just being candid. A trust-me reflex models reach for and people
# rarely use. Rewrite rule: delete the caption, keep the claim.
META_CANDOUR = [
    "honestly",
    "to be honest",
    "if i am honest",
    "if i'm honest",
    "i'll be honest",
    "in all honesty",
    "the honest version",
    "the honest answer",
    "the honest read",
    "an honest label",
    "an honest assessment",
    "candidly",
    "in plain terms",
    "plainly put",
    "let's be clear",
    "let me be clear",
    "the truth is",
    "truth be told",
    "the straightforward statement",
    "the straightforward version",
    "the real answer is",
    "the plain truth",
    "frankly",
    # 2026 manufactured-authenticity idioms: performed candour borrowed from
    # casual speech. Same trust-me reflex, a register down. Fixed idioms, so the
    # false-positive risk stays low (see ai-slop-dictionary Severity 2).
    "no sugarcoating",
    "real talk",
    "straight talk",
    "let me be real",
    "i'll be real",
    "not gonna lie",
    "not going to lie",
    "i won't lie",
    "no bs",
    "keeping it real",
]
# Noun-phrase form: "Pipeline honesty:", "One honesty:" etc. matched by regex.
META_CANDOUR_LABEL_RE = re.compile(r"\b[A-Z][a-z]+\s+honesty\s*:", re.MULTILINE)


SLOP_OPENERS = [
    "here's the thing",
    "here's what most people miss",
    "here's what nobody's talking about",
    "here's the uncomfortable truth",
    "let me be clear",
    "i'll be honest",
    "let's talk about",
    "we need to talk about",
    "what most people don't realise",
    "what most people don't realize",
    "i hope this email finds you well",
    "i hope this finds you well",
    "in today's rapidly evolving",
    "in today's fast-paced",
    "in today's digital",
    "in today's evolving",
    "i wanted to reach out",
    "i am writing to apply",
    # impeccable.design STYLE.md
    "gone are the days",
    "let's dive in",
    "let's dive into",
    "whether you're",
    "whether you are",
]

AUSE_ENDINGS = [
    # -ise verb family (AusE) vs -ize (US). Broadened to cover the common verbs;
    # a narrow list under-counts genuinely Australian prose (see notes in SKILL.md
    # "Tripwires, not targets"). Verb endings only, to avoid matching nouns like
    # "expertise", "premise", "exercise", "compromise".
    r"\borganis(ed|es|e|ing|ation|ations)\b",
    r"\brecognis(ed|es|e|ing|ation)\b",
    r"\brealis(ed|es|e|ing|ation)\b",
    r"\bprioritis(ed|es|e|ing|ation)\b",
    r"\bsummaris(ed|es|e|ing|ation)\b",
    r"\bspecialis(ed|es|e|ing|ation)\b",
    r"\bminimis(ed|es|e|ing|ation)\b",
    r"\bmaximis(ed|es|e|ing|ation)\b",
    r"\bfinalis(ed|es|e|ing|ation)\b",
    r"\bcustomis(ed|es|e|ing|ation)\b",
    r"\bstandardis(ed|es|e|ing|ation)\b",
    r"\bemphasis(ed|es|e|ing)\b",
    r"\bcategoris(ed|es|e|ing|ation)\b",
    r"\bnormalis(ed|es|e|ing|ation)\b",
    r"\bmobilis(ed|es|e|ing|ation)\b",
    r"\butilis(ed|es|e|ing|ation)\b",
    r"\boptimis(ed|es|e|ing|ation)\b",
    r"\bmodernis(ed|es|e|ing|ation)\b",
    r"\bproductis(ed|es|e|ing)\b",
    r"\bcharacteris(ed|es|e|ing|ation)\b",
    r"\bgeneralis(ed|es|e|ing|ation)\b",
    r"\bcentralis(ed|es|e|ing|ation)\b",
    r"\bcapitalis(ed|es|e|ing|ation)\b",
    r"\bstabilis(ed|es|e|ing|ation)\b",
    r"\bscrutinis(ed|es|e|ing)\b",
    r"\bapologis(ed|es|e|ing)\b",
    r"\bcriticis(ed|es|e|ing)\b",
    r"\bvisualis(ed|es|e|ing|ation)\b",
    r"\bfamiliaris(ed|es|e|ing)\b",
    r"\bincentivis(ed|es|e|ing)\b",
    r"\bdigitis(ed|es|e|ing|ation)\b",
    r"\bsynthesis(ed|es|e|ing)\b",
    r"\banalys(ed|es|e|ing)\b",  # AusE 'analyse' vs US 'analyze'
    # -our family. NOTE: 'endeavour' deliberately excluded; it's severity-1 slop
    # and must never count toward AusE visibility.
    r"\bcolour(s|ed|ing|ful)?\b",
    r"\bbehaviour(s|al)?\b",
    r"\bneighbour(s|hood|ing)?\b",
    r"\bhonour(s|ed|ing|able)?\b",
    r"\bfavour(s|ed|ing|able|ably|ite|ites)?\b",
    r"\blabour(s|ed|ing)?\b",
    r"\b(rigour|vigour|valour|flavour|savour|vapour|odour|tumour|demeanour|candour|ardour|clamour|splendour|harbour|parlour|rumour|saviour|fervour|glamour)(s|ed|ing|able)?\b",
    # -re family
    r"\bcentre(s|d)?\b",
    r"\btheatre(s)?\b",
    r"\bfibre(s)?\b",
    r"\blitre(s)?\b",
    r"\bmetre(s)?\b",
    r"\b(calibre|lustre|sombre|spectre|manoeuvre|sabre)(s|d)?\b",
    # -ll- inflections (AusE doubles the l)
    r"\btravelling\b",
    r"\bmodelling\b",
    r"\bcancelled\b",
    # 'fulfilling' is spelled identically in AusE and US, so it is not a regional
    # marker and is intentionally absent from both lists.
    r"\blabelling\b",
    r"\b(modelled|labelled|travelled|signalled|fuelled|funnelled|counselled|levelled|totalled|marvelled|cancelling)\b",
    # digraphs (ae/oe) common in AusE, especially medical
    r"\b(haemo\w*|haemato\w*|anaemi\w*|leukaemi\w*|paediatric\w*|orthopaedic\w*|oedema|oesophag\w*|foetal|foetus|oestrogen|coeliac)\b",
    # -ogue / misc
    r"\bcatalogue(s|d)?\b",
    r"\bdialogue(s)?\b",
    r"\banalogue(s)?\b",
    r"\bprogramme(s)?\b",
    r"\bpractis(ed|es|e|ing)\b",  # AusE verb
    r"\blicence(s|d)?\b",  # AusE noun
    r"\bdefence\b",
    r"\boffence\b",
    r"\backnowledgement(s)?\b",
    r"\bjudgement(s)?\b",
]

US_ENDINGS = [
    r"\borganiz(ed|es|e|ing|ation|ations)\b",
    r"\brecogniz(ed|es|e|ing|ation)\b",
    r"\brealiz(ed|es|e|ing|ation)\b",
    r"\bprioritiz(ed|es|e|ing|ation)\b",
    r"\bsummariz(ed|es|e|ing|ation)\b",
    r"\bspecializ(ed|es|e|ing|ation)\b",
    r"\bminimiz(ed|es|e|ing|ation)\b",
    r"\bmaximiz(ed|es|e|ing|ation)\b",
    r"\bfinaliz(ed|es|e|ing|ation)\b",
    r"\bcustomiz(ed|es|e|ing|ation)\b",
    r"\bstandardiz(ed|es|e|ing|ation)\b",
    r"\bemphasiz(ed|es|e|ing)\b",
    r"\butiliz(ed|es|e|ing|ation)\b",
    r"\boptimiz(ed|es|e|ing|ation)\b",
    r"\banalyz(ed|es|e|ing)\b",
    r"\bcolor(s|ed|ing|ful)?\b",
    r"\bbehavior(s|al)?\b",
    r"\bneighbor(s|hood|ing)?\b",
    r"\bhonor(s|ed|ing|able)?\b",
    r"\bfavor(s|ed|ing|able|ably|ite|ites)?\b",
    r"\blabor(s|ed|ing)?\b",
    r"\b(rigor|vigor|valor|flavor|savor|vapor|odor|tumor|demeanor|candor|ardor|clamor|splendor|harbor|parlor|rumor|savior|endeavor|fervor|glamor)(s|ed|ing|able)?\b",
    r"\bcenter(s|ed)?\b",
    r"\btheater(s)?\b",
    r"\bfiber(s)?\b",
    r"\bliter(s)?\b",
    r"\bmeter(s)?\b",
    r"\btraveling\b",
    r"\bmodeling\b",
    r"\bcanceled\b",
    r"\b(modeled|labeled|traveled|signaled|fueled|funneled|counseled|leveled|totaled|marveled)\b",
    r"\blabeling\b",
    r"\b(hemo\w*|hemato\w*|anemi\w*|leukemi\w*|pediatric\w*|orthopedic\w*|edema|esophag\w*|fetal|fetus|estrogen|celiac)\b",
    r"\bcatalog(s|ed|ing)?\b",
    r"\bdialog(s)?\b",
    r"\banalog(s)?\b",
    r"\bdefense\b",
    r"\boffense\b",
    r"\bjudgment(s)?\b",  # US
]

CONTRACTIONS = [
    r"\b(don't|doesn't|didn't|won't|wouldn't|couldn't|shouldn't|can't|cannot)\b",
    r"\b(it's|that's|there's|here's|what's|who's)\b",
    r"\b(i'm|i'll|i've|i'd)\b",
    r"\b(you're|you'll|you've|you'd)\b",
    r"\b(we're|we'll|we've|we'd)\b",
    r"\b(they're|they'll|they've|they'd)\b",
    r"\b(he's|she's|he'd|she'd|he'll|she'll)\b",
    r"\b(isn't|aren't|wasn't|weren't|hasn't|haven't|hadn't)\b",
    r"\b(let's)\b",
]

# Precompiled once at import. The dialect-ending and contraction scans run on
# every draft, so compiling these (76 + 40 + 9 patterns) per call was pure waste.
AUSE_ENDING_RES = [re.compile(p, re.IGNORECASE) for p in AUSE_ENDINGS]
US_ENDING_RES = [re.compile(p, re.IGNORECASE) for p in US_ENDINGS]
CONTRACTION_RES = [re.compile(p, re.IGNORECASE) for p in CONTRACTIONS]


# ---------------------------------------------------------------------------
# Google Developer Documentation Style Guide overlay (developers.google.com/
# style). Every check built from these constants is gated behind
# style_guide=="google" in all_checks(), except inclusive_language_count,
# which is always present but only HARD in google mode. Defaults preserve
# every existing caller's behaviour exactly when style_guide is omitted. See
# references/google-style-guide.md for the editorial guidance these detectors
# don't cover.
# ---------------------------------------------------------------------------

# "e.g."/"i.e."/"etc." end in a period, a non-word character, so the shared
# _term_re helper's trailing \b can never match here (a word boundary needs a
# word-char/non-word-char transition, and period-then-space is non-word-then-
# non-word). Bespoke regexes with a trailing (?!\w) instead.
GOOGLE_LATIN_ABBREV_RES = {
    "e.g.": re.compile(r"\be\.g\.(?!\w)", re.IGNORECASE),
    "i.e.": re.compile(r"\bi\.e\.(?!\w)", re.IGNORECASE),
    "etc.": re.compile(r"\betc\.(?!\w)", re.IGNORECASE),
}

# Google's "timeless documentation" word list, pruned. The full list also
# includes now/new/newer/old/older/existing; those are dropped here because
# they're among the most common words in English and their timelessness-
# anchoring sense can't be distinguished from an ordinary sense ("create a
# new branch") without grammatical judgement that lives in
# references/google-style-guide.md instead.
GOOGLE_TIMELESS_TERMS = [
    "currently",
    "presently",
    "at present",
    "as of this writing",
    "in the future",
    "does not yet",
    "doesn't yet",
    "soon",
    "eventually",
    "latest",
]

PLEASE_RE = re.compile(r"\bplease\b", re.IGNORECASE)
PLEASE_NOTE_RE = re.compile(r"\bplease note\b", re.IGNORECASE)

CLICK_ON_RE = re.compile(r"\bclick(s|ed|ing)?\s+on\b", re.IGNORECASE)

# Inclusive-language terms genuinely absent from the engine before this
# change (confirmed by grep). "slave" alone covers the paired master/slave
# case too, since slave alone already fails regardless of master's presence.
# "master" alone is deliberately excluded -- Google's own guidance for it is
# "use with caution", not "don't use", and it's genuinely context-dependent
# (git branch, DB replication, a degree, a key); that nuance lives in
# references/google-style-guide.md instead.
INCLUSIVE_LANGUAGE_TERMS = [
    "whitelist", "whitelisted", "whitelisting", "whitelists",
    "white list", "white-list", "white-listed", "white-listing",
    "blacklist", "blacklisted", "blacklisting", "blacklists",
    "black list", "black-list", "black-listed", "black-listing",
    "slave",
]
MASTER_RE = re.compile(r"\bmaster\b", re.IGNORECASE)

# Excludes markdown image syntax (![alt](url)) and GitHub-style admonitions
# (> [!NOTE], > [!WARNING]) so PR-description and runbook callout blocks
# don't false-fire.
EXCLAMATION_RE = re.compile(r"(?<!\[)!(?!\[)")

# No trailing \b -- "(s)" ends in ")", a non-word character, the same trap as
# the Latin abbreviations above.
OPTIONAL_PLURAL_RE = re.compile(r"\b\w+\(s\)")

# Scoped to SPACED ampersands only ("trust & safety"), mirroring the file's
# existing spaced-vs-unspaced convention (spaced_hyphen_dash, em/en dash).
# Unspaced ampersands (AT&T, R&D, Q&A) are almost always abbreviations or
# brand names, not "&" standing in for "and", and are deliberately ignored.
AMPERSAND_RE = re.compile(r"(?<=[a-zA-Z])\s&\s(?=[a-zA-Z])")

GOOGLE_THREE_WORD_CONTRACTIONS = [
    "shouldn't've", "wouldn't've", "couldn't've", "mustn't've",
    "needn't've", "oughtn't've", "mightn't've", "can't've", "won't've", "shan't've",
]

AND_OR_RE = re.compile(r"\band/or\b", re.IGNORECASE)

# Heading Title Case detector. A full proper-noun-vs-title-case distinction
# needs a dictionary this file doesn't have (a heading full of legitimate
# product names looks identical to Title Case at the word-shape level).
# Instead this keys off a small closed set of function words that are never
# correctly capitalised outside the sentence-initial position in true
# sentence case, whatever else is in the heading. ALL-CAPS tokens (acronyms)
# are skipped. ATX headings only, matching _strip_frontmatter_headers' own
# ATX-only scope.
GOOGLE_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)
TITLE_CASE_TELLTALE_WORDS = {
    "a", "an", "the", "and", "or", "but", "nor", "for", "of", "in", "on",
    "at", "to", "from", "with", "by", "as", "your", "is", "are",
}


# ---------------------------------------------------------------------------
# Shared helpers. These scan/strip idioms recur across many checks; keeping one
# copy each stops the checks drifting apart.
# ---------------------------------------------------------------------------

WORD_RE = re.compile(r"\b[\w'-]+\b")

# The antithesis ("binary contrast") tic, shared by structural_tell_count and
# binary_contrast_density so the two views always measure the same thing.
BINARY_INLINE_RE = re.compile(r"\b\w+,\s+not\s+\w+", re.IGNORECASE)
CLASSIC_BINARY_RE = re.compile(
    r"(?:it's|its)\s+not\s+(?:about|because|that)\s+.{3,40}?,?\s*(?:it's|its)\s+(?:about|because|that)",
    re.IGNORECASE,
)
NOT_JUST_RE = re.compile(
    r"\bnot\s+(?:just|only)\s+.{2,40}?,?\s+but(?:\s+also)?\b", re.IGNORECASE
)
# Negated-copula antithesis: "the factor isn't X, it's Y". Same negate-then-reveal
# move as the classic form, but built on isn't/aren't/wasn't rather than "it's not",
# so the classic regex misses it. Length-bounded to avoid runaway matches.
NEGATED_COPULA_RE = re.compile(
    r"\b(?:isn't|isnt|is not|aren't|arent|are not|wasn't|wasnt|was not|weren't|werent|were not)\b"
    r"[^.?!]{2,40}?,\s*(?:it's|its|that's|thats|they're|theyre)\b",
    re.IGNORECASE,
)


# Negation pivot: "less about X, more about Y" (impeccable.design STYLE.md). Same
# antithesis move as the binary contrast, a different surface the other regexes miss.
NEG_PIVOT_RE = re.compile(r"\bless about\b.{2,40}?\bmore about\b", re.IGNORECASE)

# Triple/template tells scanned by structural_tell_count, compiled once.
TRIPLE_AND_RE = re.compile(
    r"\b(\w+(?:\s+\w+){0,2}),\s+(\w+(?:\s+\w+){0,2}),\s+and\s+(\w+(?:\s+\w+){0,2})\b"
)
TRIPLE_NO_AND_RE = re.compile(
    r"(\w+(?:\s+\w+){0,2}),\s+(\w+(?:\s+\w+){0,2}),\s+(\w+(?:\s+\w+){0,2})(?=[.!?])"
)
SENTENCE_TEMPLATE_RE = re.compile(
    r"The\s+(?:best\s+)?\w+s?\s+don'?t\s+\w+[^.]*\.\s+They\s+\w+"
)
# Cross-sentence reframe template: "This isn't X. It's Y." The negate-then-reveal
# antithesis split across a sentence boundary, which the comma-form contrast
# regexes miss (they forbid a full stop in the gap). The reveal must be a copula
# (It's / That's / It is) so a plain continuation ("This isn't working. It needs a
# fix.") does not false-fire. Bounded gap keeps it from spanning unrelated text.
SENTENCE_REFRAME_RE = re.compile(
    r"\b(?:This|That|It)\s+(?:isn'?t|is not|doesn'?t|does not|won'?t|will not)\b"
    r"[^.?!]{0,60}[.?!]\s+(?:It'?s|That'?s|It is|That is|They'?re)\b"
)
# "Despite its X, the Y faces several challenges" template. The stock quantifier
# is required, so "we faced no real challenges" and a plain "despite these
# challenges, we shipped" stay quiet. One hit per piece. The gap is bounded and
# cannot cross a sentence end, so it stays inside one clause.
DESPITE_CHALLENGES_RE = re.compile(
    r"\bDespite\s+(?:its|their|his|her|these|this|the|such)\b[^.!?]{0,100}?"
    r"\b(?:faces?|faced|facing|continues to face)\s+"
    r"(?:several|numerous|many|significant|ongoing|various|a number of|a range of)"
    r"\s+challenges\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Residue and sourcing detectors (December 2026 refresh). Phrase-level, so each is
# cheap and span-attributable. Only ai_artefacts is a hard gate: it lists
# unambiguous leftovers (unfilled placeholders, leaked citation markup, a model
# talking about itself) that no finished piece should carry. The rest are
# advisory by construction: a single hit is often legitimate prose, so they
# flag density or presence and never count toward pass/fail.
# ---------------------------------------------------------------------------

# Unambiguous leftovers. Each pattern was narrowed after a false-positive audit:
# bracketed labels that people use for redaction ("[Client A]"), UI notation
# ("[Enter]", "[Add to cart]") or minutes ("[Name] to send") stay out, and a
# placeholder followed by "(", "[" or ":" is a markdown link, not a slot.
# ai_artefacts also skips any [label] defined as a reference link in the draft.
AI_ARTEFACT_RES = [
    # Name slots: [Your name], [Recipient name here], [Company name]
    re.compile(
        r"\[(?:your|sender|recipient|first|last|full|company|client|contact)\s+name"
        r"(?:\s+here)?\](?![(\[:])",
        re.IGNORECASE,
    ),
    # [Insert ...] is template language with no ordinary use in finished prose.
    re.compile(r"\[insert\b[^\]\n]{1,40}\](?![(\[:])", re.IGNORECASE),
    # A bracketed slot straight after a greeting: "Dear [Name]," "Hi [First name]"
    re.compile(r"\b(?:dear|hi|hello|hey)\s+\[[^\]\n]{1,30}\](?![(\[:])", re.IGNORECASE),
    # Unfilled dates: 2026-XX-XX. The short "2026-XX" form is left alone, since a
    # plan can say "target 2026-XX (TBC)" on purpose.
    re.compile(r"\b(?:19|20)\d\d-[xX]{2}-[xX]{2}\b"),
    # INSERT_SOURCE_URL_HERE, PASTE_LINK. A placeholder suffix is required so a
    # real constant (INSERT_BATCH_SIZE) never matches.
    re.compile(r"\b(?:INSERT|PASTE)_[A-Z0-9_]*(?:HERE|NAME|URL|LINK|TEXT|DATE|TITLE)\b"),
    # Leaked citation and tracking markup
    re.compile(r"contentReference\[oaicite", re.IGNORECASE),
    re.compile(r"\boai_citation", re.IGNORECASE),
    re.compile(r"utm_source=(?:chatgpt\.com|openai|copilot\.com)(?![\w-])", re.IGNORECASE),
    re.compile(r"referrer=grok\.com", re.IGNORECASE),
    # A model talking about itself in the first person. The trailing "I" is
    # required, so "we position it as an AI assistant" and "As an AI researcher,
    # she..." never match.
    re.compile(
        r"\bas an AI(?: language model| assistant| model)?,?\s+I\b"
        r"|\bas a (?:large )?language model,?\s+I\b",
        re.IGNORECASE,
    ),
    # Knowledge-cutoff lines. "as of my" or "knowledge cutoff" is required, so a
    # coach's "my last training update" and an ML engineer's "my training data"
    # never match.
    re.compile(
        r"\bas of my (?:last|most recent) (?:training|knowledge) "
        r"(?:update|cutoff|cut-off|data)\b"
        r"|\bmy knowledge (?:cutoff|cut-off)\b",
        re.IGNORECASE,
    ),
]
REF_LINK_DEF_RE = re.compile(r"^[ \t]{0,3}\[([^\]\n]+)\]:", re.MULTILINE)

# Chatbot residue: the assistant's sign-off and flattery. Advisory, flagged at 1+.
# Plain "let me know" is deliberately absent; only the offer-to-do-more forms count.
CHATBOT_RESIDUE_RES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bi hope this helps\b",
        r"\bwould you like me to\b",
        r"\bis there anything else (?:i can|you['’]d like|you would like)\b",
        r"\byou['’]re absolutely right\b",
        r"\byou are absolutely right\b",
        r"\blet me know if you['’]d like me to\b",
        r"\blet me know if you would like me to\b",
        r"\bwhile specific details are (?:limited|scarce)\b",
        # Source-bundle references. Advisory, because a RAG spec or a due-diligence
        # note can say "in the provided documents" on purpose.
        r"\bin the provided (?:sources|documents|text|context|materials|search results)\b",
        r"\bin the available search results\b",
    )
] + [
    # Sentence-initial only: the start of a line (past any list or quote marker)
    # or straight after a full stop, question mark or exclamation mark.
    re.compile(
        r"(?:^[ \t>*-]*|(?<=[.!?])\s+)(?:Certainly!|Great question\b|Absolutely!)",
        re.IGNORECASE | re.MULTILINE,
    )
]

# Borrowed authority and identification-by-source: the claim is attributed to
# nobody in particular, or the source is named instead of the fact.
BORROWED_AUTHORITY_RES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bexperts (?:say|argue|agree|note|believe|suggest)\b",
        r"\bobservers (?:have )?(?:noted|cited|said)\b",
        r"\bindustry (?:reports|analysts) (?:suggest|show|indicate)\b",
        r"\bsome critics (?:argue|say)\b",
        r"\bstudies (?:show|suggest|have shown)\b",
        r"\bresearch (?:shows|suggests|has shown)\b",
        r"\bit is widely (?:regarded|considered|recognised|recognized|believed)\b",
        r"\b(?:has been|was|were|have been) (?:featured|profiled) in\b",
        r"\b(?:an )?active (?:social media|online|digital) presence\b",
        r"\bstrong digital presence\b",
        r"\bgarnered (?:significant|widespread|considerable) (?:coverage|attention)\b",
        r"\bindependent coverage\b",
        r"\btrade publications\b",
        r"\b(?:website|profile|biography|cv|curriculum vitae|records|listings|"
        r"filings|databases) (?:identifies|identify|lists|list|records|describes|"
        r"describe)\b",
    )
]

# Staged framing: signposting a point instead of making it. One is a habit of
# speech; two or more is the pattern. Flagged at 2+.
STAGED_FRAMING_RES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bthe (?:hard|tricky|interesting|important|real|new) part is\b",
        r"\bthe part that matters\b",
        r"\bthe real question is\b",
        r"\bthat distinction matters\b",
        r"\bthe distinction matters\b",
        r"\bthis matters because\b",
        r"\bwhy this matters\b",
        r"\bshould be (?:treated|read|understood|presented) as\b[^.\n]{1,60}?\brather than\b",
        r"\bdoes not by itself (?:establish|prove|mean)\b",
        r"\bshould not be confused with\b",
        r"\bshould be distinguished from\b",
        r"\bhere['\u2019]s what you need to know\b",
        r"\bwithout further ado\b",
        r"\bthat(?:['\u2019]s| is) the real win\b",
    )
]

# Phantom objection: rebutting a position nobody took. Flagged at 2+.
PHANTOM_OBJECTION_RES = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"\bi['’]m not saying\b",
        r"\bi am not saying\b",
        r"\bdon['’]t get me wrong\b",
        r"\bthis is not to say\b",
        r"\bthis isn['’]t to say\b",
        r"\bsome might say\b",
        r"\bsome may argue\b",
        r"\byou might think\b",
        r"\bone might be tempted\b",
        r"\bit would be easy to\b",
        r"\ba tempting approach would be\b",
    )
]

# Vague association: a link asserted without saying what the link is. Flagged at 3+.
VAGUE_ASSOCIATION_RE = re.compile(
    r"\bassociated with\b|\bin association with\b|\bin connection with\b"
    r"|\bconnected (?:to|with)\b",
    re.IGNORECASE,
)

# Emoji and arrow markers used as decoration at the head of a heading or list
# item. Pictographs and emoticons (1F300-1FAFF) plus the common emoji glyphs
# (tick, cross, star, warning, sparkles) and leading arrows. Plain dingbats used
# as resume bullets or status marks (check mark, ballot x, heart) stay out.
_EMOJI_CLASS = "[\U0001F300-\U0001FAFF✅❌⭐⚠✨→➡]"
EMOJI_HEADING_RE = re.compile(rf"^#{{1,6}}[ \t]+({_EMOJI_CLASS})", re.MULTILINE)
EMOJI_LIST_RE = re.compile(
    rf"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+({_EMOJI_CLASS})", re.MULTILINE
)

# Transition-slop connectors. Module-level so other passes can reuse the list.
TRANSITION_SLOP = [
    "but here's where",
    "and here's the kicker",
    "now for the surprising",
    "let me put it this way",
    "here's what's interesting",
]
TRANSITION_SLOP_RES = [re.compile(p, re.IGNORECASE) for p in TRANSITION_SLOP]

# Sentence-initial discourse-marker pileup. One formal connective opening a
# sentence is fine; two or more across a piece is the essay-bot drumbeat
# (Moreover... Furthermore... Additionally...). The blunt registers this skill
# targets almost never stack them, so the cluster is a hard tell.
TRANSITION_OPENERS = [
    "moreover",
    "furthermore",
    "additionally",
    "consequently",
    "notably",
    "importantly",
]
TRANSITION_OPENER_RES = [
    re.compile(rf"^{re.escape(w)}\b", re.IGNORECASE) for w in TRANSITION_OPENERS
]

# Filler approximations. High frequency in AI hedging, sparse in committed human
# prose. A single one is often a sanctioned aside ("roughly three weeks longer"),
# so this is advisory and flags density, never a single use. 'about'/'around'
# hedge only when numeric-adjacent ("about 40 sites"), matched separately so
# "talk about" / "think about" do not count.
APPROX_HEDGES = [
    "sort of",
    "kind of",
    "pretty much",
    "more or less",
    "give or take",
    "roughly",
    "thereabouts",
    "approximately",
]
APPROX_NUMERIC_RE = re.compile(r"\b(?:about|around|some)\s+\d", re.IGNORECASE)

# Dead metaphor / business-motion verbs. Individually some pass the per-word slop
# budget; clustered, the prose reads as pure AI ("pivot the narrative, unlock
# value, double down, amplify reach"). Advisory density view only; the per-word
# hard checks own the single-word budget. Literal-prone verbs (navigate, surface,
# dive, drive) are deliberately excluded to hold the false-positive rate down.
DEAD_VERBS = [
    "leverage",
    "unlock",
    "unpack",
    "supercharge",
    "turbocharge",
    "double down",
    "tap into",
    "pivot",
    "amplify",
    "ignite",
    "unleash",
    "move the needle",
    "level up",
]

# Subordinators that, repeated at the head of adjacent same-length sentences,
# make the false-symmetry "balanced pair" anaphora ("When X, we Y. When A, we B.").
BALANCED_SUBORDINATORS = {"when", "if", "where", "whether"}

# ---------------------------------------------------------------------------
# Presence-of-human signals (Phase 2). Unlike the rest of the engine, these flag
# the ABSENCE of human texture (concrete detail, a point of view) so a clean but
# anonymous draft gets named. All ADVISORY by construction: they report and feed
# the self-critique, never the pass/fail, so the model is never rewarded for
# tuning to them (self-harness-loop.md, the Goodhart limit).
# ---------------------------------------------------------------------------

# Plain "to be" / "to have". AI prose dodges these for fancier substitutes; a low
# plain share next to a cluster of substitutes reads as dissertation register.
COPULA_PLAIN_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being|am|isn't|aren't|wasn't|weren't|"
    r"has|have|had|hasn't|haven't|hadn't)\b",
    re.IGNORECASE,
)
COPULA_AVOIDERS = [
    "serves as", "serve as", "stands as", "stand as", "functions as",
    "function as", "acts as", "act as", "represents", "represent",
    "constitutes", "constitute", "comprises", "comprise", "embodies", "boasts",
]

# Opinion / judgement markers. Their PRESENCE is the good signal; the detector
# flags their ABSENCE in a longer non-neutral piece. Over-inclusive on purpose:
# a broad list means we rarely cry wolf on genuinely opinionated prose.
STANCE_MARKERS = [
    "i think", "i believe", "i'd argue", "i would argue", "i reckon",
    "i suspect", "in my view", "my take", "i'm convinced", "i'd cut",
    "i love", "i'd bet", "to my mind", "i doubt", "i'd rather",
    "surprising", "surprised", "obvious", "wrong", "harder", "easier",
    "better", "worse", "smarter", "underrated", "overrated", "impressive",
    "disappointing", "great", "terrible", "messy", "brilliant", "broken",
]

# A capitalised token used to spot proper nouns (skip the sentence-initial word).
PROPER_NOUN_RE = re.compile(r"^[A-Z][A-Za-z]+")
NUMERIC_RE = re.compile(r"\b\d+(?:[.,]\d+)?%?")


def _binary_contrast_hits(draft):
    """Return (inline, classic, not_just, negated_copula, neg_pivot) match lists."""
    return (
        BINARY_INLINE_RE.findall(draft),
        CLASSIC_BINARY_RE.findall(draft),
        NOT_JUST_RE.findall(draft),
        NEGATED_COPULA_RE.findall(draft),
        NEG_PIVOT_RE.findall(draft),
    )


def _strip_frontmatter(text):
    """Drop a leading --- ... --- YAML frontmatter block."""
    return re.sub(r"^---.*?---\s*", "", text, flags=re.DOTALL)


def _strip_frontmatter_headers(text):
    """Drop frontmatter and ATX headers (including the no-space #Heading form)."""
    return re.sub(r"^#+\s*.*$", "", _strip_frontmatter(text), flags=re.MULTILINE)


@lru_cache(maxsize=None)
def _term_re(term):
    """Compiled word-boundary matcher for a slop/register term, cached across calls."""
    return re.compile(rf"\b{re.escape(term)}\b")


def _count_terms(lower, terms):
    """Word-boundary occurrence counts for each term in an already-lowercased draft.

    Returns a Counter of present terms to their counts (absent terms omitted),
    matching the per-term assignment the slop/register checks rely on.
    """
    found = Counter()
    for term in terms:
        n = len(_term_re(term).findall(lower))
        if n:
            found[term] = n
    return found


def _spelling_leaks(draft, patterns):
    """Flat list of every match across a list of compiled dialect-ending patterns."""
    hits = []
    for pattern in patterns:
        hits.extend(pattern.findall(draft))
    return hits


def _runs_of_similar(values, predicate, window=3):
    """Count sliding windows of `window` consecutive values that satisfy predicate."""
    return sum(
        1 for i in range(len(values) - window + 1) if predicate(values[i : i + window])
    )


@lru_cache(maxsize=32)
def _sentences(draft):
    """Split prose into sentences, dropping frontmatter, headers, and bullets' markers.

    Returns a tuple so the cached result is immutable. The header strip also
    handles the no-space ATX form (#Heading), and markers are stripped from both
    ends so a trailing bold marker (fix.**) does not leak into the token count.
    """
    text = _strip_frontmatter_headers(draft)
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    cleaned = []
    for p in parts:
        p = p.strip().strip("-*>•").strip().strip("\"'“”‘’")
        if len(p.split()) >= 2:
            cleaned.append(p)
    return tuple(cleaned)


# Dash policy. Dashes are a style choice, not a universal tell, so by default the
# three dash checks (em dash, spaced en dash, spaced hyphen) report their counts
# and flag only overuse, on the advisory rail. A profile that bans dashes runs
# with dash_policy="ban" (CLI: --dashes=ban) and gets the hard checks back.
# Google mode keeps its own rules: unspaced em dashes allowed, spaced ones not.
DASH_POLICIES = (None, "ban")


def _dash_overuse(count, words):
    """True when a dash count reads as a habit: 3 or more in a short piece
    (under 300 words), otherwise more than 5 per 1000 words."""
    if words < 300:
        return count >= 3
    return round(count / words * 1000, 2) > 5.0


def _dash_mode(style_guide, dash_policy):
    """Resolve which rail the dash checks run on: 'ban', 'google' or 'advisory'.
    A ban wins over Google's unspaced-em-dash allowance."""
    if dash_policy not in DASH_POLICIES:
        raise ValueError(f"unknown dash_policy {dash_policy!r}; use None or 'ban'")
    if dash_policy == "ban":
        return "ban"
    return "google" if style_guide == "google" else "advisory"


def _advisory_dash_result(draft, count, mark, fields):
    """Shared advisory result for the default dash policy. Keeps every field the
    hard version carries (so eval lookups such as em_dash_count still resolve)
    and adds the density view."""
    words = _draft_words(draft)
    flagged = _dash_overuse(count, words)
    per_1000 = round(count / words * 1000, 2) if words else 0
    result = dict(fields)
    result.update(
        {
            "count": count,
            "per_1000_words": per_1000,
            "pass": not flagged,
            "advisory": True,
            "details": (
                f"{count} {mark}(s), {per_1000} per 1000 words; advisory only, "
                f"{'overused' if flagged else 'within the usual range'} "
                "(flagged at 3+ in a short piece or over 5 per 1000 words). "
                "A profile which bans dashes should run with --dashes=ban."
            ),
        }
    )
    return result


def em_dash_count(draft, style_guide=None, dash_policy=None):
    count = draft.count("—")  # em dash
    spaced = len(re.findall(r"(?<=\s)—|—(?=\s)", draft))
    unspaced = count - spaced
    mode = _dash_mode(style_guide, dash_policy)
    if mode == "advisory":
        return _advisory_dash_result(
            draft,
            count,
            "em dash",
            {"spaced_count": spaced, "unspaced_count": unspaced},
        )
    if mode == "google":
        # Google endorses unspaced em dashes for a sentence break or
        # interruption ("use an em dash...don't put a space before or after
        # it"), but a spaced em dash is never correct under that rule.
        ok = spaced == 0
        details = (
            f"{count} em dash(es): {spaced} spaced (fails google style), "
            f"{unspaced} unspaced (allowed)" if count else "no em dashes"
        )
    else:
        ok = count == 0
        details = f"{count} em dash(es) found" if count else "no em dashes"
    return {
        "count": count,
        "spaced_count": spaced,
        "unspaced_count": unspaced,
        "pass": ok,
        "details": details,
    }


def google_em_dash_density(draft):
    """Advisory density view, mirrors binary_contrast_density's per-1000-word
    convention. Google mode only: outside google mode the dash checks carry
    their own overuse rule (see _dash_overuse), so a second density key there
    would only repeat them. In google mode, presence is fine (see em_dash_count
    above), so density becomes the only signal that overuse is happening;
    Google's own examples show sparing use even though the rule doesn't forbid
    it."""
    count = draft.count("—")
    words = _draft_words(draft)
    per_1000 = round(count / words * 1000, 2) if words else 0
    flagged = _dash_overuse(count, words)
    return {
        "count": count,
        "per_1000_words": per_1000,
        "pass": not flagged,
        "advisory": True,
        "details": f"{count} em dash(es), {per_1000} per 1000 words",
    }


def en_dash_count(draft, allow_in_ranges=True, advisory=False):
    """Count en dashes. If allow_in_ranges, skip those between digits (2015-18).
    advisory=True is the default dash policy: report the count and flag only
    overuse of the non-range marks (see _dash_overuse)."""
    all_ens = draft.count("–")
    if not allow_in_ranges:
        if advisory:
            return _advisory_dash_result(
                draft, all_ens, "en dash", {"total": all_ens, "non_range_count": all_ens}
            )
        return {
            "total": all_ens,
            "non_range_count": all_ens,
            "count": all_ens,
            "pass": all_ens == 0,
            "details": f"{all_ens} en dash(es) (ranges not exempt)",
        }
    # Non-range use = a spaced en dash doing em-dash/pause work ("result - a fix").
    # Unspaced en dashes join range endpoints (2015-18, Mon-Fri) and are allowed.
    bad = len(re.findall(r"(?<=\s)–|–(?=\s)", draft))
    if advisory:
        return _advisory_dash_result(
            draft, bad, "non-range en dash", {"total": all_ens, "non_range_count": bad}
        )
    return {
        "total": all_ens,
        "non_range_count": bad,
        "count": bad,
        "pass": bad == 0,
        "details": f"{bad} non-range en dash(es); {all_ens - bad} in ranges (allowed)",
    }


def spaced_hyphen_dash(draft, advisory=False):
    """The em dash substitute: a spaced hyphen doing dash work mid-sentence.

    'the result - a cleaner pipeline - shipped' carries the same theatrical-pause
    rhythm as an em dash and reads as a dodge. List bullets at line start are
    excluded by the lookbehind. advisory=True is the default dash policy: report
    the count and flag only overuse (see _dash_overuse).
    """
    matches = re.findall(r"(?<=[a-zA-Z,)]) - (?=[a-zA-Z(])", draft)
    if advisory:
        return _advisory_dash_result(draft, len(matches), "spaced hyphen", {})
    return {
        "count": len(matches),
        "pass": len(matches) == 0,
        "details": f"{len(matches)} spaced hyphen(s) used as dash"
        if matches
        else "none",
    }


def curly_quote_count(draft, medium="plain"):
    """Medium-aware quote check.

    plain (Slack, email, markdown): curly quotes fail; straight is the human default.
    docx (word-processed deliverables): curly is the human default (autocorrect
    produces it); only MIXING curly and straight apostrophes/quotes fails.
    """
    curly = sum(draft.count(c) for c in ["“", "”", "‘", "’"])
    straight = draft.count('"') + draft.count("'")
    if medium == "docx":
        mixed = curly > 0 and straight > 0
        return {
            "count": curly,
            "straight_count": straight,
            "pass": not mixed,
            "details": (
                "mixed curly and straight quotes in a docx medium"
                if mixed
                else "docx medium: curly quotes are the human default here"
            ),
        }
    return {
        "count": curly,
        "pass": curly == 0,
        "details": f"{curly} curly quote character(s)" if curly else "no curly quotes",
    }


def google_eg_ie_etc_count(draft):
    """Google: 'Don't use i.e. or e.g.; use "that is" or "for example"
    instead' and 'Avoid etc. ... wherever possible.' Bespoke regexes, not the
    shared _count_terms/_term_re helper -- these terms end in '.', where a
    trailing \\b never matches (see GOOGLE_LATIN_ABBREV_RES)."""
    found = Counter()
    for term, pattern in GOOGLE_LATIN_ABBREV_RES.items():
        n = len(pattern.findall(draft))
        if n:
            found[term] = n
    total = sum(found.values())
    return {
        "count": total,
        "pass": total == 0,
        "found": dict(found),
        "details": f"Google Latin-abbreviation count: {total} {dict(found)}"
        if found
        else "clean",
    }


def google_timeless_words(draft):
    """Advisory: Google's 'timeless documentation' guidance bans words that
    anchor content to a point in time. Cluster threshold (<2), not zero: even
    in google mode a single legitimate use ('the latest release fixes...') is
    completely normal technical narration; only clustering is the real
    anchoring tell. Mirrors approximation_hedges/dead_verb_density's existing
    advisory-cluster design."""
    normalised = draft.replace("’", "'")
    found = _count_terms(normalised.lower(), GOOGLE_TIMELESS_TERMS)
    total = sum(found.values())
    return {
        "count": total,
        "pass": total < 2,
        "found": dict(found),
        "advisory": True,
        "details": f"{total} timeless-documentation word(s): {dict(found)}"
        if found
        else "clean",
    }


def google_please_count(draft):
    """Google: don't use 'please' in the normal course of instructions
    ('Don't use please note'; reserve 'please' for a genuine request for
    permission or forgiveness). Zero-tolerance: the permission/forgiveness
    exception routes through the existing <!--sweep-ignore--> mechanism, same
    as every other deliberate exception in this file, rather than new
    heuristics."""
    hits = PLEASE_RE.findall(draft)
    note_hits = len(PLEASE_NOTE_RE.findall(draft))
    total = len(hits)
    return {
        "count": total,
        "please_note_count": note_hits,
        "pass": total == 0,
        "details": f"{total} 'please' occurrence(s) ({note_hits} 'please note')"
        if total
        else "clean",
    }


def google_click_on_count(draft):
    """Google: 'Don't use click on.' Covers inflected forms (clicked/
    clicking/clicks on)."""
    n = len(CLICK_ON_RE.findall(draft))
    return {
        "count": n,
        "pass": n == 0,
        "details": f"{n} 'click(ed/ing) on' occurrence(s)" if n else "clean",
    }


def inclusive_language_count(draft, hard=False):
    """Google/industry-baseline inclusive-language terms genuinely absent
    from the engine before this change. Unconditional key, advisory by
    default: an unconditional engine-wide HARD fail would conflict with the
    held-out voice-fidelity gate in evals/self-harness-loop.md (a user's real
    corpus might casually say 'can you whitelist my IP' in Slack). Promoted
    to hard only under style_guide="google", where the stricter documentation
    register makes the hard gate appropriate."""
    lower = draft.lower()
    found = _count_terms(lower, INCLUSIVE_LANGUAGE_TERMS)
    total = sum(found.values())
    return {
        "count": total,
        "found": dict(found),
        "master_co_occurs": bool(MASTER_RE.search(draft)),
        "pass": total == 0,
        "advisory": not hard,
        "details": f"{total} inclusive-language term(s): {dict(found)}"
        if found
        else "clean",
    }


def google_exclamation_count(draft):
    """Google bans '!' outright in concept/reference docs and discourages it
    in procedural topics; the checker has no doc-type axis, so this collapses
    to the stricter, doc-type-independent rule: zero tolerance in google
    mode. Safe collapse because Google never encourages '!' in any technical
    doc type. Excludes markdown image syntax and GitHub-style admonition
    callouts ([!NOTE], [!WARNING]) so PR-description and runbook callout
    blocks don't false-fire. A deliberate safety-critical callout routes
    through <!--sweep-ignore-->, same as every other exception here."""
    n = len(EXCLAMATION_RE.findall(draft))
    return {
        "count": n,
        "pass": n == 0,
        "details": f"{n} exclamation mark(s)" if n else "clean",
    }


def google_optional_plural_parens_count(draft):
    """Google: 'Don't use parentheses to indicate optional plurals' (e.g.
    'API key(s)'). No trailing \\b -- see OPTIONAL_PLURAL_RE."""
    n = len(OPTIONAL_PLURAL_RE.findall(draft))
    return {
        "count": n,
        "pass": n == 0,
        "details": f"{n} optional-plural '(s)' occurrence(s)" if n else "clean",
    }


def google_ampersand_count(draft):
    """Advisory: Google bans '&' for 'and' in headings/text/nav/TOC, except
    literal UI-element names that contain '&' -- an exception this regex
    cannot resolve (it can't tell a described action from a quoted label),
    which is why this is advisory, not hard. Scoped to spaced ampersands
    only; see AMPERSAND_RE."""
    n = len(AMPERSAND_RE.findall(draft))
    return {
        "count": n,
        "pass": n == 0,
        "advisory": True,
        "details": f"{n} spaced ampersand(s) used as 'and'" if n else "clean",
    }


def google_ellipsis_count(draft):
    """Google prefers three periods '...' over the single-character ellipsis
    glyph '…' (U+2026)."""
    count = draft.count("…")
    return {
        "count": count,
        "pass": count == 0,
        "details": f"{count} ellipsis character(s) (…); use three periods (...)"
        if count
        else "clean",
    }


def google_three_word_contraction_count(draft):
    """Google's contractions guidance flags compound/triple contractions as
    ungainly even where ordinary contractions are fine ('wouldn't've' vs
    'wouldn't have'). Closed list, all terms end alphabetic -- safe for the
    shared _count_terms helper. Normalises curly apostrophes first, matching
    contraction_types' existing precedent."""
    normalised = draft.replace("’", "'")
    found = _count_terms(normalised.lower(), GOOGLE_THREE_WORD_CONTRACTIONS)
    total = sum(found.values())
    return {
        "count": total,
        "pass": total == 0,
        "found": dict(found),
        "details": f"{total} triple contraction(s): {dict(found)}"
        if found
        else "clean",
    }


def google_and_or_count(draft):
    """Google discourages 'and/or' as ambiguous; spell out the relationship
    ('a or b, or both')."""
    n = len(AND_OR_RE.findall(draft))
    return {
        "count": n,
        "pass": n == 0,
        "details": f"{n} 'and/or' occurrence(s)" if n else "clean",
    }


def _title_case_headings(draft):
    """Shared title-case rule: (heading text, [capitalised function words]) for
    every ATX heading that reads as Title Case. See GOOGLE_HEADING_RE and
    TITLE_CASE_TELLTALE_WORDS for why this is scoped to a closed set of function
    words rather than a general title-case detector. One copy, so the engine-wide
    heading_title_case and the google_heading_title_case key never drift."""
    hits = []
    for m in GOOGLE_HEADING_RE.finditer(draft):
        text = m.group(2).strip("*_ ")
        words = text.split()
        if len(words) < 3:
            continue
        flagged_words = []
        for w in words[1:]:
            core = w.strip("\"'(),.:;")
            if not core or core.isupper():
                continue
            if core.lower() in TITLE_CASE_TELLTALE_WORDS and core[0].isupper():
                flagged_words.append(core)
        if flagged_words:
            hits.append((text, flagged_words))
    return hits


def google_heading_title_case(draft):
    """Advisory: Google wants sentence-case headings, not Title Case. See
    _title_case_headings for the rule."""
    hits = _title_case_headings(draft)
    return {
        "count": len(hits),
        "advisory": True,
        "pass": len(hits) == 0,
        "examples": hits[:5],
        "details": f"{len(hits)} heading(s) read as Title Case: {hits[:3]}"
        if hits
        else "headings read as sentence case",
    }


def heading_title_case(draft):
    """Advisory, engine-wide: headings in Title Case rather than sentence case.
    Same rule as google_heading_title_case, run in every mode. Flagged at 1+."""
    hits = _title_case_headings(draft)
    return {
        "count": len(hits),
        "advisory": True,
        "pass": len(hits) == 0,
        "hits": [text for text, _ in hits],
        "examples": hits[:5],
        "details": f"{len(hits)} heading(s) read as Title Case: {hits[:3]}"
        if hits
        else "headings read as sentence case",
    }


def _phrase_hits(draft, patterns):
    """Matched strings, in document order, across a list of compiled patterns.
    Sentence-initial patterns can capture leading list or quote markers, so each
    hit is stripped of surrounding whitespace and marker characters."""
    hits = []
    for pattern in patterns:
        for m in pattern.finditer(draft):
            hits.append(m.group(0).strip(" \t\n>*-"))
    return hits


def ai_artefacts(draft):
    """Hard: unambiguous leftovers a finished piece should never carry. Unfilled
    placeholders, leaked citation and tracking markup, and a model talking about
    itself in the first person. Pass only at zero. Markdown links, reference-link
    labels and "As an AI researcher, ..." do not match (see AI_ARTEFACT_RES)."""
    defined = {m.group(1).strip().lower() for m in REF_LINK_DEF_RE.finditer(draft)}
    # Collect spans so one artefact matched by two patterns ("Dear [Your Name]")
    # counts once, and skip any [label] the draft defines as a reference link.
    spans = []
    for pattern in AI_ARTEFACT_RES:
        for m in pattern.finditer(draft):
            label = re.search(r"\[([^\]\n]+)\]", m.group(0))
            if label and label.group(1).strip().lower() in defined:
                continue
            spans.append((m.start(), m.end(), m.group(0).strip()))
    hits, last_end = [], -1
    for start, end, text in sorted(spans):
        if start < last_end:
            continue
        hits.append(text)
        last_end = end
    return {
        "count": len(hits),
        "pass": len(hits) == 0,
        "hits": hits,
        "details": f"{len(hits)} AI artefact(s): {hits[:5]}" if hits else "none",
    }


def _advisory_phrase_check(draft, patterns, label, threshold=1):
    """Advisory phrase check: flagged once the match count reaches `threshold`."""
    hits = _phrase_hits(draft, patterns)
    flagged = len(hits) >= threshold
    return {
        "count": len(hits),
        "threshold": threshold,
        "pass": not flagged,
        "advisory": True,
        "hits": hits,
        "details": (
            f"{len(hits)} {label} (flagged at {threshold}+): {hits[:5]}"
            if hits
            else f"no {label}"
        ),
    }


def chatbot_residue(draft):
    """Advisory, flagged at 1+: the assistant's sign-off, flattery and offers to
    do more ("I hope this helps", "You're absolutely right"). Plain "let me know"
    is ordinary human prose and never matches."""
    return _advisory_phrase_check(draft, CHATBOT_RESIDUE_RES, "chatbot residue phrase(s)")


def borrowed_authority(draft):
    """Advisory, flagged at 1+: claims attributed to unnamed experts, studies or
    coverage, and identification by source ("the website lists") in place of the
    fact itself."""
    return _advisory_phrase_check(
        draft, BORROWED_AUTHORITY_RES, "borrowed-authority phrase(s)"
    )


def staged_framing(draft):
    """Advisory, flagged at 2+: signposting a point instead of making it ("the
    hard part is", "this matters because") and corrective framing ("should be
    read as X rather than Y"). One is a habit of speech; two or more is the tell."""
    return _advisory_phrase_check(
        draft, STAGED_FRAMING_RES, "staged-framing phrase(s)", threshold=2
    )


def phantom_objection(draft):
    """Advisory, flagged at 2+: rebutting a position nobody took ("I'm not
    saying", "don't get me wrong", "some might say")."""
    return _advisory_phrase_check(
        draft, PHANTOM_OBJECTION_RES, "phantom-objection phrase(s)", threshold=2
    )


def vague_association(draft):
    """Advisory, flagged at 3+: a link asserted without saying what the link is
    ("associated with", "in connection with", "connected to")."""
    return _advisory_phrase_check(
        draft, [VAGUE_ASSOCIATION_RE], "vague-association phrase(s)", threshold=3
    )


def emoji_markers(draft):
    """Advisory, flagged at 1+: an emoji or arrow glyph leading a markdown
    heading or list item. An arrow mid-heading ("v1 → v2") is ordinary notation
    and does not count."""
    hits = [m.group(1) for m in EMOJI_HEADING_RE.finditer(draft)]
    hits += [m.group(1) for m in EMOJI_LIST_RE.finditer(draft)]
    return {
        "count": len(hits),
        "threshold": 1,
        "pass": len(hits) == 0,
        "advisory": True,
        "hits": hits,
        "details": (
            f"{len(hits)} emoji or arrow marker(s) in headings or list items: {hits[:5]}"
            if hits
            else "no emoji markers"
        ),
    }


def severity_1_slop_count(draft):
    """Count Severity 1 slop words (case-insensitive, word-boundary)."""
    lower = draft.lower()
    found = _count_terms(lower, SEVERITY_1_SLOP)
    # 'landscape' is severity-1 slop only in its metaphorical sense (see
    # LANDSCAPE_METAPHOR_RE). Literal uses are left alone so this hard check
    # does not false-fire.
    metaphorical = len(LANDSCAPE_METAPHOR_RE.findall(lower))
    if metaphorical:
        found["landscape(metaphor)"] = metaphorical
    total = sum(found.values())
    return {
        "count": total,
        "pass": total == 0,
        "found": dict(found),
        "details": f"Sev 1 slop found: {dict(found)}" if found else "clean",
    }


def severity_2_3_slop_count(draft):
    found = _count_terms(draft.lower(), SEVERITY_2_3_SLOP)
    total = sum(found.values())
    return {
        "count": total,
        "pass": total <= 2,  # engine default budget: 0-2 per piece
        "found": dict(found),
        "details": f"Sev 2-3 slop count: {total}",
    }


def slop_opener_check(draft):
    """Check if the draft opens with a slop opener."""
    first_chunk = draft.strip()[:200].lower()
    hit = None
    for opener in SLOP_OPENERS:
        if first_chunk.startswith(opener) or f"\n{opener}" in first_chunk[:250]:
            hit = opener
            break
    return {
        "pass": hit is None,
        "opener_found": hit,
        "details": f'Slop opener: "{hit}"'
        if hit
        else "no slop opener in first 200 chars",
    }


# Opener policy. Some profiles ban sentences that open with "I" or "This" in
# formal channels (cover letters, formal external email). That is a voice choice,
# not an AI tell, so by default the check reports the count and stays advisory.
# A profile with the ban runs with opener_policy="ban" (CLI: --openers=ban) and
# gets the hard check back, in formal channels only.
OPENER_POLICIES = (None, "ban")


def i_this_openers(draft, formal=False, opener_policy=None):
    """Count sentences opening with 'I' or 'This'.

    Some profiles ban these openers in formal channels (cover letters, formal
    external email). That is a voice choice, not an AI tell, so the engine
    always reports the count and gates only when opener_policy="ban", and then
    only in formal channels. Elsewhere these openers are natural and
    restructuring every one becomes its own tic, so the check stays advisory.
    """
    if opener_policy not in OPENER_POLICIES:
        raise ValueError(f"unknown opener_policy {opener_policy!r}; use None or 'ban'")
    count_i = 0
    count_this = 0
    for s in _sentences(draft):
        if re.match(r"^I\b", s):
            count_i += 1
        elif re.match(r"^This\b", s):
            count_this += 1
    total = count_i + count_this
    hard = formal and opener_policy == "ban"
    if hard:
        suffix = ""
    elif formal:
        suffix = (
            " (advisory: a profile banning these openers in formal channels "
            "should run with --openers=ban)"
        )
    else:
        suffix = " (advisory: not a formal channel)"
    return {
        "count": total,
        "i_openers": count_i,
        "this_openers": count_this,
        "formal_channel": formal,
        "opener_policy": opener_policy,
        "pass": (total == 0) if hard else True,
        "advisory": not hard,
        "details": f"{count_i} 'I' opener(s), {count_this} 'This' opener(s)" + suffix,
    }


def sentence_length_profile(draft):
    """Burstiness tripwire: runs of 3+ consecutive sentences within 5 words of
    each other in length. Also reports the range for the engine's default targets
    (3x ratio, one sentence under 8 words, one over 20) without failing on them;
    those are tripwires, not quotas."""
    lengths = [len(s.split()) for s in _sentences(draft)]
    if len(lengths) < 3:
        return {
            "sentences": len(lengths),
            "runs_of_3": 0,
            "pass": True,
            "advisory": True,
            "details": "too short to profile",
        }
    runs = _runs_of_similar(lengths, lambda w: max(w) - min(w) <= 5)
    ratio = round(max(lengths) / max(min(lengths), 1), 1)
    return {
        "sentences": len(lengths),
        "min_words": min(lengths),
        "max_words": max(lengths),
        "range_ratio": ratio,
        "runs_of_3": runs,
        "pass": runs == 0,
        "advisory": True,
        "details": (
            f"{len(lengths)} sentences, {min(lengths)}-{max(lengths)} words "
            f"(ratio {ratio}x), {runs} run(s) of 3 similar-length sentences"
        ),
    }


def paragraph_shape(draft):
    """Advisory: three or more consecutive paragraphs of near-identical length
    is a uniformity tell. Short drafts pass automatically."""
    text = _strip_frontmatter(draft)
    paras = [p for p in re.split(r"\n\s*\n", text) if len(p.split()) >= 15]
    counts = [len(p.split()) for p in paras]
    if len(counts) < 3:
        return {
            "paragraphs": len(counts),
            "similar_runs": 0,
            "pass": True,
            "advisory": True,
            "details": "too few paragraphs to profile",
        }
    runs = _runs_of_similar(counts, lambda w: max(w) <= min(w) * 1.25)
    return {
        "paragraphs": len(counts),
        "word_counts": counts,
        "similar_runs": runs,
        "pass": runs == 0,
        "advisory": True,
        "details": f"{len(counts)} paragraphs, {runs} run(s) of 3 similar-length paragraphs",
    }


def ause_count(draft):
    """Count distinct AusE spellings appearing in the draft.

    Tripwire, not a quota: a short natural piece can have zero -ise words.
    Treat as advisory in evals; never pad a draft to lift this number."""
    hits = {pattern for pattern in AUSE_ENDING_RES if pattern.search(draft)}
    return {
        "count": len(hits),
        "pass": len(hits) >= 2,
        "advisory": True,
        "patterns_matched": len(hits),
        "details": f"{len(hits)} distinct AusE spelling pattern(s) found (tripwire, not quota)",
    }


def us_spelling_clean(draft):
    """For US-tagged content: confirm no AusE leakage."""
    ause_hits = _spelling_leaks(draft, AUSE_ENDING_RES)
    return {
        "pass": len(ause_hits) == 0,
        "ause_leaks": len(ause_hits),
        "details": f"{len(ause_hits)} AusE spelling(s) in US content"
        if ause_hits
        else "clean",
    }


def ause_spelling_clean(draft):
    """For AU-tagged content: confirm no US leakage on key endings."""
    us_hits = _spelling_leaks(draft, US_ENDING_RES)
    return {
        "pass": len(us_hits) == 0,
        "us_leaks": len(us_hits),
        "details": f"{len(us_hits)} US spelling(s) in AU content"
        if us_hits
        else "clean",
    }


def contraction_types(draft):
    # Normalise curly apostrophes to straight: in docx, curly (U+2019) is the human
    # default, but the CONTRACTIONS patterns are written with straight apostrophes.
    normalised = draft.replace("’", "'")
    types_found = sum(1 for pattern in CONTRACTION_RES if pattern.search(normalised))
    return {
        "distinct_types": types_found,
        "pass": types_found >= 3,
        "advisory": True,
        "details": f"{types_found} distinct contraction type(s) (tripwire, not quota)",
    }


def word_count(draft):
    # strip markdown frontmatter, headers, bullets
    cleaned = _strip_frontmatter_headers(draft)
    words = WORD_RE.findall(cleaned)
    return {
        "count": len(words),
        "details": f"{len(words)} words",
    }


def structural_tell_count(draft, contrast_hits=None):
    """Heuristic count of structural tells. Not exhaustive and noisy at the
    edges (the triple regex both over- and under-fires); treat as a flag for a
    human re-read, not as ground truth.

    June 2026: no longer truncates the binary-inline hit list (a long doc used
    to hide forty contrasts behind a reported three), adds the 'not just X but
    Y' / 'not only X but also Y' form, and the pass threshold is now density-
    aware: short pieces keep the <=1 absolute budget, long docs are graded on
    contrasts per 1000 words by `binary_contrast_density`. See that function for
    the scaled view."""
    hits = []

    # Binary contrasts (inline / classic / not-just / negated-copula) - shared with
    # binary_contrast_density so both views measure the same thing. all_checks passes
    # the hits in so the five-regex scan runs once per draft, not once per view.
    binary_inline, classic_binary, not_just, negated_copula, neg_pivot = (
        contrast_hits if contrast_hits is not None else _binary_contrast_hits(draft)
    )
    hits.extend([f'binary_inline: "{m}"' for m in binary_inline])
    if classic_binary:
        hits.append(f"classic_binary_contrast: {len(classic_binary)}")
    if not_just:
        hits.append(f"not_just_but: {len(not_just)}")
    if negated_copula:
        hits.append(f"negated_copula_contrast: {len(negated_copula)}")
    if neg_pivot:
        hits.append(f"negation_pivot: {len(neg_pivot)}")

    # Triple (three items separated by commas, same structure)
    # "X, Y, and Z" where X, Y, Z are short phrases of similar length.
    triples = TRIPLE_AND_RE.findall(draft)
    if len(triples) >= 2:
        hits.append(f"triples: {len(triples)} (threshold 2+)")
    # Triple without "and": three short parallel comma-separated phrases closing a
    # sentence ("Ship fast, learn deeply, repeat endlessly."). The rhythmic LinkedIn
    # triple the with-"and" regex misses. Drop matches whose items start with a
    # connector, which are usually the tail of a longer Oxford list, not a triple.
    triples_no_and = TRIPLE_NO_AND_RE.findall(draft)
    triples_no_and = [
        t
        for t in triples_no_and
        if not any(p.split()[0].lower() in ("and", "or", "but", "nor") for p in t)
    ]
    if triples_no_and:
        hits.append(f"triple_no_and: {len(triples_no_and)}")

    # Transition slop
    for pat in TRANSITION_SLOP_RES:
        if pat.search(draft):
            hits.append(f'transition_slop: "{pat.pattern}"')

    # Sentence template: "The [X] don't Y. They Z."
    template = SENTENCE_TEMPLATE_RE.search(draft)
    if template:
        hits.append("sentence_template")

    # Cross-sentence reframe: "This isn't X. It's Y."
    if SENTENCE_REFRAME_RE.search(draft):
        hits.append("sentence_reframe")

    # "Despite its X, the Y faces challenges": one hit however many times it recurs.
    if DESPITE_CHALLENGES_RE.search(draft):
        hits.append("despite_challenges")

    return {
        "count": len(hits),
        "pass": len(hits) <= 1,
        "hits": hits,
        "details": f"{len(hits)} structural tell(s): {hits}",
    }


def binary_contrast_density(draft, contrast_hits=None):
    """Scale-aware view of the antithesis tic ('X, not Y', 'it's not X it's Y',
    'not just X but Y'). The per-piece budget breaks down on long documents:
    one contrast per section across sixteen sections is sixteen across the doc,
    and every one reads as a tic. This measures contrasts per 1000 words so a
    30-page memo gets graded on rate, not on an absolute count tuned for a tweet.

    Advisory: the script can't tell a load-bearing contrast (a the user signature)
    from an empty one, so this flags density for a human or the adversarial
    reviewer to adjudicate. Threshold: more than 1 contrast per 600 words on a
    piece over 300 words."""
    inline, classic, not_just, negated_copula, neg_pivot = (
        contrast_hits if contrast_hits is not None else _binary_contrast_hits(draft)
    )
    total = len(inline) + len(classic) + len(not_just) + len(negated_copula) + len(neg_pivot)
    words = len(WORD_RE.findall(draft))
    per_1000 = round(total / words * 1000, 2) if words else 0
    # Short pieces: any more than one is suspect. Long pieces: grade on density.
    if words < 300:
        ok = total <= 1
    else:
        ok = per_1000 <= 1.67  # ~1 per 600 words
    return {
        "count": total,
        "per_1000_words": per_1000,
        "words": words,
        "inline": len(inline),
        "classic": len(classic),
        "not_just": len(not_just),
        "negated_copula": len(negated_copula),
        "neg_pivot": len(neg_pivot),
        "pass": ok,
        "advisory": True,
        "details": f"{total} binary contrast(s), {per_1000} per 1000 words "
        f"(inline {len(inline)}, classic {len(classic)}, "
        f"not-just {len(not_just)}, negated-copula {len(negated_copula)})",
    }


def fragment_colon_headers(draft):
    """The fragment-then-colon drumbeat: 'The recommendation.' / 'The ask.' /
    'The key finding:' used as a section opener. Punchy once, a template by the
    third. Flags a cluster of three or more short label-fragments (1-4 words,
    ending in a full stop or colon, followed by a capitalised sentence), not the
    single deliberate beat."""
    # Sentence- or line-initial short fragment ending in . or : then a capital.
    pattern = re.compile(
        r"(?:^|(?<=[.!?])\s+|\n)\*{0,2}((?:The\s+)?[A-Z][a-z]+(?:\s+\w+){0,2})([.:])\*{0,2}(?=\s+[A-Z*])",
        re.MULTILINE,
    )
    # A colon is an unambiguous label signal (cap 4 words). A full stop is ambiguous,
    # so only count it as a label when very short (<=2 words, "The ask."); longer
    # period fragments are ordinary terse sentences ("Tests passed cleanly."), not a
    # drumbeat, and must not false-fire here.
    hits = []
    for m in pattern.finditer(draft):
        label, terminator = m.group(1), m.group(2)
        words = len(label.split())
        if (terminator == ":" and words <= 4) or (terminator == "." and words <= 2):
            hits.append(label)
    return {
        "count": len(hits),
        "pass": len(hits) < 3,
        "advisory": True,
        "examples": hits[:6],
        "details": f"{len(hits)} fragment-colon label opener(s)"
        + (f": {hits[:6]}" if len(hits) >= 3 else " (cluster threshold 3)"),
    }


def self_narrated_honesty(draft):
    """Meta-candour: the writing captioning its own honesty ('Pipeline honesty:',
    'the honest version of', 'an honest label', 'to be honest'). Models reach for
    it to earn trust; people just are candid. Hard check, like vocabulary slop:
    delete the caption, keep the claim."""
    found = _count_terms(draft.lower(), META_CANDOUR)
    labels = META_CANDOUR_LABEL_RE.findall(draft)
    if labels:
        found["<Noun> honesty: label"] = len(labels)
    total = sum(found.values())
    return {
        "count": total,
        "pass": total == 0,
        "found": dict(found),
        "details": f"Self-narrated honesty: {dict(found)}" if found else "clean",
    }


def academic_register(draft):
    """Register-paper verbs and phrases ('operationalises', 'stems from',
    'predicated on', 'constitutes', 'indicative of'). Copula avoidance's fancier
    cousin. One or two in a long piece is tolerable; clustering is a rewrite.
    Threshold mirrors severity-2/3 slop: pass at <= 2."""
    found = _count_terms(draft.lower(), ACADEMIC_REGISTER)
    total = sum(found.values())
    return {
        "count": total,
        "pass": total <= 2,
        "found": dict(found),
        "details": f"Academic-register count: {total} {dict(found)}"
        if found
        else "clean",
    }


def transition_pileup(draft):
    """Sentence-initial discourse-marker pileup (Moreover / Furthermore /
    Additionally / Consequently / Notably / Importantly). One opener is a normal
    connective; two or more across a piece is the essay-bot drumbeat the blunt
    registers this skill targets almost never produce. Hard fail at the cluster
    threshold (>= 2); a single opener passes so a legitimate connective is not
    punished."""
    hits = []
    for s in _sentences(draft):
        for pat in TRANSITION_OPENER_RES:
            if pat.match(s):
                hits.append(s.split()[0].rstrip(",").lower())
                break
    return {
        "count": len(hits),
        "pass": len(hits) < 2,
        "found": hits,
        "details": f"{len(hits)} sentence-initial transition opener(s): {hits} "
        "(cluster threshold 2)"
        if hits
        else "no sentence-initial transition pileup",
    }


def approximation_hedges(draft):
    """Advisory: filler approximations (roughly, sort of, kind of, pretty much,
    more or less, about 40). High frequency in AI hedging, sparse in committed
    prose, but a single one is often a sanctioned aside, so this flags density,
    never a single use, and never gates. Threshold: a cluster (3+) or a high rate
    (> 1 per 100 words) on a piece long enough to judge."""
    lower = draft.lower()
    found = _count_terms(lower, APPROX_HEDGES)
    numeric = len(APPROX_NUMERIC_RE.findall(draft))
    if numeric:
        found["about/around <number>"] = numeric
    total = sum(found.values())
    words = len(WORD_RE.findall(_strip_frontmatter_headers(draft))) or 1
    per_100 = round(total / words * 100, 2)
    flagged = total >= 3 or (words >= 80 and per_100 > 1.0)
    return {
        "count": total,
        "per_100_words": per_100,
        "found": dict(found),
        "pass": not flagged,
        "advisory": True,
        "details": f"{total} approximation hedge(s), {per_100} per 100 words"
        if found
        else "no approximation hedges",
    }


def dead_verb_density(draft):
    """Advisory: clustering of dead metaphor/business verbs (leverage, unlock,
    pivot, double down, amplify). No single one is a hard fail here (the per-word
    slop budget owns that); three or more in a piece is the metaphor-soup tell the
    per-word view misses. Narrow list: only verbs whose business sense dominates,
    so literal uses elsewhere stay quiet."""
    found = _count_terms(draft.lower(), DEAD_VERBS)
    total = sum(found.values())
    words = len(WORD_RE.findall(_strip_frontmatter_headers(draft))) or 1
    per_100 = round(total / words * 100, 2)
    return {
        "count": total,
        "per_100_words": per_100,
        "found": dict(found),
        "pass": total < 3,
        "advisory": True,
        "details": f"{total} dead metaphor verb(s): {dict(found)}"
        if found
        else "no dead metaphor-verb cluster",
    }


def balanced_pairs(draft):
    """Advisory: mirrored adjacent sentences ('When X, we Y. When A, we B.'), the
    false-symmetry anaphora AI reaches for. Counts adjacent pairs that share a
    subordinator opener and sit within three words of each other in length. Two or
    more such pairs (three or more consecutive mirrored sentences) is the drumbeat
    and flags; a single balanced pair is common in real prose and stays quiet.
    Conservative by design, and never gates."""
    sents = _sentences(draft)
    pairs = 0
    examples = []
    for a, b in zip(sents, sents[1:]):
        wa, wb = a.split(), b.split()
        fa, fb = wa[0].lower().strip(","), wb[0].lower().strip(",")
        if (
            fa == fb
            and fa in BALANCED_SUBORDINATORS
            and abs(len(wa) - len(wb)) <= 3
        ):
            pairs += 1
            examples.append(f"{fa} ... / {fb} ...")
    return {
        "count": pairs,
        "pass": pairs < 2,
        "examples": examples[:4],
        "advisory": True,
        "details": f"{pairs} mirrored balanced pair(s) (threshold 2)"
        if pairs
        else "no balanced-pair anaphora",
    }


def _draft_words(draft):
    """Word count on header/frontmatter-stripped text, floored at 1 for ratios."""
    return len(WORD_RE.findall(_strip_frontmatter_headers(draft))) or 1


def _sentence_has_concrete(sentence):
    """True if a sentence carries a concrete anchor: a digit or a proper noun
    (a capitalised token that is not the sentence-initial word)."""
    if NUMERIC_RE.search(sentence):
        return True
    return any(
        PROPER_NOUN_RE.match(t.strip("\"'(),.:;")) for t in sentence.split()[1:]
    )


def copula_ratio(draft):
    """Advisory: share of plain 'to be'/'to have' against fancier copula-avoidance
    substitutes (serves as, represents, constitutes). AI dodges plain copulas; a
    low share next to a cluster of substitutes reads as dissertation register.
    Flags only when substitutes cluster (>= 2) and the plain share is low on a
    piece long enough to judge. Reports the ratio for the voiceprint. Never gates."""
    lower = draft.lower()
    plain = len(COPULA_PLAIN_RE.findall(lower))
    avoid = sum(_count_terms(lower, COPULA_AVOIDERS).values())
    denom = plain + avoid
    ratio = round(plain / denom, 2) if denom else 1.0
    flagged = avoid >= 2 and ratio < 0.6 and _draft_words(draft) >= 40
    return {
        "plain": plain,
        "avoiders": avoid,
        "ratio": ratio,
        "pass": not flagged,
        "advisory": True,
        "details": f"plain copula {plain}, avoiders {avoid}, plain share {ratio}",
    }


def specificity_density(draft):
    """Advisory: concrete anchors (numbers, proper nouns) per 100 words. Low
    density on a piece long enough to carry detail is the anonymous-prose tell:
    abstractions with nothing to hold. Flags low; never rewards high (padding fake
    numbers is its own manufactured-precision tell). Short pieces auto-pass."""
    nums = len(NUMERIC_RE.findall(draft))
    propers = sum(
        1
        for s in _sentences(draft)
        for t in s.split()[1:]
        if PROPER_NOUN_RE.match(t.strip("\"'(),.:;"))
    )
    concrete = nums + propers
    words = _draft_words(draft)
    per_100 = round(concrete / words * 100, 2)
    short = words < 40
    return {
        "numbers": nums,
        "proper_nouns": propers,
        "per_100_words": per_100,
        "pass": short or per_100 >= 1.5,
        "advisory": True,
        "details": f"{concrete} concrete anchor(s) ({nums} number(s), {propers} name(s)), "
        f"{per_100} per 100 words" + (" (too short to judge)" if short else ""),
    }


def generic_to_specific(draft):
    """Advisory: the scaffolding move where an abstract general opener is followed
    by a concrete example ('Great teams ship fast. At Acme we shipped 12 in Q1.').
    A common AI shape: state the truism, then the specific. Heuristic and fuzzy, so
    advisory and a nudge for the re-read, never a gate."""
    sents = _sentences(draft)
    flagged = False
    if len(sents) >= 2 and not _sentence_has_concrete(sents[0]):
        flagged = any(_sentence_has_concrete(s) for s in sents[1:3])
    return {
        "pass": not flagged,
        "advisory": True,
        "details": "abstract opener then a concrete pivot (generic-to-specific scaffold)"
        if flagged
        else "no generic-to-specific opener detected",
    }


def stance_signal(draft, formal=False, audience_tag="aus"):
    """Advisory: presence of opinion/judgement (I think, surprising, wrong,
    better). Its ABSENCE in a longer non-neutral piece is the anonymous tell: a
    competent summary with no human behind it. Suppressed where neutral is correct
    (formal channels, status updates, board papers). Never gates."""
    tag = (audience_tag or "").lower()
    neutral_channel = formal or "board" in tag or "status" in tag
    count = sum(_count_terms(draft.lower(), STANCE_MARKERS).values())
    short = _draft_words(draft) < 40
    flagged = (not neutral_channel) and (not short) and count == 0
    return {
        "count": count,
        "neutral_channel": neutral_channel,
        "pass": not flagged,
        "advisory": True,
        "details": f"{count} stance marker(s)"
        + (" (neutral channel: stance optional)" if neutral_channel else "")
        + (" (too short to judge)" if short else ""),
    }


def burstiness(draft):
    """Coefficient of variation of sentence length (stdev / mean). Burstiness is
    one of the two axes AI detectors actually use: human prose mixes short and
    long sentences, AI prose clusters around the mean. Low CoV reads as machine.

    Advisory and diagnostic only. Never a target to pad to (the skill bans
    writing engineered to pass a detector). Flags a piece with >= 8 sentences
    and CoV below 0.45 for a human look at rhythm. Short pieces auto-pass."""
    lengths = [len(s.split()) for s in _sentences(draft)]
    if len(lengths) < 8:
        return {
            "sentences": len(lengths),
            "cov": None,
            "pass": True,
            "advisory": True,
            "details": "too short to score burstiness",
        }
    mean = sum(lengths) / len(lengths)
    var = sum((x - mean) ** 2 for x in lengths) / len(lengths)
    cov = round((var**0.5) / mean, 3) if mean else 0
    return {
        "sentences": len(lengths),
        "mean_words": round(mean, 1),
        "cov": cov,
        "pass": cov >= 0.45,
        "advisory": True,
        "details": f"sentence-length CoV {cov} over {len(lengths)} sentences "
        f"(target >= 0.45; lower means too uniform)",
    }


def contains_any(draft, patterns, case_insensitive=True):
    """Helper: check if any pattern appears in draft."""
    text = draft.lower() if case_insensitive else draft
    for p in patterns:
        check = p.lower() if case_insensitive else p
        if check in text:
            return True
    return False


def number_count(draft):
    """Count standalone numbers (heuristic for specificity)."""
    # No trailing \b: it sits between '%' (non-word) and the next char, which fails
    # after a percent, so '%' would be dropped from the match and 100% read as 100.
    numbers = re.findall(r"\b\d+(?:[.,]\d+)?%?", draft)
    return {
        "count": len(numbers),
        "details": f"{len(numbers)} numbers found",
    }


# ---------------------------------------------------------------------------
# Voiceprint (Phase 3). A scalar feature vector for the engine to compute (body)
# and the profile to store a baseline of (soul). It measures presence-of-THIS-
# voice by distance from the user's own corpus distribution, replacing the
# channel-agnostic, AI-derived absolute thresholds elsewhere. Advisory only: it
# reports a distance, not a direction to move, so there is nothing to tune toward
# (self-harness-loop.md, the Goodhart limit). The held-out judge stays the gate.
# ---------------------------------------------------------------------------

def voiceprint_features(text):
    """Stdlib scalar feature vector for the voiceprint. Each feature reuses an
    existing detector's internals so the body computes features and the soul stores
    the baseline. Scalars only, so a draft scores against a baseline by per-feature
    z-score (see voiceprint_distance)."""
    clean = strip_sweep_ignore(text)
    clean = _strip_code_spans(clean)
    lengths = [len(s.split()) for s in _sentences(clean)]
    n = len(lengths)
    mean = sum(lengths) / n if n else 0.0
    if n >= 2 and mean:
        var = sum((x - mean) ** 2 for x in lengths) / n
        cov = (var ** 0.5) / mean
    else:
        cov = 0.0
    words = _draft_words(clean)
    paras = [p for p in re.split(r"\n\s*\n", _strip_frontmatter(clean)) if p.split()]
    para_lengths = [len(p.split()) for p in paras]
    para_mean = sum(para_lengths) / len(para_lengths) if para_lengths else float(words)
    normalised = clean.replace("’", "'")
    contractions_n = sum(len(p.findall(normalised)) for p in CONTRACTION_RES)
    ause_n = sum(len(p.findall(clean)) for p in AUSE_ENDING_RES)
    stance_n = sum(_count_terms(clean.lower(), STANCE_MARKERS).values())
    return {
        "sentence_mean": round(mean, 2),
        "sentence_cov": round(cov, 3),
        "copula_ratio": copula_ratio(clean)["ratio"],
        "specificity_per_100": specificity_density(clean)["per_100_words"],
        "contraction_per_100": round(contractions_n / words * 100, 2),
        "ause_per_100": round(ause_n / words * 100, 2),
        "stance_per_100": round(stance_n / words * 100, 2),
        "paragraph_mean": round(para_mean, 2),
    }


def voiceprint_distance(draft, baseline, min_samples=3, flag_at=2.0):
    """Advisory: how far a draft sits from a corpus voiceprint baseline, as the mean
    absolute per-feature z-score. A baseline is {"samples": N, "features": {name:
    {"mean": m, "stdev": s}}}. It reports a distance, never a direction, so there is
    nothing to tune toward; the held-out judge remains the real voice gate. Refuses
    to flag when the baseline is too thin to be stable (fewer than min_samples)."""
    feats = voiceprint_features(draft)
    samples = baseline.get("samples", 0) if isinstance(baseline, dict) else 0
    base_feats = (baseline or {}).get("features", {}) or {}
    per_feature = {}
    zs = []
    for k, v in feats.items():
        b = base_feats.get(k)
        if not b or not b.get("stdev"):
            continue
        z = abs(v - b["mean"]) / b["stdev"]
        per_feature[k] = round(z, 2)
        zs.append(z)
    aggregate = round(sum(zs) / len(zs), 2) if zs else 0.0
    thin = samples < min_samples
    flagged = (not thin) and bool(zs) and aggregate >= flag_at
    return {
        "aggregate": aggregate,
        "per_feature": per_feature,
        "samples": samples,
        "pass": not flagged,
        "advisory": True,
        "details": (
            f"voiceprint distance {aggregate} (mean |z| over {len(zs)} feature(s))"
            + (" — baseline too thin to flag" if thin else "")
        ),
    }


def all_checks(
    draft,
    audience_tag="aus",
    medium="plain",
    formal=False,
    baseline=None,
    style_guide=None,
    dash_policy=None,
    opener_policy=None,
):
    """Run every check. Returns a dict of results.

    medium: 'plain' (Slack/email/markdown) or 'docx' (word-processed deliverable).
    formal: True for cover letters and formal external email. It only changes
    the I/This opener check when opener_policy="ban" (see below).
    baseline: an optional voiceprint baseline ({"samples", "features"}). When given,
    an advisory `voiceprint_distance` block is added; omitted by default so existing
    callers and the example evals are unaffected.
    style_guide: None (default) or "google". Gates the Google Developer
    Documentation Style Guide overlay (see the constants/functions above
    CONTRACTION_RES). Omitted by default so every existing caller and eval
    resolves identically; see references/google-style-guide.md and
    skill/references/technical-writing.md for when to pass "google".
    dash_policy: None (default) or "ban". By default the em dash, spaced en dash
    and spaced hyphen checks report their counts and flag only overuse, on the
    advisory rail. "ban" restores the hard checks (any em dash, spaced en dash or
    spaced hyphen dash fails) for a profile that bans dashes, and wins over
    google mode's allowance for unspaced em dashes. Under style_guide="google"
    with no policy the Google rules apply unchanged.
    opener_policy: None (default) or "ban". By default the I/This opener check
    reports its count on the advisory rail, whatever the channel. "ban" makes it
    a hard check in formal channels (formal=True) for a profile that bans those
    openers there; outside formal channels it stays advisory.
    """
    mode = _dash_mode(style_guide, dash_policy)  # raises on an unknown policy
    if opener_policy not in OPENER_POLICIES:
        raise ValueError(f"unknown opener_policy {opener_policy!r}; use None or 'ban'")
    draft = strip_sweep_ignore(draft)
    draft = _strip_code_spans(draft)
    # Scan the five binary-contrast regexes once and share with both views.
    contrast_hits = _binary_contrast_hits(draft)
    results = {
        "em_dash": em_dash_count(draft, style_guide=style_guide, dash_policy=dash_policy),
        "en_dash_non_range": en_dash_count(
            draft,
            allow_in_ranges=(style_guide != "google"),
            advisory=(mode == "advisory"),
        ),
        "spaced_hyphen_dash": spaced_hyphen_dash(draft, advisory=(mode == "advisory")),
        "curly_quotes": curly_quote_count(draft, medium=medium),
        "severity_1_slop": severity_1_slop_count(draft),
        "severity_2_3_slop": severity_2_3_slop_count(draft),
        "slop_opener": slop_opener_check(draft),
        "i_this_openers": i_this_openers(draft, formal=formal, opener_policy=opener_policy),
        "ause_visible": ause_count(draft),
        "contractions": contraction_types(draft),
        "word_count": word_count(draft),
        "structural_tells": structural_tell_count(draft, contrast_hits),
        "binary_contrast_density": binary_contrast_density(draft, contrast_hits),
        "fragment_colon_headers": fragment_colon_headers(draft),
        "self_narrated_honesty": self_narrated_honesty(draft),
        "academic_register": academic_register(draft),
        "transition_pileup": transition_pileup(draft),
        "approximation_hedges": approximation_hedges(draft),
        "dead_verb_density": dead_verb_density(draft),
        "balanced_pairs": balanced_pairs(draft),
        # Presence-of-human signals (Phase 2), all advisory.
        "copula_ratio": copula_ratio(draft),
        "specificity_density": specificity_density(draft),
        "generic_to_specific": generic_to_specific(draft),
        "stance_signal": stance_signal(draft, formal=formal, audience_tag=audience_tag),
        "sentence_profile": sentence_length_profile(draft),
        "burstiness": burstiness(draft),
        "paragraph_shape": paragraph_shape(draft),
        "numbers": number_count(draft),
        # Residue and sourcing detectors. ai_artefacts is the one hard gate;
        # every other key below is advisory (see the constants above).
        "ai_artefacts": ai_artefacts(draft),
        "chatbot_residue": chatbot_residue(draft),
        "borrowed_authority": borrowed_authority(draft),
        "staged_framing": staged_framing(draft),
        "phantom_objection": phantom_objection(draft),
        "vague_association": vague_association(draft),
        "heading_title_case": heading_title_case(draft),
        "emoji_markers": emoji_markers(draft),
    }

    # Inclusive-language baseline: always present, advisory by default,
    # promoted to a hard gate under style_guide="google". See
    # inclusive_language_count for why this is not engine-wide-hard.
    results["inclusive_language"] = inclusive_language_count(
        draft, hard=(style_guide == "google")
    )

    # Google Developer Documentation Style Guide overlay. Every key below is
    # gated behind style_guide=="google" and must never be added otherwise, so
    # every existing caller/eval resolves identically when the parameter is
    # omitted -- see evals/self-harness-loop.md's tier-2 gate.
    if style_guide == "google":
        results["google_eg_ie_etc"] = google_eg_ie_etc_count(draft)
        results["google_timeless_words"] = google_timeless_words(draft)
        results["google_please"] = google_please_count(draft)
        results["google_click_on"] = google_click_on_count(draft)
        results["google_exclamation"] = google_exclamation_count(draft)
        results["google_optional_plural_parens"] = google_optional_plural_parens_count(draft)
        results["google_ampersand"] = google_ampersand_count(draft)
        results["google_ellipsis"] = google_ellipsis_count(draft)
        results["google_three_word_contraction"] = google_three_word_contraction_count(draft)
        results["google_and_or"] = google_and_or_count(draft)
        results["google_heading_title_case"] = google_heading_title_case(draft)
        results["google_em_dash_density"] = google_em_dash_density(draft)

    # Tag-specific spelling gate. US-tagged content is checked for AusE leakage;
    # everything else (AusE, UK, internal, investor-mixed, public, or any unknown
    # tag) defaults to the AusE cleanliness check, matching cultural-calibration's
    # "default AusE". Defaulting stops a non-standard tag (e.g. 'seed-investors-mixed'
    # or 'public-pm-tech') silently skipping the gate and making an assertion
    # unresolvable, which used to cap those evals below pass regardless of the draft.
    if audience_tag and audience_tag.startswith("us"):
        results["us_spelling_clean"] = us_spelling_clean(draft)
    else:
        results["ause_spelling_clean"] = ause_spelling_clean(draft)

    # Voiceprint distance only when a corpus baseline is supplied. Advisory, so it
    # rides the advisory rail below and never counts toward pass/fail.
    if baseline is not None:
        results["voiceprint_distance"] = voiceprint_distance(draft, baseline)

    # Overall pass: advisory checks report but don't count against the summary.
    hard = {k: r for k, r in results.items() if "pass" in r and not r.get("advisory")}
    advisory = {k: r for k, r in results.items() if "pass" in r and r.get("advisory")}
    passed = sum(1 for r in hard.values() if r.get("pass") is True)
    failed = [k for k, r in hard.items() if r.get("pass") is False]
    advisory_flagged = [k for k, r in advisory.items() if r.get("pass") is False]
    wc = results["word_count"]["count"]
    # Structural density dashboard: tells per 1000 words, for the long-form pass.
    density = {
        "binary_contrasts_per_1000": results["binary_contrast_density"][
            "per_1000_words"
        ],
        "fragment_colon_labels": results["fragment_colon_headers"]["count"],
        "self_narrated_honesty": results["self_narrated_honesty"]["count"],
        "academic_register": results["academic_register"]["count"],
        "transition_openers": results["transition_pileup"]["count"],
        "burstiness_cov": results["burstiness"]["cov"],
        "structural_tell_total": results["structural_tells"]["count"],
    }
    results["_summary"] = {
        "word_count": wc,
        "long_form": wc >= 1500,
        "passed": passed,
        "total_checks": len(hard),
        "pass_rate": passed / len(hard) if hard else 0,
        "failed": failed,
        "advisory_flagged": advisory_flagged,
        "structural_density": density,
    }
    return results


if __name__ == "__main__":
    import sys
    import json as json_lib

    USAGE = (
        "Usage: python writing_checks.py <draft_file> [audience_tag] [medium] "
        "[formal] [style] [--style=google] [--dashes=ban] [--openers=ban]"
    )
    # `--` flags may appear anywhere; strip them out before the positional parse.
    argv = sys.argv[1:]
    flags = [a for a in argv if a.startswith("--")]
    positional = [a for a in argv if not a.startswith("--")]
    flag_style = ""
    dash_policy = None
    opener_policy = None
    for flag in flags:
        name, _, value = flag.partition("=")
        if name == "--style" and value in ("", "google"):
            flag_style = value
        elif name == "--dashes" and value == "ban":
            dash_policy = "ban"
        elif name == "--openers" and value == "ban":
            opener_policy = "ban"
        else:
            print(f"Unknown or invalid option: {flag}\n{USAGE}", file=sys.stderr)
            sys.exit(2)
    if not positional:
        print(USAGE)
        sys.exit(1)
    with open(positional[0], "r") as f:
        draft = f.read()
    tag = positional[1] if len(positional) > 1 else "aus"
    medium = positional[2] if len(positional) > 2 else "plain"
    formal_arg = positional[3] if len(positional) > 3 else ""
    style = positional[4] if len(positional) > 4 else ""
    if not style and formal_arg.lower() == "google":
        # A 4-arg invocation with "google" in the formal slot ("... plain
        # google") is almost certainly meant as the style argument, not a
        # formal-channel flag; "google" is never a valid formal value.
        style, formal_arg = "google", ""
    style = style or flag_style
    formal = formal_arg.lower() in ("formal", "true", "1")
    results = all_checks(
        draft,
        tag,
        medium=medium,
        formal=formal,
        style_guide=style or None,
        dash_policy=dash_policy,
        opener_policy=opener_policy,
    )
    print(json_lib.dumps(results, indent=2, default=str))
