# devoge: merge several toml files into one

Merges TOML config files into one, with later files winning. Tables are merged key by key, and every value that gets replaced is named on standard error, so an override never happens unseen.

devoge is one Python file with no dependencies. Copy `devoge.py` anywhere and run it with Python 3.11 or newer.

## A base file and a local one

```sh
$ cat tests/base.toml
title = "app"
[server]
port = 80
hosts = ["a", "b"]
[server.tls]
on = false
[[user]]
name = "ana"
$ cat tests/local.toml
[server]
port = 8080
[server.tls]
cert = "x.pem"
["odd key"]
since = 2026-01-02
$ python3 devoge.py tests/base.toml tests/local.toml
tests/local.toml: changes server.port
title = "app"

[server]
port = 8080
hosts = ["a", "b"]

[server.tls]
on = false
cert = "x.pem"

[[user]]
name = "ana"

["odd key"]
since = 2026-01-02
```

## Refuse conflicts

With --strict the merge stops when two files disagree about a key.

```sh
$ python3 devoge.py --strict tests/base.toml tests/local.toml
tests/local.toml: changes server.port
```

## How it works

The files are read from left to right. When both sides have a table with the same name, their keys are combined, at any depth. Any other value is replaced, and the full key, such as server.port, is reported when the new value differs from the old one. The result is written as TOML again: plain values first, then tables, then arrays of tables. Dates, times, numbers and quoted keys keep their type.

## Exit codes

For use in scripts: 0 after a merge, 1 when --strict finds a conflict, 2 when a file is not valid TOML.

## Get it

```sh
git clone https://github.com/gomyx/devoge
cd devoge
python3 devoge.py -h
```

## Options

```text
usage: devoge.py [-h] [-o OUTPUT] [--strict] [-f] files [files ...]

Merge several TOML files into one; later files win. Needs Python 3.11 or newer. Comments
are not kept.

positional arguments:
  files

options:
  -h, --help           show this help message and exit
  -o, --output OUTPUT
  --strict             stop when two files give different values for one key
  -f, --force          overwrite the output file if it exists
```

## Limits

- Needs Python 3.11 or newer, which can read TOML without extra packages.
- Arrays are replaced by the later file, not joined.
- Comments are not kept, because the parser does not report them.

## Tests

`tests/run.sh` runs the commands in `tests/cases.txt`, good input and bad, and compares what devoge prints and its exit code with `tests/expected.txt`.

```sh
sh tests/run.sh
```
