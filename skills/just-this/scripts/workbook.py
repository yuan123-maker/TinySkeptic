"""Read logical workbook features without writing or recalculating the input files."""
from datetime import datetime, date, time, timedelta
from hashlib import sha256
from pathlib import Path
import warnings
from zipfile import ZipFile

from openpyxl import load_workbook
from openpyxl.cell.cell import Cell
from openpyxl.cell.rich_text import CellRichText
from openpyxl.xml.functions import tostring

STYLE_KEYS = {"font.name", "font.size", "font.bold", "font.italic", "font.underline",
              "font.strike", "font.color", "font.other", "fill", "border", "alignment",
              "format", "protection", "quote_prefix"}
CELL_KEYS = STYLE_KEYS | {"value", "formula", "type", "hyperlink", "comment", "rich_text"}
PACKAGE_PREFIXES = ("xl/drawings/", "xl/media/", "xl/charts/", "xl/embeddings/",
                    "xl/pivotTables/", "xl/pivotCache/", "xl/externalLinks/",
                    "xl/slicers/", "xl/activeX/", "xl/threadedComments/", "xl/theme/",
                    "xl/worksheets/_rels/", "xl/queryTables/", "xl/connections.xml",
                    "xl/ctrlProps/", "xl/printerSettings/", "customXml/")


def xml(item):
    if item is None:
        return None
    return tostring(item.to_tree()).decode("utf-8")


def features(cell):
    f = cell.font
    extras = {k: getattr(f, k) for k in ("vertAlign", "scheme", "family", "charset",
                                         "outline", "shadow", "condense", "extend")}
    return {"font.name": f.name, "font.size": f.sz, "font.bold": bool(f.b),
            "font.italic": bool(f.i), "font.underline": f.u, "font.strike": bool(f.strike),
            "font.color": xml(f.color), "font.other": extras, "format": cell.number_format,
            "fill": xml(cell.fill), "border": xml(cell.border), "alignment": xml(cell.alignment),
            "protection": xml(cell.protection), "quote_prefix": bool(cell.quotePrefix)}


def as_value(value):
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, timedelta):
        return {"seconds": value.total_seconds()}
    if isinstance(value, CellRichText):
        return str(value)
    if isinstance(value, (str, float, int, bool)) or value is None:
        return value
    # openpyxl stores array and data-table formula attributes as objects.
    return {k: str(v) for k, v in sorted(vars(value).items())}


def logical_cell(cell, styles):
    key = tuple(cell._style) if cell._style is not None else ()
    if key not in styles:
        styles[key] = features(cell)
    comment = cell.comment
    link = cell.hyperlink
    rich = isinstance(cell.value, CellRichText)
    # A blank inline string often becomes an absent cell after an XLSX round trip.
    # Preserve whitespace, zeroes and formula results as distinct states.
    dtype = "blank" if cell.value is None else cell.data_type
    return {**styles[key], "type": dtype, "value": as_value(cell.value),
            "comment": [comment.author, comment.text] if comment else None,
            "hyperlink": [link.target, link.location, link.tooltip, link.display] if link else None,
            "rich_text": xml(cell.value) if rich else None}


def dimension(dim):
    attrs = dict(dim)
    # IDs are local to one workbook, so compare the effective style instead.
    for key in ("style", "s", "customFormat", "r", "min", "max"):
        attrs.pop(key, None)
    if dim.has_style:
        attrs["style"] = features(dim)
    if hasattr(dim, "max"):
        attrs["through"] = dim.max
    return attrs


def sheet_features(ws):
    data = {
        ("", "sheet.visibility"): ws.sheet_state,
        ("", "sheet.freeze"): ws.freeze_panes,
        ("", "sheet.gridlines"): ws.sheet_view.showGridLines is not False,
        ("", "sheet.filter"): xml(ws.auto_filter),
        ("", "sheet.validations"): xml(ws.data_validations),
        ("", "sheet.protection"): xml(ws.protection),
        ("", "sheet.format"): xml(ws.sheet_format),
        ("", "sheet.print_area"): str(ws.print_area or ""),
        ("", "sheet.print_titles"): str(ws.print_titles or ""),
        ("", "sheet.page_setup"): xml(ws.page_setup),
        ("", "sheet.conditional"): [xml(item) for item in ws.conditional_formatting],
    }
    for name in ws.tables:
        data[(name, "sheet.table")] = xml(ws.tables[name])
    for merged in ws.merged_cells.ranges:
        data[(str(merged), "sheet.merge")] = True
    for prefix, dimensions in (("row", ws.row_dimensions), ("column", ws.column_dimensions)):
        for key, dim in dimensions.items():
            props = dimension(dim)
            if props:
                data[(str(key), prefix + ".settings")] = props
    return data


def package_features(path):
    if Path(path).suffix.lower() != ".xlsx":
        raise ValueError("only unencrypted .xlsx workbooks are supported")
    with ZipFile(path) as z:
        entries = z.infolist()
        if len(entries) > 20000 or sum(e.file_size for e in entries) > 200 * 1024 * 1024:
            raise ValueError("workbook exceeds the 200 MiB expanded size or 20,000 part limit")
        if len({e.filename for e in entries}) != len(entries):
            raise ValueError("ambiguous duplicate workbook parts")
        if any(e.flag_bits & 1 or e.filename.lower().endswith("vbaproject.bin") for e in entries):
            raise ValueError("encrypted and macro-enabled workbooks are unsupported")
        result = {}
        for entry in entries:
            if not entry.filename.startswith(PACKAGE_PREFIXES):
                continue
            h = sha256()
            with z.open(entry) as stream:
                for block in iter(lambda: stream.read(65536), b""):
                    h.update(block)
            result[entry.filename] = h.hexdigest()
        return result


class Snapshot:
    def __init__(self, path):
        self.parts = package_features(path)
        with warnings.catch_warnings(record=True) as notes:
            warnings.simplefilter("always", UserWarning)
            self.wb = load_workbook(path, data_only=False, keep_links=True, rich_text=True)
        self.warnings = sorted({str(n.message) for n in notes if issubclass(n.category, UserWarning)})
        self.names = self.wb.sheetnames
        if set(self.names) != {s.title for s in self.wb.worksheets}:
            self.wb.close()
            raise ValueError("chart-only sheets are unsupported")
        self.styles = {}
        self.defaults = {ws.title: Cell(ws, row=1, column=1) for ws in self.wb}
        self.book = {"workbook.epoch": self.wb.epoch.isoformat(),
                     "workbook.calc_mode": self.wb.calculation.calcMode if self.wb.calculation else None,
                     "workbook.names": sorted(xml(n) for n in self.wb.defined_names.values())}

    def at(self, sheet, pos):
        cell = self.wb[sheet]._cells.get(pos, self.defaults[sheet])
        return logical_cell(cell, self.styles)

    def close(self):
        self.wb.close()
