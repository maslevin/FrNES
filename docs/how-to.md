# How to play FrNES 1.1.0 on a Dreamcast

FrNES is played from [FrCast](https://github.com/maslevin/FrCast), the menu program of the Fr emulators. FrCast finds your
games, has FrNES's settings, starts FrNES for an NES or Famicom game and comes back when it ends. How to start FrCast (from
a burned CD-R, an optical drive emulator or dc-load) and how to set up an SD card are in its
[getting started guide](https://github.com/maslevin/FrCast/blob/main/docs/getting-started.md). This page has what's
particular to FrNES.

FrNES doesn't include any games. You need your own ROMs, and for Famicom Disk System games your own FDS BIOS
(`disksys.rom`). Never share a disc image that has ROMs or the BIOS on it.

## What FrNES reads

- **Games**: `.nes` (iNES and NES 2.0), `.fds` (Famicom Disk System) and `.nsf` (music), as they are or
  one to a zip, up to 6 MB. They can be in any folder.
- **Movies**: FrNES's own, `.frm`, and BizHawk's, `.bk2` (NTSC movies made with the NesHawk core, with standard
  controllers, the Four Score or the Zapper).
- **The FDS BIOS**, `disksys.rom`, is looked for at `/sd/FrNES/disksys.rom` first, then `/cd/FrNES/disksys.rom`, then
  `/cd/disksys.rom`.
- **Your own Game Genie lists** go beside the game (`Game.cheats` next to `Game.nes`) or in `/sd/FrNES/cheats`.
- **Box art and manuals**: [box-art-and-manuals.md](box-art-and-manuals.md).

## What FrNES writes

- **Saves** (battery saves and save states) go to a VMU by default. With an SD card in, FrCast's **Saves** page for the NES
  can put them on the card instead (`/sd/FrNES/...`). Saves made with FrNES 1.0.0 are in the same places.
- **Movies** are recorded to `/sd/FrNES/movies`, so recording needs an SD card.

FrNES makes the folders it writes to by itself.

## In a game

| Buttons | What they do (as first set) |
| --- | --- |
| **A+B+X+Y+Start** | end the game and go back to FrCast |
| **LT+RT** | the game menu: save states, cheats, the picture, controls, reset |
| **RT** held | flip the disk in a Famicom Disk System game; the frame display in the others |

FrCast's Controls page for the NES changes these, and every button.

**CONTROLS** in the game menu changes a player's buttons without leaving the game: A, B, Select, Start, the turbo buttons
and their speed, and whether the analog stick moves the D-pad. Press **A** on a button's line, then the button you want; left
and right go through all the choices. **DEFAULTS** puts that player's buttons back as first set. FrCast gets the changes when
you go back to it.

## The Zapper

- Light gun games get the Zapper on port 2 by themselves. It's aimed with a **Dreamcast light gun** if one's plugged in,
  else the **mouse**, else controller 1.
- **Light gun**: pull the trigger to fire; **B** shoots off the screen. Light guns work on CRT TVs only, not on VGA, and
  only see bright parts of the picture. Every TV and gun reads a little differently, so choose **Calibrate** once on the
  light gun's tab of the Controls page: stand where you'll play and shoot the target in each corner.
- **Mouse**: move it to aim, any button fires.
- **Controller**: the analog stick or D-pad moves the sight, **A** fires, **B** fires off the screen.
- Games with both a pad and the Zapper (The Adventures of Bayou Billy) start with the Zapper off: turn **ZAPPER 2** on in
  the game menu.
- Vs. System games: **LT+Start** puts in a coin. In their Zapper games, shoot to start.

## The Arkanoid paddle

Arkanoid, Arkanoid II and Taito Chase H.Q. get Taito's Vaus paddle by themselves. The **mouse** is the paddle (left and
right turn the knob, any button fires); without one, controller 1's analog stick or D-pad turns it and **A** fires.

## Without FrCast

`make release` builds a stand-alone player that plays one built-in game with no menus, for testing, and `make cdi-player` a
bootable disc of it: see [building.md](building.md).
