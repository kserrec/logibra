# Optional single-file declarations

Term Logibra · `declarations-0.1` · Steps 17.2 and 17.3

The [file compiler](../lib/tfl/declarations.ml) implements a host
extension to [core-0.1](core-language.md). A file without declarations keeps its current grammar,
inferred symbols, answers, proof order, diagnostics and machine output.
There is no profile switch or implicit closed world.

## Source forms

```text
@object Ada*
@object Witness'
@term Reader
@relation Reads 2
±Ada*+Reader
```

Each declaration occupies a complete program line. Use the literal
lowercase keyword, whitespace and exactly one [name token](core-language.md#31-names).
A relation also takes whitespace and a decimal participant count.
Allow the usual indentation, whitespace and quote-aware comments.
A declaration can follow a use. Check the whole file before publishing
a program, including on reload. No declaration is accepted inside an
expression, query, comment or proof step. Quoted text may contain `@`.

Save the example as `library.tfl`. The check reports four logical
statements and four declarations. The answer is yes. Remove the last
line and the same question is open. Both possible memberships are
consistent with the remaining file.

```bash
tfl check library.tfl
tfl signed-ask library.tfl '±Ada*+Reader'
```

| Kind | Name and meaning | Contribution to reasoning |
|---|---|---|
| `@object` | A fixed token, starred or ending in an ASCII prime after lexical normalization. It denotes exactly one individual. | One reflexive premise, e.g. `±Ada*+Ada*`, and one catalog mention at the token. |
| `@term` | A general unary predicate. Its extension can be empty. | One universal reflexive premise, e.g. `−Reader+Reader`. |
| `@relation` | A general atomic relation base and its arity. The relation may be empty. | A constraint on uses of that base, with no premise, participant or object witness. |

The first two declarations have exactly the reasoning behavior of
writing the indicated premise at that position. Keep the declaration
as its original source occurrence, so a reader can tell how the symbol
entered the proof. Its reflexive formula is the compiled view. Such a
premise can appear in a proof or description and counts toward search
limits like any other. A relation constraint has no premise ID. It
cannot make relational reasoning available to a unary checker.

## Symbols and collisions

Use the [catalog key](runtime-api.md#named-objects) for unary terms.
`@object Ada*` agrees with `±"Ada"*+Reader` and differs from
`@term Ada`, `@term "Ada*"` and `@object ada*`. The same name may occur
in a fact any number of times. A declaration records one written mention
of its object, even though the reflexive premise has two occurrences.
First mention determines candidate order across declarations and facts.
Distinct keys remain distinct answers even when identity is established.

Relation heads occupy their own namespace. A use has the structural
key of the head after interpreting a valid role suffix **at the use's
arity**. Count the subject and every signed object. Thus `(Reads+Book)`
and `(Reads₂₁+Reader)` both use Reads at arity 2. `(Reads+Book+Time)`
uses it at 3. `Reads₁₁` is a different base. In a declaration use the
base spelling, without a role permutation for its declared arity.
Use ASCII digits without a sign or leading zero in 2 through 32,768.
A 65,536-byte line cannot supply more participants, even at two bytes
per signed object. Do not allocate a tuple from the declared count.
Existing passive and reasoning restrictions still apply.

A declaration constrains all occurrences of its structural key. It
does not require unrelated names to be declared. An implicit relation
may have multiple arities until a declaration constrains that base.
Do not conflate the unary term Reader with a binary relation Reader.
The old syntax permits non-atomic heads. They have no declared atomic
base. Still inspect relation uses nested in expressions. A comparison
independent of the file does not read its symbol table. File-backed
legacy queries and descriptions must check declared relation arities.
Checked questions keep the profile's existing vocabulary and admission
checks, including rejection of unknown unary symbols.

## Validation and evidence

Use [source spans](runtime-api.md#complete-program-compilation) on
the whole declaration, the name and any arity. Keep one-based physical
lines and half-open Unicode positions including indentation. An explicit
name is counted only once per declaration. A compilation result must
let the caller inspect declarations separately from logical premises.
In a program with declarations, expose that extension and the declaration
list on compilation and file inspection. Relation-only files may therefore
have zero logical statements and a nonempty symbol table.

- Invalid input bytes and malformed quoted names are lexical errors.
  Unknown directives, missing or extra fields, an invalid decimal form
  or an out-of-range arity are syntax errors. Point to the offending
  token or missing position.
- A general object, fixed general term or non-base relation declaration
  is a name resolution error at the name. Reject a second declaration of
  the same key and kind even if identical. Point to the later name and
  identify the original line and column. A different arity for a declared
  relation is a conflict. Report both counts. Repeated ordinary facts
  remain legal.
- For a mismatched use point to the offending head and identify the
  declaration. Report the first mismatch per physical line so a line
  with many bad uses contributes only one such excerpt. The order of a declaration and a use cannot change the
  result. In a legacy query or lookup the diagnostic must identify
  the input and the required arity.
- Apply the program and line byte caps, physical line count and 1,024
  parsed entry cap, including declarations. Work estimates continue to
  apply to the expanded program. Distinguish a resource refusal from a
  logical conflict. A failed compile returns no program or partial catalog.

## Acceptance checks

1. The two premises `−A−A` and `−(−A)+A` force A empty and leave nobody
   outside A. The empty domain satisfies both. Adding `@term B` or
   `@relation Reads 2` preserves that model. Adding `@object a*` forces
   a nonempty domain and makes the premises inconsistent. The
   [independent reference](../test/test_atomic_reference.ml) compares
   vocabulary extension with explicit self-statements.
2. With just `@object Ada*` and `@term Reader`, `±Ada*+Reader` is open.
   One model puts Ada in Reader, another leaves Reader empty. A question
   about an unmentioned Ben gives a name resolution error. An explicit
   negative fact about Ada yields no. A second object can co-denote.
3. `@object "Ada"*` after `@object Ada*` must fail. Replacing the second
   declaration with `±"Ada"*+Reader` produces one candidate with two
   mentions. A primed fixed name requires no class membership.
4. A declared binary Reads admits its role reversal and rejects three
   participants even in a nested use. A bare general Reader and an
   unrelated relation remain inferable. The [declaration-free
   workload](../PLAN.md#phase-19--first-end-to-end-database) keeps its
   six ground outcomes.
