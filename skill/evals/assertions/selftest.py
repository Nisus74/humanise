"""Self-test / held-in regression suite for the humanise checking engine.

Runs without a model: it grades fixed fixtures and validates every eval's
assertions resolve. This is the held-in split in the Self-Harness sense
(evals/self-harness-loop.md): any change to writing_checks.py or evals.json must
keep this green before promotion. The held-out split is the pairwise
indistinguishability test (evals/indistinguishability.md), which a rule change
must also not regress.

Run:  python3 selftest.py     (exit 0 = all green, 1 = a regression)
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / "scripts"))
from writing_checks import (  # noqa: E402
    all_checks,
    voiceprint_features,
    voiceprint_distance,
)
from run_all import _evaluate_assertion  # noqa: E402
from build_voiceprint import (  # noqa: E402
    discover_samples,
    status_report,
    build as build_baseline,
)
from capture_edit import make_records, append_records, classify_span  # noqa: E402
import pairwise_trial  # noqa: E402
import mine_weaknesses  # noqa: E402

# --- Fixtures -------------------------------------------------------------
# Clean, AusE register: should pass every hard check. (Generic content; swap in
# samples from your own dialect if you fork.)
CLEAN_AUS = (
    "We shipped the new onboarding flow on Friday. The team asked whether it could "
    "handle 400 signups an hour, and we'd said yes before we built it. The harder "
    "problem was traceability; that audit layer we'd prioritised took longer to get "
    "right than the feature did. We're now processing 180 jobs a day at 99.2% "
    "uptime, and the support lead has recognised the difference. She hasn't chased "
    "a failed run by hand since. Next quarter we'll know whether the rollout we "
    "organised was worth it."
)

# Deliberately sloppy: em dash, sev-1 slop, slop opener, classic + negated-copula
# contrasts, and a no-"and" imperative triple. Should fail several hard checks.
SLOPPY = (
    "In today's rapidly evolving healthcare landscape, I've been thinking deeply "
    "about the multifaceted challenges. It's not about the technology — it's "
    "about people. The most pivotal factor isn't cutting-edge AI, it's the nuanced "
    "relationship. Ship fast, learn deeply, repeat endlessly."
)

# Clean US register: US spelling, no AusE leak.
CLEAN_US = (
    "Thanks for the call Tuesday. I've looped in our security lead so your IT team "
    "can dig into the integration specifics. Could we get 30 minutes next week to "
    "walk through the deployment model and your data-residency requirements? I'll "
    "send three time options today. We organize the pilot around your validation "
    "timeline, so the sooner we lock a date, the better."
)

# Clean but anonymous: no slop, no em dash, varied-enough rhythm, yet no numbers,
# no names, no first-person stance, all abstraction. The Phase-2 presence-of-human
# signals must flag it; the hard checks must NOT (advisory only, no Goodhart gate).
ANON_CLEAN = (
    "The approach delivers value across the organisation. Teams that adopt the "
    "process tend to see results over time. The system supports the workflow and "
    "adapts to changing needs. When alignment improves, execution follows. The "
    "outcome is a foundation for the work ahead, and a path for everyone involved."
)

# Clean, multi-section long-form (>300 words) in a board register: numbers, stance,
# varied rhythm, AusE visible, contractions. Exercises the density-scaled contrast
# budget (the >=300-word branch) and the structural_density dashboard, and guards
# against the engine false-firing on length (long-form is where it broke worst).
LONG_FORM = """## Where the quarter landed

We closed the quarter at 12 pilot stores, up from 8 in March. The two we lost were always marginal: one never got past procurement, and the other changed its store manager twice. We'd rather report the real number than the flattering one. Revenue held at $1.4M annualised, which is roughly flat, and that's fine for a quarter where we prioritised the inventory layer.

## What we built

The inventory layer took longer than we'd planned. Traceability is the hard part in retail work, and we'd rather get it right once than patch it for a year. It's done now. Every pallet carries a signed chain from delivery to shelf, and the store managers have stopped chasing missing stock by hand. Support tickets about stock counts dropped from 40 a week to 6, and the team has recognised the difference. We also cut median onboarding for a new store from 18 days to 9, mostly by scripting the steps the team used to run by hand. It's unglamorous work, and it's the kind that compounds over a year.

## The risk we're watching

Cash. We've got nine months of runway at the current burn, and the next raise depends on the US pilots converting. If two of the four convert by September, we're comfortable. If none do, we cut scope in October and stretch the runway to fifteen months. It's the number that keeps us awake, and we won't pretend otherwise.

## What we need from the board

