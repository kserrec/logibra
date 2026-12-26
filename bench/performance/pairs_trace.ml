(* Private observer. Each pass ends with a separate summary, leaving
   the ordered semantic stream unaltered by the choice of fast path. *)
let enabled = Array.length Sys.argv > 1 && Sys.argv.(1) = "trace"
let fields = [|"work";"debits";"stops";"pairs";"don";"don_outputs";"add";"add_outputs";
               "push";"duplicate";"oversize";"stored";"hits";"empty";"no_key";
               "stream";"don_bytes";"add_bytes";"lookup_bytes";"lookups"|]
let current = Array.make (Array.length fields) 0
let summaries : Yojson.Basic.t list ref = ref []
let active = ref false
let add k v = current.(k) <- current.(k) + v
let incr_at k = add k 1
let word = output_binary_int stderr
let text s = word (String.length s); output_string stderr s
let ints xs = word (List.length xs); List.iter word xs

let[@inline never] meter k f =
  let start = Gc.allocated_bytes () in
  let x = f () in
  let bytes = Gc.allocated_bytes () -. start in
  add k (int_of_float bytes);
  x

let blank =
  for _ = 1 to 64 do meter 16 (fun () -> ()) done;
  let b = current.(16) / 64 in
  Array.fill current 0 (Array.length fields) 0;
  b

let run cap lines remaining f =
  if not enabled then f () else (
    assert (not !active);
    active := true;
    Array.fill current 0 (Array.length fields) 0;
    word 1; word cap; word lines; word remaining;
    Fun.protect ~finally:(fun () ->
      word 2;
      active := false;
      summaries := (`Assoc (Array.to_list
        (Array.mapi (fun k name -> name,`Int current.(k)) fields))) :: !summaries) f)

let debit amount remaining =
  if !active then (
    word 3; word amount; word remaining;
    incr_at 1; add 0 (min amount remaining);
    if amount > remaining then incr_at 2)

let pair i j =
  if enabled then (word 4; word i; word j; incr_at 3)

let outputs kind i j f =
  if not enabled then f () else
  let values = meter (if kind = 4 then 16 else 17) f in
  word (kind + 1); word i; word j; word (List.length values);
  incr_at kind; add (kind+1) (List.length values);
  List.iter (fun p -> text (Notation.print_proposition p)) values;
  values

let push rule parents =
  if enabled then (word 8; text rule; ints parents; incr_at 8)

let lookup f =
  if not enabled then f () else
  let key,_ as result = meter 18 f in
  word 9; text key; incr_at 19;
  result

let event kind idx =
  if enabled then (word (kind + 1); word idx; incr_at kind)

let () =
  if enabled then at_exit (fun () ->
    let stats = Yojson.Basic.to_string
      (`Assoc ["blank",`Int blank; "passes",`List (List.rev !summaries)]) in
    output_string stderr stats;
    word (String.length stats))
