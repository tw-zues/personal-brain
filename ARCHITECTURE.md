# Personal Brain: Architecture

**Created:** YYYY-MM-DD
**Last verified:** YYYY-MM-DD

This file is the reference behind the core (`AGENTS.md`): how the brain is laid out, how an AI finds the right file, how files are written, and how the brain stays healthy as it grows.

---

## Design rules

1. **The brain is the markdown files.** Everything else (hooks, scripts, any AI tool) reads them and can be replaced. If every tool here stopped working, you could still open the folder in a text editor.
2. **No tool lock-in.** No database, no paid service, no API needed to read the brain. Never restructure the brain to suit one tool.
3. **Grow by adding files, never by moving to a new system.** The same layout works at 50 files and at 5,000, because every room has an index and big rooms split into smaller ones.
4. **The hard problem is retrieval.** Storing text is easy. Getting the right 3 to 8 files in front of the AI for a task is the whole job, and the routing table and indexes exist for that.
5. **The brain holds what you learned, never the raw material.** Exports and recordings stay outside it (`INGEST.md`).

---

## How the brain loads (the pyramid)

| Layer | What | How it arrives | Size |
|---|---|---|---|
| 1. Core | `AGENTS.md` | Loaded in full at the start of every session | About one page. Keep it that way |
| 2. Map | The routing table below, and the list of room indexes | Sent by the session-start hook | Must stay under 10,000 characters |
| 3. Index | One room's `_INDEX.md` | The AI reads it when the routing table points to that room | One line per file |
| 4. File | The file itself | The AI reads it when the index says it is the right one | See "Scaling" |

An AI that loads everything at once reads none of it well. Each layer exists so the next one can stay unread until it is needed.

---

## Context Routing

**How retrieval works:** match the task to a row. Read that room's `_INDEX.md`. Read only the files the task needs. Never scan every file.

| If the task involves... | Start here | Then check if needed |
|---|---|---|
| A person in your life or work | `people/{name}.md` | `customers/` if they are also a client |
| A client or prospect | `customers/{name}.md` | `ventures/` for what you offer them |
| A business or organization you run | `ventures/{name}.md` | `projects/` for active work |
| A project or anything with a start and an end | `projects/{name}.md` | `history/` for what was tried before |
| Writing in your voice | `preferences/writing-style.md` | `preferences/profile.md` |
| How you think, decide or like to work | `preferences/profile.md` | `history/` |
| Something you researched | `research/{topic}.md` | `sources/` for where it came from |
| What was said in a past conversation, call or meeting | `records/_INDEX.md`, then that month's `_INDEX.md` | `people/{name}.md` for pointers to records |
| What was tried before, and how it went | `history/` | `projects/_archived/` |
| Importing data, or "is X in the brain yet?" | `INGEST.md` and `sources/_INDEX.md` | The source's file in `sources/` |
| Connecting an AI tool | `TOOLS.md` | `SETUP.md` |
| How the brain works or how to maintain it | This file | `AGENTS.md` |
| Something not in this table | The `_INDEX.md` of the two most likely rooms | Ask if nothing matches |

**Keep this table short.** It is sent at every session start. Add a row when a kind of task keeps landing in the wrong room, and remove rows you never use.

---

## Rooms

```
personal-brain/
├── AGENTS.md            The core. Any AI tool reads this first.
├── CLAUDE.md            One line that imports AGENTS.md for Claude Code.
├── ARCHITECTURE.md      This file.
├── INGEST.md            How to bring existing data in.
├── TOOLS.md             How to connect each kind of AI tool.
├── SETUP.md             Setting up a computer.
├── context/
│   ├── _inbox.md        Things waiting to be filed. Kept short.
│   ├── preferences/     Who you are, your voice, your rules.
│   ├── people/          One file per person who matters.
│   ├── customers/       One file per client or prospect.
│   ├── ventures/        One file per business or organization you run.
│   ├── projects/        Active and recent work.
│   ├── research/        Things you looked into.
│   ├── history/         Patterns and lessons from your past.
│   ├── records/         Whole transcripts of conversations and calls, by month.
│   ├── sources/         One file per pile of raw data: where it is, what was imported.
│   └── memory/          Notes saved by an AI tool's built-in memory.
├── tools/               Scripts for importing data. Run by hand.
├── skills/              Reusable instructions for specific jobs.
├── .claude-plugin/      Hooks (load, find, sync, health) and command files.
├── bootstrap/           Settings template and the paste-in core for chat tools.
├── raw/                 Optional scratch space. Ignored by git, never synced.
└── logs/                Hook logs. Ignored by git.
```

