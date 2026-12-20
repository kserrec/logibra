open Harness
let m : Semantics.model =
  { n=4;full=15;singular=["a",0;"b",1;"c",2];
    unary=["Reader",3;"Book",12;"Void",0;"Chosen",1];
    rels=["Read/2",[[|0;2|];[|1;3|]];"R/2",[[|0;1|];[|1;2|]]] }

let () =
  test "two books, two readers, no common book" (fun () ->
      let truth s = Semantics.eval_prop (p s) m in
      check (truth "-Reader+(Read+Book)" && not (truth "+Book+(Read₂₁-Reader)")) "scope";
      check (truth "-(Read+Book)+Reader" && truth "-Reader-(Read-Book)") "side";
      check (truth "-Reader+(Read-Void)" && truth "-Reader-(Read+Void)") "empty";
      check (truth "±a*+(Read+(+Book-Reader))" && truth "±c*+(Read₂₁±a*)") "roles");
  test "nested terms do not license transitive edges" (fun () ->
      check (Semantics.eval_prop (p "±a*+(R+(R±c*))") m &&
             not (Semantics.eval_prop (p "±a*+(R±c*)") m)) "transitivity");
  finish "binary scope"
