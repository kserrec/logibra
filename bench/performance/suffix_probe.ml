(* Step 42.2. The builder prepends the Step 42.1 client helpers.
   Each timed sweep starts from the same independently warmed sessions. *)
let prepare pair =
  let a,b = match to_list pair with [a;b] -> a,b | _ -> failwith "transition" in
  let v=ok (E.compile (field a "source")) and change=edit b in
  let rules=rules a and cs=constraints a in
  let scan v=ok (S.integrity ~rules (E.session v) cs) in
  let expected j=ok (I.check ~rules (ok (Runtime.compile (field j "source"))) cs) in
  let before=expected a and after=expected b in
  require (scan v=before && S.source (E.session (ok (E.edit v change)))=field b "source")
    "predecessor or edited source";
  before,after,(fun () -> scan v),(fun () -> scan (ok (E.edit v change)))

let () =
  let n=int_of_string Sys.argv.(1) in
  let jobs=J.from_string (read_line ()) |> to_list |> Array.of_list |> Array.map prepare in
  let time name run expected =
    let result,metric=bench n name (fun () -> Array.map run jobs) in
    Array.iteri (fun i report -> require (report=expected jobs.(i)) name) result;
    metric in
  let change=time "edit" (fun (_,_,_,f) -> f ()) (fun (_,r,_,_) -> r) in
  let repeat=time "repeat" (fun (_,_,f,_) -> f ()) (fun (r,_,_,_) -> r) in
  Gc.full_major ();
  let live=(Gc.stat ()).live_words in
  let charges=Array.to_list jobs |> list (fun (a,b,_,_) -> list int [a.I.work;b.I.work]) in
  print_endline (J.to_string (`Assoc ["metrics",`Assoc [change;repeat];"work",charges;
                                      "live",int live;"peak",int (peak ())]))
