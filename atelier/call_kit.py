"""Printable, offline contest materials. Build only from the designated rehearsal files."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .core import CONFIG
from .jury import rank, read_sheet

PUBLIC = CONFIG / "call"

DOCUMENTS = (
    "brief.html",
    "instructions.txt",
    "entry.txt",
    "production.csv",
    "permissions.csv",
    "appeals.csv",
    "publicity.csv",
    "press.txt",
    "jury-example.csv",
    "rules.json",
)


def archive():
    # Validate scores before exporting a sheet advertised as replayable.
    rank(read_sheet(PUBLIC / "jury-example.csv"))
    items = {name: (PUBLIC / name).read_bytes() for name in DOCUMENTS}
    items["ballot.csv"] = items["jury-example.csv"].splitlines()[0] + b"\n"
    out = BytesIO()
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as bundle:
        for name, data in sorted(items.items()):
            info = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, data, compress_type=ZIP_DEFLATED)
    return out.getvalue()
