# Working on pointer-drift

Purpose: audit existing ordinary JSON Pointer bindings across snapshots using one
explicit array/identity anchor per watch. Never guess IDs, apply a patch or fall
back to positions after ambiguous identity. Read [README](README.md),
[architecture](docs/architecture.md) and [related work](docs/related-work.md).

Map: `pointers.py` handles RFC tokens and resolution; `loading.py` bounds JSON;
`audit.py` proves identity/field correspondence; `report.py` renders counts/status;
`__main__.py` handles the CLI. Tests include independent enumerated relocation cases.
`scripts/check_release.py` owns the exact release inventory and link/pattern checks.

## Commands

CPython 3.13+ from this folder; no package install:

```sh
python3 -m pointer_drift examples/before.json examples/after-swap.json examples/watches.json
python3 -m pointer_drift examples/before.json examples/after-swap.json examples/watches.json --format json
python3 -m pointer_drift examples/before.json examples/after-ambiguous.json examples/watches.json
python3 -m pointer_drift examples/before.json examples/before.json examples/watches.json
python3 -m pointer_drift --help
python3 -B -m unittest discover -s tests -v
python3.13 -B -m unittest discover -s tests -v
python3 scripts/check_release.py
python3 -m compileall -q pointer_drift tests scripts
```

Swap examples expect 1 (binding changed), ambiguous example 2 (proof invalid),
unchanged/help/check commands 0. An invalid watch yields a report with no suggestion;
malformed JSON/configuration yields exit 2 with no partial report. Do not label
syntax compilation a type check; no static checker/linter is configured.

## Invariants and boundaries

- A literal resolved value is not proof of retained identity. Equal values can
  conceal retargeting; booleans are distinct from numbers in value comparisons.
- Ordinary RFC 6901 only: strict tilde escapes, exact object tokens, canonical
  decimal array indices, no URI-fragment/JSONPath/ID-extended input or output.
- Anchor prefixes and watched suffixes may traverse objects only; an array may
  be the final field value, but its elements are not tracked. Reject other array
  traversal before/after rather than infer nested identity.
- Every anchor item must be an object with a nonempty unique string ID on each
  side. Never use index fallback for duplicate/missing/invalid IDs, including
  unrelated items. ID stability across snapshots is a user assertion.
- Suggest only a proved old ID and resolved object-member suffix. Removed fields,
  removed records or unresolved anchors do not receive replacement suggestions.
- Output includes watch names and paths, never raw IDs/values. This is not anonymity.
- Semantic changes need regressions, relocation oracle, CLI cases, both installed
  Python suites and release checks. Keep source snapshots synthetic and bounded.
- Preserve owner work and existing holds. No private/employer/customer source,
  CodeRabbit/external reviewers, paid services, hardware, credential/security or
  automation changes. No bypass of denied actions. Handoff exact commit, checks,
  limits and actual publication/CI status; configuration alone is not a CI pass.
