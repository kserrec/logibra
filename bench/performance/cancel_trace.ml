(* Only the two trace builds include this module. *)
let cap = ref Limits.cancellation_nodes
let calls = ref 0
let readings = ref 0
let attempts = ref 0
let nodes = ref 0
let skipped = ref 0
let stopped = ref false
let charges : int list ref = ref []
let recording = ref false

let reset limit =
  recording := true;
  cap := limit;
  calls := 0;
  readings := 0;
  attempts := 0;
  nodes := 0;
  skipped := 0;
  stopped := false;
  charges := []

let snapshot () =
  recording := false;
  `Assoc [ "calls", `Int !calls; "readings", `Int !readings;
           "attempts", `Int !attempts; "physical", `Int !nodes;
           "skipped", `Int !skipped; "stopped", `Bool !stopped;
           "charges", `List (List.rev_map (fun x -> `Int x) !charges) ]
