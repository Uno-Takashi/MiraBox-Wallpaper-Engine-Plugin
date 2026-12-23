# Design: MiraBox Wallpaper Engine Plugin

The icon, colour, control-bar and key-face rounds (steps 3 and 4 of the building-streamdock-integrations
skill) for [spec.md](spec.md), and the user's picks. The sheets live next to this file in `design/`; each
cell is labelled with a letter (A, B, ... Z, AA, ...), and `labels.json` in each sheet folder maps letters to
files.

## Decisions so far

| Date | Decision | By |
|---|---|---|
| 2026-12-23 | Icon family: **framed** (round 1 letters B, F, J, N, R, V, Z, AD, AH, AL, AP) | the user |
| 2026-12-23 | Control-bar layout: **B**, full-bleed preview with a shaded caption and title | the user |
| 2026-12-23 | Favourite key face: **A**, full-bleed preview, monitor badge bottom right, current check top right | the user |
| 2026-12-23 | Pause, Play, Mute and Unmute as **separate stateless keys** (spec FR-010) | the user |
| 2026-12-23 | Icon colours: **sky / violet gradient** (colour round 2, sheet 1, column "gradient": D, K, R, Y, AF, AM, AT, BA, BH, BO, BV) | the user |
| 2026-12-23 | Themes for the control bar and key faces: **mono** (default), **gradient** (sky / violet with amber warnings), **grey** (greyscale previews) | the user |
| 2026-12-23 | Wallpaper volume knob (US8): built; its control-bar picture is the agent's proposal below, waiting for the user's review | the user / agent |

Every preview picture in these sheets ("Aurora Peaks", "Tidal Glow", "Night Market" and the grey
placeholders) is placeholder art drawn for this project. No Workshop image or Wallpaper Engine asset is used.

## Icons

Round 1 (monochrome, 2026-12-22): [design/icons-round-1/sheet.png](design/icons-round-1/sheet.png)
(144x144 on black; [sheet.html](design/icons-round-1/sheet.html) also shows the 72x72 actions-list size).

Eleven icons in four style families. `mute` and `unmute` are separate pictures; with the user's choice of
separate keys (FR-010) each is the face of its own key.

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

Chosen (2026-12-23): **framed** (B, F, J, N, R, V, Z, AD, AH, AL, AP). Notes from round 1: framed is the
smallest at 72x72; outline's mitred star
and play triangle are the sharpest; rounded and filled read best at 72x72.

Colour round 1 (2026-12-22): [design/colour-round-1/sheet.png](design/colour-round-1/sheet.png). A
**provisional** pick, the rounded family, chosen by the agent only to show the treatments; superseded by
colour round 2 for the chosen framed family. Accent `#38bdf8` (sky), second colour `#a78bfa` (violet); the parts drawn with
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

### Colour round 2: the framed family (2026-12-23)

For colour, the framed icons' frame now carries `class="accent"` (the monochrome look is unchanged), so a
two-colour treatment paints the frame and the glyph's accent parts in one colour and the rest of the glyph in
the other.

Sheet 1, the treatments with the sky / violet pair (`#38bdf8`, `#a78bfa`):
[design/colour-round-2/sheet.png](design/colour-round-2/sheet.png). Columns in this order: mono, flat,
duotone (white glyph, sky frame), gradient, neon (sky glyph, violet frame), pastel, off.

| Icon | mono | flat | duotone | gradient | neon | pastel | off |
|---|---|---|---|---|---|---|---|
| plugin | A | B | C | D | E | F | G |
| pause | H | I | J | K | L | M | N |
| play | O | P | Q | R | S | T | U |
| stop | V | W | X | Y | Z | AA | AB |
| mute | AC | AD | AE | AF | AG | AH | AI |
| unmute | AJ | AK | AL | AM | AN | AO | AP |
| next | AQ | AR | AS | AT | AU | AV | AW |
| random | AX | AY | AZ | BA | BB | BC | BD |
| favourite | BE | BF | BG | BH | BI | BJ | BK |
| monitor | BL | BM | BN | BO | BP | BQ | BR |
| browse | BS | BT | BU | BV | BW | BX | BY |

Sheet 2, fluorescent two-colour pairs:
[design/colour-round-2-fluorescent/sheet.png](design/colour-round-2-fluorescent/sheet.png). For each pair:
neon (glyph in the first colour, frame in the second), neon swapped (the other way round) and gradient.

