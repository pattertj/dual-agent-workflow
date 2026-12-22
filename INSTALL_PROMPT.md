# Install dual-agent-workflow

Open the target project in Claude Code, Codex or Antigravity. Copy the entire block into a fresh
session. For a project that already uses the workflow, use the [upgrade prompt](UPGRADE_PROMPT.md).

```text
Install the latest stable release of dual-agent-workflow in this project.

1. Read the project's instructions and check Git status. Work on a new branch in an
   isolated worktree. Preserve existing edits and untracked instructions. If you find
   an existing dual-agent-workflow installation, stop and report its version.

2. Find the latest stable release of https://github.com/pattertj/dual-agent-workflow
   with gh api repos/pattertj/dual-agent-workflow/releases/latest --jq .tag_name
   or GET https://api.github.com/repos/pattertj/dual-agent-workflow/releases/latest.
   Fetch that exact tag into a temporary directory outside this project. Use that
   checkout's daw executable for all commands below. Read its README.md,
   SETUP_PROMPT.md and COMPATIBILITY.md. Check the Python requirement.

3. Inspect CI, build scripts, the issue tracker, the base branch and existing agent
   instructions. Propose the high-stakes area and exact test, integration and lint
   commands. Cite the project files that support your choices. Ask about gaps.

4. Before writing project files, show me a table of the release's available models,
   vendors and defaults. Let me accept or change the orchestrator, Architect, and
   each Engineer and Reviewer for frontend, high-stakes backend, routine backend
   and mechanical work. Include the Codex default, Claude Opus and Sonnet,
   and optional Neon via Antigravity. Use the model IDs from the selected release.
   Recommend a profile and offer lightweight, standard and strict. Ask for ordered
   fallback reviewers. Require vendor independence under the routing rules. Wait for my choices.

   Show the ordinary and high-stakes review defaults. Ask which confidence floors,
   minimum and maximum rounds, filing, acceptance and reviewer rotation rules to use.
   Keep all reviews after round 1 delta-only. Escalate unresolved work at the cap.

5. Run daw init in the target worktree with my answers. If project files conflict,
   generate into an empty directory and follow SETUP_PROMPT.md for a guided merge.
   Show me the conflict resolution plan before merging. Preserve local policy,
   nested rules, provider instructions and project-specific roles. Explain whether
   the optional GitHub review check fits this project. Ask before enabling it.

6. Run daw doctor and daw diff. Check the selected clients, model access, TDD
   skills, role references and project gates. Demonstrate daw route backend and
   daw route high_stakes from the project root. Explain any failed or unverified
   checks and any remaining differences.

7. Report the installed release, worktree, branch, model assignments, profile and
   full diff, including new files. Leave the changes for my review. Wait for my
   approval before installing extra tools, committing, pushing or merging.
```
