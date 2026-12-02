# Setting up a computer

This gets one computer from nothing to a working brain in Claude Code. Do the steps in order. Each one ends with a check.

Written and run on Windows with Git Bash. The same steps apply on macOS and Linux with the path changes noted at the bottom. **The macOS path has not been tested by the author,** so if a step fails there, the log files named in Troubleshooting will say why.

You can also hand this file to your AI: "Read SETUP.md in my brain folder and walk me through it one step at a time. Ask before you change any file outside the brain folder."

---

## What you are setting up

| Piece | What it does | Where it lives |
|---|---|---|
| The brain | Your context, as markdown files | A folder in your home folder, in your own private git repo |
| The import line | Loads the core (`AGENTS.md`) in every Claude Code session, in any folder | `~/.claude/CLAUDE.md` |
| The hooks | Pull at session start, point to relevant files on each prompt, push after each reply | Scripts in the brain, registered in `~/.claude/settings.json` |
| Memory | Claude Code's own memory notes, saved into the brain so they sync | `context/memory/` |

Other AI tools are covered in `TOOLS.md`.

---

## Step 1: Tools

You need git, bash and Python 3.8 or newer.

- **Windows:** install Git for Windows (it includes Git Bash) and Python from python.org or with `winget install Git.Git Python.Python.3.12`. Download only from the publisher.
- **macOS:** git and bash are already there once the command line tools are installed (`xcode-select --install`). Install Python 3 if `python3 --version` fails.

**Check** (in Git Bash on Windows, Terminal on a Mac):

```bash
git --version
python --version || python3 --version
bash --version
```

Each prints a version. On Windows, if `python` opens the Microsoft Store, turn off the `python.exe` and `python3.exe` entries under Settings > Apps > Advanced app settings > App execution aliases.

## Step 2: Your private repo

**Do not fork this template.** A fork of a public repository is public, and the sync hook pushes everything in the folder.

1. On your git host, create a new **private**, empty repository (no README). Call it whatever you like.
2. Then:

```bash
git clone https://github.com/tw-zues/personal-brain.git ~/personal-brain
cd ~/personal-brain
git remote set-url origin https://github.com/YOUR_USERNAME/YOUR_PRIVATE_REPO.git
git push -u origin main
```

**Check:** open the repository page on your git host. It shows the files and a "Private" label. `git remote -v` shows your repository, not the template.

## Step 3: Make it yours

1. `AGENTS.md`: fill in the **Who** line near the top.
2. `context/preferences/profile.md`: who you are, what you do, how you like to work. This is the most valuable file in the brain. Talking it through works well: "Interview me to fill in my profile. One question at a time."
3. `context/preferences/writing-style.md`: how you write, with two or three real samples.
4. Delete rooms you will not use (for example `customers/`), along with their rows in the routing table in `ARCHITECTURE.md`.

**Check:** `profile.md` no longer contains comment placeholders.

## Step 4: The import line

Create `~/.claude/CLAUDE.md` if it does not exist, and add this on a line by itself:

```
@~/personal-brain/AGENTS.md
```

If the file already has content, keep it and add the line. If you cloned somewhere else, change the path.

**Check:** start a new Claude Code session in any folder and ask "What are your ask-first rules?" It lists the six from `AGENTS.md`.

## Step 5: Register the hooks

Hooks are registered in `~/.claude/settings.json`. The template for the entries is `bootstrap/claude-settings.json.template`.

1. Find your brain's full path. In the brain folder run `pwd -W 2>/dev/null || pwd`. You get something like `C:/Users/you/personal-brain` or `/Users/you/personal-brain`.
2. Open the template. Replace every `BRAIN_PATH` with that path. Use forward slashes on Windows too.
3. **If `~/.claude/settings.json` does not exist,** save the edited template there and delete the `_how_to_use` line.
   **If it exists, merge by hand:** copy the `autoMemoryDirectory` line and the four blocks inside `"hooks"` into your file. If your file already has a `hooks` section, add these entries to the matching event lists. Never overwrite a settings file that already has content.
4. Restart Claude Code.

