# settings

The settings program of aurora, a desktop for [PAX](https://github.com/wolffe-lang/pax), written in
[wolf](https://github.com/wolffe-lang/wolf-lang).

**Status: early.** A window with three pages:

- **Appearance:** light or dark.
- **Keyboard:** after how long a held key repeats, and how fast then, with a field to try it in.
- **Settings File:** where the file is, which of its lines are not used and why, and a button that has it read again.

Every change acts at once, in all windows; there is no button for that. It is kept in `~/.config/aurora/settings`, which the display server of
[horizon](https://github.com/wolffe-lang/horizon) reads and which you may edit yourself. What you edit by hand holds when you press Read Again, at the
next change made in the window, when the window is opened, and in the next session: nobody looks at the file by a timer.

It needs a display server with the group `settings`. On another one it says so, and changes nothing. Scale, theme, mouse and the other programs'
settings are not in it yet. Nothing has run on PAX.

## What it promises

- **The file is yours.** One change touches one value. Comments, order, blanks and names that it does not know stay as they are.
- **Never half a file.** It is written beside the old one, put on the disk and then renamed. A loss of power leaves the old or the new.
- **Two at once lose nothing.** What another program saves in the meantime is read again and kept.
- **What you see is what holds.** A control moves when the desktop has answered, and not when it is pressed.
- **Idle means zero.** With nothing changing, nothing wakes.
- **Tests first.** A row is committed failing before the code that turns it green, and planted faults show that the rows can fail.

Two things it cannot do. An edit that another program saves in the instant between the last look and the rename is lost. And on a disk that
does not answer, the window stands still until the disk does.

## Working on it

```sh
python3 -I tools/fetch-toolchain     # the pinned wolf and lupin, into .wolf-bin/
python3 -I tools/fetch-libraries     # the toolkit and what it draws with, at the commits in pins/, into .deps/
python3 -I tools/build               # settings itself, into .work/settings/; with --static, on Linux, one that needs no libraries
python3 -I tools/build-server        # a display server without a screen, for the rows
python3 -I tools/check-source        # licenses, formatting, what may use what
python3 -I tools/check-rows          # every row, on every engine that can run it
python3 -I tools/check-plants        # each planted fault turns exactly its own rows red
python3 -I tools/draw-goldens --look DIR    # the expected pictures of the window, to look at
```

Python 3.11 or later. Linux or macOS. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules, among them which sources may be read.

## License

GPL-3.0-or-later, with the wolf Training Data Permission
([LICENSE](LICENSE), [LICENSE-TRAINING-DATA](LICENSE-TRAINING-DATA)).
