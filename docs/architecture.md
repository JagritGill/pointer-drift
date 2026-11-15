# Architecture and tradeoffs

| File | Responsibility |
| --- | --- |
| [pointers.py](../pointer_drift/pointers.py) | Decode/encode ordinary pointer tokens and resolve existing values |
| [loading.py](../pointer_drift/loading.py) | Strict bounded JSON, exact decimal parsing, structural equality |
| [audit.py](../pointer_drift/audit.py) | Watch schema and conservative one-array identity proof |
| [report.py](../pointer_drift/report.py) | Status text without raw snapshot values/IDs |
| [CLI](../pointer_drift/__main__.py) | Input/error handling and deterministic gate exit |
| [audit tests](../tests/test_audit.py) | Exhaustive direct oracle and proof failure cases |
| [release checker](../scripts/check_release.py) | Explicit inventory, links, imports and common secret/private-path patterns |

## Proof order

First resolve the literal pointer independently in both snapshots. Preserve the
actual existence result and, when both exist, structural value equality. This
observation does not establish correspondence. JSON null is a resolved value;
it is never used as the missing sentinel.

Resolve the baseline anchor through object members only, verify it is a bounded
array, and validate every item's ID type/presence/uniqueness. Require the baseline
index and object-only suffix to exist. The original identity is taken from that
record, not supplied as an unverified guess. The plan's pointer prefix must match
the decoded anchor tokens, preventing textual-prefix/escape confusion.

Resolve and validate the after anchor and all IDs. Missing anchor paths mean the
original location cannot be evaluated; an anchor of the wrong type or bad IDs
invalidates proof. No map silently overwrites duplicate IDs. Other array traversal
in the anchor, literal suffix or old record's relocated suffix invalidates the
watch. This includes shape changes that turn a previously object-key token into
an array index.

For a valid after array, a resolved literal field binds either to the same ID or
a different one. An absent literal field is unresolved. Independently look up
the original ID: absence means removed record; failure of its object-only suffix
means removed field. Only a unique original ID plus a resolved suffix permits a
replacement pointer, encoded from unchanged anchor tokens, new canonical index
and unchanged suffix. Emit it only if different from the supplied pointer.
No claims about rename, ID reuse or untracked containers can be proved here.

## Supported scope

A single anchor is intentionally restrictive. Stable IDs are asserted by the user,
not learned or cryptographically verified. Nested arrays require separate watches
whose anchor prefixes do not themselves traverse another array; many nested-array
consumers are therefore explicitly unsupported. An array/object terminal value
can be watched as a whole, with structural value comparison but no inner identity.

The implementation is a read-only compatibility check, not a diff/patch engine.
Value changes under retained IDs are informational. No automatic edits, URI
fragment parsing, ID-extended path syntax, fuzzy matching or schema inference.
See [README](../README.md) for precise gate/error behavior and privacy limits.

## Resources and determinism

Bound each file before UTF-8/JSON parsing. Reject duplicate object members during
parsing; then count values/keys and validate depth, strings and finite values.
JSON parse recursion errors are handled. Integers/Decimal preserve supported
number values; booleans are explicitly kept distinct. Equality recursion is
bounded by accepted depth. Object-key ordering has no semantic effect.

For W watches and snapshot size N, validation/equality/array indexing may revisit
data per watch: worst-case work is proportional to W×N within declared limits.
No cache that might hide distinct ID-key validation failures is used. Memory holds
both parsed snapshots, a bounded plan, one watch's maps and the finite report.
The file/node limits do not constitute a hard process-memory or timing guarantee.

Watch order and ordinary-pointer encoding make output deterministic for identical
inputs. No runtime clock, network or subprocess. Files must be stable local inputs;
regular-file checks are not protection against adversarial concurrent changes.
The source/inventory scanner complements manual provenance review; it cannot prove
all private data absent. [Related work](related-work.md) and [notices](../THIRD_PARTY_NOTICES.md)
separate established concepts from original implementation.
