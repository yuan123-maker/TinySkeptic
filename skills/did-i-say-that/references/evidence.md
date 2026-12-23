# Evidence format

Create UTF-8 JSON only when structured evidence is useful. Preserve exact punctuation and speaker labels. The IDs are local references, not account identifiers.

**transcript.json**

```json
{
  "messages": [
    {"id":"t1", "role":"assistant", "text":"How about Monday?"},
    {"id":"t2", "role":"user", "text":"Only if the client confirms."}
  ],
  "claims": [{"id":"c1", "text":"Monday is confirmed."}]
}
```

**audit.json**

```json
{
  "findings": [
    {"claim_id":"c1", "verdict":"overstated",
     "evidence":[{"id":"t1","role":"assistant","quote":"Monday"},
                 {"id":"t2","role":"user","quote":"Only if the client confirms."}],
     "reason":"Client approval is pending.", "correction":"Monday is conditional on client approval."}
  ]
}
```

- Use exactly one finding per supplied claim. Add omissions with `"claim_id": null` and verdict `omitted`. Give each omission a correction that restores the missing condition.
- Allowed verdicts are `supported`, `overstated`, `misattributed`, `superseded`, `contradicted`, `unverified` and `omitted`. For `unverified`, an empty evidence list is permitted. For `superseded`, include the earlier and later turns in chronological order.
- Roles can be ordinary chat roles or distinct people such as `Amy` and `Ben`. Preserve the original role in every quote. The script checks contiguous substrings, including whitespace, in exactly the indicated turn. It cannot tell if a true quote has been used misleadingly.
- Exit 0 means the evidence links are valid, even if the summary is inaccurate. Exit 1 indicates a broken link or invalid coverage. Exit 2 indicates an input or format problem. Keep the original transcript local and share only an approved, redacted excerpt.
