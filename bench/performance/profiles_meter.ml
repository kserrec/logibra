(* Private observer. Only the counting build contains per-event hooks. *)
let names = [|"saturate";"closure";"equivalence";"finite";"recheck";"counts";
              "binary";"binary_check";"modal";"modal_check";"paths";"path_check";
              "path_model";"synthetic";"instantiate";"display";"other"|]
let length = Array.length names
let current = ref (length-1)
let active = ref false
let cpu = Array.make length 0.
let allocated = Array.make length 0.
let calls = Array.make length 0
let events = Array.init length (fun _ -> Hashtbl.create 8)
let ranks : (int,unit) Hashtbl.t = Hashtbl.create 128

let reset () =
  Array.fill cpu 0 length 0.;
  Array.fill allocated 0 length 0.;
  Array.fill calls 0 length 0;
  Array.iter Hashtbl.clear events;
  Hashtbl.clear ranks;
  active:=true

let add key amount =
  if !active then (
    let h=events.(!current) in
    let n=Option.value ~default:0 (Hashtbl.find_opt h key) in
    Hashtbl.replace h key (n+amount))

let rank r =
  if !active then (
    add "unrank" 1;
    if Hashtbl.mem ranks r then add "revisited" 1
    else Hashtbl.add ranks r ())

let phase k f =
  if not !active then f () else (
    let parent= !current in
    current:=k;
    calls.(k)<-calls.(k)+1;
    let bytes=Gc.allocated_bytes () and start=Sys.time () in
    let finish () =
      let elapsed=Sys.time ()-.start and used=Gc.allocated_bytes ()-.bytes in
      let post i sign =
        cpu.(i)<-cpu.(i)+.sign*.elapsed;
        allocated.(i)<-allocated.(i)+.sign*.used in
      post k 1.;
      if parent<>length-1 then post parent (-1.);
      current:=parent in
    match f () with
    | result -> finish (); result
    | exception e -> finish (); raise e)

let read n =
  active:=false;
  assert (!current=length-1);
  let avg x=`Float (x/.float n) in
  let per x=assert (x mod n=0); `Int (x/n) in
  Array.mapi (fun i name ->
      let counts=Hashtbl.fold (fun k x a -> (k,per x)::a) events.(i) [] in
      name,`Assoc ["calls",per calls.(i);"cpu_ms",avg (cpu.(i)*.1000.);
                   "allocated",avg allocated.(i);"events",`Assoc (List.sort compare counts)]) names
  |> Array.to_list |> List.filter (fun (_,s) -> Yojson.Basic.Util.member "calls" s<>`Int 0
                                            || Yojson.Basic.Util.member "events" s<>`Assoc [])
  |> fun a -> `Assoc a
