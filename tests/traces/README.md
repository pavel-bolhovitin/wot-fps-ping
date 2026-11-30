# Real traces

Trace files of the mod from the game, made short, played back by `tests/scenario/test_traces.py`: the mod must change
state as it did in the game, log no error, and keep its invariants under every mutation of the trace (calls doubled,
dropped, swapped).

To add one:

1. Play with `TRACE_LEVEL = 2` (or 3 for every frame) in `config.py`.
2. Make a trace file from `logs/sagtary.fps_ping/` in the game folder short, into here, named to say what it holds:

   ```text
   C:\Python27\python.exe tools\trace_compact.py <game folder>\logs\sagtary.fps_ping\trace_<date>.log tests\traces\<date>_<what>.log
   ```

   All the game's events and the mod's state changes stay; the frames go (each update keeps their count); the
   updates stay only around what is worth seeing, and the time between is cut out (see `tests/support/compact.py`).
   A battle of 10 minutes becomes about 1 minute and 1500 lines.
3. Run the tests: `C:\Python27\python.exe -m unittest discover -s tests -t .`

`tools/trace_report.py <file>` shows what a trace holds: the timeline, the counts of each call, the update timing.

## What is here

A session of 2026-11-30 (version 1.2.0): the game started, 7 random battles, the game closed. No errors.

| File | What is in it |
| --- | --- |
| `2026-11-30_0_session-start.log` | init, the hangar, the first arena |
| `2026-11-30_1_battle_alt_minimized.log` | Alt 5 times; the game minimized for 36 s (10 fps); hitches |
| `2026-11-30_2_battle_quiet.log` | no Alt |
| `2026-11-30_3_battle_one-alt.log` | Alt once |
| `2026-11-30_4_battle_minimized-to-end.log` | the game minimized from the middle of the battle to its end |
| `2026-11-30_5_battle_alt-x6.log` | Alt 6 times |
| `2026-11-30_6_battle_alt-burst.log` | Alt 4 times in 10 s; Alt let go between an update and its graph redraw |
| `2026-11-30_7_battle_hitches_session-end.log` | low fps with hitches of 0.5 s; the game closed from the hangar |

A replay of the same day, opened from the game's start, rewound 10 times (version 1.2.0 with the line removed at
`_dispose`). No errors.

| File | What is in it |
| --- | --- |
| `2026-11-30_replay_0_start.log` | init, the replay's avatar |
| `2026-11-30_replay_1_alt_rewind.log` | 1x, Alt 3 times, the first rewind |
| `2026-11-30_replay_2_alt_speeds_lag.log` | Alt 4 times, 2x and 0.25x, recorded lag |
| `2026-11-30_replay_3_short-rewind.log` | rewound again within seconds |
| `2026-11-30_replay_4_short-rewind_alt.log` | the same, with Alt |
| `2026-11-30_replay_5_speeds-8x-16x_lag.log` | 8x and 16x (an update every frame), recorded lag |
| `2026-11-30_replay_6_speeds-4x-16x.log` | 4x, 16x, 0.5x |
| `2026-11-30_replay_7_slow_game-closed.log` | 8x, 0.25x; the game closed while the replay plays |

What the traces show of the game:

- Into a battle: `onArenaCreated`, `onAccountBecomeNonPlayer`, `onAvatarBecomePlayer`; the page
  (`DebugPanel._populate`) 1.0–1.1 s later; `onAvatarReady` 3.3–3.8 s after the page.
- Out of a battle: `onAvatarBecomeNonPlayer`; the page goes (`DebugPanel._dispose`) 0.07–0.16 s later;
  `onAccountBecomePlayer` and `onAccountShowGUI` 1.3–1.8 s later.
- The game closed: `onAccountBecomeNonPlayer`, `onDisconnected`, then `fini`.
- Every event comes once; Alt gives one down and one up, none repeated while held.
- `BigWorld.statPing()` gives 1 while the battle loads (the first 1–3 s, mixed with real values), 0 once 33–35 s
  after `onAvatarReady` (the countdown ends), in 2 battles of 7 also 1 in the last update. A float, new nearly every
  update; it stays the same while the game is minimized.
- 3–4 fps for the first half second after `onAvatarReady`, the cap (180 fps) within 2 s; 10 fps minimized.
- Lag: 28–63 episodes a battle, most of one update (0.2 s), the longest about 2 s.

What the replay shows:

- Opened from the game's start: `init`, `onAvatarBecomePlayer`, the page 1.3 s later, `onAvatarReady` 3.1 s after the
  page. No account or arena events.
- A rewind loads the replay again: `onAvatarBecomeNonPlayer`; `onAvatarBecomePlayer` 2.6 s later; the old page
  disposed and the new one made 0.15 s after that, in one go; `onAvatarReady` 0.5 s later. `BigWorld.time()` starts
  again at 25 s; 1–2.4 s after `onAvatarReady` one frame that long seeks to where the replay was (the game time jumps
  by up to 800 s).
- At `_dispose` the panel's Flash is still there: the line was removed every time (`removeChild onPage=True`).
- The game closed while the replay plays: `onAvatarBecomeNonPlayer`, then `fini`, no `_dispose`.
- `BigWorld.callback` delays run in game time: at 16x an update every frame (80 a second), at 0.25x one every 0.8 s.
- The values come from `g_replayCtrl`: ping 34–41, fps 125–144 (whole numbers), lag 33 updates of 4885.
