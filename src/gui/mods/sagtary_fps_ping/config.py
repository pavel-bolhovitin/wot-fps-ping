# -*- coding: utf-8 -*-
"""Settings: errors, trace, timing, statistics windows, layout and look."""

# Same rate as the game's own debug panel (debug_ctrl.DebugController).
UPDATE_INTERVAL = 0.2
# FPS is counted over the frames of the last FPS_WINDOW seconds.
FPS_WINDOW = 1.0
# The game's own FPS/ping panel is hidden while the line is on the battle page; the line takes its place. When the
# line is removed, also after an error, the game's panel is shown again.
HIDE_GAME_PANEL = True

# Errors: an error in the mod is logged, the line is removed (the game's own panel is shown again) and the battle's
# loop stops; the mod starts afresh with the next battle page and battle. After MAX_ERRORS errors in a game session
# the mod is off until the game restarts. 1: off on the first error.
MAX_ERRORS = 3

# Trace: what the game calls, what the mod reads from it and what the mod does, in files of the mod's own (see log.py):
# in TRACE_DIR, relative to the game folder; a file a battle, the newest TRACE_BATTLES battles kept, whatever their size.
# TRACE_LEVEL: 0 off; 1 events: the game's events, the mod's state changes, warnings and errors; 2 calls: also every
# value read from the game, every callback but the frame's and each update (about 25 lines a second in battle, some
# 6 MB an hour); 3 frames: also every frame's callback (2 lines a frame, some 60 MB an hour at 150 FPS).
TRACE_LEVEL = 3
TRACE_DIR = 'logs/sagtary.fps_ping'
TRACE_BATTLES = 20

# time.clock() is wall time only on Windows; elsewhere it is CPU time and runs slower than the wall clock, time.time().
# If it runs slower than this ratio after CLOCK_CHECK_TIME seconds, frames are timed by BigWorld.timeExact()
# (1 ms steps) instead.
CLOCK_MIN_RATIO = 0.5
CLOCK_CHECK_TIME = 1.0

# 1% low FPS: share of the window time, window length in whole seconds, and histogram bin width in seconds.
LOW_SHARE = 0.01
LOW_WINDOW = 30
LOW_BIN = 0.00005

# Graphs: once per GRAPH_INTERVAL a point with the shown value, redrawn at the same time;
# GRAPH_SECONDS of points, newest on the right.
GRAPH_INTERVAL = 1.0
GRAPH_SECONDS = 30
GRAPH_EVERY = int(round(GRAPH_INTERVAL / UPDATE_INTERVAL))
GRAPH_POINTS = int(round(GRAPH_SECONDS / GRAPH_INTERVAL))
# Layout in Flash pixels of the battle page (scaled with the game's interface scale), in place of the game's own
# FPS/ping panel at (0, 2). Container position: the text starts where the game's panel text did.
VIEW_POSITION = (9, 2)
# Normal mode: one line, "372fps    74ms ●    21:05"; in a replay "367fps / 255replay    45ms ●    21:05" (the
# measured FPS, then the one recorded in the replay). While the extended info key (Alt) is held, also one line:
# "<graph> 372fps / 261low    <graph> 74ms <lag ticks> ●    21:05:37"; in a replay
# "<graph> 367fps / 290low / 255replay ...".
# Gaps: between a graph and its number, between two parts (fps, ping with the lamp, clock), between the ping text and
# the lamp, between the ping text and the lag ticks, between the lag ticks and the lamp. The lag ticks and the lamp are
# the lag part, so the ping text is a part's gap away from the ticks: closer, a short ping (the empty space of its
# slot on the left) would look like the ticks' number.
GAP_GRAPH = 7
GAP_PART = 16
GAP_LAMP = 12
GAP_TICKS = GAP_PART
GAP_TICKS_LAMP = 5
# The line's middle: the middle of the numbers' digits, in px from the line's top (the top of its text fields). The
# graphs, the lag ticks and the lamp are centred on it, so the whole line has one middle; the graphs are taller than
# the digits with their shadow. Estimated from the font's metrics (Python cannot read where a text field draws its
# glyphs): tune it by eye.
NUMBER_MIDDLE = 10.5
# Graphs and lag ticks: size, and y of the top, centred on the line's middle.
GRAPH_SIZE = (64, 16)
GRAPH_Y = NUMBER_MIDDLE - GRAPH_SIZE[1] / 2.0
# The graph scale goes from 0 to the highest point shown times this, so the line never touches the top.
GRAPH_HEADROOM = 1.1

