---
name: show-file-wrangler
description: Rename and file the recordings and downloads from a recurring show, meeting or session into a consistent naming scheme and folder structure, with a preview first and nothing overwritten. Use this whenever someone has podcast, livestream, webinar or meeting files to organise, says "rename these recordings", "file this week's downloads", wants a script for a repetitive file-shuffling chore after every episode or session, or has a downloads folder full of files with auto-generated names.
---

# Show file wrangler

After every recording there are the same few files: audio, video, maybe a transcript and a thumbnail, each with a name some service generated. Someone renames them, moves them, and occasionally gets it wrong. It is a five-minute chore done a hundred times a year, which makes it exactly the kind of thing to hand to a script. The person should not need to learn the scripting language; they describe what they want, and you produce something they run with one click.

## Step 1: Learn the pattern

Ask for, or work out from examples:

- **Where the files arrive.** Usually a downloads folder.
- **How to recognise them.** Extensions, a word the service puts in the name, the date.
- **Where each kind goes.** Audio here, video there, transcripts somewhere else.
- **The naming scheme.** For example `ep.<number> - <title-slug> - <date>.<ext>`.
- **How to know the episode number and title.** In the file name? In a transcript's first line? Typed in when the script runs? The next number after the highest one already filed?
- **What happens to the originals.** Move, or copy and keep.

Show two or three real file names transformed by the proposed scheme and confirm before writing anything.

## Step 2: Write the script

Use what the person's machine already has: PowerShell on Windows, a shell or Python script elsewhere. Build it so that it:

1. **Finds candidate files** by the agreed pattern, only in the agreed folder, only recent ones (for example the last two days) unless told otherwise.
2. **Works out the new name and destination** for each.
3. **Shows a preview table** and asks to proceed:

   ```
   From                                    To
   GMT20260315-recording.m4a           ->  Audio/2026/ep.551 - return-of-the-composite-model - 2026-03-15.m4a
   GMT20260315-recording.mp4           ->  Video/2026/ep.551 - return-of-the-composite-model - 2026-03-15.mp4
   3 files, 1.8 GB. Proceed? (y/n)
   ```

4. **Copies, then verifies, then removes.** Copy to the destination, confirm the size (or a checksum for anything important), and only then delete the original, if moving was requested. A move that fails halfway across drives can lose a recording that cannot be made again.
5. **Shows progress** for large files, so a long copy does not look like a hang.
6. **Writes a log line** per file: time, from, to, result.
7. **Ends with a clear summary** and waits for a key press, so a double-clicked window does not vanish before it can be read.

## Rules that protect the recordings

- **Never overwrite.** If the destination exists, stop for that file and say so. Do not add "(1)" silently and do not replace.
- **Preview by default.** The script does nothing until the person confirms. Provide a `-WhatIf` or `--dry-run` mode that only prints.
- **Touch only what matches.** A downloads folder holds everything. Match narrowly and list what was skipped.
- **Do not guess an episode number.** If it cannot be determined with confidence, ask. A wrong number propagates into every later file.
- **Safe to run twice.** If the files are already filed, the second run reports "nothing to do".
- **Cloud-synced folders.** If the destination syncs to a cloud drive, files may be online-only placeholders or mid-sync. Check that a copied file is fully present before deleting its source.
- **Keep it readable.** Settings (folders, pattern, naming scheme) at the top of the script as named values with comments, so the person can change a path without understanding the rest.

## Making titles into file names

- Lower case, words joined with hyphens.
- Remove characters that are not allowed in file names: `\ / : * ? " < > |`.
- Collapse repeated hyphens; trim leading and trailing ones.
- Keep it under a sensible length so full paths stay within system limits.
- Use ISO dates, `YYYY-MM-DD`, so files sort correctly.

## Hand over

- The script, with a one-line way to run it.
- A short note: what it looks for, where things go, how to change the settings, where the log is.
- An offer to add it to a shortcut or a scheduled task, if they want it fully hands-off. Scheduled runs should still refuse to overwrite and should log.

## Check before you finish

- The naming scheme was confirmed on real examples.
- A dry run prints the plan and changes nothing.
- A destination collision stops that file without overwriting.
- Originals are removed only after a verified copy.
- Running it a second time does nothing and says so.
