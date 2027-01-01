# settings

The settings program of aurora, a desktop for [PAX](https://github.com/wolffe-lang/pax), written in
[wolf](https://github.com/wolffe-lang/wolf-lang).

**Status: begun.** There is no window yet. What is here changes one value in the settings' file, `~/.config/aurora/settings`, which the
display server of [horizon](https://github.com/wolffe-lang/horizon) reads and which you may edit yourself.

## What it promises

- **The file is yours.** One change touches one value. Comments, order, blanks and names that it does not know stay as they are.
- **Never half a file.** It is written beside the old one, put on the disk and then renamed. A loss of power leaves the old or the new.
- **Two at once lose nothing.** What another program saves in the meantime is read again and kept.
- **Tests first.** A row is committed failing before the code that turns it green, and planted faults show that the rows can fail.

Two things it cannot do. An edit that another program saves in the instant between the last look and the rename is lost. And on a disk that
does not answer, it stands still until the disk does.

## Working on it

```sh
python3 -I tools/fetch-toolchain     # the pinned wolf and lupin, into .wolf-bin/
python3 -I tools/check-rows          # every row, on every engine that can run it
```

Python 3.11 or later. Linux or macOS. [CONTRIBUTING.md](CONTRIBUTING.md) has the rules, among them which sources may be read.

## License

GPL-3.0-or-later, with the wolf Training Data Permission
([LICENSE](LICENSE), [LICENSE-TRAINING-DATA](LICENSE-TRAINING-DATA)).
