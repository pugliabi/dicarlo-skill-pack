---
name: eight-bit-game
description: Design and build a small retro, 8-bit style browser game from an idea, starting with a short design session and ending with a single playable file and an optional shared leaderboard. Use this whenever someone wants to make a game, a mini-game, an arcade or pixel-art game, something fun for a talk, a team event or a conference booth, or wants to learn how agents build software by making something playful.
---

# Eight-bit game

Building a small game is the fastest way to learn how to direct an agent: the feedback is immediate, the requirements are things you can feel, and nobody is hurt when it goes wrong. Retro constraints help. A tiny screen, a handful of colours and one or two buttons force the design to be about the idea, not the polish. The goal is something a stranger can pick up and enjoy within a minute.

## Step 1: The design session (before any code)

Do not start building from a one-line idea. Spend a few minutes settling these, one question at a time:

- **The fantasy.** What is the player? What are they doing? One sentence.
- **The core loop.** The thing the player does over and over, every few seconds. Jump, dodge, catch, match, shoot. One verb, maybe two.
- **Win and lose.** How does a round end? What is the score?
- **The twist.** The one thing that makes this game this game. Tie it to the theme. A game for a data conference could have you catching falling rows before they hit the lakehouse.
- **Controls.** Keyboard and touch. Two or three inputs at most.
- **Length of a round.** Thirty to ninety seconds. Short rounds mean "one more go".

Write the answers into a half-page design note. Show it and get a yes before building.

## Step 2: The constraints (these give the look)

- **Low resolution, scaled up.** Draw on a small canvas, around 160 by 144 or 256 by 240, and scale it with crisp pixels. No smoothing.
- **A limited palette.** Sixteen colours or fewer, chosen once.
- **Sprites on a grid.** 8 by 8 or 16 by 16 pixels. Draw them as small arrays of palette indexes in the code, so they are editable as data.
- **Chunky text.** A pixel font drawn from a small bitmap, or large blocky system text.
- **Simple sound.** Short synthesised beeps for jump, hit, score and game over. A few notes of music at most. Sound starts only after the player's first input, because browsers require that.
- **One file.** HTML, styles and script together, no downloads, no build step. It should run by opening the file.

**Original characters only.** Invent the hero, the enemies and the world. Do not copy characters, sprites, names or music from existing games, however familiar.

## Step 3: Build in playable slices

Get to "something moves" quickly and keep it playable at every step.

1. A blank canvas with the player on it, moving.
2. The core loop: the thing to dodge, catch or hit.
3. Collision and score.
4. Lose condition and restart.
5. Difficulty that rises gently.
6. Title screen, game-over screen, high score kept locally.
7. Sound.
8. Juice: a screen shake on hit, a flash on score, a brief pause on impact. Small touches that make it feel good.

After each slice, the person plays it. Tune by feel: "jump is floaty", "too hard too soon". Change one number at a time.

## Step 4: Make it fair and fun

- **The first ten seconds are easy.** Nobody should lose before they understand the game.
- **The player can always see why they lost.**
- **Controls respond instantly.**
- **Restart is one key press.** No menus between a loss and the next attempt.
- **Keep all tuning numbers in one block** at the top: speeds, gravity, spawn rates. This is what gets changed most.
- **Fixed time step** for game logic, so it plays the same on fast and slow machines.
- **Works on a phone:** touch controls and a canvas that fits the screen.

## Step 5: Leaderboard (optional)

A shared scoreboard turns a toy into an event.

- **Keep it optional.** The game works fully offline with a local high score. The shared board is an extra.
- **What to store:** a short player name, the score, a timestamp. Nothing else.
- **Where:** a small table in a database behind a tiny endpoint. On Fabric, a SQL database with an app in front of it works well, and the scores are then ready for a report. A public endpoint that accepts scores needs the usual protections: insert-only access, length limits on the name, and a rate limit.
- **Scores can be faked.** Anyone can send a number. For a fun event, a sanity limit on the maximum plausible score is enough. Say so; do not promise it is cheat-proof.
- **Filter names.** Short length, a basic block list. Something will be typed on a conference screen.

## Rules

- **Fun first.** If a feature does not make it more fun in the first minute, leave it out.
- **Do not polish before it is playable.**
- **One idea.** A second mechanic goes in the next game.
- **No tracking.** A game for fun does not need analytics on its players.

## Check before you finish

- The design note was agreed before building.
- A new player understands the game within ten seconds without instructions.
- A round can be lost and restarted with one key press.
- It runs from a single file, on desktop and phone.
- All characters and art are original.
