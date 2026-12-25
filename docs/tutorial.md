# Your first Term Logibra program

Start at the root of the extracted Linux bundle, with its `bin` on
`PATH`. A source checkout with the commands installed works too.
Use a UTF-8 shell. The examples read local files and write only to
standard output. The quotes keep the shell from expanding `*` and `?`.

## Who reads?

Read [readers.tfl](../examples/readers.tfl) from top to bottom.

```text
±Ada*+(+Reader−Staff)
±Ben*−Reader
±Cal*+Staff
+Reader+Staff
```

The star marks an individual. The first line says that Ada is a reader
and is outside the staff. The second explicitly denies that Ben reads.
Cal is on staff. The fourth says some reader is on staff. It leaves
that person's name unspecified.

```sh
tfl check examples/readers.tfl
tfl signed-find examples/readers.tfl '±?who+Reader'
```

Expect four statements and three rows with complete coverage. Ada
gets **yes**, Ben **no**, Cal **open**. The staff reader could be Cal
or someone else. Changing the question to a reader outside the staff
excludes Cal. Ask for the reasoning behind Ada's row.

```sh
tfl signed-find examples/readers.tfl '±?who+(+Reader−Staff)'
tfl why examples/readers.tfl '±Ada*+Reader'
```

The second command traces the result back to the first line. To
inspect the two possibilities for Cal, use `tfl why-not examples/readers.tfl
'±Cal*+Reader'` on one line. Its exit status is 1 because the question
is open. The [error guide](errors.md) explains what to check in scripts.

## Check a decision in another process

```sh
tfl evidence signed-ask examples/readers.tfl '±Ada*+Reader' | tfl replay signed-ask examples/readers.tfl '±Ada*+Reader'
tfl test --snapshot examples/readers.snapshot.jsonl examples/readers.tfl examples/readers.test.jsonl
```

Expect verification against **supplied** inputs with result yes, then
seven passing tests. The first process emits the full source and proof.
The second process checks them against a separately supplied question
and file. Changing only the second question to Ben's causes a refusal.
Replaying without any arguments checks only what the record contains.
Both processes use the same implementation.

## Keep a disagreement visible

```sh
tfl support examples/disputed.tfl '±b*+Book'
tfl test examples/disputed.tfl examples/disputed.test.jsonl
```

The unrelated book fact keeps its support. The first assertion in the
[six tests](../examples/disputed.test.jsonl) asks about a disputed
reader and checks for **both**. The last uses classical reasoning on
the same file and expects **conflict**. It withholds the ordinary answer
even for the book. Choose the policy before interpreting a result.

## Follow a path through two files

[Family](../examples/family.tfl) records two direct edges, Mei to Leo
and Leo to Eve. It imports the [path rules](../examples/stdlib/v1/paths.tfl).
In the first round each direct edge becomes a path. The recursive rule
joins a path ending at `?m` to a direct edge starting at the same
`?m`. With Leo in that position the next round reaches Eve from Mei.

```sh
tfl build examples/logibra.json
tfl project-ask examples/logibra.json '±Mei*+(PathsV1.Reach±Eve*)'
tfl evidence project-ask examples/logibra.json '±Mei*+(PathsV1.Direct±Eve*)' | tfl replay project-ask examples/logibra.json '±Mei*+(PathsV1.Direct±Eve*)'
```

Expect two modules, two rules, then **yes** for the path and a verified
**open** for the direct edge. Successful verification itself exits 0.
The [project guide](projects.md) explains how to replace the entry
file and how the build identifies its inputs.

## Connect a client

```sh
printf '%s\n' '{"cmd":"embed","op":"negotiate","versions":["logibra-embed-1"]}' | logibra-engine
```

Check for `ok` set to true and the version you offered. The pipe closes
this process. For a continuing session, keep one process open and pass
its snapshot identifier back with every question. The [embedding
guide](embedding.md) walks through loading data and checking answers.
Use the [version 1 reference](v1.md) to choose another question type.
