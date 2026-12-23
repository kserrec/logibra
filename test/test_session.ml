open Harness
open Tfl
module F = Source_file
module S = Session

let ok = function
  | Ok s -> s
  | Error ds -> failwith (String.concat ", " (List.map (fun (d:F.diagnostic) -> d.message) ds))

let refused kind = function
  | Error [d] when d.F.kind = kind -> d
  | Error _ -> failwith ("expected a single " ^ F.kind_name kind)
  | Ok _ -> failwith ("expected " ^ F.kind_name kind)

let reader = "±a*+Reader"
let denial = "±a*−Reader"
let book = "±b*+Book"
let step session edit = ok (S.apply session edit)

let compare_fresh session expected =
  check_eq (S.source session) expected;
  let actual = S.runtime session and fresh = Result.get_ok (Runtime.compile expected) in
  check (Runtime.statements actual = Runtime.statements fresh &&
         Runtime.premises actual = Runtime.premises fresh &&
         Runtime.declarations actual = Runtime.declarations fresh &&
         Runtime.named_objects actual = Runtime.named_objects fresh) "stale compiled records";
  check (Runtime.Signed.ask actual reader = Runtime.Signed.ask fresh reader)
    "signed answer differs"

let () =
  test "physical lines, duplicate occurrence IDs and independent versions" (fun () ->
      let text = "-- 🦉\r\n\n  " ^ reader ^ "\n" ^ reader ^ "\n" in
      let original = ok (S.compile text) in
      let added = step original (Add book) in
      compare_fresh added (text ^ book);
      let replaced = step added (Replace (1,"@term Book")) in
      let removed = step replaced (Retract 3) in
      compare_fresh removed ("@term Book\n\n" ^ reader ^ "\n" ^ book);
      (match Runtime.premises (S.runtime removed) with
       | [_;o,_;b,_] ->
           check (o.id=2 && o.span.start_pos.line=3 && o.span.start_pos.column=1 &&
                  b.id=3 && b.span.start_pos.line=4) "wrong surviving duplicate"
       | _ -> failwith "wrong premise count");
      compare_fresh original text;
      compare_fresh (step original (Retract 4)) ("-- 🦉\r\n\n  " ^ reader ^ "\n"));
  test "empty source and terminated or unterminated last line" (fun () ->
      List.iter (fun suffix ->
          let s = ok (S.compile (reader ^ suffix)) in
          ignore (refused Syntactic (S.apply s (Retract 2)));
          compare_fresh (step s (Replace (1,book))) (book ^ suffix);
          compare_fresh (step s (Add book)) (reader ^ "\n" ^ book);
          let empty = step s (Retract 1) in
          compare_fresh empty "";
          ignore (refused Syntactic (S.apply empty (Retract 1)));
          compare_fresh (step empty (Add reader)) reader) ["";"\n"]);
  test "a failed candidate cannot change source, locations or proof" (fun () ->
      let path = "logical.tfl" and text = "@object a*\n" ^ reader in
      let original = ok (S.compile ~path text) in
      let d = refused Name_resolution (S.apply original (Add "@object a*")) in
      check (d.path=path && d.line=Some 3 && d.source_line=Some "@object a*")
        "candidate location";
      let d = refused Lexical (S.apply original (Replace (1,"-- 🦉\255"))) in
      check (d.line=Some 1 && d.column=Some 5) "UTF-8 failure position";
      (* Parsing alone rejects bad bytes too, but would also report
         the earlier syntax error before validating the entire buffer. *)
      let bad = "±a*+\n-- 🦉\255" in
      let d = refused Lexical (S.compile ~path bad) in
      check (d.path=path && d.line=Some 2 && d.column=Some 5 &&
             d.source_line=Some "-- 🦉\255") "UTF-8 validation must precede parsing";
      List.iter (fun edit -> ignore (refused Syntactic (S.apply original edit)))
        S.[Retract 0; Retract min_int; Replace (max_int,reader); Add ""; Add (book^"\n"^denial);
           Replace (2,""); Replace (2,book^"\n"^denial)];
      compare_fresh original text;
      compare_fresh (step original (Add denial)) (text ^ "\n" ^ denial));
  test "revalidate earlier uses when a later declaration changes" (fun () ->
      let text = "±a*+(R±b*)\n@relation R 2" in
      let s = ok (S.compile text) in
      let d = refused Name_resolution (S.apply s (Replace (2,"@relation R 3"))) in
      check (d.line=Some 1) "diagnostic must point to the affected use";
      compare_fresh s text;
      compare_fresh (step s (Retract 2)) "±a*+(R±b*)\n");
  test "byte, line, proposition and total limits preserve usable versions" (fun () ->
      let limit s edit =
        ignore (refused Resource_limit (S.apply s edit));
        ignore (step s (Retract 1)) in
      let long = "--" ^ String.make (Safe.max_source_bytes-2) 'x' in
      let full = String.concat "\n" (List.init 16 (fun _ -> String.sub long 0 65535)) ^ "\n" in
      check (String.length full=Safe.max_program_bytes) "total limit fixture";
      limit (ok (S.compile full)) (Add "x");
      limit (ok (S.compile long)) (Replace (1,long ^ "x"));
      limit (ok (S.compile (String.make (Safe.max_program_lines-1) '\n' ^ "--"))) (Add book);
      let lines = List.init Safe.max_program_propositions (fun _ -> reader) in
      limit (ok (S.compile (String.concat "\n" lines))) (Add denial));
  finish "sessions"
