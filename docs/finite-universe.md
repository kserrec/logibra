# Explicit finite universes

## Contract

Use the OCaml API explicitly. The carrier of size n is exactly the
integers from zero through n−1, with 0 ≤ n ≤ 32. There are no
implicit extra points. The argument vocabulary is the union of its
premises and question. Every starred name and legacy fixed prime
has one owner. Two names may designate the same point and some
points may have no name. No unique-name or name-coverage axiom is
assumed. Bound proterms are local and never choose fixed owners.
The syntax is [Scoped](scoped-proterms.md) with a further Plain
option for a [polyadic](polyadic.md) dyad. A base used for relations
has a single arity throughout. No file or command changes these
semantics implicitly.

1. `Finite_structure.evaluate` checks **one supplied interpretation**.
   Give the exact size, one assignment per fixed name and the true
   class memberships and ordered relation tuples. Omitted facts
   in these lists are false in this structure. Refuse duplicates,
   unknown keys, bad coordinates, arity mismatches or missing owners.
   The result gives a truth value for each premise and the question.
2. `Finite.ask ~size` selects `finite-universe-0.1`. Try **all**
   assignments of owners and subsets for the class and relation
   symbols. Nothing missing in the premises defaults to false.
   Evaluate the entire argument under each assignment. Apply the
   same consistency and two-sided answer policy as open reasoning.
   Return either an actual structure or a checked exhaustive interval
   per obligation. The size and profile are part of the claim.
3. Open-domain [binary](quantified-relations.md) and [fixed tuple](polyadic.md)
   decisions do not take a size. Restricting them to the number of
   names would lose countermodels.

With no points the nameless vocabulary has one interpretation.
All universal restrictions hold vacuously and particulars fail.
A name on an empty carrier makes an interpretation impossible.
The entailment operation returns a base conflict in that case.

## Exhaustion and cost

With k names, u unary predicates and arities aᵢ the enumeration
has n^k × 2^(nu + Σ n^aᵢ) labelled structures, taking 0^0 as one.
Unrank a case by its owner choices and the membership bits in
a fixed vocabulary order. This is bijective since every coordinate
has exactly one corresponding choice. Check each structure directly
against the signed syntax, including all nested quantities. Evaluate
the question itself in each structure for either polarity. This
proves exhaustion for the given universe alone.

Check multiplication before allocating the bit positions. Refuse
more than 131,072 interpretations. An independent work budget
covers construction, recursive evaluation, candidate products,
evidence and verification together. Either refusal gives no
verdict. The supplied-structure operation needs no enumeration.

A discriminator is `+A+A`, `+B+B` and the question `+A+B`. Both
premises force the only point into both classes at size one.
Two distinct points allow the classes to be disjoint. For an
otherwise unconstrained edge, a supplied empty extension yields
false while a finite-universe search can leave its truth open.

## Evaluating a given model

```ocaml
open Tfl
let structure : Finite_structure.t =
  { size=3; owners=[("Ada",true),0; ("Bea",true),1; ("Book",true),2];
    members=[]; tuples=[("Gives",3),[0;1;2]] }
let result = Finite_structure.evaluate ~structure ~premises:[]
  ~goal:(Scoped.Plain "±Ada*+(Gives±Bea*±Book*)") ()
```

Here true on a name key denotes a star, false denotes an unstarred
spelling. Membership entries have the form `(("Reader",false),0)`.
An evaluation is tagged `finite-structure-0.1`. It reports true in
this example and false with no tuples. The evaluator walks the
object block in written order, placing each selected point in its
indexed slot. Predicate denial applies after evaluating that block.
An empty universal restriction succeeds without a later witness.
In the worst case a single block of arity a examines n^a assignments.
Tests, membership and tuple checks consume the request budget.

## Checking a finite decision

```ocaml
open Tfl
let premises = [Scoped.Plain "+A+A"; Scoped.Plain "+B+B"]
let goal = Scoped.Plain "+A+B"
let report = Finite.ask ~size:1 ~premises ~goal ()
let checked = Result.bind report (Finite.verify ~size:1 ~premises ~goal)
```

The result includes the full argument, the number of interpretations,
one witness with its zero-based rank for each satisfied obligation,
and the exclusive upper bound of every closed interval. Verification
matches the supplied argument and size, reconstructs a witness at its
rank and evaluates it, or checks every rank in a closed interval.
The limit of 131,072 applies before the independent work check.

Two separate choices from a singleton must share an object.
At size two the existential `Scoped.Shared` goal may fail even
when each edge has a book witness. A [projected existential](polyadic.md#simplification)
can also be passed as a Plain goal using the printed conclusion.
Projection witnesses can be anonymous.

## Named projections

`Tfl.Finite.find ~size:2 ~premises ~query:"±?giver+(G±?who±?what)" ~select:["?giver"] ()`
instantiates variables only with fixed keys in the premises. Repeat
a variable to reuse the same key. Each branch retains the full
assignment, the ground question and its separately replayable
finite report. Group only supported rows by the selected columns.
Keep all hidden assignments in each group. Candidate substitution
does not require different keys to have different owners.

With only `±a*+(G±b*±a*)`, at size one every assignment is true.
At size two just the written assignment is forced. Both rows and
groups are empty on conflict, with a closed base certificate. A
consistent empty answer instead has a base model. Each of the d^k
assignments can require a complete finite decision, where d is the
number of names and k the number of distinct variables. The work
budget is shared.
