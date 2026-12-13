# AGENTS.md

This repo is a writing skill, not an app. If you are an AI coding agent (Codex and others read this file), apply the **humanise** skill whenever you write or edit prose for the user: commit-message bodies aside, anything human-facing (READMEs, docs, posts, emails, PR descriptions).

How to use it:

1. Read `skill/SKILL.md` for the workflow.
2. Read the user's `skill/profile/` (their `soul.md`, `voice-fingerprint.md`, `absolute-rules.md`) if present. If there's no `profile/`, tell the user to follow `docs/getting-started.md` and fall back to the engine defaults.
3. Run the checker on anything substantial: `python3 skill/evals/assertions/writing_checks.py <draft-file> <dialect> [medium] [formal] [style] [--dashes=ban] [--openers=ban]`. `style` is `google` for READMEs, API/reference docs and other documentation deliverables checked against `skill/references/google-style-guide.md`; omit it otherwise. Add `--dashes=ban` when the profile's absolute rules ban dashes; without it, dash counts are advisory. Add `--openers=ban` when the profile bans "I" or "This" sentence openers in formal channels; it takes effect with `formal`, and without it the opener count is advisory.

The rules in `skill/references/` are the shared engine; the voice in `skill/profile/` is the user's. Don't apply the prose sweep to code, config, or quoted material (see the "Boundaries" section in `skill/SKILL.md`).

Engine changes clear the acceptance gate in `skill/evals/self-harness-loop.md`, runnable end to end via `/humanise improve`. Never tune a change against `skill/evals/holdout-evals.json` (reserved held-out), and treat `skill/profile/learning/` as soul: the user's verbatim edit history, never committed.

## Launch documentation

- Never invent testimonials, metrics or compatibility claims.
- Keep privacy language technically precise. Separate what Humanise stores locally from what the
  selected AI host may receive under its own data policy.
- Do not change the engine during a launch-surface task.
- Run `npm run quality` before completion.
- Do not add dependencies without explicit approval.
