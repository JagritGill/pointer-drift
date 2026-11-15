# Related work and provenance

Research date: November 15, 2026, before implementation. Searches covered watched,
stale and rebased JSON Pointers, array identity and positional drift, contemporary
online JSON comparison tools and public repositories. The portfolio catalog was
checked: record-delta reconciles JSONL records, offset-atlas converts text positions,
and join-key-delta audits join refinement; none is an existing literal-pointer
binding audit. Search/catalog checks do not prove name availability or global novelty.

## Closest tools and overlap

| Primary source | Existing behavior and overlap | Focus here |
| --- | --- | --- |
| [RFC 6901](https://www.rfc-editor.org/rfc/rfc6901) | Defines JSON Pointer syntax, escaping and positional array tokens; no cross-document record identity | Audit bindings of supplied ordinary pointers using an explicit identity assertion |
| [Toolvore JSON Diff](https://toolvore.com/tools/json-diff) | Browser structural comparison, exact pointer filters and keyed arrays when IDs are present/unique; visible positional fallback; reports differences or patches | Existing literal consumers may silently target another ID even when the watched value is unchanged; ambiguous identity blocks suggestions |
| [jsondiffpatch array documentation](https://github.com/benjamine/jsondiffpatch/blob/master/docs/arrays.md) | objectHash and LCS identify array moves and nested delta changes | A finite watch list and ordinary-pointer compatibility report, not a document delta |
| [spatch](https://github.com/kamilczerw/spatch) | Especially close: schema-based queries/patches through ID-extended paths | Audit already-shipped standard literal addresses; proposals remain ordinary RFC 6901 syntax and never apply patches |
| [json-diff-ts](https://github.com/ltwlf/json-diff-ts) | Computes/replays deltas with stable JSONPath identity selectors; documents what changed rather than where it moved | Prove whether an existing position still binds to its old logical record, then locate the same watched field only when safe |

Identity-aware comparison, movement detection and stable paths already exist.
The narrower use case is an actionable compatibility check for specific positional
consumers, including a same-value swap that a semantic comparison may consider
unchanged. The synthetic example swaps two uniquely identified records with equal
watched values; the old pointer still resolves but selects a different record.
Another example has duplicate IDs and must produce no replacement suggestion.

This comparison uses primary published documentation, not a feature-exhaustive
review. RFC and Toolvore descriptions were corroborated during pre-build research.
No comparator implementation, test file, fixture or documentation wording is copied;
no package/service is installed or run. These sources are inspiration and standards,
not evidence of worldwide novelty or missing capabilities in every other tool.

## Original implementation

Code, synthetic snapshots, watches, tests and documentation are independently
written with AI assistance. Standard-library Python supplies JSON parsing and CLI
support. The project implements a deliberately bounded watch proof from scratch;
it does not infer identity, clone a diff library or translate another implementation.
Routine release conventions and previously verified CI pins follow the portfolio
workflow. See [notices](../THIRD_PARTY_NOTICES.md) for license boundaries.
