/*
  The WGMods cover picture, 1208 x 680: the mod's line in its four modes (battle and replay, normal and with Alt held),
  drawn as the mod draws it in the game, by the values of src/gui/mods/sagtary_fps_ping/config.py. Loaded by
  wgmods-page.html, which shows it and copies or saves it: drawCover(canvas).

  As in the game: each number is right-aligned in a slot as wide as its most digits in the session, here 3 for all
  (the ping graph reaches 131 ms); the helper texts ("fps", "low", "ms") are smaller, in text fields of their own
  whose tops are level with the numbers', so they sit raised; the "/" between values is the numbers' size, on their
  line; the clock is the last part.

  All of it is inside one function, so none of its names meet the page's: only drawCover goes out, as window.drawCover.
*/
(() => {
"use strict";

const COVER_W = 1208, COVER_H = 680;
const COVER_COND = '"Roboto Condensed", "Arial Narrow", Arial, sans-serif';
const COVER_BODY = 'Roboto, Arial, sans-serif';

/* config.py, in the Flash px of the battle page. */
const LINE = {
  gapGraph: 7, gapPart: 16, gapLamp: 12, gapTicks: 16, gapTicksLamp: 5,
  numberMiddle: 10.5, graphW: 64, graphH: 16, headroom: 1.1, points: 30,
  graphLine: 1.3, fillAlpha: 0.3, dot: 1.8, outline: 3, outlineAlpha: 0.35,
  lampR: 4, lampOutline: 1.5, lampOutlineAlpha: 0.7,
  tickW: 1, tickH: 5, tickOutline: 1.6, tickOutlineAlpha: 0.45,
  // NUMBER_HTML and UNIT_HTML sizes, the gap before a helper text, the gaps around "/", the slots' digits,
  // a text field's gutter.
  number: 15, helper: 12, unitGap: 2, sepGap: 5, slotDigits: 3, gutter: 2,
};
/* GRAPH_Y: the graphs, the ticks and the lamp are centred on the line's middle. */
LINE.graphY = LINE.numberMiddle - LINE.graphH / 2;
const LINE_COLOURS = { white: "#ffffff", green: "#3ccf4e", yellow: "#ffd23f", red: "#ef3b2d" };
/* PING_ZONES: up to 59 ms green, up to 119 yellow, then red. */
const pingColour = (value) => (value >= 120 ? LINE_COLOURS.red : value >= 60 ? LINE_COLOURS.yellow : LINE_COLOURS.green);

/* The line on the cover, times the game's size. */
const COVER_SCALE = 1.85;
const COVER_LINE_X = 205;

/* 30 seconds of points, newest last: FPS with a short drop, ping with a yellow and a red spike, two seconds of lag. */
const FPS_POINTS = [372, 375, 371, 378, 374, 376, 373, 377, 375, 372, 368, 330, 302, 341, 370, 374, 376, 373, 375,
  377, 374, 371, 376, 378, 375, 373, 376, 374, 377, 379];
const PING_POINTS = [38, 37, 38, 39, 37, 36, 38, 37, 38, 41, 52, 72, 55, 40, 38, 37, 38, 37, 39, 38, 44, 88, 131, 79,
  42, 37, 36, 38, 36, 35];
const LAG_POINTS = PING_POINTS.map((_, i) => i === 22 || i === 23);

const COVER_ROWS = [
  { title: "BATTLE", mode: "NORMAL", alt: false, fps: 338, ping: 44 },
  { title: "BATTLE", mode: "HOLD ALT", alt: true, fps: 379, low: 237, ping: 35 },
  { title: "REPLAY", mode: "NORMAL", alt: false, fps: 367, replay: 255, ping: 45 },
  { title: "REPLAY", mode: "HOLD ALT", alt: true, fps: 367, low: 290, replay: 255, ping: 45 },
];
const CLOCK = "21:05", CLOCK_ALT = "21:05:37";

/* ---------- the line's parts, in game px (the context is scaled) ---------- */

/* TEXT_SHADOW: a dark drop shadow 1 px down. Shadow sizes are in canvas px, not scaled. */
function lineShadow(ctx, scale, draw) {
  ctx.save();
  ctx.shadowColor = "rgba(0, 0, 0, 0.85)";
  ctx.shadowOffsetY = scale;
  ctx.shadowBlur = 3 * scale;
  draw();
  ctx.restore();
}

/* A text field's text: its top a gutter below the field's top, its baseline the font's ascent below that. */
function lineText(ctx, scale, x, text, size, align) {
  ctx.font = `${size}px ${COVER_COND}`;
  ctx.textAlign = align || "left";
  ctx.textBaseline = "alphabetic";
  ctx.fillStyle = LINE_COLOURS.white;
  const baseline = LINE.gutter + ctx.measureText("0").fontBoundingBoxAscent;
  lineShadow(ctx, scale, () => ctx.fillText(text, x, baseline));
}

function textWidth(ctx, text, size) {
  ctx.font = `${size}px ${COVER_COND}`;
  return ctx.measureText(text).width;
}

/* ValueText: each number right-aligned in its slot, its helper text at the slot's end, then the "/". */
function lineValues(ctx, scale, x, values) {
  const slot = Math.max(...[..."0123456789"].map((d) => textWidth(ctx, d, LINE.number))) * LINE.slotDigits;
  values.forEach(([number, unit], index) => {
    x += slot;
    lineText(ctx, scale, x, String(number), LINE.number, "right");
    lineText(ctx, scale, x + LINE.unitGap, unit, LINE.helper);
    x += LINE.unitGap + textWidth(ctx, unit, LINE.helper);
    if (index < values.length - 1) {
      lineText(ctx, scale, x + LINE.sepGap, "/", LINE.number);
      x += 2 * LINE.sepGap + textWidth(ctx, "/", LINE.number);
    }
  });
  return x;
}

/* Graph: fill, a dark outline, the line, a dot on the newest point; each segment the colour of its higher end. */
function lineGraph(ctx, x0, points, colourOf) {
  const { graphW: w, graphH: h, graphY: top } = LINE;
  const scale = Math.max(...points) * LINE.headroom;
  const step = w / (LINE.points - 1);
  const left = w - step * (points.length - 1);
  const coords = points.map((v, i) => [x0 + left + i * step, top + h * (1 - v / scale)]);
  const bottom = top + h;
  // Runs of segments of one colour.
  const runs = [];
  for (let i = 0; i < points.length - 1; i++) {
    const colour = colourOf(Math.max(points[i], points[i + 1]));
    if (runs.length && runs[runs.length - 1].colour === colour) runs[runs.length - 1].last = i + 1;
    else runs.push({ colour, first: i, last: i + 1 });
  }
  const polyline = (pts) => {
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
  };
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  for (const run of runs) {
    const pts = coords.slice(run.first, run.last + 1);
    polyline([[pts[0][0], bottom], ...pts, [pts[pts.length - 1][0], bottom]]);
    ctx.globalAlpha = LINE.fillAlpha;
    ctx.fillStyle = run.colour;
    ctx.fill();
    ctx.globalAlpha = 1;
  }
  polyline(coords);
  ctx.lineWidth = LINE.outline;
  ctx.strokeStyle = `rgba(0, 0, 0, ${LINE.outlineAlpha})`;
  ctx.stroke();
  for (const run of runs) {
    polyline(coords.slice(run.first, run.last + 1));
    ctx.lineWidth = LINE.graphLine;
    ctx.strokeStyle = run.colour;
    ctx.stroke();
  }
  const [dx, dy] = coords[coords.length - 1];
  ctx.beginPath();
  ctx.arc(dx, dy, LINE.dot, 0, Math.PI * 2);
  ctx.fillStyle = colourOf(points[points.length - 1]);
  ctx.fill();
}

/* LagTicks: short and green without lag, full height and red with it, each on a dark outline. */
function lineTicks(ctx, x0, lags) {
  const { graphW: w, graphH: h, graphY: top } = LINE;
  const step = w / LINE.points;
  lags.forEach((lag, i) => {
    const x = x0 + w - step * (lags.length - i);
    const tickH = lag ? h : LINE.tickH;
    ctx.fillStyle = `rgba(0, 0, 0, ${LINE.tickOutlineAlpha})`;
    ctx.fillRect(x, top + h - tickH - 0.5, LINE.tickOutline, tickH + 0.5);
    ctx.fillStyle = lag ? LINE_COLOURS.red : LINE_COLOURS.green;
    ctx.fillRect(x + (LINE.tickOutline - LINE.tickW) / 2, top + h - tickH, LINE.tickW, tickH);
  });
}

/* Lamp: green or red, with a dark outline, centred on the graphs. */
function lineLamp(ctx, x, lag) {
  ctx.beginPath();
  ctx.arc(x + LINE.lampR, LINE.graphY + LINE.graphH / 2, LINE.lampR, 0, Math.PI * 2);
  ctx.fillStyle = lag ? LINE_COLOURS.red : LINE_COLOURS.green;
  ctx.fill();
  ctx.lineWidth = LINE.lampOutline;
  ctx.strokeStyle = `rgba(0, 0, 0, ${LINE.lampOutlineAlpha})`;
  ctx.stroke();
}

/* LineView._show: the parts from the left, with the gaps of config.py. */
function drawLine(ctx, x0, y0, scale, row) {
  ctx.save();
  ctx.translate(x0, y0);
  ctx.scale(scale, scale);
  const alt = row.alt;
  let x = 0;
  if (alt) {
    lineGraph(ctx, x, FPS_POINTS, () => LINE_COLOURS.white);
    x += LINE.graphW + LINE.gapGraph;
  }
  const fps = [[row.fps, "fps"]];
  if (alt) fps.push([row.low, "low"]);
  if (row.replay) fps.push([row.replay, "replay"]);
  x = lineValues(ctx, scale, x, fps) + LINE.gapPart;
  if (alt) {
    lineGraph(ctx, x, PING_POINTS, pingColour);
    x += LINE.graphW + LINE.gapGraph;
  }
  x = lineValues(ctx, scale, x, [[row.ping, "ms"]]);
  if (alt) {
    x += LINE.gapTicks;
    lineTicks(ctx, x, LAG_POINTS);
    x += LINE.graphW + LINE.gapTicksLamp;
  } else {
    x += LINE.gapLamp;
  }
  lineLamp(ctx, x, false);
  x += 2 * LINE.lampR + LINE.gapPart;
  lineText(ctx, scale, x, alt ? CLOCK_ALT : CLOCK, LINE.number);
  ctx.restore();
}

/* ---------- the cover ---------- */

function drawCover(canvas) {
  canvas.width = COVER_W;
  canvas.height = COVER_H;
  const ctx = canvas.getContext("2d");
  const bg = ctx.createLinearGradient(0, 0, 0, COVER_H);
  bg.addColorStop(0, "#3d5a64");
  bg.addColorStop(1, "#1e2a27");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, COVER_W, COVER_H);

  // Title.
  ctx.save();
  ctx.shadowColor = "rgba(0, 0, 0, 0.45)";
  ctx.shadowOffsetY = 2;
  ctx.shadowBlur = 6;
  ctx.textBaseline = "alphabetic";
  ctx.fillStyle = "#ffffff";
  ctx.font = `700 50px ${COVER_BODY}`;
  ctx.fillText("FPS, Ping and Lag", 28, 78);
  const titleW = ctx.measureText("FPS, Ping and Lag").width;
  ctx.fillStyle = "#c8cfcb";
  ctx.font = `400 32px ${COVER_BODY}`;
  ctx.fillText("by Sagtary", 28 + titleW + 22, 78);
  ctx.restore();

  // Rows: a label on the left, the line beside it, a thin line between rows.
  const top = 106;
  const rowH = (COVER_H - top) / COVER_ROWS.length;
  COVER_ROWS.forEach((row, i) => {
    const y = top + i * rowH;
    ctx.fillStyle = "rgba(255, 255, 255, 0.09)";
    ctx.fillRect(0, Math.round(y), COVER_W, 1);
    const middle = y + rowH / 2;
    ctx.textAlign = "left";
    ctx.textBaseline = "alphabetic";
    ctx.letterSpacing = "2px";
    ctx.fillStyle = "#e8ece9";
    ctx.font = `700 18px ${COVER_COND}`;
    ctx.fillText(row.title, 24, middle - 4);
    ctx.fillStyle = "#a3b2ad";
    ctx.font = `400 18px ${COVER_COND}`;
    ctx.fillText(row.mode, 24, middle + 22);
    ctx.letterSpacing = "0px";
    // The line's middle is the middle of the graphs.
    drawLine(ctx, COVER_LINE_X, middle - (LINE.graphY + LINE.graphH / 2) * COVER_SCALE, COVER_SCALE, row);
  });
}

window.drawCover = drawCover;
})();
