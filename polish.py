"""Conservative checks for the optional polish_only claim. Never run project code."""

import io
from pathlib import Path
import re
import subprocess
import tokenize


def git(*args):
    return subprocess.check_output(["git", "--no-replace-objects", *args],
                                   stderr=subprocess.PIPE, timeout=30)


def normalized(path, blob, comments_only):
    text = blob.decode("utf-8")
    lines = text.split("\n")
    prose = r"[A-Za-z][A-Za-z0-9 ,.'?!()-]*"
    if not comments_only and path.suffix == ".md" and not re.search(r"```|~~~|^---|\x00", text, re.M):
        return [None if re.fullmatch(prose, line) else line for line in lines]
    if path.suffix != ".py":
        raise ValueError("unsupported polish file")

    encoding, _ = tokenize.detect_encoding(io.BytesIO(blob).readline)
    if encoding != "utf-8":
        raise ValueError("polish requires UTF-8 Python source")

    # Match real tokens, so a comment-looking line inside a string stays significant.
    tests = path.match("test_*.py") or path.match("*_test.py")
    for token in tokenize.tokenize(io.BytesIO(blob).readline):
        row, col = token.start
        if token.type == tokenize.COMMENT:
            line = token.line.removesuffix("\n")
            if re.fullmatch(r"[ \t]*# " + prose, line) and not re.search(r"\b(nosec|noqa|pragma|fmt)\b", line, re.I):
                lines[row - 1] = ("comment", line[:col])
        elif not comments_only and tests and token.type == tokenize.NAME and token.string.startswith("test_"):
            line = token.line.removesuffix("\n")
            if (re.fullmatch(r"[ \t]*def ", line[:col]) and line[token.end[1]:].startswith("(")
                    and text.count(token.string) == 1):
                lines[row - 1] = ("test", line[:col], line[token.end[1]:])
    return lines


def check_polish(previous, sha, comments_only):
    try:
        parents = git("rev-list", "--parents", "-1", sha).decode().split()
        if parents != [sha, previous]:
            raise ValueError("polish requires one direct child of the reviewed SHA")
        changes = git("diff-tree", "-r", "--no-renames", "--raw", "--no-abbrev", "-z", previous, sha)
        if not changes:
            raise ValueError("empty polish delta")
        fields = changes[:-1].split(b"\0")
        for header, name in zip(fields[::2], fields[1::2], strict=True):
            old, new, before, after, status = header.decode().split()
            if (old, new, status) != (":100644", "100644", "M"):
                raise ValueError("polish requires edits to existing regular files")
            path = Path(name.decode())
            original = normalized(path, git("cat-file", "blob", before), comments_only)
            if original != normalized(path, git("cat-file", "blob", after), comments_only):
                raise ValueError(f"non-polish change in {path}")
    except (subprocess.SubprocessError, OSError, UnicodeError, tokenize.TokenError, SyntaxError) as error:
        raise ValueError("cannot verify polish from Git objects") from error
