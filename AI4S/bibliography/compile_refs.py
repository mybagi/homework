"""Build the reviewed English bibliography with BibTeX.

Requirements: Python >= 3.9 and bibtex on PATH (TeX Live or MiKTeX).
Usage: python compile_refs.py
Input: references.bib and ordered.bst beside this file.
Output: references.bbl (TeX) and render.json (Word/PDF layout data).

The database order follows first mention. Titles keep their published case.
Source byline correction: the Geuvadis Consortium appears after Tim M. Strom
and before Hans Lehrach, as in the indexed article (PMID 24037378).
"""
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
BIB = ROOT / "references.bib"
BST = ROOT / "ordered.bst"
AUX = r"""\relax
\citation{*}
\bibstyle{ordered}
\bibdata{references}
"""
# The custom style emits TeX blocks with explicit volume, issue and page groups.
# Parsing the compiled output keeps names, order, title and DOI in sync with TeX.
BLOCK = re.compile(
    r"\\bibitem\{(?P<key>\w+)\} "
    r"\{(?P<authors>.*?)\}\.? "
    r"\\newblock \{\{(?P<title>.*?)\}\}\. "
    r"\\newblock \\textit\{(?P<journal>.*?)\}, "
    r"\{(?P<volume>[^}]+)\}(?:\(\{(?P<number>[^}]+)\}\))?:"
    r"\{(?P<pages>[^}]+)\}, \{(?P<year>\d{4})\}\. "
    r"\\newblock \\href\{(?P<url>[^}]+)\}\{doi:(?P<doi>[^}]+)\}\."
)


def compile_bibtex():
    binary = shutil.which("bibtex")
    if not binary:
        raise RuntimeError("Install BibTeX (e.g. texlive-binaries) and add it to PATH.")
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        sandbox = Path(folder)
        for source in (BIB, BST):
            shutil.copyfile(source, sandbox / source.name)
        (sandbox / "references.aux").write_text(AUX, encoding="ascii")
        process = subprocess.run(
            [binary, "references"], cwd=sandbox, capture_output=True,
            encoding="utf-8", errors="replace"
        )
        if process.returncode or "Warning--" in process.stdout:
            raise RuntimeError(process.stdout + process.stderr)
        return (sandbox / "references.bbl").read_text(encoding="utf-8")


def unpack(bbl):
    text = " ".join(bbl.replace("~", " ").split())
    rows = []
    for n, entry in enumerate(BLOCK.finditer(text), 1):
        item = {"n": n, **entry.groupdict(default="")}
        item["authors"] = item["authors"].strip("{}")
        item["pages"] = item["pages"].replace("--", "–")
        rows.append(item)
    return rows


def verify(rows):
    source = BIB.read_text(encoding="utf-8")
    source_keys = re.findall(r"@article\{(\w+),", source)
    if len(rows) != 53 or [r["key"] for r in rows] != source_keys:
        raise ValueError("Unexpected entry count or order.")
    if len({r["doi"].lower() for r in rows}) != len(rows):
        raise ValueError("Duplicate DOI.")
    if re.search(r"[\u4e00-\u9fff]|titlezh|�", source):
        raise ValueError("Non-English field or damaged UTF-8 text.")
    for field in ("title", "year", "journal", "volume", "pages", "doi", "url"):
        values = re.findall(r"^  " + field + r" = \{(.+)\},?$", source, re.M)
        expected = [v.strip("{}").replace("--", "–") if field == "pages"
                    else v.strip("{}") for v in values]
        if [r[field] for r in rows] != expected:
            raise ValueError("Mismatch in compiled field " + field)
    for row in rows:
        if row["url"] != "https://doi.org/" + row["doi"]:
            raise ValueError("URL/DOI mismatch for " + row["key"])
        if re.search(r"[{}\\~�]", "".join(str(x) for x in row.values())):
            raise ValueError("Unexpected TeX markup in " + row["key"])


def main():
    result = compile_bibtex()
    rows = unpack(result)
    verify(rows)
    (ROOT / "references.bbl").write_text(result, encoding="utf-8")
    (ROOT / "render.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("Compiled", len(rows), "journal references in citation order.")


if __name__ == "__main__":
    main()
