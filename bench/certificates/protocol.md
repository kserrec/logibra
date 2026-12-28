# Term Logibra · Step 46.2 protocol

Register before running. This is a test of two ordinary Python solutions
to the [recipient's obligation](README.md#what-the-recipient-should-accept).
It is separate from the two ground questions in Step 46.1. Neither method
uses Logibra. The question is whether either method already suffices.

## Shared obligation

The recipient retains its own canonical request bytes. The request names
the operation, version, sorted distinct single-letter vertices, directed
edges (two letters each, sorted and unique), entry, forward propagation
rule and question asking for the whole set. Use at most five vertices.
This is a fully specified finite graph. No inference about missing calls
in a real program, negative support in TFL or the producer's identity.

Transfer compact canonical JSON, including the full request and a sorted
distinct answer. Compare the request exactly. Both consumers must handle
malformed records, unsupported trusted inputs, a different request and
exhaustion separately. A rejection of evidence alone leaves the truth of
the set open. There is no source extraction. Count the conversion from
trusted request bytes to a graph and the complete record round trip.

1. A breadth-first producer supplies the reachable set. The **direct**
   recipient does its own depth-first traversal and compares sets.
2. The same producer also has a **parent** mode. Include one parent and
   depth per answer in answer order, with a null parent and zero for the
   entry. Each other depth is an integer in 1 through |V| − 1. Require a
   listed parent at a strictly lower depth connected by a real directed
   edge. Check the entry and closure of the reported set over all edges.
   Any such ranking works. Shortest paths are unnecessary.

Use separate producer, checker and reference algorithms. Share the wire
format, validation and work accounting between ordinary methods. Neither
checker may consult the producer or reference for an answer. The
recipient never takes its trusted request from a returned record.

## Expected outcomes

- Enumerate directed graphs on ABC by a nine-bit mask with AA as the low
  bit through CC in row order. Include self loops. For each of 512
  graphs and three entries, enumerate all eight sets (A is the low bit).
  Derive truth independently by enumerating every simple path from the
  entry, including length zero. Removing repeated vertices preserves a
  path to the endpoint. Exactly 1,536 sets should pass and 10,752 fail
  per method. Also require each producer's real output to pass and
  match the reference on every request.
- For parent evidence, try every assignment of a listed parent (including
  self) and depth 1 or 2 to each non-entry in every entry-containing
  set. There are 1 + 2 × 4 + 36 = 45 attempts per request. For each of
  the four sets lacking the entry, give each listed vertex itself at
  depth one. Thus 75,264 record checks reduce to 12,288 set decisions.
  Check **every** attempt. A record should pass exactly when the set
  is correct and every member has a simple path consistent with the
  supplied links and increasing ranks. A set passes if any record does.
  A refusal or unexpected status fails the experiment even if another
  record passes. Report both levels separately. Invalid encodings and
  arbitrary ranks outside this finite family get targeted controls only.
- Repeat the five-vertex example from Step 46.1. Accept ABC before and
  after dropping AC when paired correctly. Reject the omission of C,
  the invented disconnected cycle XY and a missing entry. Accept a
  longer valid route to C. Reject an unsupported link, a circular proof,
  a missing dependency, incorrect root or depth and malformed rows.
  Require rejection of repeated and undeclared answers, wrong record
  shapes and damaged JSON. Supply the edited report against the original
  request and vice versa. Independently vary each request field, including
  the rule and question. A well-formed change must yield `different_request`
  even when the set still agrees. Reject unsupported trusted operations.
- Allow 4,096 bytes per input or record and 16,384 work units per build
  or check. Charge input and output bytes plus graph and row visits
  defined below. Bound the small wire shapes before graph expansion.
  On the five-vertex positive case exercise each method with every
  smaller integer budget, then the exact required budget, then the
  full allowance. Require `limit` without partial acceptance or a
  partial record, followed by normal success.

## Accounting and stop rule

Use one unit per byte of request read, record written or record read,
one per edge scanned to build an index or check closure, one per outgoing
edge traversed, one per vertex expanded or parent row checked, and one
per answer entry emitted or received. Present these dimensions separately.
This is an accounting convention, not CPU instructions. Byte counts cover
the wire format once in each direction. Include all validation, indexing,
proof construction and serialization in the elapsed measurements as well.

Run locally with standard-library Python. Allow 60 seconds per command.
Keep deterministic counts and all discrepancies, plus the exact inputs
or enumeration coordinates for reproducing them. Retain failures and
report any interrupted run separately. For cost, use only actual valid
producer outputs on the same 1,536 requests for both methods. Warm up
once, then take six full passes alternating method order. Time construction
and checking separately with a monotonic clock, excluding fixture
generation and scoring. Keep each batch time and summarize the median
and range. Report record sizes and work totals. No speed threshold or
claim about larger graphs, startup, other languages or customer demand.

A method suffices here only if every required result agrees, including
all producer round trips and applicable controls. A cheaper record or
simpler implementation can break a tie. If either passes, take the
ordinary solution to Step 46.3 for review. A failed implementation alone
does not establish a need for Logibra.
