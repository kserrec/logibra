"""The paired Term Logibra programs. Edits are cumulative, indexed from zero."""
import json


def encode(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def classes(stage):
    lines = [
        ("±ada*+Fellow", '"fellow"(ada).'),
        ("±ben*+Suspended", '"suspended"(ben).'),
        ("±cal*+Visitor", '"visitor"(cal).'),
        ("±dia*+Reader", '"reader"(dia).'),
        ("−Fellow+Staff", '"staff"(X) :- "fellow"(X).'),
        ("−Staff+Reader", '"reader"(X) :- "staff"(X).'),
        ("−Reader+Eligible", '"eligible"(X) :- "reader"(X).'),
        ("−Suspended−Eligible", '"ineligible"(X) :- "suspended"(X).'),
    ]
    if stage >= 1:
        lines.append(("−Visitor+Reader", '"reader"(X) :- "visitor"(X).'))
    if stage >= 2:
        del lines[5]
    if stage >= 3:
        lines.append(("±ben*+Reader", '"reader"(ben).'))
    tfl, clauses = zip(*lines)
    request = dict(task="classes", source="\n".join(tfl), query="±?who+Eligible")
    datalog = "\n".join((*clauses, '"eligible"(X)?', '"ineligible"(X)?'))
    return encode(request), [datalog]


PROGRAMS = {"classes": classes}
