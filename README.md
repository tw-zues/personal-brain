# Personal Brain

A memory for Claude Code that you own: plain markdown files in your own private git repo, loaded automatically at the start of every session.

This is a public template of the system I use for my own AI work.

## The problem

A new AI session doesn't know your clients, your rules, or what you've already tried, so you either explain it all again or it guesses.

## What it does

- **Loads your context at startup:** your rules, plus a routing table that tells the AI which file to read for which task.
- **Finds the right file:** keywords in your prompt point to the matching file.
- **Captures what you tell it to remember:** phrases like "from now on" send your message to an inbox for you to review, so your curated files stay clean.
- **Syncs between computers:** it pulls at session start, then commits and pushes at session end.
- **Includes three skills:** competitor teardown, project estimation, and loop-break.

## Why it's built this way

The files are the source of truth, so you can read, edit, and move them, and any AI tool that can read files can use them. The hooks make no AI calls, so they stay fast and free.

## Quick start

**Keep your copy private. Do not fork this repo.** Forks of a public repo are public, and the sync hook pushes everything in the folder.

1. Create an empty private repo on GitHub, then run:

   ```bash
   git clone https://github.com/tw-zues/personal-brain.git ~/personal-brain
   cd ~/personal-brain
   git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_PRIVATE_REPO.git
   git push -u origin main
   ```

2. Fill in `context/preferences/profile.md` and `writing-style.md`.
3. Follow `SETUP.md` to register the hooks. Merge the settings into your existing `~/.claude/settings.json` rather than overwriting it.

## How To Use It (For Any AI Session)

**On every session, in this order:**

1. Read `CLAUDE.md`: session behavior directive
2. Read `ARCHITECTURE.md`: system design + routing table (which files to read for which task)
3. Match the current task to the routing table
4. Read the relevant `_INDEX.md` files
5. Read only the specific files the task needs

**Critical:** read the actual markdown files. Do not use built-in memory tools, scratchpad summaries, or AI-managed memory features to reconstruct what's already in the files. The files are the source of truth.

## Directory Structure

```
personal-brain/
├── CLAUDE.md              <- Session behavior. Read first.
├── ARCHITECTURE.md        <- Routing table + system design. Read second.
├── README.md              <- This file.
├── SETUP.md               <- New-machine setup walkthrough.
├── bootstrap/             <- Templates for per-machine config (settings.json).
├── .claude-plugin/        <- Hooks, slash command files, scripts.
├── context/
│   ├── _inbox.md          <- Unsorted captures. Review and file periodically.
│   ├── customers/         <- One file per client/prospect.
│   ├── history/           <- Synthesized patterns from your past.
│   ├── preferences/       <- Identity, voice, rules.
│   ├── projects/          <- Active campaigns, analyses, experiments.
│   ├── research/          <- Market data, competitive intel.
│   └── ventures/          <- Business entity profiles.
├── skills/                <- Portable Claude Code skill definitions.
└── logs/                  <- Hook logs (gitignored).
```

Every `context/` subdirectory has an `_INDEX.md` file describing its contents. Read the index before opening files in that directory.

## How Sync Works

1. **Session start:** `git pull` to get the latest brain from any other machine
2. **Session end:** `git commit && push` to save new context

Once the hooks are registered, they handle sync automatically (`sync-start.sh` and `sync-stop.sh`).

If running manually: just `git pull` before working and `git push` when done.

## What To Do With New Information

When the AI learns something worth saving:

| Type | File it in |
|------|------------|
| Specific company or person | `context/customers/{name}.md` |
| Active initiative | `context/projects/{name}.md` |
| Your identity, style, or rules | `context/preferences/{topic}.md` |
| Business entity | `context/ventures/{name}.md` |
| Market data / competitors | `context/research/{topic}.md` |
| Pattern from your past | `context/history/{topic}.md` |
| Doesn't fit any room | Stage in `context/_inbox.md`, ask where it belongs |

After filing, update the directory's `_INDEX.md`.

## Anti-Patterns (Things AI Should NOT Do)

- Do not use built-in memory palace, scratchpad, or AI-managed memory tools to "remember" things that should be in the brain. Write them to the brain instead.
- Do not construct summaries of the brain in conversation context. Read the actual files when you need them.
- Do not ignore the routing table and scan all files. Use the routing table to load only what the task needs.
- Do not create a new top-level directory without asking first.
- Do not skip reading `CLAUDE.md` and `ARCHITECTURE.md` at session start.

## Customizing

This is a template. Make it yours:

1. **Fill in your profile**: `context/preferences/profile.md`
2. **Add your writing style**: `context/preferences/writing-style.md`
3. **Add your first customer**: copy `context/customers/_TEMPLATE.md`
4. **Add your first venture**: copy `context/ventures/_TEMPLATE.md`
5. **Customize the routing table**: edit `ARCHITECTURE.md` to match your work
6. **Add keyword triggers**: edit `.claude-plugin/hooks/keyword-map.json`
7. **Adapt the slash command files**: create new `.md` files in `.claude-plugin/commands/`

## License

MIT. See `LICENSE`.