| Room | Holds | Goes stale |
|---|---|---|
| `preferences/` | Identity, voice, working rules | Rarely |
| `people/` | Who someone is to you, how to work with them, open threads | Sometimes |
| `customers/` | Deal status, contacts, history with a client | Quickly |
| `ventures/` | What a business is, who is in it, what it offers | Rarely |
| `projects/` | Goal, status, decisions, results | Often |
| `research/` | Findings with their sources and dates | As the world moves |
| `history/` | What happened and what you learned from it | Rarely |
| `records/` | Conversations, calls and voice notes kept whole, one file each, in a folder per month with its own index | Never. A record is what was said that day |
| `sources/` | The record of each import: location of the raw data, plan, progress | When you import |
| `memory/` | Short notes an AI saved about how to work with you | Sometimes |

These rooms are a starting set. If your life does not have customers, delete that room and its routing row. Add a room only when a kind of information keeps turning up with nowhere to go, and ask the owner before creating one.

---

## Indexes

Every room has an `_INDEX.md`. It is the sign on the door: an AI reads it to decide which file to open, without opening any.

```
# {Room} - Index

**Last updated:** YYYY-MM-DD

## Active
- **filename.md** - What is in it and when you would need it, in one sentence. (Last verified: YYYY-MM-DD)

## Archived
- **_archived/old-file.md** - Why it was archived. (Archived: YYYY-MM-DD)
```

**How to write an index line**

- Write it for someone deciding whether to open the file. Name the person, company, topic and time period.
- Weak: `- **notes.md** - Notes.` Strong: `- **lake-house-purchase.md** - Buying the lake house, 2023 to 2024: the offers, the inspection problems, the lender, and what we would do differently.`
- Write the file name in bold exactly as it is on disk. The health check matches on it.
- One sentence. If a file needs three sentences to describe, it holds three topics and should be split.

**Keeping indexes true**

- Add the line in the same step as creating the file. Change the line when the file's subject changes. Move the line to Archived when the file moves.
- The health check lists files an index is missing and index lines whose file is gone: `python .claude-plugin/hooks/brain_health.py`.
- An index is cheap to rebuild. If one is badly out of date, ask your AI to read every file in the room and write the index again from scratch.

---

## Finding things by keyword

`.claude-plugin/hooks/keyword-map.json` maps words to files. When a prompt contains the word, the hook tells the AI which file is probably relevant. It sends a pointer, never the file.

```json
{
  "lake house": "projects/lake-house-purchase.md",
  "dana": "people/dana-reyes.md"
}
```

Add an entry for names and terms you use often, especially ones the routing table would not catch. Keys are lowercase and match anywhere in the prompt, so prefer specific phrases over short common words.

---

## Scaling

| When | Do this |
|---|---|
| A room passes about 50 files | Split it into subfolders, each with its own `_INDEX.md`. The room's index then lists the subfolders, one line each |
| A file passes about 300 lines | Split it by topic or by time period, and index each part |
| The routing table passes about 20 rows | Merge rows that point to the same room |
| The session-start text passes 10,000 characters | Shorten the routing table. The health check reports this |
| The inbox passes about 50 entries | File or delete. Do not let it grow |

The numbers are starting points that worked in practice, not limits a tool enforces, except the 10,000 characters, which is where Claude Code stops showing hook text in full.

---

## Writing a file

**Naming:** lowercase with hyphens, clear from the name alone: `dana-reyes.md`, `lake-house-purchase.md`. System files start with an underscore: `_INDEX.md`, `_TEMPLATE.md`, `_archived/`.

**Top of every file with facts in it:**

```
source: <tool> | model: <id> | machine: <computer> | date: YYYY-MM-DD

**Created:** YYYY-MM-DD
**Last verified:** YYYY-MM-DD
```

- `Created` is when the file was first written. `Last verified` is the last time a person, or a session checking against a real source, confirmed it is still true.
- Editing a file is not verifying it. Bump `Last verified` only when the content was checked.
- More than 60 days past `Last verified`, a file with numbers, statuses or claims about the outside world is stale. The AI says so before relying on it.