The simplest way to do the merge: "Read bootstrap/claude-settings.json.template and my ~/.claude/settings.json. Show me the merged result with BRAIN_PATH filled in, and write it only after I say yes. Make a backup copy of my settings file first."

**Check:**

- A new session shows "Brain loaded" at the start.
- Your first prompt carries a system note that begins `LOAD-BEARING INFERENCE CHECK`.
- `python .claude-plugin/hooks/brain_health.py` (run from the brain folder) prints OK for the registration lines.

**What the sync hook does, so nothing surprises you:** after every reply it commits everything in the brain folder that `.gitignore` does not exclude, and pushes it to your private repository. Files over 50 MB are left out and reported by the health check. It runs in the background, so a reply never waits for it.

## Step 6: Command files (optional)

`.claude-plugin/commands/` holds a few ready-made commands (`/status`, `/week-retro`, `/office-hours` and others). To use them:

```bash
mkdir -p ~/.claude/commands && cp ~/personal-brain/.claude-plugin/commands/*.md ~/.claude/commands/
```

Read each one first and delete the ones that do not fit your work. Several were written for a sales-led business.

Skills in `skills/` are installed the same way into `~/.claude/skills/`. See `skills/README.md`.

## Step 7: Final check

| Test | Do this | Passes when |
|---|---|---|
| Core loads | New session: "Who am I, and which file told you?" | It answers from `profile.md` and names it |
| Routing | "What do you know about <a person or project you added>?" | It reads that room's index, then the file |
| Sync out | Ask it to add a line to a file in the brain, wait a minute, look at your repository online | A new commit named `brain-sync: ...` |
| Sync in | Edit a file on the git host's website, then start a new session | The session sees the edit |
| Health | `python .claude-plugin/hooks/brain_health.py` | `0 problem(s)` |
| Tools | `python -m unittest discover -s tools/tests` | All tests pass |

Then go to `INGEST.md` to bring your existing data in.

---

## A second computer

Repeat steps 1, 4 and 5, and in step 2 clone **your private repository** directly:

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_PRIVATE_REPO.git ~/personal-brain
```

Keep the folder in the same place relative to your home folder on every computer. The hook registration (`settings.json`) and the import line are per computer and do not sync.

## macOS and Linux

- Paths are `/Users/you/personal-brain` (macOS) or `/home/you/personal-brain` (Linux).
- Use `python3` where a command above says `python`. The hooks find whichever one works.
- Everything else is the same.

## Troubleshooting

**The session does not seem to know the brain.** Check the import line (step 4) and the hooks (step 5). Then run the start hooks by hand and read what they print:

```bash
bash ~/personal-brain/.claude-plugin/hooks/sync-start.sh
bash ~/personal-brain/.claude-plugin/hooks/run-python.sh ~/personal-brain/.claude-plugin/hooks/load-brain.py
```

**Nothing is being pushed.** Read `~/personal-brain/logs/sync-stop.log`. Run `git -C ~/personal-brain push` by hand to see the real error. The usual causes are a sign-in that expired and a file too large for the host.

**The health check says "two computers changed the same lines".** Both copies edited the same part of a file before either synced. The hook undoes its own attempt and leaves your files as you had them, with your change saved in a commit on this computer. In the brain folder, tell your AI: "Run git pull --rebase in my brain, show me each conflict with both versions, and let me choose." Then the next sync goes through. Until you do, this computer keeps working but stops sending and receiving changes.

**Every hook seems to run twice.** They are registered twice. Each script should appear once in `~/.claude/settings.json`.

**A push is refused for a large file.** The size guard leaves out files over 50 MB, but a file committed before the guard existed can still block you. Ask your AI to remove it from the unpushed commits, and move the file to your raw folder (`INGEST.md`, section 2).

**The hooks are silent by design.** Every hook exits cleanly on an error so it can never block a session. The price is that failures are quiet. The health check is how you find them: it runs at every session start and puts problems at the top.

## If your git host is down, or you stop using all of this

The brain is a folder of text files on your disk. Every file opens in any editor, and any AI can be handed the files by hand. Nothing here is in a format that needs this template to read it.
