# Sangokushi DS — English Translation

A fan translation of **Sangokushi DS** (三國志DS, Koei, 2006) for the Nintendo DS into English. It is
the first DS entry in the *Romance of the Three Kingdoms* series, based on *Romance of the Three
Kingdoms III*, with a new Original Mode and seven Challenge scenarios made for the DS: you lead one of
the warlords of the late Han dynasty, build up your cities, win over officers, and fight to unify China.
The game was only released in Japan.

> **This is a full machine translation.** All of the game's text was translated from
> Japanese by an AI model, not by a human translator, and it has not been
> proofread by a fluent Japanese speaker. Expect occasional mistranslations, awkward
> phrasing and inconsistent terms. Corrections are welcome.

> **Beta.** Versions 0.9.x are beta releases: the whole game is in English, and the menus, diplomacy,
> battles, duels, many events and the ending have been checked in an emulator, some of them by jumping
> straight to the scene, but the game has not been played from start to end. Save often, and please
> report text that is cut off, overlaps or reads wrongly (a screenshot helps).

This repository contains the English text and the tools that build the patch.
It does **not** contain the game, any of its data, or the Japanese script — you need
your own copy of the game.

## Screenshots

| | | |
|:-:|:-:|:-:|
| ![Start menu](docs/screenshots/01_start_menu.png) | ![Scenario select](docs/screenshots/02_scenario_select.png) | ![Ruler select](docs/screenshots/03_ruler_select.png) |
| Start menu | Scenario select | Ruler select |
| ![Event](docs/screenshots/04_event.png) | ![Strategy map](docs/screenshots/05_map_menu.png) | ![Diplomacy menu](docs/screenshots/06_diplomacy.png) |
| Event | Strategy map | Diplomacy menu |
| ![Raising an army](docs/screenshots/07_army.png) | ![Field battle](docs/screenshots/08_battle.png) | ![Envoy](docs/screenshots/09_envoy.png) |
| Raising an army | Field battle | An envoy |

## What's translated

- All in-game text: dialogue and events, notices, menus, lists, help lines, the tutorial, the gallery,
  all three modes (Original, Orthodox, Challenge), the settings and save screens, the officer
  biographies and the roll of officers at the end of the game
- Names: officers, cities, battlefields and items
- Graphics: menu buttons, headings, button guides and the labels of the information and battle panels
- A proportional English font with word wrap
- New Officers: names are typed on a page of Latin letters and hold up to 12 letters
- The game's title in the DS menu is in English

Not translated: the title logo, which is kept as the original artwork, and the small program that
DS Download Play sends to a second console (it is signed, and a real DS refuses a changed one).

## Applying the patch (players)

1. Download the release zip (`Sangokushi_DS_English_v<version>.zip`) from the Releases
   page. It contains the patch, `sangokushi_ds_en_v<version>.xdelta`, and a README.txt.
2. You need an unmodified dump of the Japanese game, **Rev 2** (game code `A3GJ`). Other
   revisions do not work:

   | | |
   |---|---|
   | Size  | 67,108,864 bytes |
   | CRC32 | `F04EB2EB` |
   | MD5   | `1414d559f2f0498277a177192357d5b6` |
   | SHA-1 | `4773da504c27da58d821461efffa5663f98694a9` |

3. Apply it with an xdelta tool, e.g. [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher)
   or the command line:

   ```
   xdelta3 -d -s sangokushi_ds.nds sangokushi_ds_en_v<version>.xdelta sangokushi_ds_en_v<version>.nds
   ```

   The patched ROM is smaller than the original (about 36 MB): the unused space at the end is left out.

## Building from source

Requirements: Python 3.10+, `xdelta3`, and one font for the redrawn graphics:

| Font file | Usual package |
|---|---|
| `NotoSerif-CondensedBlack.ttf` | Arch: `noto-fonts-extra` · Debian/Ubuntu: `fonts-noto-extra` |

It is found by file name in the system's font folders, or in a folder `fonts/` in the repository.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp /path/to/your/dump.nds sangokushi_ds.nds        # must match the checksums above
.venv/bin/python tools/build.py                    # writes build/sangokushi_ds_en.nds + .xdelta
```

`tools/build.py` checks the ROM's SHA-1 and the English text, unpacks the ROM into `work/` on its
first run, and redraws the graphics from the ROM's own pictures. `build/` and `work/` are never
committed. The same ROM, sources, font and library versions give a byte-identical patch.

To make a release package, run `.venv/bin/python tools/package.py <version>` after building:
it writes `release/Sangokushi_DS_English_v<version>.zip` with the versioned xdelta patch
and a plain-text README.txt (notice, patching instructions, clean and patched ROM checksums, known
issues, credits). The ROM itself is never packaged.

## Repository layout

| Path | Contents |
|---|---|
| `tl/progstr/*.txt` | English for the strings in the game program (dialogue, notices, menus, help) |
| `tl/glyphtext/*.txt` | English for texts stored as font glyph numbers (introductions, guide line, officer roll) |
| `tl/bio.txt`, `tl/names/*.txt` | Officer biographies; officer, city, battlefield and item names |
| `tools/build.py` | Builds the patched ROM and the patch |
| `tools/progstr.py`, `glyphtext.py`, `bio.py`, `names.py` | Read, check and show translations |
| `tools/extract.py` | Unpacks the ROM |
| `tools/patch.py`, `namedict.py` | Changes to the program: proportional letters, word wrap, names, memory, layout |
| `tools/nameentry.py` | Name entry with Latin letters |
| `tools/draw.py`, `pics.py`, `pixfont.py`, `tinyfont.py`, `narrow.py`, `fonts.py` | Redraw English into the game's pictures |
| `tools/hooktest.py`, `entrytest.py` | Checks: the text hooks, name entry |
| `tools/package.py` | Makes the release zip (patch + README.txt with checksums) |
| `tools/emu/`, `tools/dev/` | Development helpers (headless melonDS automation, survey scripts) |
| other `tools/*.py` | Development helpers (disassembly, cross references) |
| `docs/screenshots/` | README screenshots |

## Known issues

- Machine translation: some lines will read oddly, and terms may vary between messages.
- Many labels and names are abbreviated to fit the original boxes (for example "XB" for crossbows and
  "H.XB" for heavy crossbows), and long names are drawn in narrower letters.
- Not seen in game yet: battles with ships, the end of a duel you win, a ruler surrendering, successful
  appointments, linked play between two consoles, and some rare notices.
- A 12-letter name of a created officer touches the next column in some lists.
- Saves made with officers created in the Japanese version have not been tested.
- Tested in melonDS only, not on a real console.

Please report bugs and mistranslations as
[GitHub issues](https://github.com/damon-daemon/sangokushi-ds-english/issues), with a screenshot and
where it happened.

## Credits

- Translation and hacking: [damon-daemon](https://github.com/damon-daemon)
- Sangokushi DS © Koei Tecmo. This is an unofficial fan project, not affiliated with or
  endorsed by Koei Tecmo. Please support the official releases.

## License

The tools, documentation and English translation text in this repository
are released under the [MIT License](LICENSE). This covers only original work in
this repository: the game itself and all of its content (code, Japanese text,
graphics, audio) are copyright Koei Tecmo and are not included or licensed here.
