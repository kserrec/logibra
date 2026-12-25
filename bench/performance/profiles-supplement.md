# Step 43.4 review · Live heap and general count expansion

Register after independent review of the primary recordings. Keep those
files, the original protocol and the screening decision intact.
On OCaml 4.14.5 a call to `Gc.stat` alone left the major collection
count at two. Forcing collection reduced reported live words from
410,518 to 346,541 in a probe with a discarded array. The main recording
samples the current major heap after timing, without forcing a final
collection. Also, both general count expansions used one observer slot.

Use the same locked builds and pinned 102 cases. Preserve outputs,
process controls and the 12 s, 768 MiB child limits. Limit each build
invocation to 600 s and the separate recording to 900 s. Keep all
failures. No optimization, changed budget or performance decision.

* For each uninstrumented release, use three fresh processes per case,
  alternating initial order by repetition. Warm the same primary call
  once and discard its result. Force a full collection with the prepared
  request live, while holding one more answer, and after releasing it
  and finishing the usual check, export and replay. Keep the request
  live throughout. Require the returned result to match the original
  exactly. Expect little residual growth on these one-shot calls.
  Record all three live word counts and signed differences. Include
  runtime and measurement bookkeeping. A core assertion retains only
  a success tag. The tour retains the collected rows. Draw no leak or
  long-term process conclusion.
* In two separate disposable observer builds distinguish
  `Counted_general.ask` expansion from the lazy reconstruction in
  `verify_in`. Run every generated general count case, including
  the refusal. Require exact original responses, charges and combined
  events. Expect one expansion per side with identical child counts
  for the six successes, none on a mixed verb. Count once, then
  profile three fresh processes after one warm-up each, same batches
  as before. Keep CPU and allocation per expansion separately. Timing
  includes neither external replay nor the rest of model checking.
  No subtraction or claim based on tiny spans.