# Clock: the local time of the computer, time.localtime() (the game has no clock of its own for this; its
# helpers/time_utils.py uses the same function). The last part of the line, in the font of the numbers. The text
# changes in the first frame of each second.
# Format: the user's Windows time format (registry, HKEY_CURRENT_USER\Control Panel\International): the short one
# (sShortTime) in normal mode, the long one with seconds (sTimeFormat) in extended mode; read when the view is created.
# If it cannot be read or is not understood, these 24-hour formats, written the Windows way (HH hours 0-23 with a
# leading zero, mm minutes, ss seconds).
CLOCK_FORMATS = (u'HH:mm', u'HH:mm:ss')
# AM and PM markers: the user's Windows ones (s1159, s2359) if they are plain ASCII text, else these. Drawn like the
# helper text after a number.
CLOCK_MARKERS = (u'AM', u'PM')
CLOCK_MARKER_HTML = u'<font face="$FieldFont" size="12" color="#FFFFFF">%s</font>'

# Look: the game's own panel font, all text pure white like the panel's label picture. Numbers 15 px, the helper
# text after a number ("fps", "low", "replay", "ms") 12 px, 2 px after it; the values of one part are split by a
# 15 px "/", like the numbers, with 5 px on both sides. Each is a text field of its own, its top level with the
# number's: the "/" is on the numbers' line, the smaller helper text sits raised beside its number, which keeps the
# number easy to read. The gaps are spaces of a smaller font size (half the size in px), so a size 4 space is 2 px.
NUMBER_HTML = u'<font face="$FieldFont" size="15" color="#FFFFFF">%s</font>'
UNIT_HTML = u'<font face="$FieldFont" size="4"> </font><font face="$FieldFont" size="12" color="#FFFFFF">%s</font>'
SEPARATOR_HTML = (u'<font face="$FieldFont" size="10"> </font>'
                  u'<font face="$FieldFont" size="15" color="#FFFFFF">/</font>'
                  u'<font face="$FieldFont" size="10"> </font>')
# Numbers: each one is right-aligned in a slot as wide as the most digits its value (fps, low, replay or ms, each on
# its own) has had in this game session, from the client's start, and at least this many: the widest digit times their
# count. So the helper text after it and everything after that keep their place while the numbers change; the line
# moves only when a value gets more digits than ever before in the session.
VALUE_MIN_DIGITS = 2
# Text widths: Python cannot read the width of a shown text field reliably, so the width of each digit, helper text
# and separator is measured once when the view is created. These are the widths the game gives (digit, then the
# texts); if any measured width is more than TEXT_WIDTH_RATIO times wider or narrower than its own here, the measuring
# did not work (0, or one width for all texts: "replay" as wide as "fps"), and these are used.
TEXT_WIDTHS = (8.0, {u'fps': 18.0, u'low': 20.0, u'replay': 36.0, u'ms': 17.0, u'/': 15.0})
TEXT_WIDTH_RATIO = 1.5
# Text shadow, a DropShadowFilter like the game's own panel text has (read from the game in 2.4), but a little
# darker: strength 0.8 instead of 0.6. Distance, angle, colour, alpha, blur, strength, quality.
TEXT_SHADOW = (1.0, 90.0, 0x000000, 1.0, 4.0, 0.8, 2)

# Graph look: line thickness, fill alpha under the line, radius of the dot on the newest point, and a light dark
# outline of the line (the same line drawn wider under it: thickness, colour, alpha).
GRAPH_LINE = 1.3
GRAPH_FILL_ALPHA = 0.3
GRAPH_DOT = 1.8
GRAPH_OUTLINE = (3.0, 0x000000, 0.35)
# The FPS graph is white.
FPS_GRAPH_COLOUR = 0xFFFFFF
# The ping graph is coloured by value, by the scale the game itself uses for the ping of the servers in the hangar
# (predefined_hosts.py: up to 59 ms good, up to 119 normal, then high): (from ms, colour). Each segment of the
# graph and the fill under it get the colour of its higher end.
PING_ZONES = ((0, 0x3CCF4E), (60, 0xFFD23F), (120, 0xEF3B2D))

# Lag: the lamp is green while the server's updates come, red while they do not (BigWorld.statLagDetected(), the
# game panel's lamp): radius and outline (thickness, colour, alpha).
LAG_COLOURS = (0x3CCF4E, 0xEF3B2D)
LAMP_RADIUS = 4.0
LAMP_OUTLINE = (1.5, 0x000000, 0.7)
# Lag ticks, one per graph point (red if there was lag in that second): tick width, height without lag (with lag the
# full graph height), and the dark outline under each tick (width, colour, alpha).
TICK_WIDTH = 1.0
TICK_HEIGHT = 5.0
TICK_OUTLINE = (1.6, 0x000000, 0.45)
