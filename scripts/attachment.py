# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl", "pypdf"]
# ///
"""Show one part of an Excel, PDF or text file, so nobody has to load all of it.

Without a part it gives the outline: the sheets of a workbook with their first rows, or the
first page of a PDF and how each later page starts. Every answer has a size limit and says how to get the rest.
"""

import argparse
import sys
from pathlib import Path

LIMIT = 4000
BIGGEST = 20_000_000
FIRST_ROWS = 4
PAGE_STARTS = 1500  # Characters for how the later pages of a PDF start.
LINE = 200
TEXT = (".csv", ".txt", ".md", ".log")
READABLE = (".xlsx", ".xlsm", ".pdf", *TEXT)


def clip(lines, start, what):
    """Lines from number `start` on, up to the limit, and where to go on."""
    shown, size, number = [], 0, start
    for number, line in enumerate(lines, start):
        if size + len(line) > LIMIT:
            if not shown:  # One huge line must not stop the reading.
                shown.append(line[:LIMIT] + "…")
                number += 1
            return "\n".join(shown) + f"\n[There is more. Go on with start={number}{what}.]"
        shown.append(line)
        size += len(line) + 1
    return "\n".join(shown) or "[Nothing here]"


def rows(sheet, start=1, stop=None):
    for row in sheet.iter_rows(min_row=start, max_row=stop, values_only=True):
        cells = ["" if c is None else " ".join(str(c).split()) for c in row]
        yield " | ".join(cells).rstrip(" |")


def workbook(path, part, start):
    from openpyxl import load_workbook

    # Values and not formulas, and one row at a time.
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        names = book.sheetnames
        if part:
            name = next((n for n in names if n.casefold() == part.casefold()), None)
            if name is None:
                raise ValueError(f"No sheet {part!r}. Sheets: {', '.join(names)}")
            return clip(rows(book[name], start), start, f" and part={name}")
        outline = [f"{len(names)} sheet{'s' if len(names) != 1 else ''}. Name one as part to read it."]
        for name in names:
            sheet = book[name]
            if not hasattr(sheet, "iter_rows"):
                continue  # A sheet that holds only a chart.
            outline.append(f"## {name} ({sheet.max_row or 'unknown'} rows)")
            outline += rows(sheet, 1, FIRST_ROWS)
            if (sheet.max_row or 0) > FIRST_ROWS:
                outline.append(f"[{sheet.max_row - FIRST_ROWS} more rows. Read them with part={name}.]")
        text = "\n".join(outline)
        return text if len(text) <= LIMIT else f"{text[:LIMIT]}…\n[Cut short. All sheets: {', '.join(names)}]"
    finally:
        book.close()


def page_starts(book):
    """The first lines of each page after the first, so a reader can tell which one to open."""
    shown, size = [], 0
    for number in range(2, len(book.pages) + 1):
        every = [" ".join(line.split()) for line in (book.pages[number - 1].extract_text() or "").splitlines()]
        every = [line for line in every if line]
        # Say what was left out. Half a date, or half a list, was once taken for all there is.
        lines = [line if len(line) <= LINE else f"{line[:LINE]}… [cut, open this page for the rest]" for line in every[:FIRST_ROWS]]
        if len(every) > FIRST_ROWS:
            lines.append(f"[{len(every) - FIRST_ROWS} more lines. Read them with part={number}.]")
        text = "\n".join([f"## Page {number} starts", *(lines or ["[No text]"])])
        if size + len(text) > PAGE_STARTS:
            return "\n".join([*shown, f"[Pages {number} to {len(book.pages)} are not shown here.]"])
        shown.append(text)
        size += len(text) + 1
    return "\n".join(shown)


def pdf(path, part, start):
    from pypdf import PdfReader

    book = PdfReader(path)
    if book.is_encrypted and not book.decrypt(""):
        raise ValueError("The PDF needs a password")
    count = len(book.pages)
    number = int(part) if part else 1
    if not 1 <= number <= count:
        raise ValueError(f"No page {part}. The PDF has {count}")
    text = (book.pages[number - 1].extract_text() or "").strip()
    head = f"Page {number} of {count}. Give a page number as part to read another.\n"
    body = (clip(text.splitlines()[start - 1:], start, f" and part={number}") if text
            else "[No text on this page. It may be a scanned picture.]")
    starts = page_starts(book) if not part and start == 1 else ""
    return head + body + (f"\n\n{starts}" if starts else "")


def read(path, part="", start=1):
    """One part of a file as text. Raises ValueError with a reason when it can't be read."""
    path, part, start = Path(path), str(part or "").strip(), max(1, int(start or 1))
    kind = path.suffix.lower()
    if kind not in READABLE:
        raise ValueError(f"Cannot open {kind or 'this kind of'} files. It can open {', '.join(READABLE)}")
    if not path.is_file():
        raise ValueError(f"No file {path.name}")
    if path.stat().st_size > BIGGEST:
        raise ValueError(f"{path.name} is larger than {BIGGEST // 1_000_000} MB")
    try:
        if kind == ".pdf":
            return pdf(path, part, start)
        if kind in TEXT:
            with path.open(encoding="utf-8-sig", errors="replace") as lines:
                for _ in range(start - 1):
                    next(lines, None)
                return clip((line.rstrip("\n") for line in lines), start, "")
        return workbook(path, part, start)
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001 - a broken file raises whatever its parser likes
        raise ValueError(f"{path.name} could not be read: {type(exc).__name__}") from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--part", default="", help="a sheet's name or a page's number")
    parser.add_argument("--start", type=int, default=1, help="the row or line to start from")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(read(args.file, args.part, args.start))
    except ValueError as exc:
        sys.exit(f"standup attachment failed: {exc}")


if __name__ == "__main__":
    main()
