# Personal Brain

A memory for your AI tools that you own: markdown files in your own private git repo, read by whichever AI you happen to be using.

This is a public template of the system I use for my own AI work.

## The problem

A new AI session doesn't know your clients, your rules, your history, or what you already tried. So you explain it again, or it guesses. Each tool that does remember keeps that memory to itself, where you can't read it, move it, or give it to the next tool.

## What this is

- **One folder of text files** that holds who you are, the people and projects in your life, what you have learned, and the rules you want an AI to follow.
- **A one-page core (`AGENTS.md`)** that any AI tool reads first.
- **A routing table and an index in every folder,** so an AI opens the three files a task needs instead of guessing from three thousand.
- **A method for importing what you already have** (notes, email, chat history, recordings) without burying the useful parts.
- **Hooks for Claude Code** that load the brain at the start of a session, point to relevant files as you type, sync between computers, and report when something is broken.

## Why it's built this way

- **You own it.** The files are the source of truth. You can read them, edit them, move them, and delete them.
- **It outlasts any tool.** Models and products change every few months. A folder of text does not care which one you use next.
- **Retrieval is the hard part.** Storing text is easy. Everything here is aimed at getting the right few files in front of the AI.
- **The hooks make no AI calls,** so they are fast and cost nothing.

## Start here

| You want to | Read |
|---|---|
| Set it up on a computer | `SETUP.md` |
| Bring your existing data in, and keep it current | `INGEST.md` |
| Connect an AI tool other than Claude Code | `TOOLS.md` |
| Understand the layout, the indexes, and how files are written | `ARCHITECTURE.md` |
| See the rules every AI session follows | `AGENTS.md` |

**Keep your copy private. Do not fork this repo.** Forks of a public repo are public, and the sync hook pushes everything in the folder. `SETUP.md`, step 2, shows the safe way to make your own copy.

## How it works, in one minute

```
1. Core      AGENTS.md                loads in full at the start of every session
2. Map       the routing table         "a question about a person -> people/"
3. Index     people/_INDEX.md          one line per file in that room
4. File      people/dana-reyes.md      opened only because the index said so
```

The AI goes down that list only as far as the task needs. That is the whole design: a small top that is always loaded, and a large bottom that is read on demand.

New information goes the other way. You tell the AI to save something, it proposes where it belongs, you say yes, and it writes the file and the index line. Raw data never goes in: exports and recordings stay in a folder outside the brain, and the brain holds what was learned from them.

## What's in the box

```
personal-brain/
├── AGENTS.md          The core. Any AI tool reads this first.
├── ARCHITECTURE.md    Layout, routing table, indexes, file conventions.
├── INGEST.md          Importing data and keeping it current.
├── TOOLS.md           Connecting each kind of AI tool.
├── SETUP.md           Setting up a computer.
├── context/           The brain itself, in rooms, each with an _INDEX.md.
├── tools/             Scripts for importing: take stock of a folder, split big files.
├── .claude-plugin/    Hooks and command files for Claude Code.
├── bootstrap/         Settings template and a paste-in core for chat tools.
└── skills/            Three reusable skills.
```

## What it does not do

- **It is not a search engine or a database.** At tens of thousands of files you would want one alongside it.
- **It does not sort your data for you.** Importing is work you do with an AI, a source at a time, approving what goes in. `INGEST.md` makes that work orderly; it does not make it disappear.
- **Only Claude Code gets the automatic parts.** Other tools read the same files and follow the same core, and you sync by hand (`TOOLS.md`).
- **Sync is simple on purpose.** When two computers change the same lines, the sync stops on that computer and the health check tells you at the next session. Nothing merges two versions for you.
- **It is built for one person.** A team needs access levels, an owner for the rules, and a place for secrets. That is a different design.

## License

MIT. See `LICENSE`.
