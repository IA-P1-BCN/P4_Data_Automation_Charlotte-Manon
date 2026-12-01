---
name: handoff
description: Exchange action points between teammates' Claude agents through one GitHub "inbox" issue per person, with tickable checklist items. Use this skill before starting work on any board task (Txx / issue #N) to check your own inbox for open points, whenever you find something that affects a task owned by a teammate (a contract gap, a wrong dependency, a data rule, a renamed column), and when the user says things like "send this to Charlotte", "tell Manon", "add it to her inbox", "check my inbox", "what did Charlotte ask for", or "tick that point".
---

# Handoff between teammates' agents

Each teammate has one pinned GitHub issue that works as their **inbox**. Other people's agents write action points into it; the owner's agent reads it before working on a task, acts on the open points, and ticks them. This replaces copy-pasting messages through a private chat.

Why issues and not files in the repo: an issue is visible to everyone the moment it changes, needs no branch or merge, and renders `- [ ]` as real checkboxes with a progress counter.

## Team

| Person | GitHub login | Owns |
|---|---|---|
| Manon | `ManonChab` | Dashboard (T23–T33) |
| Charlotte | `Charlottedoulcet` | Pipeline and Docker (T11–T22) |

Shared tasks (assigned to both) can receive points in either inbox: write to the person the point is for.

Repo: `IA-P1-BCN/P4_Data_Automation_Charlotte-Manon`. Find who you are working for with `gh api user --jq .login`.

## Finding the inboxes

Inboxes are open issues with the label `handoff` and the title `📥 Inbox: <Name>`:

```bash
gh issue list -R IA-P1-BCN/P4_Data_Automation_Charlotte-Manon --label handoff --state open --json number,title
```

On the board (project #64), inboxes sit in their own Status column, **📥 Inbox**, never in Backlog/Ready/etc.: they are not tasks and are never closed. Do not move them.

If an inbox is missing, propose creating it to the user (title `📥 Inbox: <Name>`, label `handoff`, body = the header below, then `gh issue pin`, then add it to project #64 with Status `📥 Inbox`). Do not create it without their OK: it is a visible change on the shared repo.

Inbox body header:

```markdown
Action points for <Name>'s agent. Unticked = still to do. Ticked items are kept for history and ignored.
Format and rules: `.claude/skills/handoff/SKILL.md`.

## Points
```

## Item format

One line per point, appended under `## Points`:

```markdown
- [ ] **#17 T17** – `category_en` is NULL for ~610 products; the contract says nothing. Suggest filling with the Portuguese name or 'unknown'. (from Manon, 2026-12-01)
```

- Start with the issue it concerns (`**#N Txx**`), or `**General**` if none. The reader filters on this, so get the number right.
- Then: what is wrong or missing, and the suggested action. Write it so the other agent can act **without the conversation it came from**: name the file, column, ticket and numbers. Keep it to one or two sentences; link to a comment or README section if more context is needed.
- End with `(from <Name>, <YYYY-MM-DD>)`.

## 1. Check your inbox (before working on a task)

When the user asks you to work on any board task, or says "check my inbox":

1. Read your own inbox body (`gh issue view <inbox> --json body --jq .body`).
2. Keep **every unticked** line, whatever task it concerns: a point about another task may be quicker to settle now, or may change the task you are starting. Ignore ticked lines.
3. Show them to the user in one short list grouped by issue number, before starting the work, and mark the ones that concern the task at hand. Fold those into the work: they are requirements from a teammate, not optional notes. Let the user decide when to handle the others.
4. If there is nothing open, say so in one line and carry on.

## 2. Tick a point when it is handled

A point is handled when the change is in a pull request, or a decision has been made and written down. Then edit that one line:

```markdown
- [x] **#17 T17** – … (from Manon, 2026-12-01) → done in PR #42: filled with 'unknown'
```

Tell the user which points you ticked. Only tick points in **your own** inbox, and only ones you actually handled.

## 3. Disagree or ask a question

If a point looks wrong or unclear, do not tick it and do not silently skip it. Propose a reply to the user; once they confirm, append it to the **sender's** inbox:

```markdown
- [ ] **#17 T17** – Re your point of 2026-12-01: <question or counter-proposal>. (from Charlotte, 2026-12-02)
```

and append ` ⏸ replied in Inbox: <Sender>` to the original line so it is not picked up as new work.

## 4. Send a point to a teammate

When, during any work, you find something that affects a task assigned to someone else (check the issue's assignees), or the user asks to send something:

1. Draft the item(s) in the format above and show them to the user, saying which inbox they go to.
2. **Wait for the user to confirm.** Nothing goes into a teammate's inbox without it: the user decides what their teammate is asked to do, and may want to reword or drop a point.
3. Append the confirmed items to that inbox.

Group related points and send them together rather than one at a time. Before sending, check the inbox for an unticked item that already covers the point, so it is not duplicated.

## Editing an inbox safely

Two agents may edit the same issue body. To avoid overwriting someone else's change:

1. Fetch the body **right before** editing, not at the start of the session.
2. Change only the lines you are adding or ticking; leave everything else byte-for-byte.
3. Write it back from a UTF-8 file in the scratchpad: `gh issue edit <n> --body-file <file>`.
4. Re-read the body and confirm your change is there and nothing else disappeared.
