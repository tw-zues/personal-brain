# Connecting your AI tools

The brain is a folder of text files, so any AI tool can use it. What differs is how each tool reaches the files and whether it can write changes back. Find your tool's kind below.

**The one rule for every tool:** it reads `AGENTS.md` first, then follows the routing table in `ARCHITECTURE.md` to the files a task needs. If a tool has done that, it is using the brain. If it is answering from its own memory of you, it is not.

AI products change quickly. This file describes kinds of tools and what to check, because a claim about one product's current features would be out of date within months.

---

## Kind 1: tools that work in a folder on your computer

Coding agents and desktop agents that read and write files: Claude Code, and others that work the same way.

**Claude Code** is the tool this template is built around. `SETUP.md` covers it: one import line loads the core in every session, and hooks pull the brain at the start, point to relevant files on each prompt, and push changes after each reply.

**Other agents that work in a folder:**

1. Clone the brain to the same place on that computer (`~/personal-brain`).
2. Tell the tool to load `AGENTS.md` at the start of every session. Many agents read a file named `AGENTS.md` from the folder they are started in, and most have a global instructions file. Check your tool's documentation for where its always-loaded instructions go, and put this line there:

   ```
   Before anything else, read ~/personal-brain/AGENTS.md and follow it. It tells you where everything else is.
   ```
3. Sync by hand until you have confirmed what the tool does: `git pull` before a session, `git add -A && git commit -m "update" && git push` after one. The automatic sync in this template is wired to Claude Code's hooks only.

**Check it worked:** in a new session, ask "Who am I, and which file did you read to know that?" It should name `context/preferences/profile.md`.

## Kind 2: tools that reach your git host over the internet

Web and mobile assistants and hosted agents that can read a repository through a connector or an access token.

1. Give the tool access to **the brain repo only.** On GitHub, create a fine-grained personal access token, select only the brain repository, and grant "Contents" permission: read-only if the tool should only read, read and write if it should save changes. Never give a tool a token that covers all your repositories.
2. Give it this standing instruction, in whatever the tool calls its custom instructions or project instructions:

   ```
   My context lives in the git repository <owner>/<repo>. At the start of every conversation,
   read AGENTS.md from it and follow it. Use the routing table in ARCHITECTURE.md to decide
   which other files to read. Read files from the repository whenever I ask about my work or
   my life. Do not answer from memory when the repository would have the answer.
   ```
3. Decide whether it writes. A tool that can commit is convenient and is also one more thing that can put a mistake in your brain. A reasonable start: read-only, and when it learns something worth saving it gives you the text to file from a tool you trust more.

**Things to know**

- A token is a key to everything in the brain. Store it only in the tool that needs it, give it an expiry date, and revoke it when you stop using the tool.
- Read each tool's data policy before connecting it. Whatever the tool reads from your brain is sent to that company's servers.
- These tools usually read at the moment you ask. Something you saved from another tool a minute ago is visible only once it has been pushed.

## Kind 3: chat tools with no access to your files

Tools where all you have is a custom instructions box and file upload.

1. Paste `bootstrap/paste-in-core.md` into the tool's custom instructions.
2. Upload the handful of files the tool needs most: `AGENTS.md`, `ARCHITECTURE.md`, `context/preferences/profile.md`, `context/preferences/writing-style.md`, and the files for whatever you use that tool for.
3. Uploaded copies go stale. Put a date in your calendar to replace them, or better, move that work to a tool of kind 1 or 2.
4. To save something learned there, ask for it "as a note for my brain, with the file it belongs in", and file it from a tool that can write.

## Kind 4: an agent or bot you build yourself

An agent on any model's API, a scheduled job, a bot in your team chat.

- **Give it file tools, not a copy of the brain.** Read a file, list a folder, search text. Then put `AGENTS.md` and the routing table in its system prompt and let it fetch what it needs. Loading the whole brain into a prompt is slow, expensive, and worse than routing.
- **Decide what it may write.** A safe default for an unattended agent: it may add records (`INGEST.md`, section 7) and may propose changes to notes, and a person approves the proposals.
- **Give it its own identity.** Its commits should carry its own name, so `git log` shows what a person did and what an agent did.

---

## Using several tools at once

- **One brain, many readers.** Every tool points at the same repo. Never keep a second copy that a tool edits on its own.
- **Changes reach the others through git.** A tool that writes must commit and push, and a tool that reads must pull or read the remote.
- **Start every write with a source line** naming the tool, the model and the computer (`AGENTS.md`). When something in the brain looks wrong, that line tells you which tool wrote it.
- **Different tools forget the rules at different rates.** If a tool keeps skipping `AGENTS.md`, make its standing instruction shorter and blunter, and say at the start of a session: "Read my brain's AGENTS.md first."
- **A tool's own memory feature is not the brain.** Let it remember small things about how you like to talk to it. Facts about your life and work go in the files, where every tool can read them.

## What the other tools do not get

The session-start loading, the keyword pointers, the ask-before-guessing reminder, the automatic sync and the health check are Claude Code hooks. In any other tool, the same behavior depends on the tool following the instructions in `AGENTS.md`, and on you syncing. That is a real difference, and it is why the core is one short page: a short file is the one a tool actually reads.
