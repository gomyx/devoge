#!/usr/bin/env python3
"""Merge several TOML files into one; later files win. Needs Python 3.11 or newer."""
import argparse, datetime, json, math, os, re, sys, tomllib


def same(a, b):
    """Equal in value and in type: in Python true == 1 == 1.0, in TOML they differ."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(map(same, a, b))
    return a == b or a != a and b != b


def merge(base, extra, path="", conflicts=None):
    """Merge tables key by key. Any other value, arrays included, is replaced by the later file."""
    for key, value in extra.items():
        where = f"{path}{key}"
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merge(base[key], value, where + ".", conflicts)
        else:
            if conflicts is not None and key in base and not same(base[key], value):
                conflicts.append(where)
            base[key] = value
    return base


def name(key):
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else text(key)


def text(s):
    return json.dumps(s, ensure_ascii=False).replace("\x7f", "\\u007f")


def value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, str):
        return text(v)
    if isinstance(v, float):
        return repr(v) if math.isfinite(v) else "nan" if v != v else "inf" if v > 0 else "-inf"
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)):
        return v.isoformat()
    if isinstance(v, list):
        return "[" + ", ".join(map(value, v)) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{name(k)} = {value(x)}" for k, x in v.items()) + "}"
    return str(v)


def dump(table, path=()):
    """Return TOML lines: plain values first, then sub-tables, then arrays of tables."""
    is_tables = lambda v: isinstance(v, list) and v and all(isinstance(x, dict) for x in v)
    lines = [f"{name(k)} = {value(v)}" for k, v in table.items() if not isinstance(v, dict) and not is_tables(v)]
    for k, v in table.items():
        here = path + (name(k),)
        if isinstance(v, dict):
            lines += ["", "[" + ".".join(here) + "]"] + dump(v, here)
        elif is_tables(v):
            for item in v:
                lines += ["", "[[" + ".".join(here) + "]]"] + dump(item, here)
    return lines


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__ + " Comments are not kept.")
    p.add_argument("files", nargs="+")
    p.add_argument("-o", "--output")
    p.add_argument("--strict", action="store_true", help="stop when two files give different values for one key")
    p.add_argument("-f", "--force", action="store_true", help="overwrite the output file if it exists")
    a = p.parse_args(argv)
    if a.output and os.path.exists(a.output) and not a.force:
        print(f"{a.output} exists already; use --force to overwrite it", file=sys.stderr)
        return 2
    result = {}
    for file in a.files:
        conflicts = []
        try:
            with open(file, "rb") as f:
                merge(result, tomllib.load(f), conflicts=conflicts)
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
            print(f"{file}: {e}", file=sys.stderr)
            return 2
        for key in conflicts:
            print(f"{file}: changes {key}", file=sys.stderr)
        if conflicts and a.strict:
            return 1
    out = "\n".join(dump(result)).strip("\n") + "\n"
    if a.output:
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(out)
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
