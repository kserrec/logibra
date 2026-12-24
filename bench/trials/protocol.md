# Term Logibra comparative trial protocol

Fixed before implementing or timing the pairs. [Expected results](expected.json)
are hand targets. The independent checks below must agree with these targets
before either program can earn a correct answer. Use all four snapshots
per task, each starting from fresh state. Changes are cumulative.

## 1. Eligibility

Compare Logibra signed classification with **Racket Datalog**. On these
inputs positive inclusions and an explicit exclusion have a direct Horn
encoding. Ask who is eligible among Ada, Ben, Cal and Dia, in that order.

- Ada is a fellow, Ben is suspended, Cal is a visitor, Dia is a reader.
  Fellows are staff, staff are readers, readers are eligible, and
  suspended people are excluded. Expect yes, no, open, yes.
- Add that visitors are readers. Cal changes to yes.
- Withdraw that staff are readers. Ada changes to open.
- Add that Ben is a reader. Now the base is inconsistent. Require
  conflict on **all four** names, including Dia.

Datalog must ask for eligibility and explicit opposition separately.
The host must check for overlap globally before giving any ordinary
answer. No positive tuple alone licenses a negative. This translation
is specific to the question. For example it need not enumerate all
consequences of contraposition. Independently try the 64 assignments
of the six classes at each name. Any empty set of possible assignments
makes the entire base inconsistent. Otherwise use all possible truth
values of eligibility. Logibra permits aliases and unnamed people.
Every permitted local choice extends to a model with distinct owners
by picking an allowed assignment for every other name. No fact forces
two names together, so the distinct symbols in Datalog suffice here.

## 2. Escalation routes

Compare Logibra's named support selection with **Racket Datalog**.
Recursion over a finite set of links is the ordinary reachability
problem in both. Use desk (d), ops (o), lead (l) and legal (g).
A route needs one or more links. Ask for **all 16 ordered pairs**,
including cycles. There is always a separate written denial of a
route from lead to ops. Positive support still propagates through a
dispute. No identity assertions, default negation or automatic reverse
links. Both sides use named keys. Future identity facts would require
an explicit equivalence treatment in Datalog.

- Start with d→o, o→l, d→g and g→l. Expect five supported pairs.
- Add l→o. Expect nine, including o→o and l→l.
- Remove o→l. Expect six. The path d→g→l survives.
- Remove g→l. Expect three. No d→l route remains supported.

The JSON lists the full positive sets. In every snapshot add the
opposition set {lo}, giving opposed-only first and both thereafter
for that pair. Every other absent pair has neither sign. Check both
signs by enumerating walks of length one through four, independently
of the recursive evaluation. A shortest nonempty return needs at most
four edges and a shortest path between distinct points at most three.

## 3. Missing credentials

Compare Murphree exact numerical entailment with **lp_solve** using an
integer linear program. The issue is a sharp bound over all populations,
which can be expressed as integer optimization on three counts. Ask whether at most four applicants lack a badge or a diploma
or both. For each result, explain the bound and check possible witnesses.

- At most two lack a badge and at most three lack a diploma. The
  minimum and maximum numbers missing something are 0 and 5. Open.
- At least one lacks both. The extremes are 1 and 4. Yes.
- Replace the badge limit with exactly five missing badges. The extremes
  are 5 and 7. No.
- Also impose the original badge limit. No model remains. Conflict.

Use nonnegative integer counts x for missing only a badge, y for
missing only a diploma and z for missing both. Badge exceptions total
x + z, diploma exceptions y + z. Minimize and maximize x + y + z.
Infeasibility must be explicit on both solves. Inspect the returned
assignments and check both optima by enumerating **all** triples in
0..5 cubed. Each coordinate is bounded by a premise. Fully qualified
applicants and nonapplicants cannot change the result, even on an
infinite domain. Every feasible triple has a finite realization in
three disjoint groups. There are no named individuals.

## Measures and decision rules

1. Run both actual tools on the same revisions and compare every
   result to the target and the independent check. Treat an incomplete
   scan, unexpected exit, timeout, malformed output, missing tool or
   failed evidence check as a failed trial. Never substitute a stored
   answer in a live comparison. Count completed answers and refusals
   separately. Preserve open, both, neither and conflict.
2. Compare the language constructs and extra host work for each query.
   Count UTF-8 bytes in the exact rendered inputs, including queries,
   syntax and necessary fields. For the two optimization calls report
   the total and show how much is shared. Count authored facts or
   constraints and rules, edited statements (one replacement counts
   once) and query calls separately. Exclude common benchmark code.
   Distinguish adapter choices from language requirements. Assess
   clarity by what the reader must encode, without claims about users.
3. Check what each actual answer contains. For Logibra record work,
   saved evidence size and replay against the original request. For
   Datalog inspect returned tuples and for the optimizer inspect its
   objective and assignments. Distinguish those from explanations
   reconstructed by the experiment. Compare evidence by what can be
   checked, never by treating a missing certificate as zero bytes.
4. Time a fresh process per request, including startup, input and
   output. One paired warm-up then nine measured pairs per snapshot,
   alternating launch order. Include both optimizer invocations.
   Also measure the database tasks inside each process in nine batches
   of 20 after a warm-up, rebuilding the theory and asking each time.
   Keep source preparation, independent checks and optional evidence
   export and replay outside timing. Check results of timed runs.
   Report median milliseconds and spread. Include versions and host,
   identify startup effects, and draw no general throughput conclusions.
5. Report wins, ties and losses by dimension. Equal answer sets alone
   show no advantage. State explicitly if no benefit was demonstrated.
   There is no overall score or timing threshold. Retain failures and
   disclose any post-registration change. No network or live models
   during the trials. Comparison tools are optional and stay outside
   the Logibra package.
