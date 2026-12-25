(* Additional, untimed client check. The prototype keeps one saved
   result in an abstract compiled object. Two independently compiled
   equal inputs should still compare as before after a query. Test
   ordinary polymorphic equality and table lookups without accessing
   the hidden representation. Observe both consistency outcomes. *)
open Tfl

let budget () = Derive.create_work_budget ()

let probe label source =
  let compile () =
    let facts = List.map (fun text -> Result.get_ok (Safe.parse text)) source in
    Result.get_ok (Signed_terms.compile (budget ()) facts) in
  let left = compile () and right = compile () in
  let table = Hashtbl.create 16 in
  Hashtbl.add table left ();
  let observe when_ =
    Printf.printf "%s %s equal=%b same=%b twin=%b\n" label when_
      (left=right) (Hashtbl.mem table left) (Hashtbl.mem table right) in
  observe "fresh";
  let a = Signed_terms.consistency (budget ()) left in
  observe "first";
  let b = Signed_terms.consistency (budget ()) right in
  if a<>b then failwith "different answers";
  observe "both"

let () =
  let fact = "±Ada*+Reader" in
  probe "model" [fact];
  probe "closed" [fact; "±Ada*−Reader"]
