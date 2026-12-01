---
name: handoff
description: Exchange action points between teammates' Claude agents. Each point is its own GitHub issue (label `handoff`, assigned to the recipient, sub-issue of their "📥 Inbox" issue, card in the board's 📥 Inbox column); closing it means it is handled. Use this skill before starting work on any board task (Txx / issue #N) to check your open points, whenever you find something that affects a task owned by a teammate (a contract gap, a wrong dependency, a data rule, a renamed column), and when the user says things like "send this to Charlotte", "tell Manon", "add it to her inbox", "check my inbox", "what did Charlotte ask for", or "close that point".
---

# Handoff between teammates' agents

Teammates pass action points to each other's agents as **GitHub issues**, one issue per point, instead of copy-pasting messages through a private chat. Each point:

- has the label `handoff` and is **assigned to the person who must act on it**;
- is a **sub-issue** of that person's inbox issue (`📥 Inbox: <Name>`), which only groups the points and shows progress;
- is a card in the **📥 Inbox** column of the board (project #64);
- is **closed** once handled; the board then moves it to Done by itself.

Why one issue per point: each is visible on the kanban, has its own comment thread for questions, can be closed by a PR with `Closes #N`, and appears on the timeline of the task it mentions.

## Team and IDs

| Person | GitHub login | Inbox issue | Owns |
|---|---|---|---|
| Manon | `ManonChab` | #40 | Dashboard (T23–T33) |
| Charlotte | `Charlottedoulcet` | #39 | Pipeline and Docker (T11–T22) |

Shared tasks (assigned to both) can receive points for either person: assign the one the point is for.

- Repo: `IA-P1-BCN/P4_Data_Automation_Charlotte-Manon` (below: `$R`). Who you work for: `gh api user --jq .login`.
- Board: project `64`, owner `IA-P1-BCN`, project id `PVT_kwDOE6KzAs4BuD4p`, Status field `PVTSSF_lADOE6KzAs4BuD4pzhsKIOM`, option **📥 Inbox** = `358897b7`.

If an ID stops working, look it up again (`gh project field-list 64 --owner IA-P1-BCN`) rather than guessing.

## 1. Check your open points (before working on any task)

When the user asks you to work on any board task, or says "check my inbox":

```bash
gh issue list -R $R --label handoff --assignee @me --state open --json number,title,body
```

Ignore the `📥 Inbox:` parent issues themselves (they are never assigned and never closed).

1. Show **every** open point to the user in one short list (number, title), whatever task it concerns: a point about another task may be quick to settle now, or may change the task you are starting. Mark the ones that concern the task at hand.
2. Fold those into the work: they are requirements from a teammate, not optional notes. Let the user decide when to handle the others.
3. If there is nothing open, say so in one line and carry on.

## 2. Close a point when it is handled

A point is handled when the change is in a pull request, or a decision has been made and written down.

- Through a PR: put `Closes #<point>` in the PR description, next to the task's own `Closes #N`.
- Otherwise: `gh issue close <point> -R $R --comment "<one line: what was done, where>"`.

Only close points assigned to the user you work for, and only ones actually handled. Tell the user which points you closed.

## 3. Disagree or ask a question

If a point looks wrong or unclear, do not close it and do not silently skip it. Draft a comment for the user; once they confirm, post it on the point and **reassign it to the sender** so it shows up in their open points:

```bash
gh issue comment <point> -R $R --body-file <file>
gh issue edit <point> -R $R --remove-assignee <you> --add-assignee <sender>
```

The sender's agent answers in the same thread and assigns it back. The point stays where it is on the board.

## 4. Send a point to a teammate

When, during any work, you find something that affects a task assigned to someone else (check the issue's assignees), or the user asks to send something:

1. Check that no open `handoff` issue already covers it (`gh issue list -R $R --label handoff --state open`).
2. Draft the point(s) and show them to the user: title, body, and who it goes to.
3. **Wait for the user to confirm.** Nothing is sent without it: the user decides what their teammate is asked to do, and may want to reword, merge or drop a point.
4. Create it (steps below).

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

Write the body to a UTF-8 file in the scratchpad, then:

```bash
# 1. the issue, assigned to the recipient
URL=$(gh issue create -R $R --title "<title>" --label handoff --assignee <recipient-login> --body-file <file>)
N=${URL##*/}
# 2. make it a sub-issue of the recipient's inbox (#39 Charlotte, #40 Manon)
CHILD_ID=$(gh api repos/$R/issues/$N --jq .id)
gh api repos/$R/issues/<inbox>/sub_issues -X POST -F sub_issue_id=$CHILD_ID
# 3. card in the 📥 Inbox column (item-add returns the item even if auto-add already added it)
ITEM=$(gh project item-add 64 --owner IA-P1-BCN --url $URL --format json --jq .id)
gh project item-edit --project-id PVT_kwDOE6KzAs4BuD4p --id $ITEM \
  --field-id PVTSSF_lADOE6KzAs4BuD4pzhsKIOM --single-select-option-id 358897b7
```

Then give the user the issue link(s).

## Inbox parents

`📥 Inbox: <Name>` issues (#39, #40) stay open, unassigned, in the 📥 Inbox column; do not close, move or assign them. If one is missing, propose creating it to the user (title `📥 Inbox: <Name>`, label `handoff`, no assignee, pinned, Status 📥 Inbox) and do it only once they agree: it is a visible change on the shared repo.
