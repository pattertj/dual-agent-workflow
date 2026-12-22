# Configuration and upgrades

## Version 1 contract

Use Python 3.11 or later. The CLI reads UTF-8 TOML with `schema = 1`.
The [schema for editors](dual-agent.schema.json) describes the structure, keys and defaults.
The [project configuration](.dual-agent.toml) is a complete working example.

| Section | Required values | Optional values |
|---|---|---|
| `workflow` | `high_stakes`, `tracker` | `base_branch` defaults to main, `profile` defaults to standard |
| `gates` | `test`, `lint` | Omit `integration` when the full suite includes it |
| `models` | None | Coordinator, planner and work-type assignments listed in the schema |
| `fallbacks` | None | Ordered arrays of reviewer aliases per work type |

Use nonempty single-line strings for project details and commands. Reserve double braces for
template substitutions. The CLI checks vendor independence after it applies defaults. If a new
Engineer conflicts with a default reviewer, set the corresponding reviewer too. Fallback lists
exclude the primary reviewer and the Engineer's vendor. The [routing guide](README.md#profiles-and-fallbacks)
describes selection when other vendors contribute to a change.

Version 1.x accepts schema 1 settings and preserves the original TOML, including comments.
New optional keys may require a newer CLI. Unknown keys, unsupported schemas and locks from
newer releases fail before installation. Model aliases are stable settings. Model IDs and
generated instructions can change across releases. Review the diff before upgrading.

## Codex model settings

Use `astra` for all new Codex assignments. The CLI reads the legacy `sol` alias in
`[models]` and `[fallbacks]` as `astra` and warns without rewriting the TOML. If both
aliases occur in a reviewer list, the first takes precedence. Replace the old alias and
remove redundant fallbacks to match the editor schema. Preview with `daw diff`.
Finish reviews that recorded the old alias with their original verifier and configuration.
Keep historical author and reviewer names intact.

## Upgrade to 1.2

Schema 1 and the v1.1 review format still work. Existing records retain PR-wide vendor
exclusions. The verifier infers the axis for each fixed ID. Keep the PR-level `authors` list.
Optional round `authors` must cover every round and their union must match the PR list.
Use `polish_only: true` only with available Git history and the [documented limits](templates/agent-workflow/review.md#polish-in-a-reviewed-pr).
The orchestrator exception requires both fields. Older verifiers cannot enforce these rules.

For managed installs preview `daw diff` and run `daw update`. For a hand merge, update
the root author rule, routing, review, merge checklist and both applicable reviewer contracts.
Route only blocking fixes to their original axes. Send advisory IDs to correctness. Add PR
claim and documentation checks. Preserve local gates and model choices. Update any copied
[GitHub workflow](examples/review.yml) separately, including the verifier pin and the isolated
history checkout. Use the ordinary Engineer route until the new verifier is available.

## Review settings

Version 1.1 adds optional `[review]` and `[review.high_stakes]` tables to schema 1.
Existing projects get the [profile defaults](README.md#review-thresholds-and-limits) on update.
The high-stakes table inherits blocking and filing severities, minor filing and risk acceptance
from the ordinary table. Its score floor, round limits, rotation and approval use independent
defaults. Explicit high-stakes settings override the inherited values.

Use integers from 0 to 100 for confidence. Set positive round counts with the minimum at
most the maximum. Use `major` or `blocker` for the severity options. Minor filing has its own
opt-in and approval check. Strict and high-stakes changes always require final-SHA approval.
Use `daw route backend` and `daw route high_stakes` to inspect the effective settings.

The optional verifier now checks numeric confidence and evidence. Finish in-flight reviews
with their pinned verifier or rescore their findings before switching to the v1.1 workflow.
Retain the existing SHA chain and add the fields shown in [the example](examples/review.json).
Historical records remain readable by `daw metrics`. It counts legacy false positives and
rejections as dismissals. Only explicitly marked new issues count as created.

## Upgrade procedure

1. Start on a clean project branch. Keep a copy of any untracked project instructions.
2. Select the starting point in the table below.
3. Run the new release's `daw diff` in the project. Review the policy, role and provider changes.
4. Resolve any conflicts. Save local additions in a separate project file or subtree policy.
   Restore managed files from the previous installation after saving custom edits. For a custom
   merge, keep both versions and follow [the guided merge](SETUP_PROMPT.md).
5. Run `daw update`. Confirm the file list. Run `daw doctor` to check client access.
6. Run `daw diff` again. A clean comparison exits with status 0.
7. Review and commit the policy, roles, project settings and lock together.

| Starting point | Preparation |
|---|---|
| Before v0.4.0 or hand-edited policies | Generate into an empty directory with `daw init`. Compare and merge project-specific rules first. |
| v0.4.0 wizard | Run `daw init` from [v0.5.0](https://github.com/pattertj/dual-agent-workflow/releases/tag/v0.5.0) with the original answers. Confirm identical files and commit the new settings and lock. |
| v0.5.0 | Upgrade directly. Existing choices use the standard profile with no fallbacks. |
| v0.6.0 or v0.7.0 | Upgrade directly. Preserve profile and fallback choices. Update any optional review workflow separately. |
| v1.x | Use a release at least as recent as the installed lock. |

The lock records SHA-256 checksums of managed files. An edit blocks replacement or removal.
A missing file can be regenerated. The CLI serializes installation and restores completed writes
if a later write fails. After an interrupted process, check for a live installer and inspect the
Git diff before removing a stale `.dual-agent.installing` file. To roll back, restore the previous
project commit and use its matching CLI release.

## Release checks for maintainers

1. Bump `VERSION` in `workflow.py`, the verifier ref in `examples/review.yml` and the changelog.
2. Run `python3 -B -m unittest discover -v` from a clone with full release history.
   The compatibility tests install pinned releases in temporary directories and upgrade each to HEAD.
3. Check the reference installation and worked PR in CI. Merge the release PR after checks pass.
4. Publish a GitHub release at the merged commit with the matching changelog section.
5. Verify the remote tag, release and milestone against that commit.