**Say where each fact came from.** Tag the claims a later decision might rest on.

| Tag | Meaning | How far to trust it |
|---|---|---|
| `(source: direct)` | The owner said it | Trust it unless it is clearly out of date |
| `(source: document, name, date)` | Read from a specific document or export | Trust it, and check the date |
| `(source: live data, YYYY-MM-DD)` | Pulled from an account or system on that date | True on that date |
| `(source: synthesized)` | An AI's summary of a large amount of material | Best available. Check before acting on it |
| `(source: inferred)` | An AI's interpretation, not stated anywhere | A guess. Confirm it first |
| `(source: external research, date)` | From the web or a publication | Check the date |

Everything an AI extracts while importing data is `synthesized` until the owner has checked it.

**New file or existing file?** A new person, project or topic gets a new file. New information about something that already has a file goes in that file. A single stray fact never gets its own file: it goes in the file it belongs to, or in the inbox.

**Changing something:** leave the old wording, mark it `**Replaced YYYY-MM-DD:** <what>, because <why>`, and write the new wording beside it. The history of why something changed is part of the brain.

**Archiving:** move a file to `_archived/` in its room when the project ends, the relationship goes quiet for six months, or newer work replaces it. Never delete. Update the index.

---

## Where new information goes

| If it is about... | It goes in... |
|---|---|
| A person | `people/{name}.md` |
| A client or prospect | `customers/{name}.md` |
| A business you run | `ventures/{name}.md` |
| Work with a start and an end | `projects/{name}.md` |
| You: identity, voice, preferences, rules | `preferences/{topic}.md`, or a one-line rule in `AGENTS.md` |
| Something researched | `research/{topic}.md` |
| A lesson or pattern from the past | `history/{topic}.md` |
| A pile of data you might import | `sources/{name}.md` |
| None of these | Stop and ask. Say what it is and why it fits nowhere, and offer options. Use `_inbox.md` only while waiting for the answer |

After filing, add or update the line in the room's `_INDEX.md`.

---

## Hooks

Registered in `~/.claude/settings.json` (see `SETUP.md`, step 5). They live in `.claude-plugin/hooks/`.

| File | Runs | What it does |
|---|---|---|
| `sync-start.sh` | Session start | Pulls the latest brain |
| `load-brain.py` | Session start | Sends health problems, the routing table, and the list of room indexes |
| `ask-over-assume-reminder.json` | Every prompt | Reminds the AI to ask before guessing on anything that would change the answer |
| `keyword-inject.py` | Every prompt | Points to files whose keywords appear in the prompt |
| `sync-stop.sh` | After every reply, and before a long conversation is compacted | Commits and pushes changes, leaving out oversized files |
| `brain_health.py` | Called by `load-brain.py`, or by hand | Checks registration, hook errors, sync, indexes, inbox size and large files |
| `sync-lock.sh`, `run-python.sh`, `_utils.py` | Helpers | Lock, Python launcher, shared functions |
| `capture.py` | Off by default | See below |

**Every hook exits cleanly on any error,** so a broken hook never blocks a session. The cost is that a broken hook is silent, which is why the health check exists and why its findings go at the top of the startup text.

**`capture.py` is off by default.** It copies any message containing a phrase like "from now on" or "never" into the inbox. In daily use those words turn up constantly, the inbox fills faster than anyone files it, and an unread inbox becomes a second, worse brain. Saving on purpose works better: say "save that to the brain" and approve what the AI proposes. To turn the hook on anyway, register it under `Stop` in your settings and empty the inbox weekly.

---

## Other tools

`AGENTS.md` is written for any tool. `CLAUDE.md` exists only to import it for Claude Code. `TOOLS.md` covers how each kind of tool reads the brain and how changes get back into it.

---

## Extending

- **A routing row:** edit the table above.
- **A keyword:** edit `.claude-plugin/hooks/keyword-map.json`.
- **A room:** create the folder, add `_INDEX.md`, add a line to the Rooms table and a routing row.
- **A rule:** one line in `AGENTS.md` under "Your own rules", with the date and the reason.
- **A hook:** add the script, register it in `~/.claude/settings.json`, and keep it fast. A slow hook delays every reply.