| Pair | Colours |
|---|---|
| cyan / magenta | `#22e5ff`, `#ff3dd8` |
| lime / violet | `#b6ff3b`, `#a855f7` |
| amber / pink | `#ffb020`, `#ff3d9a` |

| Icon | cyan/magenta neon | swapped | gradient | lime/violet neon | swapped | gradient | amber/pink neon | swapped | gradient |
|---|---|---|---|---|---|---|---|---|---|
| plugin | A | B | C | D | E | F | G | H | I |
| pause | J | K | L | M | N | O | P | Q | R |
| play | S | T | U | V | W | X | Y | Z | AA |
| stop | AB | AC | AD | AE | AF | AG | AH | AI | AJ |
| mute | AK | AL | AM | AN | AO | AP | AQ | AR | AS |
| unmute | AT | AU | AV | AW | AX | AY | AZ | BA | BB |
| next | BC | BD | BE | BF | BG | BH | BI | BJ | BK |
| random | BL | BM | BN | BO | BP | BQ | BR | BS | BT |
| favourite | BU | BV | BW | BX | BY | BZ | CA | CB | CC |
| monitor | CD | CE | CF | CG | CH | CI | CJ | CK | CL |
| browse | CM | CN | CO | CP | CQ | CR | CS | CT | CU |

Agent's note: the lime / violet gradient turns greyish in the middle (F, O, X ...); its neon versions keep
both colours clean.

Chosen (2026-12-23): **gradient** with the sky / violet pair (sheet 1: D, K, R, Y, AF, AM, AT, BA, BH, BO, BV).
The plugin also keeps the white **mono** versions (sheet 1: A, H, O ...) for keys set to the `mono` and `grey`
themes. No separate off picture: a key that cannot act is dimmed with a "not running" caption by the renderer.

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

Chosen layout (2026-12-23): **B** (full-bleed preview). Default theme: **mono** (white on black). Colour
themes offered through the `theme` setting: **pending**, see colour round 2 below.

| State | mono | grey | accent |
|---|---|---|---|
| current mark | white check | white check | `#34d399` check |
| pending | white dashed ring | white dashed ring | `#38bdf8` dashed ring |
| not running, set up | white caption, dimmed preview | white caption, dimmed grey preview | `#f5a623` caption |
| unknown, no preview, hidden | `#8a8a8a` caption, grey placeholder | same | same |

Agent's notes from round 1: layout A keeps the title readable but shows the preview smallest; B shows the
most picture but puts text over it; C is a middle way. Fast knob turns redraw only the final selection (spec
US3).

### Colour round 2: layout B in the colour themes (2026-12-23)

[design/control-bar-round-2/sheet.png](design/control-bar-round-2/sheet.png): one row per state, six themes
side by side. `mono` stays the default; the fluorescent themes use the icon pairs above and add a glowing
gradient line along the bottom edge of the segment (dimmed when Wallpaper Engine is not running).

| Theme | Badge, pending, type caption | Current mark, "not running", "set up" | Edge |
|---|---|---|---|
| mono | white | white | none |
| grey | white (preview greyscale) | white | none |
| accent | `#38bdf8` | `#34d399` current, `#f5a623` warnings | none |
| neon-cyanmagenta | `#22e5ff` | `#ff3dd8` | cyan to magenta |
| neon-limeviolet | `#b6ff3b` | `#a855f7` | lime to violet |
| neon-amberpink | `#ffb020` | `#ff3d9a` | amber to pink |

| State | mono | grey | accent | neon-cyanmagenta | neon-limeviolet | neon-amberpink |
|---|---|---|---|---|---|---|
| browse | A | B | C | D | E | F |
| browse-current | G | H | I | J | K | L |
| browse-pending | M | N | O | P | Q | R |
| browse-long-title | S | T | U | V | W | X |
| browse-no-preview | Y | Z | AA | AB | AC | AD |
| browse-hidden | AE | AF | AG | AH | AI | AJ |
| current | AK | AL | AM | AN | AO | AP |
| current-unknown | AQ | AR | AS | AT | AU | AV |
| not-running | AW | AX | AY | AZ | BA | BB |
| setup | BC | BD | BE | BF | BG | BH |

