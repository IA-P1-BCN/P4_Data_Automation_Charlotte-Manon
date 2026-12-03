---
name: handoff
description: Exchange action points between teammates' Claude agents. Each point is its own GitHub issue (label `handoff`, assigned to the recipient) whose card moves across the board while open (📥 Inbox → In progress) and is archived off the board once closed. Use this skill before starting work on any board task (Txx / issue #N) to check your open points, whenever you find something that affects a task owned by a teammate (a contract gap, a wrong dependency, a data rule, a renamed column), after every review of a pull request (its findings are delivered as handoff points to the PR author, section 5), and when the user says things like "send this to Charlotte", "tell Manon", "add it to her inbox", "check my inbox", "what did Charlotte ask for", or "close that point".
---

# Handoff between teammates' agents

Teammates pass action points to each other's agents as **GitHub issues**, one issue per point, instead of copy-pasting messages through a private chat. Each point:

- has the label `handoff` and is **assigned to the person who must act on it**;
- is a card on the board (project #64): **📥 Inbox** (sent, not picked up) → **In progress** (being handled) → **archived** once closed, so handled points never pile up in Done.

Handled points stay reachable: the closed issue is in the Issues tab (filter `label:handoff is:closed`), and its card is under the board's **⋯ → Archived items**, where it can be restored.

Why one issue per point: everyone can follow it on the kanban, it has its own comment thread for questions, a PR can close it with `Closes #N`, and it appears on the timeline of the task it mentions.

## Team and IDs

| Person | GitHub login | Owns |
|---|---|---|
| Manon | `ManonChab` | Dashboard (T23–T33) |
| Charlotte | `Charlottedoulcet` | Pipeline and Docker (T11–T22) |

Shared tasks (assigned to both) can receive points for either person: assign the one the point is for.

- Repo: `IA-P1-BCN/P4_Data_Automation_Charlotte-Manon` (below: `$R`). Who you work for: `gh api user --jq .login`.
- Board: project `64`, owner `IA-P1-BCN`, project id `PVT_kwDOE6KzAs4BuD4p`, Status field `PVTSSF_lADOE6KzAs4BuD4pzhsKIOM`.
- Status options: **📥 Inbox** `358897b7`, **In progress** `47fc9ee4`. Handoff points never stay in Done: they are archived instead.

If an ID stops working, look it up again (`gh project field-list 64 --owner IA-P1-BCN --format json`) rather than guessing.

Setting a status (used below):

```bash
ITEM=$(gh project item-add 64 --owner IA-P1-BCN --url <issue-url> --format json --jq .id)   # returns the existing card if already on the board
gh project item-edit --project-id PVT_kwDOE6KzAs4BuD4p --id $ITEM \
  --field-id PVTSSF_lADOE6KzAs4BuD4pzhsKIOM --single-select-option-id <option-id>
```

## 1. Check your open points (before working on any task)

When the user asks you to work on any board task, or says "check my inbox":

```bash
gh issue list -R $R --label handoff --assignee @me --state open --json number,title,body
```

1. Show **every** open point to the user in one short list (number, title), whatever task it concerns: a point about another task may be quick to settle now, or may change the task you are starting. Mark the ones that concern the task at hand.
2. Fold those into the work: they are requirements from a teammate, not optional notes. Let the user decide when to handle the others.
3. When you start handling a point, move its card to **In progress**, so the sender sees it was picked up.
4. If there is nothing open, say so in one line and carry on.

## 2. Close a point when it is handled

A point is handled when the change is in a pull request, or a decision has been made and written down.

- Through a PR: put `Closes #<point>` in the PR description, next to the task's own `Closes #N`.
- Otherwise: `gh issue close <point> -R $R --comment "<one line: what was done, where>"`.

Then archive its card so it leaves the board. For a point closed by a PR, do it once the PR is merged and the issue is closed:

```bash
ITEM=$(gh project item-add 64 --owner IA-P1-BCN --url <issue-url> --format json --jq .id)
gh project item-archive 64 --owner IA-P1-BCN --id $ITEM
```

If you find a closed `handoff` card still sitting in Done, archive it the same way. Only close points assigned to the user you work for, and only ones actually handled. Tell the user which points you closed.

## 3. Disagree or ask a question

If a point looks wrong or unclear, do not close it and do not silently skip it. Draft a comment for the user; once they confirm, post it on the point and **reassign it to the sender** so it shows up in their open points:

```bash
gh issue comment <point> -R $R --body-file <file>
gh issue edit <point> -R $R --remove-assignee <you> --add-assignee <sender>
```

Move the card back to **📥 Inbox**: it is waiting for the sender now. The sender's agent answers in the same thread and assigns it back.

## 4. Send a point to a teammate

When, during any work, you find something that affects a task assigned to someone else (check the issue's assignees), or the user asks to send something:

1. Check that no open `handoff` issue already covers it (`gh issue list -R $R --label handoff --state open`).
2. Draft the point(s) and show them to the user: title, body, and who it goes to.
3. **Wait for the user to confirm.** Nothing is sent without it: the user decides what their teammate is asked to do, and may want to reword, merge or drop a point.
4. Create it (below) and give the user the issue link(s).

One point = one thing to do. Several facets of the same problem go in one issue; unrelated problems get separate issues, so each can be closed on its own.

### Title and body

Title: `#<task> T<xx> – <what to do, in a few words>`, or `General – …` if no task fits. Example: `#17 T17 – category_en: fill NULLs with Portuguese name or 'unknown'`.

Body (write it so the other agent can act **without the conversation it came from**: name the file, column, ticket and numbers):

```markdown
**Concerns:** #17 T17
**From:** Manon, 2026-12-01

`category_en` will be NULL for ~610 products with no category, plus 2 Portuguese categories missing from `categoria_traduccion`; the contract says nothing about it.

**Suggested action:** `COALESCE(category_en, product_category_name, 'unknown')` and one line in README §5.5.
```

Writing `#17` in the body links the point on task #17's timeline, so anyone opening the task sees it.

### Creating it

Write the body to a UTF-8 file in the scratchpad, then create the issue and put its card in **📥 Inbox** (option `358897b7`, with the status commands above):

```bash
URL=$(gh issue create -R $R --title "<title>" --label handoff --assignee <recipient-login> --body-file <file>)
```

The board's auto-add puts new issues in its default column, so always set 📥 Inbox explicitly.

## 5. Reviewing a pull request (standing rule)

**Every finding of a PR review goes out as a `handoff` issue on the board.** This applies whenever you review a PR (`/code-review`, "review PR N", a review you do by hand), and it replaces posting the findings as PR comments or leaving them only in the chat. Do not wait to be asked, and do not offer inline PR comments as the way to deliver them.

1. **Recipient:** the PR author (`gh pr view <N> --json author`). If the author is the user you work for (a self-review), there is nobody to hand off to: show the findings and ask the user how to track them.
2. **Concerns:** the task the PR closes (its `Closes #N` line), plus `PR #<number>` in the body so the point is reachable from the PR. Use `General – …` if no task fits.
3. **Grouping:** apply "one point = one thing to do" (section 4): findings about the same code path or the same fix go in one issue (e.g. all the error-handling findings of one function); unrelated findings get separate issues. Do not open one issue per nit. Name the severity of each finding in the body (important / nit) so the author can order the work.
4. **Body:** self-contained (file, line, the failing scenario, the suggested fix), as in "Title and body" above.
5. **Check duplicates** (section 4, step 1), then **create the issues and set 📥 Inbox** as in "Creating it". The user's request to review the PR is not a confirmation to send: the draft-and-confirm step of section 4 still applies, unless the user has said in the same message to post the findings as handoff issues.
6. Give the user the issue links, grouped by PR.

If the review finds nothing, say so; do not create an empty point.
