# Issue tracker: GitHub Issues + Local Markdown

Issues and specs for this repo are tracked in **both** local markdown files (`.scratch/`) during planning/breakdown and **GitHub Issues** (`Varto-Kai/sistema-de-pontos`) for official repository governance.

## Mandatory Rule for Every Implementation

For every implementation, feature, or bugfix executed in this repository:
1. **Create the GitHub Issue(s) First:** Always create the issue following the sequential `TASK-0XX: <Title>` pattern **before** authoring commits, ensuring the commit message uses the exact number assigned by GitHub.
2. **Commit & Push** referencing the issue number(s) explicitly (`closes #XX`).
3. **Close/Resolve the Issue(s)** on GitHub once tests pass and the push succeeds.
4. **Reset Demo Database:** If `pytest` was executed, always run `python reset_ambiente.py` afterward so the local PostgreSQL database (`kairos_ponto`) stays clean for external testers.

### Official CLI Tool for GitHub Governance (TASK-056)

For automated and consistent interactions with GitHub issues without relying on the external `gh` binary, use `scripts/gh_issues.py` (which authenticates automatically via Git Credential Helper or `GITHUB_TOKEN`):

```bash
# 1. Create issue before starting implementation
python scripts/gh_issues.py create --title "TASK-0XX: <Title>" --body "## Contexto..."

# 2. Check issue details or status
python scripts/gh_issues.py status <issue_number>
python scripts/gh_issues.py status <issue_number> --json

# 3. List recent repository issues
python scripts/gh_issues.py list --state open --limit 10

# 4. Close issue after commit and push
python scripts/gh_issues.py close <issue_number>
```

### Enforced by hook (TASK-052)

Step 2 is enforced mechanically by `.githooks/commit-msg`: commits without `closes|fixes|resolves|refs #N` are rejected (Git-generated Merge/Revert/fixup!/squash! are exempt). Activate once per clone:

```bash
git config core.hooksPath .githooks
```

## Local Markdown Conventions (`.scratch/`)

- One feature per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01`, never a single combined tickets file
- Triage state is recorded as a `Status:` line near the top of each issue file (see `triage-labels.md` for the role strings)
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<effort>/map.md` (the Notes / Decisions-so-far / Fog body).
- **Child ticket**: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`); a `Status:` line records `claimed`/`resolved`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every file it lists is `resolved`.
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are open, unblocked, and unclaimed; first by number wins.
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.

