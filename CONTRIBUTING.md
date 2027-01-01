# Contributing

## Sources

settings is written from public knowledge: published specifications, user guides and black-box runs. **Do not read the source of another
desktop's settings program or toolkit**, whatever its license, while working on this one. The organization's own repositories may be read.

## Tests come first

1. Write the row. Run it and see it fail, for the reason you expect.
2. Commit it failing. Then make it pass, in another commit.

## The code

- `lines/` changes one value in the text of the file. It knows no disk.
- `store/` is the only place that touches the disk.
- `tests/faults/` is a small library, in C, that makes one chosen system call fail, wait or end the program there, or lets another program
  act at that moment. Nothing that is released contains it.

## Style

`wolf fmt` decides the layout. Commits are small, imperative and one line. Text here is public: plain words, no private names.
