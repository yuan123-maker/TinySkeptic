# Reproducible fixtures

Use `python3 scripts/generate.py --help` to list options. The default sheet is `Data`. The eight fields are case key, identifier, display name, zone, date, units, amount and note. Names and identifiers are fictional labels.

| Kind | Deliberate change |
| --- | --- |
| `leading_zero_loss` | Convert a padded text identifier to an integer |
| `zero_width` | Insert U+200B into the display name |
| `mixed_date` | Store a true date as day/month/year text |
| `scientific` | Keep the numeric amount and change its display format |
| `space_only` | Replace an empty note with three spaces |
| `number_text` | Write an integer as text |
| `same_name` | Copy the first name into another record with a distinct ID |
| `punctuation` | Mix full-width characters and ASCII punctuation |
| `missing` | Remove a quantity |
| `duplicate_id` | Copy the first identifier into a different record |
| `nbsp` | Append U+00A0 to a zone |

Use `--kinds zero_width nbsp space_only` to restrict the cases. The generator places one change in each selected row. It rounds `rows × rate` to the nearest integer, with halves rounded up. Types rotate in the supplied order. If a duplicate case is used, reserve the first row as a clean reference by keeping the number of affected rows below the record count.

Supported sizes are 1 to 50,000 rows. Use `--layout plain` for fewer than three rows. `report` adds five independent structural cases even at a zero cell rate. Use `plain --rate 0` for a clean control. A report includes two header rows, a repeated header, a blank row and the requested data rows.

The answer key stores canonical and observed row numbers, coordinates, values, Excel types and number formats. Strings escape non-ASCII code points so that invisible differences are inspectable. A fixed seed and runtime reproduce the data and placement. Workbook metadata and ZIP timestamps may vary. Verification checks the mapped fields and documented layout cases, not every Excel property.
