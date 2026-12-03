# FPS, Ping and Lag by Sagtary

A World of Tanks mod that shows FPS, ping and lag in battle and in replays, in place of the game's own FPS/ping panel.

## What it shows

One line in the top left corner. Hold **Alt** (the game's extended info key) to see more: the graphs, 1% low and the
lag history. In replays the line also shows the FPS recorded in the replay.

Each number keeps a place as wide as the most digits it has had since the game started (at least 2), so the line does
not move while the numbers change. It moves only when a number gets a digit more than ever before.

### FPS

#### Current FPS

Frames per second now. Example: `338fps`.

- Counted over the last second, from the time of every frame.
- In a replay: the FPS of the playback now.

#### FPS graph

FPS history for the last 30 seconds, newest on the right. Alt only.

- One point per second, white.
- The scale goes from 0 to the highest point, so a drop stands out.

#### 1% low

FPS of the slowest moments. Alt only. Example: `237low`.

- The FPS of the slowest 1% of the time over the last 30 seconds.
- Shows stutters that the average FPS hides: 379fps with 237low means short drops to about 237.

#### Replay FPS

FPS of the recorded battle. Replays only. Example: `255replay`.

- The FPS the game's own panel showed when the battle was played and recorded.

### Ping

#### Current ping

Ping to the server in milliseconds. Example: `44ms`.

- The same value as the game's own panel showed.
- In a replay: the ping recorded in it.
- During lag it freezes at the last value.

#### Ping graph

Ping history for the last 30 seconds, newest on the right. Alt only.

- One point per second, coloured with the game's own scale for server ping in the hangar:
  - green: up to 59 ms (good);
  - yellow: 60–119 ms (normal);
  - red: 120 ms and more (high).
- Each segment between two points, with the fill under it, takes the colour of its higher end: a spike to 131 ms
  is red down to the bottom.
- The dot at the end has the colour of the current ping.

### Lag

#### Lag lamp

Connection to the server now.

- Green: updates from the server arrive.
- Red: updates stopped, so the ping and the positions of other tanks are out of date. It turns red within 0.4 s.
- This is the game's own lag signal, the lamp of its panel. High ping alone does not make it red.
- In a replay: the lag recorded in it.

#### Lag ticks

Lag history for the last 30 seconds, newest on the right. Alt only.

- One tick per second.
- Short and green: no lag in that second.
- Tall and red: there was lag at least once in that second.

### Clock

The time on your computer, at the end of the line. Example: `21:05` or `9:05 PM`.

- With Alt held: with seconds, `21:05:37`.
- In your Windows time format, 12- or 24-hour: the short format, with Alt the long one. 24-hour if the format cannot
  be read.
- In a replay: the time now, not the time of the recorded battle.

## Installation

![Copy the file into the game version folder in mods](docs/install-guide.png)

Copy `sagtary.fps_ping_<version>.wotmod` into `mods/<game version>/` in the game folder, where `WorldOfTanks.exe` is.

## Report a bug

[Create an issue](https://github.com/pavel-bolhovitin/wot-fps-ping/issues/new). No GitHub account? Write in the
comments on WGMods.

## Build

Build with Python 2.7, the game's Python version:

```text
C:\Python27\python.exe build.py            # build/<id>_<version>.wotmod
C:\Python27\python.exe build.py --install  # also copy it into the game's mods folder
```

The game folder is `D:\programs\World_of_Tanks_EU` unless the `WOT_DIR` environment variable says otherwise.

The build first checks that only the WoT API layer (`src/gui/mods/sagtary_fps_ping/wot_api/`) imports the game, then
runs the tests. To run the tests alone:

```text
C:\Python27\python.exe -m unittest discover -s tests -t .
```

The tests run the mod against a simulated game (`tests/support/`): small tests of each part, and big ones of whole
battles and replays, with the game's calls doubled, dropped, reordered or failing.

## Trace logs

Off in the released mod (`TRACE_LEVEL = 0` in `config.py`): it makes no files, and only its start line, warnings and
errors go to the game's own log. For an investigation set 1 (events, a few KB a battle), 2 (also calls) or 3 (every frame,
about 15 MB a battle). Then the mod writes what the game calls and what it does into `logs/sagtary.fps_ping/` in the game
folder: a file a battle, the last 20 battles kept (`TRACE_BATTLES`). To see what a file holds:

```text
C:\Python27\python.exe tools\trace_report.py <trace file>...
```

A trace made short into `tests/traces/` is played back by the tests (see `tests/traces/README.md`):

```text
C:\Python27\python.exe tools\trace_compact.py <trace file> tests\traces\<name>.log
```
