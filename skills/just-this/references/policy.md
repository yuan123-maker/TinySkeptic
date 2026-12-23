# Excel edit policy

Use valid UTF-8 JSON with `allow`, `expect` or both. An empty `allow` array means no edits were authorized. With no policy file the program reports differences without deciding permission.

```json
{
  "expect": [
    {"sheet":"Data","range":"A1:H1","field":"font.name","equals":"Arial"},
    {"sheet":"Data","range":"B2","field":"value","equals":"00123","cells":"all"}
  ],
  "allow": [
    {"sheet":"Data","range":"C2:C10","fields":["alignment"]}
  ]
}
```

- `expect` authorizes a field on its targets and verifies its final value. Defaults to cells containing a value or formula in either version. An entirely empty selection fails. Specify `"cells":"all"` to include blanks within a bounded rectangle of up to 50,000 cells. Use the top-left anchor for merged titles. Setting a text value that also changes the cell type requires a separate `type` rule.
- `allow` permits changes without requiring them. The sheet may be `"*"` in these rules only. Use literal sheet names otherwise. Ranges are individual A1 addresses, inclusive rectangles like `B2:F12` or `"*"` for the used area. To approve multiple disjoint areas, give separate rules.
- Supported cell fields are `value`, `type`, `formula`, `font.name`, `font.size`, `font.bold`, `font.italic`, `font.underline`, `font.strike`, `font.color`, `font.other`, `format`, `fill`, `border`, `alignment`, `protection`, `quote_prefix`, `hyperlink`, `comment` and `rich_text`. Font sizes are numbers. Number formats use Excel format strings. Null cells and empty inline strings read as blanks. Spaces and zero-width characters remain significant. Dates are ISO strings. For composite styles inspect the unscoped report first and only require values specified independently by the user.
- A change to or from a formula is a `formula` event even if the displayed number looks identical. A `value` rule never authorizes it. Require the exact formula string with its leading equals sign. A policy can authorize a replacement of a formula with a number using `allow` on `formula` and `expect` on `value`.
- The comparator flags sheet addition, removal, order, visibility, grids, merges, freeze panes, row/column properties, named ranges, tables, filters, validations and selected print/format properties outside cell permissions. When one of these was requested, explain it separately. A renamed sheet appears as removal and addition. Cells on missing sheets are not paired.
- `review` signals a reader warning or changed raw part, including drawings, images, charts and some relationships. Serialization alone may cause a change. Cached formula results, VBA, external data contents, rich comment threads, exact rendering and all possible workbook metadata are outside the guarantee. Expanded input is capped at 200 MiB and 20,000 package parts per workbook.
- `--limit N` retains up to N samples per status. Counts include all field changes and failed expectations. `--hide-values` leaves sheet names, addresses and field names visible. Output goes to stdout. Exit 0 means `match` or `pass`. Exit 1 means `different`, `fail` or `review`. Exit 2 means invalid input.
