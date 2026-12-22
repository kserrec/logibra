# Numerical relations

## Counted positions

Select [Tfl.Counted](../lib/tfl/counted.mli) explicitly. The profile
`counted-relations-0.1` extends the [polyadic](polyadic.md) source
convention with [Murphree's bounds](numerical-terms.md#the-four-forms)
(1998, p. 354). The concrete spelling and the semantics of successive
object counts here are Logibra's. Ordinary TFL files, commands, levels,
and the monadic APIs retain their readings.

```ocaml
open Tfl
let source = Counted.parse "-3T+(G+4B-5S)"
let canonical = Result.map (fun s -> Counted.print s.Counted.claim) source
```

The canonical form is `−3T+(G+4B−5S)`. In this example G has the roles
teacher, book, student. For each teacher, count distinct books for
which at most five students did **not** receive that book from that
teacher. At most three teachers may have fewer than four such books.
This is a transcription of [Castro-Manzano, CEUR 2585, Table 6,
p. 7](https://ceur-ws.org/Vol-2585/paper1.pdf#page=7), taking positive
counts as minima. The paper gives a nested formula. The transcription
makes our chosen order explicit.

| Participant | What to count among the members of X |
|---|---|
| `+nX` | At least n satisfy the rest of the block |
| `−nX` | At most n fail the rest of the block |
| `+=nX` | Exactly n satisfy the rest of the block |
| `+X`, `−X`, `±a*` | Short for `+1X`, `−0X`, `+1a*` respectively, with the wild sign restricted to fixed references |

Digits are ASCII decimal, adjacent to the sign or `+=`. Use ASCII
`-` or Unicode `−`. Leading zeros disappear on printing. Values run
through 10¹². A minimum of zero is refused as trivial. Exact zero
and zero exceptions are meaningful. On an empty restriction all
exception bounds and exact zero hold. Every positive minimum and
positive equality fails.

A dyad is one participant, a quality sign and either a unary term or
`(head object ...)` with one through eight participants as objects.
Each restriction is a level-zero unary term, including complements,
intersections and fixed names. There are no counts inside a restriction.
The predicate sign negates or affirms the **whole object block**, before
the subject count. Thus `+1T−(R+2B)` requires a teacher with fewer than
two related books. It does not count missing edges. A denied question
negates the entire dyad, including its outer count.

Read binders left to right. A suffix on the relation head assigns each
binder a separate tuple coordinate. With the same G, `−3T+(G₁₃₂−5S+4B)`
lets each student have a different selection of four books. In
`−3T+(G+4B−5S)` the exceptional students can instead differ by book.
To require one choice shared by all students write `−0S` inside the
book count. A witness may be reused under different earlier bindings.
No distinctness between roles, classes or names is implied. This
counts individual objects. A group acting collectively would require
a separate interpretation.

`Counted.compile ~premises ~goal ()` keeps one arity per verb, even
across the question. It records premise occurrences from one, the
question at zero, and half-open Unicode spans for each statement and
binder prefix. The core tokenizer and parser own all ordinary tokens
and terms. The counted reader consumes the decimal suffixes and checks
that every one belongs to a binder. It rechecks changed canonical
spellings. The [source limits](../lib/tfl/safe.ml) and shared work
budget apply. Scanning is linear in bytes for a fixed depth and arity.
Fractions, quantity levels, further nested relations and statements
are outside this profile.

## A supplied structure or a supplied size

[Counted_finite](../lib/tfl/counted_finite.mli) uses the carrier,
vocabulary, sparse structures, limits and rank order of
[Phase 7F](finite-universe.md). Use `evaluate` for one fully specified
structure, or `ask ~size` to quantify over all structures of that size.
The profile on the result distinguishes `counted-structure-0.1` from
`counted-universe-0.1`.

```ocaml
open Tfl
let premises = ["+1T+(G+=2B+1S)"]
let goal = "+1T+(G+1B+1S)"
let result = Counted_finite.ask ~size:2 ~premises ~goal ()
let checked = Result.bind result (Counted_finite.verify ~size:2 ~premises ~goal)
```

Some teacher gave exactly two books to at least one student each.
The students may differ. The question requires at least one such
book. At size two the answer is **yes**. Take both points as books,
the first as teacher and the second as student. Include the tuples
(0,0,1) and (0,1,1). At size one the answer is **conflict** because
the premise requires two distinct books. No names are required.
This vocabulary has 2⁶ possible class extensions and 2⁸ possible
relations at size two, for 16,384 interpretations. At size three the
enumeration exceeds the 131,072 interpretation limit.

```ocaml
open Tfl
let structure : Finite_structure.t =
  { size=5; owners=[];
    members=[("T",false),0; ("B",false),1; ("B",false),2;
             ("S",false),3; ("S",false),4];
    tuples=[("G",3),[0;1;3]; ("G",3),[0;2;4]] }
let result = Counted_finite.evaluate ~structure
  ~premises:["+1T+(G₁₃₂−0S+1B)"] ~goal:"+1T+(G+1B−0S)" ()
```

Here each student receives a book, but no book reaches both students.
Adding (0,1,4) makes the question true. With no students the premise
still requires a teacher, and the question also requires a book.

For each restricted point, recursively check its suffix and count
one success (or one exception) at most. At the innermost point look
up the ordered tuple. This proves the recursion by induction on
the number of remaining roles. A missing fact is false only when
evaluating a particular interpretation. A block with a roles can
take nᵃ tuple lookups, plus restriction checks and key lengths.
Stop when success or failure is settled.

A finite decision checks the base, then each polarity, with the
same rank enumeration as `Finite.ask`. A model gives a rank and its
exact structure. A proof covers the entire interval of ranks. Replay
rebuilds the vocabulary and rechecks the claimed structures or all
excluded ranks. Evaluation, decision and verification accept
`~max_work`. One request pays for all its stages including automatic
replay. A limit returns no verdict. See [the census](../LOG.md#step-122).

## Limited derivations

[Murphree, §4.3.2, pp. 359–360](https://projecteuclid.org/journals/notre-dame-journal-of-formal-logic/volume-39/issue-3/Numerical-Term-Logic/10.1305/ndjfl/1039182251.pdf#page=14)
distinguishes several readings of a three-place relation. His sample
proof on p. 360 gives the six premises and five applications of the
dictum de omni below. Positive counts are minima. The book and
student roles in that example are 2 and 3. We make the binding order
explicit and do not infer distinct books across teachers or students.
Group participants in braces and a requirement for globally separate
objects are outside this interpretation.

```ocaml
open Tfl
let premises = ["−3T+(G+4B−5S)"; "−2T+U"; "−0B+E";
                "−7S+I"; "+50S+S"; "+10T+T"]
let goal = "+5U+(G+4E+38I)"
let result = Counted_rules.derive ~premises ~goal ()
let checked = Result.bind result (fun report ->
    Counted_rules.verify ~premises ~goal report.certificate)
```

| Line | Parents | Role | Result |
|---|---|---|---|
| 7 | 1, 6 | Teacher | `+7T+(G+4B−5S)` |
| 8 | 7, 5 | Student | `+7T+(G+4B+45S)` |
| 9 | 8, 2 | Teacher | `+5U+(G+4B+45S)` |
| 10 | 9, 3 | Book | `+5U+(G+4E+45S)` |
| 11 | 10, 4 | Student | `+5U+(G+4E+38I)` |

For the student-first reading use `−3T+(G₁₃₂−5S+4B)` in line 1
and `+5U+(G₁₃₂+38I+4E)` as goal. The same bounds follow within
that order. Nothing here licenses a change of order. In particular,
the four books for one student need not be the four for another.

### What each step preserves

Fix the earlier participants. Let P be the set of individuals for
which the remaining block holds, including its original tuple roles.

* **Population.** If X has at least m members and at most k fail P,
  then at least m−k succeed. Require m > k. An exact population also
  supplies the minimum.
* **Transfer of a minimum.** From at least m successes in X, discard
  at most k members outside Y. The remaining m−k belong to Y and
  still succeed. Again require m > k.
* **Transfer of an exception bound.** At most n failures in X and at
  most k members of Y outside X give at most n+k failures in Y.
  The direction of the class premise is reversed. A sum over 10¹²
  cannot supply a permitted target by weakening.
* **Weakening.** A positive equality gives its minimum. Decreasing a
  minimum or increasing an exception allowance preserves truth.

These set arguments work for infinite classes too. Each earlier
minimum or exception bound is monotone in the success set. Each
earlier exact count is a barrier. Two teachers with two books and one
book respectively show why. Exactly one has at least two books, but
both have at least one. Dropping the outer equality to a minimum
first makes the inner weakening sound. The procedure also refuses to
transport a change under negative predicate quality.

A side premise `−kX+Y` bounds X outside Y. So does `+=kX−Y`.
[Castro-Manzano, 2025, Table 4](https://www.scielo.org.mx/scielo.php?pid=S0188-66492025000100345&script=sci_arttext)
requires care. Translating the prose with [exclusive counts](quantities.md#szabolcsis-counts)
gives `−3A+(H+19C)`, `−8F+A`, `+=6C−L` and `−11F+(H+13L)`.
The printed positive outer sign in the conclusion would require
witnesses even when F is empty. The printed intermediate object
count loses six before applying the exception premise. Use the
original 19 until that transfer. Table 8 uses a subjective quantity
whose size is unspecified. No number is supplied for it here.

[Counted_rules](../lib/tfl/counted_rules.mli) selects
`counted-rules-0.1`. For each positive relational premise matching
the goal's verb and ordered roles, it first tries to produce the
requested minima from equalities or the largest matching population.
Then it changes restrictions directly toward the goal using the
smallest available exception bound. Finally it weakens. At most
three passes over the roles scan the unary premises, for quadratic
work in the number of sources at fixed arity and length. Each
generated line is parsed again under budget.

A `Derived` result cites its first line and records every parent,
role, rule and conclusion. Replay checks the local implications
against the original occurrences. `Not_derived` means this search
ran out of steps. Replay repeats that search. Neither result tests
consistency. For example, a shared book suffices for each student
but this operation does not exchange those binders. The size-two
decision proves that implication. The [tests](../test/test_counted_rules.ml)
also reject changes of role and stronger counts.

## General decisions

Use [Counted_general](../lib/tfl/counted_general.mli) for a decision
over **all domains**, including infinite ones and the empty domain.
The profile `counted-aligned-0.1` requires every premise and the
question to use the same relation, the same ordered tuple roles and
the same single class name in each position. The class names for
different positions must be distinct. Their members can overlap.
The counts and the predicate sign may differ freely.

```ocaml
open Tfl
let premises = ["+1T+(G+=2B+1S)"]
let goal = "+1T+(G+3B+1S)"
let result = Counted_general.ask ~premises ~goal ()
let checked = Result.bind result (fun report ->
    Counted_general.verify ~premises ~goal report.certificate)
let answer = Result.map (fun report ->
    Answer_policy.verdict report.Counted_general.certificate.answer) result
```

Keep the premise that **some teacher gave exactly two books**, each
to at least one student. Vary only the minimum in the question.

| Some teacher gave at least… | General decision | Size one | Size two | Limited rules |
|---|---|---|---|---|
| One book | Yes | Conflict | Yes | Derived |
| Three books | Open | Conflict | No | Not derived |

For the second row, give one teacher two books and one student to
receive them. This meets the premise and falsifies the question.
Add a second teacher who gives the same student those books and a
third. Both statements now hold, so the general answer is open.
A domain of size two cannot contain three distinct books. Size one
already contradicts the premise. The limited rules establish only
the weakening in the first row. [Both rows are tested](../test/test_counted_general.ml).

The six-premise proof above uses unary side premises and changes
class names. A general request for that proof returns
`Outside_fragment`. A finite request at size 50 exceeds the
[universe limits](finite-universe.md). Neither refusal casts doubt
on the five local implications. Repeated class names across roles,
fixed references, compound restrictions, different orders and
different verbs also fall outside the general procedure.

### Why the general procedure terminates

Give each source one bit, premises first and the question last.
For a fixed choice of the first few participants, a **mask** records
the simultaneous truth values of the remaining blocks. For fixed
sizes of all remaining classes, collect the masks possible as the
relation varies. Call that set a **family**. Keep separate families
for different size choices unless their entire sets of masks agree.

1. With every participant fixed there is one tuple. It can be absent
   or present, so the first family contains the all-zero and all-one
   masks. Predicate negation is applied later.
2. Work from the last participant back to the first. Fix one child
   family D. Start with the all-zero count vector at class size zero.
   To add a member, extend each reachable vector once for every mask
   in D. Immediately before counting the subject, flip the bits of
   negative predicates. Count successes for minima and equalities,
   failures for exception bounds. Cap a minimum at its threshold and
   the other counters at their threshold plus one. Larger values
   have exactly the same effect under every further increment.
3. At each size, test every vector against the bounds to get a new
   family. Stop increasing this size when two successive **sets of
   counter vectors** agree. The next transition is the same function,
   so every later set agrees. Equal masks alone would be insufficient.
   For example, one and two successes both fail a minimum of three.
4. At the root, keep only masks satisfying every premise. No such
   mask means conflict. Otherwise the possible question bits give
   yes, no or open.

Let L be the largest cap at this position. In a list of at least
L × |D| children some mask occurs at least L times. Duplicating it
leaves the capped vector unchanged. In a list longer than L × |D|
some mask occurs more than L times and one copy can be removed.
This proves equality of successive sets by size L × |D|. Even an
infinite list can be reduced to that size. Keep at most L copies
of each mask and fill the remaining positions with copies of a
mask occurring infinitely often. This works for every earlier
prefix with the **same** new size.

For completeness, proceed by induction from the tuple. In any
interpretation every prefix shares the remaining class sizes.
By induction one child family covers all those prefixes. At a
finite size choose the corresponding child masks, or use the
reduction above at an infinite size. This preserves all source
truths together. Conversely every generated choice can be realized.
Choose one representative vector of sizes per family. Give each
role a class of that size and reuse each member at its index under
every prefix. Different paths specify different ordered tuples, so
the chosen relation entries are independent. Distinct class names
let us take disjoint copies for this construction. Overlap in the
original interpretation poses no restriction on the construction.
Changing the order or reusing a class name could invalidate that
independence or the choice of sizes.

For m sources there are at most 2ᵐ masks and 2^(2ᵐ) families at a
layer. For each family, at most L × |D| + 1 sizes need testing,
each with at most the product of (cap + 1) over all sources in
vectors. Each vector has |D| extensions with m counters, plus
ordered map operations. The implementation uses at most
`Sys.int_size − 2` source bits (61 on a 64-bit build). Both the
bit limit and an exhausted work budget give `Resource_limit`.

A witness tree has one list per prefix and one Boolean per tuple.
Replay checks a common length at each depth and counts directly,
without caps. Unreachable later classes can be empty. A refutation
lists the families at each layer, innermost first. Replay rebuilds
them and checks that no root mask satisfies the requested side.
The original sources and profile must also match. Each decision
includes its own replay in the work budget.

### Where two-variable counting fits

For a binary block use variables x and y, with R(x,y) or R(y,x)
according to the roles. For a class X and body P, a minimum counts
x satisfying X(x) ∧ P(x) with ∃≥n. Equality uses ∃=n. An exception
bound uses ∃≤n on X(x) ∧ ¬P(x). Zero is expressible by negating
existence. Nest the object count inside the subject count and apply
predicate negation to the object result. Unary restrictions use
Boolean combinations. A fixed reference can use a unary predicate
of size one, allowing different names to coincide. Check the empty
domain separately under a nonempty-domain convention.

This gives a route to a wider binary procedure. Both satisfiability
and finite satisfiability for two-variable logic with counting are
in NEXPTIME, and the logic lacks the finite model property
([Pratt-Hartmann, §1](https://arxiv.org/pdf/cs/0411031#page=1)).
For example, require exactly one successor per point, at most one
predecessor per point and some point without a predecessor. The
natural numbers with successor work. In a finite domain an injection
into itself is surjective. The ordinary two-variable finite bound
therefore cannot justify a counting decision. A tuple G(x,y,z)
also needs all three variables simultaneously in this translation.
No translation for ratios follows from fixed numerical thresholds.
The implemented decision uses the narrower alignment argument above
and requires no external solver.
