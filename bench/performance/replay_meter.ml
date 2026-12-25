(* Private Term Logibra measurement module, linked only in disposable builds. *)
external now : unit -> float = "logibra_monotonic"

let counts = Hashtbl.create 16
let stages = ref []
let reset () = Hashtbl.clear counts; stages:=[]
let get k = Option.value (Hashtbl.find_opt counts k) ~default:0
let add k n = Hashtbl.replace counts k (get k+n)
let visit d = if d>get "depth" then Hashtbl.replace counts "depth" d

let time name f =
  let nodes = get "nodes" in
  let bytes = Gc.allocated_bytes () in
  let cpu = Sys.time () in
  let wall = now () in
  let v = f () in
  let elapsed = now () -. wall in
  let used = Sys.time () -. cpu in
  let alloc = Gc.allocated_bytes () -. bytes in
  stages := (name,elapsed,used,alloc,get "nodes"-nodes)::!stages;
  v

let equal a b = time "result_equal" (fun () -> a=b)

let read_metrics n =
  let mean f = `Float (f /. float n) in
  let count i = assert (i mod n=0); `Int (i/n) in
  let counters = Hashtbl.fold (fun key v acc ->
      (key, (if key="depth" then `Int v else count v))::acc) counts [] in
  let fields key =
    let calls,wall,cpu,alloc,nodes =
      List.fold_left (fun ((k,w,c,a,d) as acc) (name,t,u,b,m) ->
          if key=name then k+1,w+.t,c+.u,a+.b,d+m else acc)
        (0,0.,0.,0.,0) !stages in
    key,`Assoc ["calls",count calls; "wall_ms",mean (wall *. 1000.);
                "cpu_ms",mean (cpu *. 1000.); "allocated",mean alloc; "nodes",count nodes] in
  let names = List.map (fun (key,_,_,_,_) -> key) !stages |> List.sort_uniq compare in
  ["events",`Assoc counters; "stages",`Assoc (List.map fields names)]