Chosen themes (2026-12-23): **mono** (default), **gradient** and **grey**. The `gradient` theme of the plugin
combines the chosen sky / violet pair with the status colours of `accent`: badges and the bottom edge in the
sky-to-violet gradient (`#38bdf8` to `#a78bfa`), the current check in sky, the pending ring in violet, "not
running" and "set up" in amber (`#f5a623`).

## Wallpaper volume knob (US8): the agent's proposal, for the user's review

The user chose to build the volume knob after the control-bar rounds, so it has no round of its own yet. This
proposal follows the skill's default control-bar layout (label, value, level bar) in the chosen themes:
[design/volume-knob-round-1/sheet.png](design/volume-knob-round-1/sheet.png) (`design/control-bar-volume.svg`
with `design/volume-states.json`; `grey` draws like `mono`, since the knob shows no preview).

| State | mono | gradient |
|---|---|---|
| normal (45 %) | A | B |
| pending (50 %, not yet confirmed) | C | D |
| muted | E | F |
| no-sound (Wallpaper Engine has no audio session) | G | H |
| not-running | I | J |

Status: **waiting for the user's review** (spec SC-008); the renderer draws it this way until then.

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

Chosen (2026-12-23): **A** (full-bleed preview, monitor badge bottom right, current check top right).
Animated faces depend on spec FR-019 (first frame only is recommended).

### Colour round 2: key face A in the colour themes (2026-12-23)

[design/key-faces-round-2/sheet.png](design/key-faces-round-2/sheet.png): one row per state, five themes
side by side (the same themes as the control bar, without `grey`). The fluorescent themes add a glowing
gradient border just inside the key, dimmed when Wallpaper Engine is not running.

| State | mono | accent | neon-cyanmagenta | neon-limeviolet | neon-amberpink |
|---|---|---|---|---|---|
| normal | A | B | C | D | E |
| current | F | G | H | I | J |
| pending | K | L | M | N | O |
| not-running | P | Q | R | S | T |
| no-preview | U | V | W | X | Y |
| missing | Z | AA | AB | AC | AD |

Chosen themes (2026-12-23): the same as the control bar's (**mono**, **gradient**, **grey**); the gradient
theme draws the key's border as in the neon columns, in sky to violet.

## Final icons (`design/final/`)

The images the plugin ships, from the chosen framed family: the colour treatment is the sky / violet gradient,
and every key picture also has a white `-mono` version for the `mono` and `grey` themes.

| File | Size | From | Used as |
|---|---|---|---|
| `plugin.svg` | 144x144 | framed plugin, gradient | the plugin icon |
| `category.svg` | 56x56 | framed plugin, white on transparent | the category icon in the actions list |
| `icon-{pause,play,mute,unmute,favourite,current,browse,volume}.svg` | 72x72 | framed pause, play, mute, unmute, favourite, monitor, browse, unmute; gradient | the action icons |
| `key-{pause,play,mute,unmute,favourite,current}.svg` and `-mono.svg` | 144x144 | the same icons, gradient and mono | key faces (the manifest's state images and the renderer's base pictures) |
| `knob-{browse,volume}.svg` and `-mono.svg` | 176x112 | the icon centred on black | the knob actions' state images before the plugin draws |

`scripts/export_icons.py` renders them into `com.unotakashi.wallpaperengine.sdPlugin/static/img/` with headless
Chrome.

## Regenerating

