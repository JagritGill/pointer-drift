# pointer-drift

An existing JSON Pointer can still resolve—and even return the same value—after
an array reorder silently changes which record it addresses. pointer-drift audits
a finite list of those consumers across two snapshots. It checks explicit stable
identity and suggests an ordinary RFC 6901 replacement only when the original
record and watched field can both be located safely. It never rewrites a snapshot
or applies a patch.

## Quickstart

CPython 3.13+ and standard library only; no install. From this folder:

```sh
python3 -m pointer_drift examples/before.json examples/after-swap.json examples/watches.json
```

This intentionally exits **1**. Both records have the same watched state, but their
positions are exchanged:

<!-- example-output:start -->
```text
pointer-drift: watches=1 retained=0 retargeted=1 unresolved=0 invalid=0
dashboard: literal=resolved binding=retargeted value_equal=true original=present
  pointer="/jobs/0/state" suggestion="/jobs/1/state"
gate: exit=1
```
<!-- example-output:end -->

For the complete machine-readable report, also exiting 1:

```sh
python3 -m pointer_drift examples/before.json examples/after-swap.json examples/watches.json --format json
```

The ambiguous-ID example intentionally exits **2**, reports
`after_anchor:duplicate_id` and emits no suggestion, even though the literal value
still matches:

```sh
python3 -m pointer_drift examples/before.json examples/after-ambiguous.json examples/watches.json
```

These commands exit 0:

```sh
python3 -m pointer_drift examples/before.json examples/before.json examples/watches.json
python3 -m pointer_drift --help
python3 -B -m unittest discover -s tests -v
python3 scripts/check_release.py
```

## Watch contract

```json
{
  "version": 1,
  "watches": [
    {"name": "dashboard", "pointer": "/jobs/0/state", "array": "/jobs", "id_key": "id"}
  ]
}
```

The plan has exactly `version` (integer 1) and `watches` (1–64 entries). Each watch
has exactly the four fields above. Names are unique ASCII letters/digits/`_-`,
starting with a letter, up to 48 characters. `id_key` is a literal object member
name, up to 128 characters, not a pointer; even an empty member name is permitted.
The `array` pointer identifies the one array whose elements may move. It can be
empty for a root array. `pointer` must extend its decoded tokens by an element
index and an optional object-member suffix. A watch can address the entire record.

Both paths are ordinary JSON Pointer strings, at most 1024 characters/64 tokens;
no URI-fragment, JSONPath, relative or ID-extended syntax. Object keys are exact,
without Unicode normalization. Escape `~` as `~0` and `/` as `~1`. Array indices
are zero-based ASCII decimal without leading zeros; `-` cannot resolve an existing
element. Numeric-looking tokens are ordinary keys when the current node is an object.

Every item in the anchored array must be an object with a **nonempty string ID**
of at most 256 characters, unique within that snapshot. All items are checked,
not only the watched record. Missing, duplicate, numeric, boolean or empty IDs
invalidate the proof; there is no positional fallback. The user asserts that a
given ID means the same logical record across both snapshots. Reused IDs or an
unrelated array substituted at the same object path cannot be detected as such.

## Conservative proof and outcomes

The anchor prefix and watched suffix may traverse **objects only**. Another array
traversal, before or after, is invalid even if that nested element happens to have
an `id` field. An array may be the terminal watched value; its elements are not
individually tracked. This restriction avoids inventing identity for unanchored
positions. A missing baseline field/index cannot establish an existing consumer.

Each result separates the literal pointer from the original logical record:

| Field | Meaning |
| --- | --- |
| `literal.before_resolved` / `after_resolved` | Actual ordinary-pointer resolution, independent of whether identity proof succeeds |
| `literal.value_equal` | Structural value equality if both resolve, otherwise null; never identity evidence |
| `binding` | `retained`, `retargeted`, `unresolved`, or `unknown` when proof is invalid |
| `original_after` | `present`, `record_removed`, `field_removed`, `anchor_unresolved`, or `unknown` |
| `suggested_pointer` | Ordinary pointer to the proved original ID and suffix when its address changed; otherwise null |
| `error` | Invalid proof's phase/code, or null |

Retargeting requires the literal field to resolve under a different ID. If it
does not resolve, binding is unresolved even if its containing position now holds
another record. When the original ID still exists, the same object-member suffix
must resolve without another array traversal before a suggestion is allowed.
Missing/type-changed suffixes are reported as field removal (the former field
address no longer resolves). Missing/nontraversable anchor paths are unresolved
anchors; an anchor resolving to a non-array is invalid input. No rename is inferred.

Values are compared structurally: object order is ignored, array order matters,
booleans differ from numbers, and JSON numbers use exact integer/decimal comparison
without binary floating-point rounding. `1` equals `1.0`. A changed value under
the same identity is reported as `value_equal=false` but does not fail this binding
gate. This is not a general document-change detector.

| Exit | Meaning |
| --- | --- |
| 0 | Every watch retains identity; or help |
| 1 | At least one retargeted/unresolved binding, with no invalid proof |
| 2 | Invalid/ambiguous proof, unsupported input, parse/resource/usage error |

Invalid per-watch proofs still produce a complete report, with no suggestion for
those watches. Invalid JSON/plan shape or resource-limit failures produce no report.
An invalid watch takes exit precedence over changed bindings in other watches.
Results retain input watch order. There is no apply mode or gate override.

## Input and privacy limits

Each snapshot/plan must be a trusted, stable local regular UTF-8 JSON file, at most
2 MiB, 100,000 values/keys and 64 nesting levels (root depth 0). Strings are limited
to 16,384 characters; number literals to 128 characters. Written exponents must be within
±999,999,999,999,999,999, and the value must be representable as a finite Decimal.
Anchored arrays are limited to 10,000 records. Duplicate object
members, BOM, nonfinite constants, invalid UTF-8 and unpaired surrogates are rejected.
These are deliberate supported-input limits, not a complete implementation of
every possible JSON document. Files are read into bounded buffers, not streamed.

Checks do not protect arbitrary concurrent path replacements or create an atomic
snapshot of all three files. No network, credentials, subprocess or clock is used
by the runtime. Output omits raw IDs and snapshot values, but includes names, paths
and structural statuses. Paths can themselves contain sensitive key names; this
is not anonymization. Text escapes pointers to avoid raw control characters.

## Verification and architecture

```sh
python3.13 -B -m unittest discover -s tests -v
python3 -m compileall -q pointer_drift tests scripts
```

Verified locally on CPython 3.13.5 and 3.15.0. Tests enumerate 3,798 relocation/
field-presence scenarios and compare 11,394 watches with a direct positional/ID
oracle. They also cover escaped/empty keys, root arrays, removed fields/records,
duplicate/missing IDs, unsafe nested arrays, exact numbers and real CLI exits.
The README example output is checked verbatim. No static checker/linter is
configured or installed; syntax compilation is not type checking.

[Architecture](docs/architecture.md) explains proof ordering and bounds.
[AGENTS](AGENTS.md) records invariants and commands. [CI](.github/workflows/ci.yml)
is configured for Python 3.13/3.15; observed execution/publication status belongs
outside the release folder. Pattern/source inspection is not a privacy guarantee.

[Related work](docs/related-work.md) credits existing ID-aware diff/patch tools,
especially spatch; this is a narrow existing-consumer compatibility audit, not a
novel identity algorithm. No global uniqueness claim. Original code uses
[MIT](LICENSE), with AI assistance disclosed and [attribution](THIRD_PARTY_NOTICES.md).