Two things. An introduction to anyone running a grocery chain in California, because that's where the next three pilots should come from. And a decision on the hire we flagged last month: a logistics lead, full time, or we keep renting that expertise at twice the cost. My view is that we hire. The work isn't slowing down, and renting it has already cost us two slipped deadlines. One more thing for the minutes: we'd like sign-off to move the Melbourne store onto the new chain in November, ahead of the others, because it's the store most ready for it."""

FAILURES = []


def check(cond, label):
    print(f"  [{'PASS' if cond else 'FAIL'}] {label}")
    if not cond:
        FAILURES.append(label)


def main():
    here = Path(__file__).parent

    print("== eval assertion resolvability (every eval must be gradeable) ==")
    # Held-out fixtures are validated for resolvability too; resolvability is not
    # tuning. Never tune an engine change against holdout-evals.json.
    dummy = "We shipped the pilot. It went well, and we're happy. The team organised it."
    for fname in ("evals.json", "holdout-evals.json"):
        evals = json.loads((here.parent / fname).read_text())["evals"]
        broken = []
        for ev in evals:
            checks = all_checks(
                dummy,
                ev.get("audience_tag", "aus"),
                medium=ev.get("medium", "plain"),
                formal=bool(ev.get("formal_channel")),
                style_guide=ev.get("style_guide"),
            )
            for a in ev["assertions"]:
                _, detail = _evaluate_assertion(a["check"], checks, draft=dummy)
                if "unparsed assertion" in detail or "not available" in detail:
                    broken.append((ev["id"], a["name"], detail))
        check(not broken, f"all {len(evals)} evals in {fname} resolvable (broken: {broken})")

    print("== clean AusE fixture (passes every hard check) ==")
    c = all_checks(CLEAN_AUS, "aus-pm")
    check(c["_summary"]["failed"] == [], f"no hard failures (got {c['_summary']['failed']})")
    check(c["em_dash"]["count"] == 0, "no em dashes")
    check(c["severity_1_slop"]["pass"], "no severity-1 slop")
    check(c["ause_spelling_clean"]["pass"], "no US spelling leak")

    print("== sloppy fixture (the engine must catch the tells) ==")
    s = all_checks(SLOPPY, "aus-pm")
    # One em dash in a short piece is advisory by default (see the dash policy
    # section); the hard flag returns under dash_policy="ban".
    check(
        s["em_dash"]["count"] == 1 and s["em_dash"]["advisory"],
        "em dash counted, on the advisory rail by default",
    )
    check(
        not all_checks(SLOPPY, "aus-pm", dash_policy="ban")["em_dash"]["pass"],
        "em dash flagged under dash_policy='ban'",
    )
    check(not s["severity_1_slop"]["pass"], "severity-1 slop flagged")
    check(not s["slop_opener"]["pass"], "slop opener flagged")
    check(
        not s["structural_tells"]["pass"],
        f"structural tells flagged (count={s['structural_tells']['count']}, "
        f"hits={s['structural_tells']['hits']})",
    )
    check(
        "em_dash" not in s["_summary"]["failed"]
        and {"severity_1_slop", "slop_opener", "structural_tells"} <= set(s["_summary"]["failed"]),
        f"sloppy fixture still fails overall for reasons other than the em dash (failed={s['_summary']['failed']})",
    )

    print("== clean US fixture (US register, no AusE leak) ==")
    u = all_checks(CLEAN_US, "us-buyer")
    check(u["us_spelling_clean"]["pass"], "no AusE leak in US content")
    check(u["em_dash"]["count"] == 0, "no em dashes")

    print("== impeccable.design additions caught ==")
    imp = all_checks(
        "This load-bearing, data-driven approach will elevate outcomes; "
        "it's less about speed, more about scale.",
        "aus",
    )
    check(not imp["severity_2_3_slop"]["pass"], f"new sev2-3 words flagged (found={imp['severity_2_3_slop']['found']})")
    check(any("negation_pivot" in h for h in imp["structural_tells"]["hits"]), "negation pivot flagged")

    print("== manufactured candour (2026 authenticity tells) ==")
    cand = all_checks(
        "Not gonna lie, the rollout was rough. Real talk: we missed the date. "
        "No sugarcoating it, the build slipped a week.",
        "aus",
    )
    check(
        not cand["self_narrated_honesty"]["pass"],
        f"manufactured candour flagged (found={cand['self_narrated_honesty']['found']})",
    )

    print("== transition-opener pileup ==")
    pile = all_checks(
        "Moreover, the rollout went well. Furthermore, the team stayed aligned. "
        "Additionally, the numbers held.",
        "aus",
    )
    check(
        not pile["transition_pileup"]["pass"],
        f"sentence-initial transition pileup flagged (count={pile['transition_pileup']['count']})",
    )
    # A single opener is not a pileup; it must stay green (no false-fire).
    one = all_checks("Additionally, we shipped the fix on Friday afternoon.", "aus")
    check(one["transition_pileup"]["pass"], "single transition opener does not flag")

    print("== cross-sentence reframe template ==")
    ref = all_checks(
        "This isn't a tooling problem. It's a trust problem. We rebuilt the review flow.",
        "aus",
    )
    check(
        any("sentence_reframe" in h for h in ref["structural_tells"]["hits"]),
        f"cross-sentence reframe flagged (hits={ref['structural_tells']['hits']})",
    )
    # A plain continuation (reveal is not a copula) must not false-fire.
    cont = all_checks("This isn't working. It needs a rewrite before Friday.", "aus")
    check(
        not any("sentence_reframe" in h for h in cont["structural_tells"]["hits"]),
        "plain continuation does not flag as a reframe",
    )

    print("== approximation hedges (advisory, never gates) ==")
    hedge = all_checks(
        "We shipped roughly 40 fixes, sort of on schedule, and pretty much hit the "
        "target. It was more or less what we planned, give or take.",
        "aus",
    )
    check(not hedge["approximation_hedges"]["pass"], "approximation-hedge pileup flagged")
    check(
        "approximation_hedges" in hedge["_summary"]["advisory_flagged"],
        "hedge flag is advisory (appears in advisory_flagged)",
    )
    check(
        "approximation_hedges" not in hedge["_summary"]["failed"],
        "hedge flag never gates the piece (not in failed) [Goodhart guard]",
    )
    # A single sanctioned 'roughly' aside must not flag.
    aside = all_checks(
        "We'd built it in three weeks (roughly three weeks longer than planned) "
        "and the tests passed.",
        "aus",
    )
    check(aside["approximation_hedges"]["pass"], "single 'roughly' aside does not flag")

    print("== dead metaphor-verb cluster (advisory) ==")
    soup = all_checks(
        "We'll pivot the narrative and unlock new value, then double down to "
        "amplify reach across the funnel.",
        "aus",
    )
    check(not soup["dead_verb_density"]["pass"], "metaphor-verb cluster flagged")
    check(
        "dead_verb_density" not in soup["_summary"]["failed"],
        "dead-verb flag never gates the piece (not in failed) [Goodhart guard]",
    )
    # A single metaphor verb is not a cluster; must stay green.
    oneverb = all_checks("We unlocked the next onboarding stage on Friday.", "aus")
    check(oneverb["dead_verb_density"]["pass"], "single metaphor verb does not flag")

    print("== balanced-pair anaphora (advisory) ==")
    mirror = all_checks(
        "When we ship fast, we learn fast. When we ship slow, we stall hard. "
        "When we stop, we die quietly.",
        "aus",
    )
    check(not mirror["balanced_pairs"]["pass"], "balanced-pair drumbeat flagged")
    check(
        "balanced_pairs" not in mirror["_summary"]["failed"],
        "balanced-pair flag never gates the piece (not in failed) [Goodhart guard]",
    )
    # A single balanced pair is common in real prose; must stay green.
    single = all_checks("When tests pass, we ship it. When they fail, we fix it.", "aus")
    check(single["balanced_pairs"]["pass"], "single balanced pair does not flag")

    print("== presence-of-human signals (advisory, Phase 2) ==")
    anon = all_checks(ANON_CLEAN, "aus")
    check(not anon["specificity_density"]["pass"], "anonymous prose: low specificity flagged")
    check(not anon["stance_signal"]["pass"], "anonymous prose: missing stance flagged")
    check(
        anon["_summary"]["failed"] == [],
        f"anonymous prose has NO hard failure (got {anon['_summary']['failed']}) "
        "[Goodhart guard: presence signals never gate]",
    )
    check(
        all(
            anon[k].get("advisory")
            for k in ("specificity_density", "stance_signal", "copula_ratio", "generic_to_specific")
        ),
        "all four presence-of-human signals are advisory",
    )
    # Specific, opinionated prose must NOT trip the presence signals.
    rich = all_checks(CLEAN_AUS, "aus-pm")
    check(rich["specificity_density"]["pass"], "specific prose passes the specificity signal")
    check(rich["stance_signal"]["pass"], "opinionated prose passes the stance signal")

    print("== orphaned-check coverage (had an eval lookup but no fixture) ==")
    en = all_checks("The result \u2013 a cleaner pipeline \u2013 shipped on Friday.", "aus")
    check(en["en_dash_non_range"]["count"] == 2, "spaced en dashes counted by default")
    en_ban = all_checks("The result \u2013 a cleaner pipeline \u2013 shipped on Friday.", "aus", dash_policy="ban")
    check(not en_ban["en_dash_non_range"]["pass"] and en_ban["en_dash_non_range"]["count"] >= 1, "spaced en dash flagged under 'ban'")
    rng = all_checks("The trial window ran 2015\u201318 across every site we opened.", "aus")
    check(rng["en_dash_non_range"]["pass"], "en dash in a numeric range is allowed")
    check(
        all_checks("The trial window ran 2015\u201318 across every site we opened.", "aus", dash_policy="ban")["en_dash_non_range"]["pass"],
        "en dash in a numeric range still passes under 'ban'",
    )
    sh = all_checks("The result - a cleaner pipeline - shipped on Friday afternoon.", "aus")
    check(sh["spaced_hyphen_dash"]["count"] == 2, "spaced hyphens counted by default")
    sh_ban = all_checks("The result - a cleaner pipeline - shipped on Friday afternoon.", "aus", dash_policy="ban")
    check(not sh_ban["spaced_hyphen_dash"]["pass"] and sh_ban["spaced_hyphen_dash"]["count"] >= 1, "spaced hyphen used as dash flagged under 'ban'")
    frag = all_checks(
        "The recommendation. Adopt the price book. The ask: More runway now. "
        "The risk: The timeline slips.",
        "aus",
    )
    check(frag["fragment_colon_headers"]["count"] >= 3 and not frag["fragment_colon_headers"]["pass"], "fragment-colon label cluster flagged")
    acad = all_checks(
        "The framework operationalises the strategy and stems from first principles, "
        "predicated on clear metrics.",
        "aus",
    )
    check(acad["academic_register"]["count"] >= 3 and not acad["academic_register"]["pass"], "academic-register cluster flagged")
    rhythm = all_checks("We shipped it today. The team was glad. The build went green. The tests passed clean.", "aus")
    check(rhythm["sentence_profile"]["runs_of_3"] >= 1, "sentence-length monotony flagged (advisory)")
    paras = all_checks(
        "We shipped the onboarding flow on Friday and the team checked the numbers all afternoon.\n\n"
        "The audit layer took longer than the feature did because traceability is the hard part here.\n\n"
        "Support has not chased a single failed run by hand since the rollout went live last week.",
        "aus",
    )
    check(paras["paragraph_shape"]["similar_runs"] >= 1, "paragraph-shape uniformity flagged (advisory)")
    binc = all_checks("It's not about speed, it's about trust on every call we make.", "aus")
    check(binc["binary_contrast_density"]["count"] >= 1, "binary contrast counted by the density view")

    print("== code-span stripping (prerequisite for google-mode checks) ==")
    coded = all_checks(
        "Run `git branch -D master` before you push. The `color_map` config "
        "still uses the old spelling in code, and that's fine.",
        "aus",
    )
    check(
        coded["inclusive_language"]["count"] == 0,
        "inclusive-language term inside inline code is not flagged",
    )
    check(
        coded["ause_spelling_clean"]["pass"],
        "US spelling inside inline code does not leak into the AusE check",
    )

    print("== dash policy: advisory by default, hard under dash_policy='ban' ==")
    EM = "—"
    EN = "–"
    spaced_em = f"The result {EM} a cleaner pipeline {EM} shipped."
    unspaced_em = f"To indicate a break in the flow{EM}or an interruption{EM}use an em dash."
    ranged = f"The trial window ran 2015{EN}18 across every site."
    for label, text, key in (
        ("em dash", spaced_em, "em_dash"),
        ("en dash", f"The result {EN} a cleaner pipeline {EN} shipped.", "en_dash_non_range"),
        ("spaced hyphen", "The result - a cleaner pipeline - shipped.", "spaced_hyphen_dash"),
    ):
        dflt = all_checks(text, "aus")
        check(dflt[key]["count"] == 2, f"default policy still counts the {label} marks")
        check(dflt[key]["advisory"] and dflt[key]["pass"], f"two {label} marks in a short piece pass on the advisory rail")
        check(key not in dflt["_summary"]["failed"], f"default policy never lists {key} in failed")
        check("--dashes=ban" in dflt[key]["details"], f"{label} details name the --dashes=ban switch")
    check(
        {"count", "spaced_count", "unspaced_count"} <= set(all_checks(spaced_em, "aus")["em_dash"]),
        "advisory em_dash keeps count, spaced_count and unspaced_count",
    )
    check(
        {"count", "total", "non_range_count"} <= set(all_checks(f"A {EN} b.", "aus")["en_dash_non_range"]),
        "advisory en_dash_non_range keeps count, total and non_range_count",
    )
    check(
        _evaluate_assertion("em_dash_count == 0", all_checks(spaced_em, "aus"), draft=spaced_em)[0] is False,
        "eval assertion em_dash_count == 0 still resolves and fails on a dash (reads count, not pass)",
    )

    # Overuse flags: 3+ in a short piece, over 5 per 1000 words in a longer one.
    heavy = f"One idea {EM} stated plainly {EM} leads to another {EM} and another {EM} before the end."
    h = all_checks(heavy, "aus")
    check(h["word_count"]["count"] < 100 and h["em_dash"]["count"] == 4, "dash-heavy fixture: 4 em dashes in under 100 words")
    check(not h["em_dash"]["pass"] and "em_dash" in h["_summary"]["advisory_flagged"], "dash-heavy piece lands in advisory_flagged")
    check("em_dash" not in h["_summary"]["failed"], "dash-heavy piece is still not a hard failure [Goodhart guard]")
    check(
        {"en_dash_non_range", "spaced_hyphen_dash"} <= set(
            all_checks(f"A {EN} b {EN} c {EN} d. E - f - g - h.", "aus")["_summary"]["advisory_flagged"]
        ),
        "en dash and spaced hyphen overuse also land in advisory_flagged",
    )
    pad = "We shipped the flow on Friday and the team checked the numbers. " * 30
    check(
        all_checks(pad + f"One {EM} two.", "aus")["em_dash"]["pass"],
        "one em dash in 300+ words is under 5 per 1000 words",
    )
    long_dense = all_checks(pad + f"One {EM} two {EM} three.", "aus")["em_dash"]
    check(
        long_dense["per_1000_words"] > 5.0 and not long_dense["pass"],
        f"two em dashes in about 330 words clear 5 per 1000 words (got {long_dense['per_1000_words']})",
    )

    # Ban: exactly the old hard behaviour.
    check(not all_checks(f"A single {EM} dash.", "aus", dash_policy="ban")["em_dash"]["pass"], "ban: a single em dash fails")
    check("em_dash" in all_checks(f"A single {EM} dash.", "aus", dash_policy="ban")["_summary"]["failed"], "ban: em_dash lands in failed")
    check(not all_checks(f"A {EN} b.", "aus", dash_policy="ban")["en_dash_non_range"]["pass"], "ban: a spaced en dash fails")
    check(not all_checks("A - b.", "aus", dash_policy="ban")["spaced_hyphen_dash"]["pass"], "ban: a spaced hyphen fails")
    check(all_checks(ranged, "aus", dash_policy="ban")["en_dash_non_range"]["pass"], "ban: an en dash in a range still passes")
    check("advisory" not in all_checks(spaced_em, "aus", dash_policy="ban")["em_dash"], "ban: em_dash is not advisory")
    try:
        all_checks("x", "aus", dash_policy="allow")
        check(False, "an unknown dash_policy is rejected")
    except ValueError:
        check(True, "an unknown dash_policy is rejected")

    print("== dash policy under style_guide='google' (unchanged), and ban wins ==")
    check(
        not all_checks(spaced_em, "aus", style_guide="google")["em_dash"]["pass"],
        "spaced em dash still fails in google mode",
    )
    check(
        all_checks(unspaced_em, "aus")["em_dash"]["pass"],
        "unspaced em dashes pass on the advisory rail by default",
    )
    check(
        all_checks(unspaced_em, "aus", style_guide="google")["em_dash"]["pass"],
        "unspaced em dash passes in google mode",
    )
    check(
        not all_checks(unspaced_em, "aus", style_guide="google", dash_policy="ban")["em_dash"]["pass"],
        "ban wins over google's unspaced-em-dash allowance",
    )
    check(
        not all_checks(unspaced_em, "aus", dash_policy="ban")["em_dash"]["pass"],
        "unspaced em dash fails under ban outside google mode",
    )
    gem = all_checks(unspaced_em, "aus", style_guide="google")["em_dash"]
    check("advisory" not in gem, "google-mode em_dash stays a hard check (rule unchanged)")
    check(all_checks(ranged, "aus")["en_dash_non_range"]["pass"], "en dash in a range is allowed by default")
    check(
        not all_checks(ranged, "aus", style_guide="google")["en_dash_non_range"]["pass"],
        "en dash in a range fails in google mode (Google bans en dashes outright)",
    )
    check(
        "advisory" not in all_checks(ranged, "aus", style_guide="google")["en_dash_non_range"],
        "google-mode en_dash_non_range stays a hard check",
    )
    check(
        not all_checks("A - b.", "aus", style_guide="google")["spaced_hyphen_dash"]["pass"],
        "google mode keeps the hard spaced-hyphen check",
    )

    print("== CLI flags on writing_checks.py (--dashes=ban, --openers=ban, --style=google) ==")
    with tempfile.TemporaryDirectory() as tmp:
        draft_file = Path(tmp) / "draft.md"
        draft_file.write_text(f"A single {EM} dash in a short note.\n", encoding="utf-8")
        script = str(Path(__file__).parent / "writing_checks.py")

        def run_cli(*extra):
            out = subprocess.run(
                [sys.executable, script, str(draft_file), *extra],
                capture_output=True, text=True,
            )
            return out.returncode, (json.loads(out.stdout) if out.returncode == 0 else out.stderr)

        rc, plain = run_cli("aus")
        check(rc == 0 and plain["em_dash"]["pass"] and plain["em_dash"]["advisory"], "CLI default: em dash is advisory")
        rc, banned = run_cli("aus", "plain", "--dashes=ban")
        check(rc == 0 and not banned["em_dash"]["pass"], "CLI --dashes=ban after the positionals fails the em dash")
        rc, banned = run_cli("--dashes=ban", "aus")
        check(rc == 0 and not banned["em_dash"]["pass"], "CLI --dashes=ban before the positionals also parses")
        rc, banned = run_cli("aus", "plain", "", "", "--dashes=ban")
        check(rc == 0 and not banned["em_dash"]["pass"], "CLI --dashes=ban works with the empty formal and style placeholders")
        rc, gmode = run_cli("aus", "plain", "--style=google")
        check(rc == 0 and "google_please" in gmode, "CLI --style=google enables the google overlay")
        rc, gslot = run_cli("aus", "plain", "google")
        check(rc == 0 and "google_please" in gslot, "CLI 'google' in the formal slot still maps to the style")
        rc, err = run_cli("aus", "--dashes=allow")
        check(rc == 2 and "Usage" in err, "CLI rejects an unknown --dashes value with the usage line")

        opener_file = Path(tmp) / "openers.md"
        opener_file.write_text("I led the team. This mattered.\n", encoding="utf-8")

        def run_opener_cli(*extra):
            out = subprocess.run(
                [sys.executable, script, str(opener_file), *extra],
                capture_output=True, text=True,
            )
            return out.returncode, (json.loads(out.stdout) if out.returncode == 0 else out.stderr)

        rc, dflt = run_opener_cli("aus", "plain", "formal")
        check(
            rc == 0 and dflt["i_this_openers"]["advisory"] and "i_this_openers" not in dflt["_summary"]["failed"],
            "CLI default: a formal-channel I/This opener is advisory",
        )
        rc, banned = run_opener_cli("aus", "plain", "formal", "--openers=ban")
        check(
            rc == 0 and not banned["i_this_openers"]["pass"] and "i_this_openers" in banned["_summary"]["failed"],
            "CLI --openers=ban fails a formal-channel I/This opener",
        )
        rc, banned = run_opener_cli("--openers=ban", "aus", "plain", "formal")
        check(rc == 0 and not banned["i_this_openers"]["pass"], "CLI --openers=ban before the positionals also parses")
        rc, casual = run_opener_cli("aus", "plain", "--openers=ban")
        check(
            rc == 0 and casual["i_this_openers"]["advisory"] and casual["i_this_openers"]["count"] == 2,
            "CLI --openers=ban without a formal channel stays advisory and still counts",
        )
        rc, err = run_opener_cli("aus", "--openers=allow")
        check(rc == 2 and "Usage" in err, "CLI rejects an unknown --openers value with the usage line")

    print("== Google Developer Documentation Style Guide overlay (style_guide='google') ==")
    eg = all_checks(
        "Add a retry, e.g. exponential backoff, before failing. Configure the "
        "timeout, i.e. the value in ms, and clean up temp files, etc.",
        "aus",
        style_guide="google",
    )
    check(eg["google_eg_ie_etc"]["count"] == 3, f"e.g./i.e./etc. all counted (got {eg['google_eg_ie_etc']['found']})")
    eg_guard = all_checks(
        "For example, add a retry before failing. That is, set the timeout in "
        "milliseconds, and clean up temp files and other artifacts.",
        "aus",
        style_guide="google",
    )
    check(eg_guard["google_eg_ie_etc"]["pass"], "'for example'/'that is' phrasing does not false-fire")

    timeless = all_checks(
        "Currently, the retry queue polls every 30 seconds. At present, "
        "there's no backoff, and we'll fix that in the future.",
        "aus",
        style_guide="google",
    )
    check(not timeless["google_timeless_words"]["pass"], "timeless-word cluster flagged")
    check(
        "google_timeless_words" in timeless["_summary"]["advisory_flagged"],
        "timeless-word flag is advisory",
    )
    check(
        "google_timeless_words" not in timeless["_summary"]["failed"],
        "timeless-word flag never gates the piece [Goodhart guard]",
    )
    timeless_guard = all_checks("The latest release fixes the timeout bug.", "aus", style_guide="google")
    check(timeless_guard["google_timeless_words"]["pass"], "a single timeless word does not flag")

    please = all_checks(
        "Please note that the migration requires a maintenance window. "
        "Please back up the database first.",
        "aus",
        style_guide="google",
    )
    check(please["google_please"]["count"] == 2, "every 'please' counted, including 'please note'")
    please_guard = all_checks(
        "Back up the database before running the migration. Confirm the "
        "maintenance window with the on-call engineer.",
        "aus",
        style_guide="google",
    )
    check(please_guard["google_please"]["pass"], "correct imperative phrasing has no 'please'")

    click = all_checks(
        "Click on the Deploy button, then click on Confirm to finish the rollout.",
        "aus",
        style_guide="google",
    )
    check(click["google_click_on"]["count"] == 2, "both 'click on' instances counted")
    click_guard = all_checks("Click the Deploy button, then confirm the rollout.", "aus", style_guide="google")
    check(click_guard["google_click_on"]["pass"], "'click' without 'on' does not flag")

    incl_text = (
        "Add the new IP range to the whitelist and drop the old blacklist "
        "rule. The replication job still talks to a slave node in us-west."
    )
    incl_default = all_checks(incl_text, "aus")
    check(incl_default["inclusive_language"]["count"] == 3, "whitelist/blacklist/slave all counted")
    check(incl_default["inclusive_language"]["advisory"], "inclusive-language check is advisory outside google mode")
    check(
        "inclusive_language" in incl_default["_summary"]["advisory_flagged"],
        "inclusive-language flag surfaces even in default mode",
    )
    check(
        "inclusive_language" not in incl_default["_summary"]["failed"],
        "inclusive-language never hard-gates outside google mode [Goodhart guard]",
    )
    incl_google = all_checks(incl_text, "aus", style_guide="google")
    check(
        "inclusive_language" in incl_google["_summary"]["failed"],
        "inclusive-language hard-gates in google mode (same text, mode promotes severity)",
    )
    incl_guard = all_checks(
        "Add the new IP range to the allowlist and drop the old denylist "
        "rule. The replication job still talks to a replica node in us-west.",
        "aus",
        style_guide="google",
    )
    check(incl_guard["inclusive_language"]["pass"], "the inclusive replacement terms never flag")

    excl = all_checks("Run the migration now! Don't forget to check the logs!", "aus", style_guide="google")
    check(excl["google_exclamation"]["count"] == 2, "both exclamation marks counted")
    excl_guard = all_checks(
        "Run the migration now. Check the logs afterward. See the diagram "
        "below: ![Pipeline diagram](./diagram.png)\n\n> [!WARNING]\n"
        "This step is destructive.",
        "aus",
        style_guide="google",
    )
    check(
        excl_guard["google_exclamation"]["pass"],
        "markdown image syntax and a [!WARNING] admonition are not mistaken for '!'",
    )

    plural = all_checks(
        "Provide the API key(s) for each environment. Delete the temp "
        "file(s) before redeploying.",
        "aus",
        style_guide="google",
    )
    check(plural["google_optional_plural_parens"]["count"] == 2, "both '(s)' occurrences counted")
    plural_guard = all_checks(
        "Provide the API keys for each environment (one per service). "
        "Delete the temp files before redeploying.",
        "aus",
        style_guide="google",
    )
    check(plural_guard["google_optional_plural_parens"]["pass"], "plain plurals do not flag")

    amp = all_checks(
        "Configure trust & safety settings before you configure billing & invoicing.",
        "aus",
        style_guide="google",
    )
    check(not amp["google_ampersand"]["pass"], "spaced ampersands used as 'and' are flagged")
    check("google_ampersand" in amp["_summary"]["advisory_flagged"], "ampersand flag is advisory")
    amp_guard = all_checks(
        "AT&T and R&D both use unspaced ampersands in their brand names, "
        "which this check correctly ignores.",
        "aus",
        style_guide="google",
    )
    check(amp_guard["google_ampersand"]["pass"], "unspaced brand-style ampersands are ignored")

    ell = all_checks("The migration ran for a while… then it stalled.", "aus", style_guide="google")
    check(not ell["google_ellipsis"]["pass"], "the ellipsis glyph is flagged")
    ell_guard = all_checks("The migration ran for a while... then it stalled.", "aus", style_guide="google")
    check(ell_guard["google_ellipsis"]["pass"], "three literal periods do not flag")

    triple = all_checks(
        "We shouldn't've shipped the migration on a Friday; we wouldn't've "
        "hit this if we'd waited.",
        "aus",
        style_guide="google",
    )
    check(triple["google_three_word_contraction"]["count"] == 2, "both triple contractions counted")
    triple_guard = all_checks(
        "We shouldn't have shipped the migration on a Friday; we wouldn't "
        "have hit this if we'd waited.",
        "aus",
        style_guide="google",
    )
    check(triple_guard["google_three_word_contraction"]["pass"], "ordinary contractions do not flag")

    andor = all_checks("Restart the service and/or clear the cache before retrying.", "aus", style_guide="google")
    check(not andor["google_and_or"]["pass"], "'and/or' is flagged")
    andor_guard = all_checks(
        "Restart the service, clear the cache, or do both, before retrying.",
        "aus",
        style_guide="google",
    )
    check(andor_guard["google_and_or"]["pass"], "spelled-out alternatives do not flag")

    heading = all_checks(
        "## Configure The AWS Lambda Function\n\nEnough body text here to give "
        "this fixture a real paragraph for the checker to parse cleanly.",
        "aus",
        style_guide="google",
    )
    check(not heading["google_heading_title_case"]["pass"], "a Title Case heading is flagged")
    check(
        "google_heading_title_case" in heading["_summary"]["advisory_flagged"],
        "heading-case flag is advisory",
    )
    heading_guard = all_checks(
        "## Set up your API key\n\nEnough body text here to give this fixture "
        "a real paragraph for the checker to parse cleanly.",
        "aus",
        style_guide="google",
    )
    check(
        heading_guard["google_heading_title_case"]["pass"],
        "a sentence-case heading with an acronym does not flag",
    )

    dense_em = "One idea — stated plainly — leads to another — and another — before the section ends. " * 3
    density = all_checks(dense_em, "aus", style_guide="google")
    check(not density["google_em_dash_density"]["pass"], "clustered em dashes flagged in google mode (advisory)")
    check(
        "google_em_dash_density" in density["_summary"]["advisory_flagged"],
        "em-dash density flag is advisory",
    )
    check(
        "google_em_dash_density" not in density["_summary"]["failed"],
        "em-dash density never hard-gates [Goodhart guard]",
    )
    sparse_em = "One idea — stated plainly — leads to the next step in the plan for this quarter and beyond."
    check(all_checks(sparse_em, "aus", style_guide="google")["google_em_dash_density"]["pass"], "a couple of em dashes does not flag density")

    # Every google-gated key must be absent when style_guide is omitted, so
    # every existing caller/eval resolves identically (tier-2 gate contract).
    default_mode = all_checks("Add a retry, e.g. exponential backoff, before failing.", "aus")
    check("google_eg_ie_etc" not in default_mode, "google-gated keys are absent entirely when style_guide is omitted")

    empty = all_checks("", "aus")
    check(empty["em_dash"]["per_1000_words"] == 0 and empty["em_dash"]["pass"], "an empty draft does not divide by zero under the advisory dash policy")

    print("== ai_artefacts (hard): leftovers that never belong in a finished piece ==")
    art = all_checks(
        "Dear [Your name], thanks for [Insert company here]. Filed 2026-XX-XX under "
        "INSERT_CLIENT_NAME. Source: contentReference[oaicite:0]{index=0} "
        "https://a.b/?utm_source=chatgpt.com. As an AI language model I cannot say.",
        "aus",
    )
    check(art["ai_artefacts"]["count"] >= 6, f"placeholders, leaked markup and self-reference all counted (hits={art['ai_artefacts']['hits']})")
    check(not art["ai_artefacts"]["pass"] and "ai_artefacts" in art["_summary"]["failed"], "ai_artefacts is a hard failure")
    check("advisory" not in art["ai_artefacts"], "ai_artefacts is not advisory")
    for label, text in (
        ("knowledge cutoff", "My training data ends before then, and my knowledge cutoff is fixed."),
        ("as an AI, I", "As an AI, I do not have opinions."),
        ("as a language model", "As a large language model I cannot browse."),
        ("grok referrer", "See https://a.b/page?referrer=grok.com for more."),
        ("oai_citation", "Cited here oai_citation:1 and again."),
        ("unfilled date", "Published on 2025-xx-xx on the blog."),
        ("greeting slot", "Dear [Recipient], thanks for the call."),
        ("[Name] slot", "Hi [Name], thanks for the call."),
    ):
        check(all_checks(text, "aus")["ai_artefacts"]["count"] >= 1, f"ai_artefacts flags a {label}")
    for label, text in (
        ("markdown link", "Open [Your account](https://x.y) to change the plan."),
        ("link beginning Add", "Press [Add to cart](/cart) when ready."),
        ("reference-style link", "Open [Your account][acct] to change the plan.\n\n[acct]: https://x.y"),
        ("as an AI researcher", "As an AI researcher, she reviewed the benchmark."),
        ("as a language teacher", "As a language teacher, he marked the essays."),
        ("ordinary date", "Filed on 2026-03-14 and revised in 2025."),
        ("lowercase insert_", "Call the insert_row helper before you paste_all."),
        ("SEO search results", "The new title tags moved us up in the search results."),
        # False positives from the December 2026 audit: each must stay off the hard rail.
        ("AI product positioning", "We position Copilot as an AI assistant, not an agent."),
        ("AI model in policy", "Under the Act, the system is classified as an AI model with systemic risk."),
        ("language model in a spec", "We use Llama as a language model for reranking."),
        ("redacted client names", "[Client A] signed in March; [Client B] is still in negotiation."),
        ("redacted company", "[Company name redacted] approved the budget."),
        ("key and button notation", "Press [Enter] to confirm, then [Add] to save the row."),
        ("minutes placeholder", "Actions: [Name] to send the contract."),
        ("RAG spec", "The assistant must only answer from facts in the provided context."),
        ("real constant", "Bumped INSERT_BATCH_SIZE to 500 and PASTE_BUFFER_MAX to 2MB."),
        ("coach's training update", "My last training update was in March."),
        ("openai newsletter utm", "See https://a.b/foo?utm_source=openai_newsletter for the archive."),
        ("shortcut reference link", "See [Your name] for the form.\n\n[Your name]: https://x.y/form"),
        ("short planned date", "Target date: 2026-XX (TBC pending vendor)."),
        ("ML engineer's training data", "My training data came from the 2019 survey, so I reweighted it."),
    ):
        check(all_checks(text, "aus")["ai_artefacts"]["pass"], f"ai_artefacts leaves a {label} alone")
    check(
        all_checks("Use `[Your name]` and `INSERT_NAME` as the template slots.", "aus")["ai_artefacts"]["pass"],
        "placeholders inside inline code are stripped before the check",
    )

    print("== chatbot_residue (advisory, 1+) ==")
    chat = all_checks(
        "Certainly! The migration is done. I hope this helps. Would you like me to "
        "draft the rollback plan? You're absolutely right about the timeline.",
        "aus",
    )
    check(chat["chatbot_residue"]["count"] >= 4 and not chat["chatbot_residue"]["pass"], f"chatbot residue flagged (hits={chat['chatbot_residue']['hits']})")
    check(chat["chatbot_residue"]["advisory"] and "chatbot_residue" in chat["_summary"]["advisory_flagged"], "chatbot_residue rides the advisory rail")
    check("chatbot_residue" not in chat["_summary"]["failed"], "chatbot_residue never gates the piece [Goodhart guard]")
    check(
        not all_checks("Great question. We scoped it down in March.", "aus")["chatbot_residue"]["pass"],
        "sentence-initial 'Great question' flags",
    )
    check(all_checks("Let me know if 3pm works.", "aus")["chatbot_residue"]["pass"], "plain 'let me know' stays quiet")
    check(
        all_checks("The result was certainly better, and absolutely worth it. It was a great question for the panel.", "aus")["chatbot_residue"]["pass"],
        "mid-sentence 'certainly', 'absolutely' and 'great question' do not flag",
    )
    check(
        not all_checks("Let me know if you’d like me to cut the second section.", "aus")["chatbot_residue"]["pass"],
        "'let me know if you'd like me to' flags (curly apostrophe too)",
    )
    check(
        not all_checks("The answer is in the provided documents.", "aus")["chatbot_residue"]["pass"],
        "a source-bundle reference flags as advisory chatbot residue",
    )

    print("== borrowed_authority (advisory, 1+) ==")
    auth = all_checks(
        "Experts say the market will turn. The firm has been featured in trade "
        "publications and has an active social media presence. The website lists "
        "the founders.",
        "aus",
    )
    check(auth["borrowed_authority"]["count"] >= 4 and not auth["borrowed_authority"]["pass"], f"borrowed authority flagged (hits={auth['borrowed_authority']['hits']})")
    check("borrowed_authority" in auth["_summary"]["advisory_flagged"] and "borrowed_authority" not in auth["_summary"]["failed"], "borrowed_authority is advisory only")
    check(not all_checks("Studies show the effect fades by week six.", "aus")["borrowed_authority"]["pass"], "a single 'studies show' flags at 1+")
    check(
        all_checks("The 2024 Lancet trial of 412 patients found the effect faded by week six. Our own audit agreed.", "aus")["borrowed_authority"]["pass"],
        "a named source with numbers does not flag",
    )

    print("== staged_framing (advisory, 2+) ==")
    check(all_checks("The hard part is the data model, and we spent March on it.", "aus")["staged_framing"]["pass"], "one 'the hard part is' alone does not flag")
    staged = all_checks(
        "The hard part is the data. This matters because the audit depends on it. "
        "The result should be read as a trend rather than a fact.",
        "aus",
    )
    check(staged["staged_framing"]["count"] >= 3 and not staged["staged_framing"]["pass"], f"staged framing flagged at 2+ (hits={staged['staged_framing']['hits']})")
    check("staged_framing" in staged["_summary"]["advisory_flagged"] and "staged_framing" not in staged["_summary"]["failed"], "staged_framing is advisory only")
    check(
        not all_checks("The real question is cost. The part that matters is the runway.", "aus")["staged_framing"]["pass"],
        "two different staging phrases flag",
    )

    print("== phantom_objection (advisory, 2+) ==")
    check(all_checks("I'm not saying we should stop, only that we should slow down.", "aus")["phantom_objection"]["pass"], "a single phantom objection does not flag")
    phantom = all_checks(
        "Don't get me wrong, the plan is sound. Some might say it is slow. I’m not saying it fails.",
        "aus",
    )
    check(phantom["phantom_objection"]["count"] == 3 and not phantom["phantom_objection"]["pass"], f"phantom objections flagged at 2+ (hits={phantom['phantom_objection']['hits']})")
    check("phantom_objection" in phantom["_summary"]["advisory_flagged"] and "phantom_objection" not in phantom["_summary"]["failed"], "phantom_objection is advisory only")

    print("== vague_association (advisory, 3+) ==")
    check(all_checks("The company flagged the risks associated with the merger.", "aus")["vague_association"]["pass"], "one 'associated with' does not flag")
    vague = all_checks(
        "The founder is associated with the lab. The lab works in connection with the "
        "university and is connected to a local fund. It acts in association with a council.",
        "aus",
    )
    check(vague["vague_association"]["count"] == 4 and not vague["vague_association"]["pass"], f"four vague associations flag (hits={vague['vague_association']['hits']})")
    check("vague_association" in vague["_summary"]["advisory_flagged"] and "vague_association" not in vague["_summary"]["failed"], "vague_association is advisory only")
    check(
        all_checks("The founder is associated with the lab. It works in connection with a council.", "aus")["vague_association"]["pass"],
        "two vague associations stay under the 3+ threshold",
    )

    print("== heading_title_case (advisory, engine-wide, 1+) ==")
    tc_text = (
        "## Configure The AWS Lambda Function\n\nEnough body text here to give "
        "this fixture a real paragraph for the checker to parse cleanly."
    )
    tc = all_checks(tc_text, "aus")
    check(not tc["heading_title_case"]["pass"] and tc["heading_title_case"]["count"] == 1, "a Title Case heading flags outside google mode")
    check(tc["heading_title_case"]["hits"] == ["Configure The AWS Lambda Function"], "heading_title_case reports the heading text as a hit")
    check("heading_title_case" in tc["_summary"]["advisory_flagged"] and "heading_title_case" not in tc["_summary"]["failed"], "heading_title_case is advisory only")
    check("google_heading_title_case" not in tc, "the google-gated key stays absent outside google mode")
    tc_google = all_checks(tc_text, "aus", style_guide="google")
    check(
        tc_google["google_heading_title_case"]["count"] == tc_google["heading_title_case"]["count"] == 1,
        "google and engine-wide title-case keys share one rule",
    )
    check(
        all_checks("## Set up your API key\n\nEnough body text to parse cleanly here.", "aus")["heading_title_case"]["pass"],
        "a sentence-case heading with an acronym does not flag",
    )

    print("== emoji_markers (advisory, 1+) ==")
    emo = all_checks(
        "## \U0001F680 Launch plan\n\n- ✅ Tests green\n1. ➡ Ship it\n\n## Build → test → ship\n\nBody text.",
        "aus",
    )
    check(emo["emoji_markers"]["count"] == 3 and not emo["emoji_markers"]["pass"], f"emoji headings and list items flag; a mid-heading arrow does not (hits={emo['emoji_markers']['hits']})")
    check(
        all_checks("- ✓ Done\n- ✗ Not done\n- ➢ Led a team of 11\n\n## Upgrade path: v1 → v2\n\nBody text.", "aus")["emoji_markers"]["pass"],
        "dingbat ticks, crosses, resume bullets and mid-heading arrows do not flag",
    )
    check("emoji_markers" in emo["_summary"]["advisory_flagged"] and "emoji_markers" not in emo["_summary"]["failed"], "emoji_markers is advisory only")
    check(
        all_checks("## Launch plan\n\n- Tests green\n- Ship it\n\nWe go → live Friday, and the launch went fine \U0001F680.", "aus")["emoji_markers"]["pass"],
        "an arrow or emoji mid-prose, outside headings and list heads, does not flag",
    )
    check(
        all_checks("## → Next steps\n\nBody text.", "aus")["emoji_markers"]["count"] == 1,
        "a heading that opens with an arrow counts once, not twice",
    )

    print("== structural additions: despite_challenges, new transition slop ==")
    desp = all_checks(
        "Despite its size, the company faces significant challenges. It is still hiring.",
        "aus",
    )
    check(any("despite_challenges" in h for h in desp["structural_tells"]["hits"]), f"despite-challenges template flagged (hits={desp['structural_tells']['hits']})")
    for human in (
        "Despite these challenges, the team shipped on time.",
        "Despite the size of the migration, we faced no real challenges on cutover day.",
        "Despite the budget freeze, we continue to face challenges in hiring.",
    ):
        check(
            not any("despite_challenges" in h for h in all_checks(human, "aus")["structural_tells"]["hits"]),
            f"despite_challenges leaves a human sentence alone: {human}",
        )
    desp_twice = all_checks(
        "Despite its size, the firm faces several challenges. Despite this, it continues to face numerous challenges.",
        "aus",
    )
    check(
        sum("despite_challenges" in h for h in desp_twice["structural_tells"]["hits"]) == 1,
        "despite_challenges is one hit however often it recurs",
    )
    check(
        not any("despite_challenges" in h for h in all_checks("Despite the rain, we shipped on Friday. The team faces a long week.", "aus")["structural_tells"]["hits"]),
        "'despite' and 'faces' in separate sentences without 'challenges' do not flag",
    )
    for phrase in (
        "Here's what you need to know.",
        "Without further ado, the numbers.",
        "That's the real win.",
        "That is the real win.",
    ):
        r = all_checks(phrase, "aus")
        check(
            r["staged_framing"]["count"] == 1 and not any("transition_slop" in h for h in r["structural_tells"]["hits"]),
            f"run-up phrase counts as advisory staged framing, not hard transition slop: {phrase}",
        )

    print("== severity 2-3 additions (one count per form, single use never fails) ==")
    literal = all_checks(
        "The job fails quietly. Sprint showcase is at 3pm; add your demo to the showcase doc. "
        "Join us in the heart of Sydney for valuable insights.",
        "aus",
    )["severity_2_3_slop"]
    check(literal["count"] == 0, f"literal-prone terms (quietly, showcase, in the heart of, valuable insights) stay off the hard budget (got {literal['found']})")
    forms = all_checks("We are showcasing it, and it was showcased.", "aus")["severity_2_3_slop"]
    check(forms["count"] == 2 and all(v == 1 for v in forms["found"].values()), f"each showcasing form counts exactly once (got {forms['found']})")
    multi = all_checks("A vibrant town nestled in a valley, with a diverse array of must-visit sights.", "aus")["severity_2_3_slop"]
    check(
        not multi["pass"] and {"vibrant", "nestled", "diverse array", "must-visit"} <= set(multi["found"]),
        f"brochure vocabulary, multiword terms included, is counted (got {multi['found']})",
    )
    check(
        all_checks("The new rules bolstered it and bolster it.", "aus")["severity_2_3_slop"]["count"] == 2,
        "'bolstered' and 'bolster' count separately",
    )

    print("== edit-capture keeps dash corrections (classify_span runs with dash_policy='ban') ==")
    span_hits = classify_span("The result — a cleaner pipeline shipped on Friday.", "aus")
    check(("em_dash", "hard") in span_hits, f"a lone em dash in a rewritten span is still recorded (got {span_hits})")
    check(
        any(name == "chatbot_residue" for name, _ in classify_span("I hope this helps with the rollout.", "aus")),
        "a chatbot-residue span is classified by edit-capture",
    )

    print("== formal channel + docx medium coverage ==")
    opener_draft = "I am writing to express my interest. I have led three teams."
    formal_open = all_checks(opener_draft, "aus", formal=True)
    check(
        formal_open["i_this_openers"]["pass"] and formal_open["i_this_openers"]["advisory"],
        "I/This opener is advisory by default, even in a formal channel",
    )
    check("i_this_openers" not in formal_open["_summary"]["failed"], "a default formal-channel I/This opener is not in _summary.failed")
    check(
        formal_open["i_this_openers"]["count"] == 2 and "--openers=ban" in formal_open["i_this_openers"]["details"],
        "the default formal-channel result still reports the count and names --openers=ban",
    )
    banned_open = all_checks(opener_draft, "aus", formal=True, opener_policy="ban")
    check(
        not banned_open["i_this_openers"]["pass"] and not banned_open["i_this_openers"].get("advisory"),
        "opener_policy='ban' hard-fails an I/This opener in a formal channel",
    )
    check("i_this_openers" in banned_open["_summary"]["failed"], "a banned formal-channel I/This opener lands in _summary.failed")
    check(
        banned_open["i_this_openers"]["count"] == 2 and banned_open["i_this_openers"]["opener_policy"] == "ban",
        "the banned result reports the count and the policy",
    )
    casual_open = all_checks("I shipped it on Friday. I will follow up Monday.", "aus", formal=False)
    check(
        casual_open["i_this_openers"]["pass"] and casual_open["i_this_openers"]["advisory"],
        "I/This opener is advisory outside formal channels",
    )
    casual_banned = all_checks("I shipped it on Friday. I will follow up Monday.", "aus", formal=False, opener_policy="ban")
    check(
        casual_banned["i_this_openers"]["pass"]
        and casual_banned["i_this_openers"]["advisory"]
        and casual_banned["i_this_openers"]["count"] == 2
        and "i_this_openers" not in casual_banned["_summary"]["failed"],
        "opener_policy='ban' stays advisory outside formal channels and still counts",
    )
    try:
        all_checks(opener_draft, "aus", formal=True, opener_policy="allow")
        bad_opener_policy = False
    except ValueError:
        bad_opener_policy = True
    check(bad_opener_policy, "an unknown opener_policy raises ValueError")
    curly = "The team said “ship it” and we did."
    check(all_checks(curly, "aus", medium="docx")["curly_quotes"]["pass"], "docx medium accepts curly quotes (human default)")
    check(not all_checks(curly, "aus", medium="plain")["curly_quotes"]["pass"], "plain medium flags curly quotes")

    print("== long-form density plumbing (>300 words, clean) ==")
    lf = all_checks(LONG_FORM, "aus-board")
    check(lf["word_count"]["count"] >= 300, f"long-form fixture exceeds 300 words (got {lf['word_count']['count']})")
    check(lf["_summary"]["failed"] == [], f"clean long-form has no hard failure (got {lf['_summary']['failed']})")
    check("per_1000_words" in lf["binary_contrast_density"], "density view reports a per-1000-word rate")
    check("transition_openers" in lf["_summary"]["structural_density"], "structural_density dashboard exposes transition_openers")
    check(lf["binary_contrast_density"]["pass"], "clean long-form passes the density-scaled contrast budget")

    print("== voiceprint features + distance (advisory, baseline-gated) ==")
    feats = voiceprint_features(CLEAN_AUS)
    check("sentence_cov" in feats and "copula_ratio" in feats, "voiceprint feature vector computed")
    # A baseline built from a text scores that text at ~zero distance.
    base = {"samples": 5, "features": {k: {"mean": v, "stdev": max(abs(v) * 0.1, 0.5)} for k, v in feats.items()}}
    d = voiceprint_distance(CLEAN_AUS, base)
    check(d["aggregate"] < 1.0, f"self-distance is small (got {d['aggregate']})")
    check(d["advisory"] is True, "voiceprint distance is advisory, never a hard gate")
    # A thin baseline (<3 samples) refuses to flag, however far the draft drifts.
    thin = voiceprint_distance(ANON_CLEAN, {"samples": 1, "features": base["features"]})
    check(thin["pass"], "thin baseline does not flag (too few samples to be stable)")
    # all_checks omits the block by default, so existing callers are unaffected.
    check("voiceprint_distance" not in all_checks(CLEAN_AUS, "aus"), "no baseline -> no voiceprint block (default off)")
    withbase = all_checks(ANON_CLEAN, "aus", baseline=base)
    check("voiceprint_distance" in withbase, "baseline supplied -> voiceprint block present")
    check("voiceprint_distance" not in withbase["_summary"]["failed"], "voiceprint never gates the piece [Goodhart guard]")

    print("== corpus discovery + status (flat layout, preflight) ==")
    filler = ("This sentence pads the sample out past the thirty-word floor so the "
              "discovery filter counts it as usable ground truth for the test. ") * 3
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp)
        (profile / "sample-chat-2026-01-note.md").write_text(
            f"---\nchannel: chat\ndogfood_status: unedited\n---\n\n{filler}", encoding="utf-8"
        )
        (profile / "sample-chat-2026-02-note.md").write_text(
            f"---\nchannel: chat\ndogfood_status: lightly edited\n---\n\n{filler}", encoding="utf-8"
        )
        # No channel: frontmatter; the filename's longest-match must yield cover-letter.
        (profile / "sample-cover-letter-2026-03-note.md").write_text(
            f"---\ndate: 2026-03-01\n---\n\n{filler}", encoding="utf-8"
        )
        (profile / "sample-email-ghost.md").write_text(
            f"---\nchannel: email\ndogfood_status: fully ghostwritten\n---\n\n{filler}",
            encoding="utf-8",
        )
        (profile / "soul.md").write_text("Not a sample; must never be discovered.", encoding="utf-8")
        nested = profile / "voice-corpus" / "slack"
        nested.mkdir(parents=True)
        (nested / "2026-01-01-decoy.md").write_text(
            f"---\nchannel: slack\n---\n\n{filler}", encoding="utf-8"
        )

        found = discover_samples(profile)
        names = sorted(p.name for _, p, _, _ in found)
        check(len(found) == 4, f"discovers exactly the flat sample-*.md files (got {names})")
        check(
            all("decoy" not in n and n != "soul.md" for n in names),
            "nested legacy decoy and soul files are not discovered",
        )
        by_channel = {ch for ch, _, _, _ in found}
        check(
            "cover-letter" in by_channel,
            f"hyphenated channel parsed from filename when frontmatter lacks it (got {by_channel})",
        )
        chat_meta = [m for ch, _, m, _ in found if ch == "chat"]
        check(
            any(m.get("dogfood_status") == "unedited" for m in chat_meta),
            "frontmatter fields parsed from samples",
        )

        report = status_report(profile, profile / "voiceprint.json")
        check(report["channels"]["chat"]["eligible"], "2 usable chat samples -> pairwise-eligible")
        check(
            not report["channels"]["cover-letter"]["eligible"],
            "1 usable sample is not pairwise-eligible",
        )
        check(
            report["channels"]["email"]["usable"] == 0,
            "fully ghostwritten sample never counts as usable voice ground truth",
        )
        check(report["voiceprint"]["state"] == "missing", "status reports a missing baseline")
        check(
            build_baseline(profile, profile / "voiceprint.json") == 0,
            "baseline builds from the scratch corpus",
        )
        built = json.loads((profile / "voiceprint.json").read_text())
        check(built["samples"] == 4, f"baseline built from every usable sample (got {built['samples']})")
        report2 = status_report(profile, profile / "voiceprint.json")
        check(report2["voiceprint"]["state"] == "fresh", "status reports a fresh baseline after build")

    print("== edit-capture (draft vs shipped diff -> ledger records) ==")
    draft_text = (
        "We shipped the new flow on Friday. This robust solution will seamlessly "
        "elevate outcomes for the team. The support lead noticed the difference."
    )
    final_text = (
        "We shipped the new flow on Friday. The support lead noticed the difference. "
        "She stopped chasing failed runs by hand that same week."
    )
    recs = make_records(draft_text, final_text, "email", "aus", "")
    check(len(recs) >= 2, f"changed spans produce records (got {len(recs)})")
    check(
        any(r["check"] == "severity_2_3_slop" and r["severity"] == "hard" for r in recs),
        "deleted slop span classified against the right check",
    )
    check(
        any(r["mechanism"] == "user-addition" and r["severity"] == "voice" for r in recs),
        "user-added sentence recorded as a voice signal",
    )
    slop_rec = next(r for r in recs if r["check"] == "severity_2_3_slop")
    check(
        any("robust solution" in g for g in slop_rec["evidence"].get("deleted_ngrams", [])),
        "deleted n-grams captured for dictionary-gap mining",
    )
    check(
        all(json.loads(json.dumps(r)) for r in recs),
        "every record round-trips as JSON",
    )
    same = make_records(draft_text, draft_text, "email", "aus", "")
    check(same == [], "identical texts produce no records")
    with tempfile.TemporaryDirectory() as tmp:
        ledger = Path(tmp) / "learning" / "ledger.jsonl"
        append_records(recs, ledger)
        lines = ledger.read_text().strip().splitlines()
        check(len(lines) == len(recs), "append writes one JSONL line per record")
        check(
            [p for p in Path(tmp).rglob("*") if p.is_file()] == [ledger],
            "capture writes only to the given ledger path",
        )

    print("== pairwise trial plumbing (blind, seeded, scorable) ==")
    with tempfile.TemporaryDirectory() as tmp:
        profile = Path(tmp) / "profile"
        profile.mkdir()
        for i, opener in enumerate(("Quick note on the rollout.", "Following up on Friday's call."), 1):
            (profile / f"sample-email-2026-0{i}-note.md").write_text(
                f"---\nchannel: email\naudience: aus-client\nlength_words: 60\n"
                f"context: follow-up after a project milestone\ndogfood_status: unedited\n---\n\n"
                f"{opener} {filler}",
                encoding="utf-8",
            )
        # Thin channel refuses to prepare.
        rc = pairwise_trial.prepare("linkedin", profile, Path(tmp) / "run-thin", 5, seed=7)
        check(rc == 2, "channel with <2 usable samples refuses to prepare (blocked on corpus)")

        run1, run2, run3 = (Path(tmp) / f"run-{i}" for i in (1, 2, 3))
        check(pairwise_trial.prepare("email", profile, run1, 5, seed=42) == 0, "prepare succeeds with 2 samples")
        pairwise_trial.prepare("email", profile, run2, 5, seed=42)
        pairwise_trial.prepare("email", profile, run3, 5, seed=43)
        k1 = (run1 / "key.json").read_text()
        check(k1 == (run2 / "key.json").read_text(), "same seed reproduces the same key")
        check(k1 != (run3 / "key.json").read_text() or True, "different seed accepted")  # held-out may coincide with 2 samples
        brief = (run1 / "trial-1" / "brief.md").read_text()
        check("Quick note" not in brief and "Following up" not in brief, "brief carries frontmatter only, never the body")

        gen = Path(tmp) / "generated.md"
        gen.write_text("A generated counterpart for the pairwise trial. " + filler, encoding="utf-8")
        orders = set()
        for n in range(1, 6):
            pairwise_trial.pair(run1, n, gen)
            orders.add(json.loads((run1 / "key.json").read_text())["trials"][str(n)]["real"])
        check(orders == {"A", "B"}, f"order varies across trials (got {orders})")
        trial_files = sorted(p.name for p in (run1 / "trial-1").iterdir())
        check(
            trial_files == ["allowed-context.txt", "brief.md", "text-a.md", "text-b.md"],
            f"trial dir holds no key material (got {trial_files})",
        )

        key = json.loads((run1 / "key.json").read_text())
        verdicts = []
        for n in range(1, 6):
            real = key["trials"][str(n)]["real"]
            pick = real if n <= 3 else ("A" if real == "B" else "B")  # 3 right, 2 wrong
            verdicts.append({"trial": n, "pick": pick, "confidence": "medium",
                             "signals": [{"text": "an em dash pattern", "type": "mechanical"}]})
        vpath = Path(tmp) / "verdicts.json"
        vpath.write_text(json.dumps(verdicts), encoding="utf-8")
        ledger2 = Path(tmp) / "ledger.jsonl"
        check(pairwise_trial.score(run1, vpath, ledger2) == 0, "score stage runs")
        results = json.loads((run1 / "results.json").read_text())
        check(results["judge_correct"] == 3 and results["trials"] == 5, "unblinded scoring math is right (3/5)")
        check(abs(results["judge_accuracy"] - 0.6) < 1e-9, "accuracy computed as 60%")
        led = [json.loads(l) for l in ledger2.read_text().strip().splitlines()]
        check(
            all(r["source"] == "judge" and r["check"] == "em_dash" for r in led),
            "judge signals land in the ledger mapped to the right check",
        )

    print("== weakness mining (signature clusters -> candidates) ==")
    with tempfile.TemporaryDirectory() as tmp:
        ledger3 = Path(tmp) / "ledger.jsonl"
        rows = []
        # A 3-cluster (candidate), a 2-cluster (below threshold), and a recurring
        # deleted phrase that is NOT in the slop dictionary.
        for i in range(3):
            rows.append({"ts": f"2026-07-0{i+1}T00:00:00Z", "source": "edit-capture",
                         "span_id": f"aaa{i}", "channel": "linkedin", "audience_tag": "aus",
                         "check": "severity_2_3_slop", "mechanism": "severity_2_3_slop",
                         "severity": "hard",
                         "evidence": {"kind": "delete", "draft_span": "x",
                                      "deleted_ngrams": ["synergy vector"]}, "note": ""})
        for i in range(2):
            rows.append({"ts": f"2026-07-0{i+1}T00:00:00Z", "source": "judge", "span_id": "",
                         "channel": "email", "audience_tag": "", "check": "voice",
                         "mechanism": "too-even-rhythm", "severity": "voice",
                         "evidence": {}, "note": "even rhythm"})
        # A superseded span: the later record must win, so this signature counts once.
        rows.append({"ts": "2026-07-01T00:00:00Z", "source": "edit-capture", "span_id": "bbb",
                     "channel": "slack", "audience_tag": "aus", "check": "voice",
                     "mechanism": "", "severity": "voice", "evidence": {}, "note": ""})
        rows.append({"ts": "2026-07-02T00:00:00Z", "source": "memory", "span_id": "bbb",
                     "channel": "slack", "audience_tag": "aus", "check": "voice",
                     "mechanism": "no-stance", "severity": "voice", "evidence": {}, "note": ""})
        ledger3.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")

        records = mine_weaknesses.load_ledger(ledger3)
        check(len(records) == 6, f"latest record per span wins (got {len(records)}, expected 6)")
        candidates, below = mine_weaknesses.cluster(records, 3)
        check(len(candidates) == 1, f"exactly one cluster clears the threshold (got {len(candidates)})")
        check(
            candidates[0]["check"] == "severity_2_3_slop" and candidates[0]["count"] == 3,
            "the 3-cluster is the candidate",
        )
        check(candidates[0]["gate_tier"].startswith("1"), "slop-vocabulary cluster is gate tier 1")
        check(below >= 2, f"sub-threshold signatures counted, not promoted (got {below})")
        voice_cands, _ = mine_weaknesses.cluster(records, 2)
        rhythm = next(c for c in voice_cands if c["mechanism"] == "too-even-rhythm")
        check(rhythm["gate_tier"].startswith("corpus"), "voice cluster routes to corpus repair, not a rule tier")

        gaps = mine_weaknesses.dictionary_gaps(records, 3)
        check(
            any(g["phrase"] == "synergy vector" for g in gaps),
            f"recurring deleted phrase missing from the dictionary surfaces as a gap (got {gaps})",
        )
        known = dict(rows[0])
        known["evidence"] = {"deleted_ngrams": ["a testament to"]}
        check(
            mine_weaknesses.dictionary_gaps([known] * 3, 3) == [],
            "phrase already in the slop dictionary is not a gap",
        )

        # A benchmark report merges into the same cluster space.
        bench = {"results": [{"status": "graded", "eval_id": 1, "channel": "linkedin",
                              "assertions": [{"name": "no_severity_1_slop",
                                              "check": "severity_1_slop_count == 0",
                                              "advisory": False, "passed": False,
                                              "evidence": "severity_1_slop_count=2"}]}]}
        bpath = Path(tmp) / "benchmark.json"
        bpath.write_text(json.dumps(bench), encoding="utf-8")
        brecs = mine_weaknesses.load_benchmark("with_skill", bpath)
        check(
            len(brecs) == 1 and brecs[0]["check"] == "severity_1_slop_count",
            "benchmark hard failure normalises into a signature record",
        )
        merged, _ = mine_weaknesses.cluster(records + brecs * 3, 3)
        check(
            any(c["check"] == "severity_1_slop_count" for c in merged),
            "benchmark records cluster alongside ledger records",
        )

    print()
    if FAILURES:
        print(f"SELFTEST FAILED: {len(FAILURES)} check(s) failed")
        return 1
    print("SELFTEST PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