- Source SVGs (repository root): `design/icons/<icon>/<family>-<icon>.svg`; colour treatments in
  `design/colour/<icon>/` (`rounded-*` round 1, `framed-<icon>-<treatment>.svg` and
  `framed-<icon>-<pair>-<neon|neonswap|gradient>.svg` round 2); control-bar layouts
  `design/control-bar-{a,b,c}.svg` with `design/states.json` (round 1) and `design/states-round-2.json`; key
  faces `design/key-face-{a,b,c,d}.svg` with `design/key-states.json` and `design/key-states-round-2.json`.
  The mockups rendered from them are in `design/knob/mockups*/` and `design/key/mockups*/`. The chosen icons
  go to `design/final/` (step 3, stage C) once the user has picked the colours.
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
  ICONS="plugin pause play stop mute unmute next random favourite monitor browse"
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 7 \
    --title "Colour round 1 - rounded (provisional)" --out specs/001-wallpaper-engine/design/colour-round-1 \
    $(for a in $ICONS; do ls design/colour/$a/rounded-*.svg; done)
  # colour round 2: framed, sky / violet, then three fluorescent pairs
  main=""; fluo=""
  for a in $ICONS; do
    node $SKILL_DIR/scripts/svg-tools.mjs treat design/icons/$a/framed-$a.svg --treatment all \
      --accent "#38bdf8" --accent2 "#a78bfa" --out design/colour/$a
    node $SKILL_DIR/scripts/svg-tools.mjs treat design/icons/$a/framed-$a.svg --treatment off --out design/colour/$a
    for t in mono flat duotone gradient neon pastel off; do main="$main design/colour/$a/framed-$a-$t.svg"; done
    for pair in "cyanmagenta #22e5ff #ff3dd8" "limeviolet #b6ff3b #a855f7" "amberpink #ffb020 #ff3d9a"; do
      set -- $pair; tmp=$(mktemp -d)
      node $SKILL_DIR/scripts/svg-tools.mjs treat design/icons/$a/framed-$a.svg --treatment neon,gradient \
        --accent $2 --accent2 $3 --out $tmp
      mv $tmp/framed-$a-neon.svg design/colour/$a/framed-$a-$1-neon.svg
      mv $tmp/framed-$a-gradient.svg design/colour/$a/framed-$a-$1-gradient.svg
      node $SKILL_DIR/scripts/svg-tools.mjs treat design/icons/$a/framed-$a.svg --treatment neon \
        --accent $3 --accent2 $2 --out $tmp
      mv $tmp/framed-$a-neon.svg design/colour/$a/framed-$a-$1-neonswap.svg
      for v in neon neonswap gradient; do fluo="$fluo design/colour/$a/framed-$a-$1-$v.svg"; done
    done
  done
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 7 --title "Colour round 2 - framed" \
    --out specs/001-wallpaper-engine/design/colour-round-2 $main
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 9 \
    --title "Colour round 2 - framed fluorescent" --out specs/001-wallpaper-engine/design/colour-round-2-fluorescent $fluo
  for l in a b c; do node $SKILL_DIR/scripts/svg-tools.mjs mockup design/control-bar-$l.svg \
    --states design/states.json --out design/knob/mockups; done
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size knob --columns 6 --title "Control bar round 1" \
    --out specs/001-wallpaper-engine/design/control-bar-round-1 design/knob/mockups
  for l in a b c d; do node $SKILL_DIR/scripts/svg-tools.mjs mockup design/key-face-$l.svg \
    --states design/key-states.json --out design/key/mockups; done
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 4 --title "Key faces round 1" \
    --out specs/001-wallpaper-engine/design/key-faces-round-1 design/key/mockups
  # colour round 2: the chosen layout B and key face A
  node $SKILL_DIR/scripts/svg-tools.mjs mockup design/control-bar-b.svg --states design/states-round-2.json \
    --out design/knob/mockups-round-2
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size knob --columns 6 --title "Control bar B - colour round 2" \
    --out specs/001-wallpaper-engine/design/control-bar-round-2 design/knob/mockups-round-2
  node $SKILL_DIR/scripts/svg-tools.mjs mockup design/key-face-a.svg --states design/key-states-round-2.json \
    --out design/key/mockups-round-2
  node $SKILL_DIR/scripts/svg-tools.mjs sheet --size key --columns 5 --title "Key face A - colour round 2" \
    --out specs/001-wallpaper-engine/design/key-faces-round-2 design/key/mockups-round-2
  ```

- `sheet.png`: the optional resvg renderer is not installed, so each `sheet.svg` was rendered with headless
  Chrome on Windows (Chrome's `--headless=new --screenshot` at the sheet's exact size: icons 704x2305,
  colour rounds 1 and 2 1232x2305, fluorescent 1584x2305, control bar round 1 1248x2641 and round 2
  1248x1781, key faces round 1 704x2509 and round 2 880x1285). Text in the mockups uses Segoe UI there;
  the device pictures are drawn later by the plugin's Pillow renderer to match the chosen mockups.
- PNGs for the plugin: `svg-tools.mjs export` in step 6, after the choice. Device pictures (key faces and
  control-bar segments) are rendered at run time by the plugin (step 12); the state names above become the
  states of `data-model.md` (step 5).
