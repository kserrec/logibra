(* Diagnostic builds only. Nothing here participates in timing decisions. *)
let enabled = ref false
let payments = Buffer.create 4096
let ledger : int array Weak.t = Weak.create 1
let names = [|"search";"base";"assumed";"members";"points";"proof";"wire";"hits";"paid"|]
let counters = Array.make (Array.length names) 0
let tick i = if !enabled then counters.(i) <- counters.(i)+1
let first = ref (-1)
let debit limit remaining amount =
  if !enabled then (
    Buffer.add_int32_le payments (Int32.of_int limit);
    Buffer.add_int32_le payments (Int32.of_int remaining);
    Buffer.add_int32_le payments (Int32.of_int amount))
let enter (remaining:int) assumed =
  tick (if assumed then 2 else 1);
  if !enabled && not assumed && counters.(1)=2 then first:=remaining
let start () =
  first:= -1;
  Buffer.reset payments;
  Array.fill counters 0 (Array.length counters) 0;
  enabled:=true
let finish () =
  enabled:=false;
  let bytes=Buffer.contents payments in
  Buffer.reset payments;
  let digest=Digestif.SHA256.(to_hex (digest_string bytes)) in
  Gc.full_major ();
  let counts = Array.to_list (Array.mapi (fun i k -> k,`Int counters.(i)) names) in
  `Assoc (["debits",`Int (String.length bytes/12); "digest",`String digest;
           "remaining",`Int !first; "retained",`Bool (Weak.check ledger 0)] @ counts)
