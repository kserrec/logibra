(* Private observers, inserted after the original expand. No counters
   or per-comparison hooks in the expansion used for timing. *)
module Trace = struct
  let mode = if Array.length Sys.argv < 2 then "" else Sys.argv.(1)
  let names = [|"work";"charges";"counts";"families";"masks";"levels";"extend";
                "vectors";"steps";"built";"collisions";"stable";"transition_bytes";
                "cons_bytes";"members_bytes";"same_masks"|]
  let values = Array.make (Array.length names) 0
  let add k v = values.(k) <- values.(k) + v
  let inc i = add i 1
  let event x = Marshal.to_channel stderr x [Marshal.No_sharing]
  let pay b amount = inc 1; add 0 amount; event (`Pay amount); pay b amount
  let counts a c = inc 2; event (`Counts (a,c))
  let families a c = inc 3; event (`Families (a,c))
  module Key = struct
    type t = int
    let compare a c = inc 4; event (`Masks (a,c)); Int.compare a c
  end
  let[@inline never] probe i f =
    let start = Gc.allocated_bytes () in
    let r = f () in
    add i (int_of_float (Gc.allocated_bytes () -. start)); r
  let blank =
    for _ = 1 to 64 do probe 12 (fun () -> ()) done;
    values.(12) / 64
  let step f counters child =
    inc 8;
    let result = probe 12 f in
    event (`Transition (counters,child,result)); result
  let rec tree = function
    | Edge v -> `Bool v
    | Members xs -> `List (List.map tree xs)
  let ints xs = `List (List.map (fun x -> `Int x) xs)
  let small roots p =
    let rows = Masks.bindings roots |> List.map (fun (mask,t) -> `List [`Int mask; tree t]) in
    let layers = List.map (fun layer -> `List (List.map ints layer)) p.layers in
    prerr_endline (Yojson.Basic.to_string (`Assoc ["roots",`List rows;"layers",`List layers]))
  let totals = ref [] and passes = ref []
  let total b =
    if mode="trace" then totals := `Int (b.Derive.limit-b.remaining) :: !totals
  let observed phase run =
    Array.fill values 0 (Array.length values) 0;
    let roots,p = run () in
    event (`Result (Masks.bindings roots,p.layers));
    let stats = Array.mapi (fun i k -> k,`Int values.(i)) names in
    passes := `Assoc (("phase",`String phase)::Array.to_list stats) :: !passes;
    roots,p
  let clock phase run =
    let bytes = Gc.allocated_bytes () and start = Sys.time () in
    let r = run () in
    let elapsed = Sys.time () -. start and used = Gc.allocated_bytes () -. bytes in
    passes := `Assoc ["phase",`String phase;"cpu_ms",`Float (1000. *. elapsed);
                      "allocated",`Float used] :: !passes;
    r
  let () =
    if mode="trace" || mode="split" then at_exit (fun () ->
      let summary = Yojson.Basic.to_string (`Assoc ["blank",`Int blank;
        "totals",`List (List.rev !totals);"passes",`List (List.rev !passes)]) in
      output_string stderr summary;
      output_binary_int stderr (String.length summary))
end
