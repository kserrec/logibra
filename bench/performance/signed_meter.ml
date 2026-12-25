(* Only in the disposable instrumented library. Each measurement wraps
   one disjoint operation, including a final attempt that exhausts work. *)
external now : unit -> float = "logibra_monotonic"

type sample = { mutable count:int; mutable work:int; mutable seconds:float;
                mutable cpu:float; mutable bytes:float }

let stages = ["compile"; "reserve_sources"; "reserve_find"; "ground";
              "base_fee"; "goal_fee"; "base"; "positive"; "negative";
              "replay_base"; "replay_positive"; "replay_negative"]
let readings = List.map (fun k ->
    k, {count=0; work=0; seconds=0.; cpu=0.; bytes=0.}) stages
let vocabulary_cells = ref 0
let owners = ref 0
let joined_cells = ref 0
let fixed_slots = ref 0
let requirement_slots = ref 0
let copies = ["vocabulary_cells",vocabulary_cells; "owners",owners;
              "joined_cells",joined_cells; "fixed_slots",fixed_slots;
              "requirement_slots",requirement_slots]
let add counter n = counter := !counter + n
let events = ref []

let meter key (b:Derive.work_budget) f =
  let s = List.assoc key readings in
  let before = b.remaining in
  let first = Gc.allocated_bytes () and cpu = Sys.time () and start = now () in
  let finish () =
    s.seconds <- s.seconds +. (now () -. start);
    s.cpu <- s.cpu +. (Sys.time () -. cpu);
    s.bytes <- s.bytes +. (Gc.allocated_bytes () -. first);
    s.count <- s.count + 1;
    s.work <- s.work + before - b.remaining;
    events := key :: !events in
  Fun.protect ~finally:finish f

let measure f =
  events := [];
  List.iter (fun (_,r) -> r := 0) copies;
  List.iter (fun (_,s) ->
      s.count <- 0; s.work <- 0; s.seconds <- 0.; s.cpu <- 0.; s.bytes <- 0.) readings;
  let cpu = Sys.time () and start = now () and bytes = Gc.allocated_bytes () in
  let result = f () in
  let wall = now () -. start and used = Sys.time () -. cpu
  and allocated = Gc.allocated_bytes () -. bytes in
  let metrics wall cpu bytes =
    ["wall_ms",`Float (1000. *. wall); "cpu_ms",`Float (1000. *. cpu);
     "allocated",`Float bytes] in
  let counts = List.map (fun (k,s) -> k,`List [`Int s.count; `Int s.work]) readings in
  let costs = List.map (fun (k,s) -> k,`Assoc (metrics s.seconds s.cpu s.bytes)) readings in
  let structures = List.map (fun (k,r) -> k,`Int !r) copies in
  let stats = `Assoc ["calls_work",`Assoc counts; "copies",`Assoc structures;
                      "order",`List (List.rev_map (fun k -> `String k) !events)] in
  result, stats, `Assoc (("total",`Assoc (metrics wall used allocated))::costs)
