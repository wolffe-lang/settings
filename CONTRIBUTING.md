# Contributing

## Sources

settings is written from public knowledge: published specifications, user guides and black-box runs. **Do not read the source of another
desktop's settings program or toolkit**, whatever its license, while working on this one. The organization's own repositories may be read.

## Tests come first

1. Write the row. Run it and see it fail, for the reason you expect.
2. Commit it failing. Then make it pass, in another commit.

## The code

- `settings.lu` is the program, and `start/` reads the words behind it.
- `window/` is what one sees, and the loop.
- `state/` is what the desktop has said. It knows no window, file or connection.
- `words/` is what is said to a person, in American spelling.
- `desk/` is the display server's client, copied: change it there, and name the new commit in `desk/PIN`.
- `lines/` changes one value in the text of the file. It knows no disk.
- `store/` is the only place that is given the path of a file.
- `tests/faults/` is a small library, in C, that makes one chosen system call fail, wait or end the program there, or lets another program
  act at that moment. Nothing that is released contains it.

PAX runs only static programs, and answers fewer system calls than Linux. `pins/pax-calls` lists those it answers, and the family `static` fails
when the program makes another one. It runs on Linux x86-64 only. The pictures in `tests/window/goldens/` are drawn by `tools/draw-goldens`: look at
them before you commit them.

## Style

`wolf fmt` decides the layout. Commits are small, imperative and one line. Text here is public: plain words, no private names.
