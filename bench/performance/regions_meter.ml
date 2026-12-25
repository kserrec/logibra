(* Private, single-process instrument. A refusal unwinds each active stage. *)
let active = ref false
let checking = ref false
let budget = ref None
let stopped = ref ""
let events = Hashtbl.create 64
let fields = [|"matrix";"single";"reduce";"digits";"search";"reconstruct";"model";"check"|]
let cpu = Array.make 8 0.
let allocated = Array.make 8 0.
let work = Array.make 8 0
let spent = ref 0
let current = ref (-1)
let initial = Derive.default_max_work
let attach b = if !active then budget:=Some b
let remaining () = match !budget with None -> initial | Some b -> b.Derive.remaining

let reset () =
  Hashtbl.clear events;
  Array.fill cpu 0 8 0.;
  Array.fill allocated 0 8 0.;
  Array.fill work 0 8 0;
  spent:=0; stopped:=""; active:=true

let event op k x =
  if !active then (
    let name=(if !checking then "check_" else "")^k in
    let prev=Option.value ~default:0 (Hashtbl.find_opt events name) in
    Hashtbl.replace events name (op prev x))
let add = event (+)
let high = event max
let vector v = Array.iter (fun x -> high "magnitude" (abs x)) v

let phase k f =
  if not !active || !checking then f ()
  else (
    let parent= !current in
    current:=k; checking:=k=7;
    let fuel=remaining () and bytes=Gc.allocated_bytes () and start=Sys.time () in
    let finish () =
      let elapsed=Sys.time ()-.start and used=Gc.allocated_bytes ()-.bytes in
      let cost=fuel-remaining () in
      let post i sign =
        cpu.(i)<-cpu.(i)+.float sign*.elapsed;
        allocated.(i)<-allocated.(i)+.float sign*.used;
        work.(i)<-work.(i)+sign*cost in
      post k 1;
      if parent>=0 then post parent (-1);
      current:=parent; checking:=false in
    match f () with
    | result -> finish (); result
    | exception e ->
        (match e with
         | Derive.Work_limit_exceeded _ | Safe.Resource_exhausted _ ->
             if !stopped="" then stopped:=fields.(k)
         | _ -> ());
        finish (); raise e)

let one run =
  budget:=None;
  let result=run () in
  spent:= !spent+initial-remaining ();
  result

let read n =
  active:=false;
  let avg x=`Float (x/.float n) in
  let per x=assert (x mod n=0); `Int (x/n) in
  let stages=Array.mapi (fun i name ->
      name,`Assoc ["cpu_ms",avg (cpu.(i)*.1000.);"allocated",avg allocated.(i);
                   "work",per work.(i)]) fields in
  `Assoc ["stages",`Assoc (Array.to_list stages);"spent",per !spent;
          "stopped",`String !stopped;
          "events",`Assoc (Hashtbl.fold (fun k x a -> (k,`Int x)::a) events [])]
