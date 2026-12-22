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
