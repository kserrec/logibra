# Query variables over named objects

Term Logibra · `named-unary-0.1` · Phases 18 and 19

This is a query operation over the [compiled catalog](runtime-api.md#named-objects).
Its logical meaning comes entirely from [signed ground questions](signed-terms.md).
The [typed parser](runtime-api.md#named-query-parsing) implements the
first form. [Runtime enumeration](runtime-api.md#named-subject-enumeration)
implements the checks below. See the [offline command example](command-line.md#named-query-example)
and [engine records](runtime-api.md#named-query-records).

## One free subject

```text
±?who+Reader
±?who+(+Reader−Staff)
±?who−Staff
```

A variable stands for one fixed **name** from the file. In the first
query, substitute each name for `?who`, then check whether that individual
is a Reader. The second asks about one intersection. Its negative side
can be established by showing that an individual is Staff, even if their
Reader membership is unknown. The third asks for explicit exclusion
from Staff. Absence of a Staff fact is insufficient.

The dedicated operation is `signed-find`. Keep the ground commands,
the expression grammar and the file grammar independent of this syntax.
The first form admits exactly this grammar.

```text
query       ::= wild variable quality class
wild        ::= "±" | "+-" | "+−"
variable    ::= "?" letter (letter | digit | "_")*
quality     ::= "+" | "−" | "-"
letter      ::= "A" … "Z" | "a" … "z"
digit       ::= "0" … "9"
```

Use ordinary TFL whitespace between tokens and around the expression.
Keep the two characters of a wild alias together and the variable token
intact. Variables are case-sensitive. A variable takes no star, prime,
level, subscript, quotes or surrounding parentheses. The question mark
is part of the token. A quoted `"?who"` or `"?who"*` is an ordinary
name. Comments belong to program lines.

Use the core signed predicate parser for `quality class`. Admit its
level-zero unary terms including complements, signed intersections and
fixed names. Apply the existing normalization of explicit zero levels.
Require a [signed](signed-terms.md#what-a-term-means) program even if
it supplies no candidates. Every predicate atom, including inside a
negation, must occur in that program's unary vocabulary. Validate before
enumeration. A relation declaration alone supplies no unary atom.

| Input | Required handling |
|---|---|
| `±?x+Reader` in a fact, ground question or proof claim | Existing lexical error at the unquoted question mark |
| `±?x+Reader` in a named query with no Reader in the program | `name_resolution` spanning Reader |
| `±?x+(+Reader−"Night Staff")` with only Reader known | `name_resolution` spanning the entire quoted name |
| `+?x+Reader`, `±Ada*+Reader`, `±?x*+Reader`, `±?_+Reader` | `syntactic` at the non-wild sign, fixed subject, star or anonymous token respectively |
| `±?x+?y`, `±?x+(+A−?x)`, `±?x+(?r+Book)` | `syntactic` at the misplaced variable even if the spelling repeats |
| `±?x+(Reads+Book)`, `±?x+[p]`, `±?x+Reader¹` | `outside_fragment` on the predicate |
| Invalid bytes, unsafe quoted text or unclosed quote | `lexical` with the ordinary notation range |

Use the same byte and nesting limits and half-open code-point ranges as
a ground question. Locate missing fields at the insertion point. Retain
the template, the exact variable token and their spans in the query
input. Keep premise locations relative to the file.

## Substitution and evidence

1. Read the compiled list in first written mention order. Each pair of
   parsed name and star flag occurs once. Repeated facts or declarations
   followed by uses cannot add a duplicate answer. Include primed names.
   Exclude generated witnesses and bare statement symbols.
2. Replace only the parsed subject slot with that fixed atom. Print its
   ordinary compact name with the proper quotes and star. Preserve the
   signed predicate tree. Use the ordinary compact proposition spelling
   for the ground question. Never search and replace variable text
   inside other names. For example, grounding `±?x+"?x"` at `"A B"*`
   gives `±"A B"*+"?x"`.
3. Record the binding key and its first mention, the ground claim and
   the full checked [signed report](runtime-api.md#signed-answer-records).
   Its goal span belongs to that ground claim. Check the resulting
   evidence against the original program and ground input. The template
   determines which claim belongs to each key.
4. Return rows for every completed check in that order. A supported
   binding is a `yes` row. Retain `no`, `open` and `conflict` explicitly.
   Follow the [consistency-first table](database-answers.md#decision-table).
   A premise conflict skips both sides and exposes its refutation.
   No arbitrary name becomes a supported answer by explosion.

The result also carries a checked base consistency report, including
when the catalog is empty. A consistent base with no names has zero
rows and complete coverage. A conflicting base with no names still
exposes the conflict. With names, each completed conflict row agrees
with the ground operation. The base report is independent of coverage.

## Limits and coverage

Use one shared allowance per request, at most 8,000,000 work units.
Reserve work for the template, catalog output, grounding, base decision,
every ground check and evidence verification. Limit both the input and
each rendered ground question to 65,536 bytes. The caller may lower
the allowance. A request rejected during validation or before completing
the base check returns a classified failure without an answer.

After the base check the catalog is split into a **completed prefix**
and an **unchecked suffix**. Coverage is `complete` exactly when the
suffix is empty. On a work or grounded-size limit, stop at the first
unfinished candidate. Return `partial`, the exact reason, completed
rows and all remaining keys in order, starting with that candidate.
No unfinished check has a verdict, even if one side already closed.
An internal failure is a failed request. Repeating the query from the
start with more allowance must preserve every completed row. Limit
metadata and coverage belong to the result, separately from any
individual ground decision.

For n catalog keys the unary operation makes at most n ground checks
and one initial consistency check. Each uses the finite signed class
decision, potentially exponential in the input. The catalog is a
substitution range only. It neither limits domain size nor supplies
every witness.

## Later positions and projection

The following rules reserve meanings for [Phases 20 and 21](../PLAN.md#phase-20--relational-bindings).
Their extra syntax remains unavailable in the first form.

- A variable occupies an individual participant position, never a
  predicate, relation head, role suffix, quantity or binder. A slot
  belongs to one query. Grounding substitutes structural keys at
  designated sites simultaneously. Local binders must use independent
  identities and be freshened before substitution. Reject a crossing
  into an unsupported scope. A prime is a fixed name in this profile.
- Order distinct named variables by first occurrence. Enumerate tuples
  in that column order with the rightmost slot varying fastest. Each
  repeated variable reuses exactly the same key. For two names a and b,
  a repeated slot gives (a,a) and (b,b). Two independent slots also
  allow (a,b) and (b,a), even if an equality proves they co-denote.
  Logical equality and inequality need evidence. Different spellings
  alone establish neither.
- Reserve `?_` for an independent hidden participant per occurrence.
  It ranges over the same catalog. Two anonymous slots are independent
  choices and may choose the same key. Insert each slot in occurrence order for enumeration. Hide it only during
  projection. Anonymous model witnesses remain outside the catalog.
- Project supported rows onto the requested ordered columns. Group
  identical key tuples in order of first support, retaining contributing
  rows and their evidence. A display limit must identify omissions.
  Never collapse aliases, silently drop conflicting rows or treat an
  unfinished projection as complete. With zero visible columns the
  empty tuple is supported exactly when a named row succeeds.

## Acceptance examples

The [executable table](../test/test_bindings.ml) records 11 cases
and 19 individual ground questions. Each question has an independently
checked verdict and a replayable signed report. The partial case
stops after the first candidate with a limit of 20,000 work units.

Use the [four-fact program](../PLAN.md#phase-19--first-end-to-end-database).
In catalog order the independent interpretation count gives these rows.
There are 342 satisfying assignments among 18,244 through four people.

| Key | Reader, true / false | Verdict | Non-Staff Reader, true / false | Verdict |
|---|---|---|---|---|
| Ada* | 342 / 0 | yes | 342 / 0 | yes |
| Ben* | 0 / 342 | no | 0 / 342 | no |
| Cal* | 204 / 138 | open | 0 / 342 | no |

For Cal's open answer, place only Ada and a fourth person in Reader,
and Cal and that fourth person in Staff. Adding Cal to Reader preserves
all facts. Adding `±Ada*−Reader` to the program instead creates a
premise conflict for every candidate. Stop after Ada in the original
program and both Ben and Cal must remain unchecked. With
`±Alias*+Ada*` and `±Ada*+Reader`, return Alias then Ada, both yes.

With only `+Reader+Reader` the catalog is empty despite the existential.
Even `−(−a*)+b*` together with `+Reader+Reader` has no certain named
Reader. Make a and b different people and choose either one alone as
the Reader. Both questions are open although every person is named.

## Free participants of a binary fact

The [ground relation profile](named-relations.md) has its own typed
operation, `Tfl.Runtime.Ground.find`. Use the same variable spelling
as above. Give both participants wild quantity, write a plus or minus
on the predicate and use a known relation head. A fixed participant
must be a name in the compiled file. A quoted `"?who"*` stays a name.

| Template | Meaning |
|---|---|
| `±?who+(Reads±Book*)` | Check each possible reader of Book. |
| `±Book*+(Reads₂₁±?who)` | The same tuples in passive orientation. |
| `±?who−(Reads±Book*)` | Check for explicit exclusion from that relation. |
| `±Ada*+(Reads±?what)` | Check each possible object that Ada reads. |

The template retains the head, relation key and written slots with
source spans and roles. Substitute the parsed catalog key into its
position, print a compact ground claim and issue an ordinary checked
ground question. Read in first-mention order. A supported binding
can be an alias of a name in a fact. Distinct names remain distinct
answers. No name is assigned to a purely existential witness.

The report keeps the template, catalog, checked base, rows, total
candidate count, limit and work spent. Each row pairs its assignment
with the entire [ground report](runtime-api.md#named-ground-relations).
`Complete` covers only the listed catalog. On `Partial`, `next` is the
zero-based index of the first unchecked assignment. The reason is a
work refusal or an oversized ground claim. Keep the whole remaining
suffix unchecked. A failure before the base and catalog are available
is an error. An inconsistent base remains visible even with zero rows.

### Pairs and repeated variables

For `±?reader+(Reads±?book)` bind two independent names. They may
be the same name or two names for the same individual. For
`±?x+(Reads±?x)` choose one name and use it twice. This checks
self-edges. In both queries every slot has its own source position.

Take distinct variables in first written order, before any role
permutation. The last varies fastest. With Ada, Book and Cal in that
order the first four pairs are (Ada, Ada), (Ada, Book), (Ada, Cal)
and (Book, Ada). If the first unchecked index is 3, start the
remaining suffix with (Book, Ada). The count is nine for two distinct
variables and three for a repeated one. A declared relation with no
facts leaves every edge open on an otherwise unconstrained catalog.
With zero names the product is empty. Read base consistency even then.
