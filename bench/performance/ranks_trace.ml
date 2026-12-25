(* Binary debit stream and rank markers, strictly outside timed builds. *)
open Answer_policy
let mode = if Array.length Sys.argv>1 then Sys.argv.(1) else ""
let census = mode="census"
let on = census || mode="trace"
let emit x = if on then output_binary_int stderr x
let visit replay side rank =
  let kind=match side with Base->1 | With_denial->2 | With_query->3 in
  emit (-3*replay-kind); emit rank

let enumerate count examine =
  if census then (
    let int i=`Int i and str s=`String s in
    let values convert xs=`List (List.map convert xs) in
    let atom ((name,fixed),i)=`List [str name;`Bool fixed;int i] in
    let edge ((name,arity),args)=`List [str name;int arity;values int args] in
    for rank=0 to count-1 do
      let inspect side =
        visit 0 side rank;
        let ok,n,owners,members,tuples=examine side rank in
        ok,`List [int n;values atom owners;values atom members;values edge tuples] in
      let base,m=inspect Base in
      let denial,d=inspect With_denial in
      let query,q=inspect With_query in
      assert (d=m && q=m);
      print_endline (Yojson.Basic.to_string
                       (`List [int rank;m;`Bool base;`Bool denial;`Bool query]))
    done;
    exit 0)
