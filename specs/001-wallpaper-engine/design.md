# Design: MiraBox Wallpaper Engine Plugin

Round 1 of the icon, colour, control-bar and key-face designs (steps 3 and 4 of the
building-streamdock-integrations skill) for [spec.md](spec.md). Nothing is chosen yet: every pick below is
the user's. The sheets live next to this file in `design/`; each cell is labelled with a letter (A, B, ...
Z, AA, ...), and `labels.json` in each sheet folder maps letters to files.

Every preview picture in these sheets ("Aurora Peaks", "Tidal Glow", "Night Market" and the grey
placeholders) is placeholder art drawn for this project. No Workshop image or Wallpaper Engine asset is used.

## Icons

Round 1 (monochrome, 2026-12-22): [design/icons-round-1/sheet.png](design/icons-round-1/sheet.png)
(144x144 on black; [sheet.html](design/icons-round-1/sheet.html) also shows the 72x72 actions-list size).

Eleven icons in four style families. `mute` and `unmute` are separate pictures so that either key model of
spec FR-010 can use them (two stateless keys, or a toggle's two faces).

| Family | Description |
|---|---|
| filled | solid silhouettes; the boldest at 72x72 |
| framed | the filled glyph, smaller, inside a rounded-square frame (a "screen" around every action) |
| outline | 7 px open shapes, sharp corners and mitred joins |
| rounded | 10 to 11 px strokes with round caps, joins and corners |

| Icon | filled | framed | outline | rounded |
|---|---|---|---|---|
| plugin (stacked pictures) | A | B | C | D |
| pause | E | F | G | H |
| play | I | J | K | L |
| stop | M | N | O | P |
| mute (speaker with a cross) | Q | R | S | T |
| unmute (speaker with waves) | U | V | W | X |
| next (skip to next) | Y | Z | AA | AB |
| random (shuffle) | AC | AD | AE | AF |
| favourite (star) | AG | AH | AI | AJ |
| monitor (current wallpaper on a display) | AK | AL | AM | AN |
| browse (picture between arrows, for the knob) | AO | AP | AQ | AR |

Chosen: **pending (the user)**. Notes for the choice: framed is the smallest at 72x72; outline's mitred star
and play triangle are the sharpest; rounded and filled read best at 72x72.

Round 2 (colour, 2026-12-22): [design/colour-round-1/sheet.png](design/colour-round-1/sheet.png). A
**provisional** pick, the rounded family, chosen by the agent only to show the treatments; it changes with
the user's family choice. Accent `#38bdf8` (sky), second colour `#a78bfa` (violet); the parts drawn with
`class="accent"` (sun and mountains, waves, cross, shuffle arrowheads, the next bar, the browse arrows) take the second colour
where a treatment uses it.

| Icon | mono | flat | duotone | gradient | pastel | neon | off |
|---|---|---|---|---|---|---|---|
| plugin | D | B | A | C | G | E | F |
| pause | K | I | H | J | N | L | M |
| play | R | P | O | Q | U | S | T |
| stop | Y | W | V | X | AB | Z | AA |
| mute | AF | AD | AC | AE | AI | AG | AH |
| unmute | AM | AK | AJ | AL | AP | AN | AO |
| next | AT | AR | AQ | AS | AW | AU | AV |
| random | BA | AY | AX | AZ | BD | BB | BC |
| favourite | BH | BF | BE | BG | BK | BI | BJ |
| monitor | BO | BM | BL | BN | BR | BP | BQ |
| browse | BV | BT | BS | BU | BY | BW | BX |

Treatments: mono (white on black), flat (accent lines on a dark tile), duotone (white with the accent parts
in the accent), gradient (lines in a sky-to-violet gradient), pastel (pale tile, dark lines of the accent
hue), neon (glowing accent lines), off (dim grey, for a disabled or "not running" key).

Chosen: **pending (the user)**. Off state: **pending**.

## Control bar

Mockups (2026-12-22): [design/control-bar-round-1/sheet.png](design/control-bar-round-1/sheet.png), 176x112
per cell (one N4 Pro knob segment). Each row holds two states, each in three themes side by side: `mono`,
`grey`, `accent`. The same layouts serve the Wallpaper browser knob (US3: states starting `browse`) and the
Current wallpaper knob (US4: states starting `current`).

| Layout | Description |
|---|---|
| A | square preview on the left (72x72), title on two lines, caption and position on the right, monitor badge top right; the current mark sits on the preview's corner |
| B | full-bleed preview, a dark shade at the bottom with the caption and a one-line title; monitor badge top left, position pill top right |
| C | preview as a banner across the top (176x62), one-line title below, a "MON n" pill with the caption and the position pill on the banner |

| Theme | Description |
|---|---|
| mono | white text and badges on black, preview in its own colours (the default, like MiraBox Stream Dock's built-in knobs) |
| grey | as mono, with the preview in greyscale too: fully monochrome |
| accent | sky badges and pending marks, green "current", amber "not running" and "set up" |

| State | Meaning | Layout A | Layout B | Layout C |
|---|---|---|---|---|
| browse | browsing, a scene, 12 of 38 | A B C | AE AF AG | BI BJ BK |
| browse-current | the selection is already on the target monitor | D E F | AH AI AJ | BL BM BN |
| browse-pending | pressed, waiting for Wallpaper Engine to confirm | G H I | AK AL AM | BO BP BQ |
| browse-long-title | a long title, target All | J K L | AN AO AP | BR BS BT |
| browse-no-preview | the item has no readable preview | M N O | AQ AR AS | BU BV BW |
| browse-hidden | preview hidden (not rated "Everyone") | P Q R | AT AU AV | BX BY BZ |
| current | Current wallpaper knob, monitor 2 | S T U | AW AX AY | CA CB CC |
| current-unknown | current wallpaper unknown (playlist, unreadable files) | V W X | AZ BA BB | CD CE CF |
| not-running | Wallpaper Engine not running (browsing still works) | Y Z AA | BC BD BE | CG CH CI |
| setup | Wallpaper Engine not found | AB AC AD | BF BG BH | CJ CK CL |

(Letters in each cell: mono, grey, accent.)

Chosen layout: **pending (the user)**. Default theme: **mono** (white on black), unless the user prefers
`grey` as the default. Colour themes offered through the `theme` setting: **pending**.

| State | mono | grey | accent |
|---|---|---|---|
| current mark | white check | white check | `#34d399` check |
| pending | white dashed ring | white dashed ring | `#38bdf8` dashed ring |
| not running, set up | white caption, dimmed preview | white caption, dimmed grey preview | `#f5a623` caption |
| unknown, no preview, hidden | `#8a8a8a` caption, grey placeholder | same | same |

Agent's notes: layout A keeps the title readable but shows the preview smallest; B shows the most picture
but puts text over it; C is a middle way. Fast knob turns redraw only the final selection (spec US3).

## Key faces

Mockups (2026-12-22): [design/key-faces-round-1/sheet.png](design/key-faces-round-1/sheet.png), 144x144 per
cell, for the Favourite wallpaper key (US2): its preview is the face, with a small badge for the target
monitor. Each row holds two states, each in `mono` and `accent`.

| Variant | Description |
|---|---|
| A | full-bleed preview, monitor badge bottom right, current check top right |
| B | full-bleed preview with a shaded band at the bottom: caption, title and monitor badge |
| C | inset preview in a thin frame that lights up (white or green) when the wallpaper is current; badge bottom left |
| D | preview on top, a black strip below with a monitor symbol, its number and the status or current check |

| State | Meaning | A | B | C | D |
|---|---|---|---|---|---|
| normal | monitor 1 | A B | M N | Y Z | AK AL |
| current | showing on monitor 2 now | C D | O P | AA AB | AM AN |
| pending | pressed, target All | E F | Q R | AC AD | AO AP |
| not-running | Wallpaper Engine not running | G H | S T | AE AF | AQ AR |
| no-preview | no readable preview | I J | U V | AG AH | AS AT |
| missing | the wallpaper was removed or unsubscribed | K L | W X | AI AJ | AU AV |

(Letters in each cell: mono, accent.)

Chosen: **pending (the user)**. Animated faces depend on spec FR-019 (first frame only is recommended).

## Regenerating

- Source SVGs (repository root): `design/icons/<icon>/<family>-<icon>.svg`, colour treatments in
  `design/colour/<icon>/`; control-bar layouts `design/control-bar-{a,b,c}.svg` with `design/states.json`;
  key faces `design/key-face-{a,b,c,d}.svg` with `design/key-states.json`. The mockups rendered from them are
  in `design/knob/mockups/` and `design/key/mockups/`. The chosen icons go to `design/final/` (step 3, stage C)
  once the user has picked.
- Commands (from the repository root; `$SKILL_DIR` is the building-streamdock-integrations skill folder):

  ```bash
  node $SKILL_DIR/scripts/svg-tools.mjs check design/icons
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 4 --title "Icons round 1" \
    --out specs/001-wallpaper-engine/design/icons-round-1 design/icons/plugin design/icons/pause \
    design/icons/play design/icons/stop design/icons/mute design/icons/unmute design/icons/next \
    design/icons/random design/icons/favourite design/icons/monitor design/icons/browse
  for a in plugin pause play stop mute unmute next random favourite monitor browse; do
    node $SKILL_DIR/scripts/svg-tools.mjs treat design/icons/$a/rounded-$a.svg --treatment all \
      --accent "#38bdf8" --accent2 "#a78bfa" --out design/colour/$a
    node $SKILL_DIR/scripts/svg-tools.mjs treat design/icons/$a/rounded-$a.svg --treatment off --out design/colour/$a
  done
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 7 \
    --title "Colour round 1 - rounded (provisional)" --out specs/001-wallpaper-engine/design/colour-round-1 \
    design/colour/plugin design/colour/pause design/colour/play design/colour/stop design/colour/mute \
    design/colour/unmute design/colour/next design/colour/random design/colour/favourite \
    design/colour/monitor design/colour/browse
  for l in a b c; do node $SKILL_DIR/scripts/svg-tools.mjs mockup design/control-bar-$l.svg \
    --states design/states.json --out design/knob/mockups; done
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size knob --columns 6 --title "Control bar round 1" \
    --out specs/001-wallpaper-engine/design/control-bar-round-1 design/knob/mockups
  for l in a b c d; do node $SKILL_DIR/scripts/svg-tools.mjs mockup design/key-face-$l.svg \
    --states design/key-states.json --out design/key/mockups; done
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 4 --title "Key faces round 1" \
    --out specs/001-wallpaper-engine/design/key-faces-round-1 design/key/mockups
  ```

- `sheet.png`: the optional resvg renderer is not installed, so each `sheet.svg` was rendered with headless
  Chrome on Windows (Chrome's `--headless=new --screenshot` at the sheet's exact size: icons 704x2305,
  colour 1232x2305, control bar 1248x2641, key faces 704x2509). Text in the mockups uses Segoe UI there;
  the device pictures are drawn later by the plugin's Pillow renderer to match the chosen mockups.
- PNGs for the plugin: `svg-tools.mjs export` in step 6, after the choice. Device pictures (key faces and
  control-bar segments) are rendered at run time by the plugin (step 12); the state names above become the
  states of `data-model.md` (step 5).
