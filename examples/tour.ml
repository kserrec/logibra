(* Term Logibra offline examples. Run from the root of the checkout. *)
open Tour_check

let examples = [
  "core", "Classification and bounded description", Tour_database.core;
  "readers", "Signed classes, complements and a limited scan", Tour_database.readers;
  "books", "Roles, filters and projection", Tour_database.books;
  "dispute", "Four states of support and integrity", Tour_database.dispute;
  "alternatives", "Named rules and classical conditionals", Tour_database.alternatives;
  "club", "Reading club project and acyclic rules", Tour_database.club;
  "family", "Ancestry by positive recursion", Tour_database.family;
  "organization", "Escalation to an on-call team", Tour_database.organization;
  "statements", "Conditionals with complete propositions", Tour_logic.statements;
  "relations", "Quantified relations and paired roles", Tour_logic.relations;
  "scope", "A shared book and a local self-reference", Tour_logic.scope;
  "giving", "Three roles and a permuted tuple", Tour_logic.giving;
  "finite", "Two names in one or two places", Tour_logic.finite;
  "existence", "Free terms and two kinds of existential import", Tour_logic.existence;
  "counts", "Murphree rules and exact counting", Tour_numbers.counts;
  "comparison", "Szabolcsi counts and comparisons", Tour_numbers.comparison;
  "shares", "Fractions and Peterson quantities", Tour_numbers.shares;
  "teachers", "Counts on several participants", Tour_numbers.teachers;
  "modal", "What holds in every possible world?", Tour_profiles.modal;
  "relevance", "Two copies of a premise", Tour_profiles.relevance;
  "synthetic", "Eight combinations of counts, modality and relevance", Tour_profiles.synthetic;
  "moss", "Eleven source fragments and their translations", Tour_profiles.moss;
]

let list () =
  List.iter (fun (name,title,_) -> Printf.printf "  %-14s %s\n" name title) examples

let usage () =
  prerr_endline "Usage  tour [--list | [--records] [NAME]]";
  exit 2

let () =
  let args = List.tl (Array.to_list Sys.argv) in
  let args = match args with
    | "--records"::rest -> records := true; rest
    | ["--list"] -> list (); exit 0
    | rest -> rest in
  let selected = match args with
    | [] -> examples
    | [key] -> List.filter (fun (name,_,_) -> name=key) examples
    | _ -> usage () in
  if selected=[] then usage ();
  List.iter (fun (name,title,run) ->
      say ("\n" ^ name ^ " — " ^ title);
      try run () with Failure message ->
        prerr_endline (name ^ "  " ^ Terminal_field.escape_terminal_field message);
        exit 1) selected
