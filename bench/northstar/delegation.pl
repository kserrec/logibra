% Input is a ground list of numeric relations. One database per process.
:- use_module(library(apply), [maplist/2]).
:- dynamic report/4, edge/3, flag/1.
:- table authority/3.

authority(X, Y, S) :- report(_, X, Y, S).
authority(X, Z, S) :- authority(X, Y, S), edge(Y, Z, _).

context(0).
enabled(F) :- context(0), flag(F).

load_report([Id, X, Y, S]) :- assertz(report(Id, X, Y, S)).
load_edge([Id, A, B]) :- assertz(edge(A, B, Id)).
load_flag(Id) :- assertz(flag(Id)).

load_graph :-
    read([Reports, Edges, Flags]),
    maplist(load_report, Reports),
    maplist(load_edge, Edges),
    maplist(load_flag, Flags).

answers(Facts) :-
    findall([X,Y,S], authority(X, Y, S), Facts).

grounds(Apps, Reports, Flags) :-
    findall([E,X,S], (authority(X, Y, S), edge(Y, _, E)), Apps),
    findall([Id,X,Y,S], report(Id, X, Y, S), Reports),
    findall(Id, enabled(Id), Flags).

measure(Goal, [Us, Calls]) :-
    statistics(cputime, T0),
    statistics(inferences, C0),
    call(Goal),
    statistics(inferences, C1),
    statistics(cputime, T1),
    Us is round(1000000 * (T1 - T0)),
    Calls is C1 - C0.

% The optional noninteractive trace covers the answer query only.
probe :-
    use_module(library(prolog_trace)),
    trace(report/4, +exit),
    trace(edge/3, +exit),
    trace(authority/3, +exit),
    answers(Facts),
    notraceall,
    current_table(authority(_, _, _), Trie),
    trie_property(Trie, value_count(N)),
    format(user_error, 'Answer table contains ~d values~n', [N]),
    writeln(Facts).

main :-
    measure(load_graph, Prepare),
    measure(answers(Facts), Answer),
    measure(grounds(Apps, Reports, Flags), Explain),
    writeln([[Facts, Apps, Reports, Flags], [Prepare, Answer, Explain]]).
