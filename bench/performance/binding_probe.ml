(* Linked only in the private builds. The parent loop is called legacy
   and Raw contains the plan without the dispatch threshold. *)
module J = Yojson.Basic
let check ok what = if not ok then failwith what
let print fields = print_endline (J.to_string (`Assoc fields))
let fresh () = Derive.create_work_budget ()
let compile fields = Runtime.compile (String.concat "\n" fields) |> Result.get_ok
let objects n = List.init n (fun i -> Printf.sprintf "@object u%d*" i)
let classes n = compile (["@term P";"@term Q"] @ objects n)
let variable i = "?v" ^ string_of_int i
let many n = {body=List.init n (fun i -> "±" ^ variable i ^ "+P");head="±?v0+Q"}
let pair = {body=["±?x+P";"±?y+P"];head="±?y+Q"}
let setup program rules =
  let b = fresh () in
  let db = index b program in
  db,prepare b db.ctx rules

let controls () =
  let checks = ref 0 and refusals = ref 0 in
  let exercise label program rules change limits =
    let db,plan = setup program rules in
    let plan = change plan in
    let observe execute limit =
      let db = {db with count=db.count} in
      let seen = ref [] and left = ref None in
      let result = run ~max_work:limit (fun b ->
          let evaluate (r:rule) fire =
            let read key parent =
              seen := (r.id,key,parent,b.remaining)::!seen in
            fire read in
          Fun.protect ~finally:(fun () -> left := Some b.remaining)
            (fun () -> execute b db plan evaluate)) in
      result,!left,!seen,db.count,db.reversed,db.by_key in
    let compare limit =
      let original = observe legacy limit in
      check (original = observe saturate limit)
        (Printf.sprintf "different %s at %d" label limit);
      incr checks;
      let result,left,seen,_,_,_ = original in
      if Result.is_error result then incr refusals;
      result,Option.get left,seen in
    List.iter (fun limit -> ignore (compare limit)) limits;
    compare in
  let normal label program rules =
    let limit = Derive.default_max_work in
    let compare = exercise label program rules Fun.id [] in
    let result,left,reads = compare limit in
    check (result=Ok ()) label;
    let used = limit-left in
    let stops = List.concat_map (fun (_,_,_,left) ->
        let n = limit-left in [n-1;n;n+1]) reads in
    List.iter (fun n -> if n>0 then ignore (compare n))
      (List.sort_uniq Int.compare (1::(used-1)::used::(used+1)::stops));
    check (compare limit=(result,left,reads)) "recovery" in
  List.iter (fun n -> normal "catalog" (classes n) [pair]) [0;1;3;4;5];
  let graph = compile (["@term Q";"@term P";"±u0*+P";"±u2*+u3*";"±u2*−u3*";
                        "±u0*+(R±u2*)";"±u2*−(R±u0*)"] @ objects 4) in
  normal "reverse" graph
    [{body=["±?x+(R₂₁±?y)";"±?y−(R₂₁±?x)"];head="±?x−(R₂₁±?y)"}];
  normal "fixed" graph
    [{body=["±?x+(R±u2*)";"±?y+P";"±?x+?y"];head="±u1*+(R±?x)"}];
  normal "alias" graph
    [{body=["±?x+(R±?y)";"±?y−?y"];head="±?y+Q"};pair];
  normal "repeat" graph
    [{body=["±?x+(R±?x)";"±?y+P";"±?y+P"];head="±?y+(R±?y)"}];
  normal "fallback" graph
    [{body=["±u0*+P"];head="±u3*+Q"};{pair with body=pair.body @ List.init 31 (fun _ -> "±?x+P")}];
  let broken (p:plan) = {p with rules=List.map (fun (r:rule) ->
      {r with variables=["?x";"?other"]}) p.rules} in
  let malformed = exercise "malformed" graph [pair] broken [1;192;555] in
  check (let r,_,_=malformed 5000 in Result.is_error r) "missing variable";
  let wide = compile (["@object "^String.make 32761 'a'^"*";"@relation RRRR 2"] @ objects 3) in
  let field = "±?x−(RRRR₂₁±?y)" in
  let long = exercise "size" wide [{body=[field];head=field}] Fun.id
      [1;191;192;193;262551;262552;262553] in
  (match long 8000000 with
   | Error {kind=Resource_limit;message="Source exceeds the 65536-byte limit";
            where=Some "rule 1 condition 1";_},_,[] -> ()
   | _ -> failwith "wrong size error");
  let huge = exercise "huge" (classes 64) [many 8] Fun.id [1;384;385;655;656;10000] in
  (match huge 383 with
   | Error {kind=Resource_limit;where=Some "rules";_},0,[] -> ()
   | _ -> failwith "late product refusal");
  let fallback = exercise "arity" (classes 2) [many 9] Fun.id [1;415;416] in
  ignore (fallback 8192);
  let overflow width rules message where =
    let db = index (fresh ()) (classes width) in
    match run (fun b -> prepare b db.ctx rules) with
    | Error {kind=Resource_limit;where=Some actual;message=m;_} ->
        check (actual=where && m=message) "overflow diagnostic"
    | _ -> failwith "overflow accepted" in
  overflow 256 [many 8] "Too many possible bindings" "rule 1 head";
  overflow 2 [many 61;many 61] "Too many rule instances" "rules";
  print ["checks",`Int !checks;"refusals",`Int !refusals;"overflow",`Int 2]

external now : unit -> float = "logibra_monotonic"

let batch repetitions action =
  ignore (Sys.opaque_identity (action ()));
  Gc.full_major ();
  let alloc = Gc.allocated_bytes () and cpu = Sys.time () in
  let start = now () in
  for _=1 to repetitions do ignore (Sys.opaque_identity (action ())) done;
  let elapsed = now () -. start in
  let used = Sys.time () -. cpu and bytes = Gc.allocated_bytes () -. alloc in
  let per x = `Float (x /. float repetitions) in
  `Assoc ["wall_ns",per (elapsed *. 1e9);"cpu_ns",per (used *. 1e9);
          "allocated",per bytes;"calls",`Int repetitions]

let extra rule catalog value =
  let bytes x = Obj.reachable_words (Obj.repr (rule,catalog,x)) * (Sys.word_size/8) in
  bytes value - bytes ()

let measure reverse width =
  let db,plan = setup (classes width) [pair] in
  let rule = List.hd plan.rules and catalog = plan.context.catalog in
  let fired = Hashtbl.create 1 and observe _ _ = () in
  let prepare () = Raw.prepare (Array.of_list catalog) rule in
  let raw = prepare () in
  let old () =
    let b = fresh () in
    let result = fire b db plan fired 1 rule observe in
    result,b.remaining in
  let slots () =
    let b = fresh () in
    let result = Raw.scan b db fired 1 rule (prepare ()) observe in
    result,b.remaining in
  let result,left = old () in
  let work = Derive.default_max_work-left in
  check (result=[] && slots ()=(result,left) && raw.total=width*width) "micro disagreement";
  let n = max 32 (16384/raw.total) in
  let a,b = if reverse then let b=batch n slots in batch n old,b
            else let a=batch n old in a,batch n slots in
  print ["width",`Int width;"visits",`Int raw.total;"work",`Int work;
         "plan_bytes",`Int (extra rule catalog raw);
         "old",a;"slots",b;"prepare",batch 16384 prepare]

let scale arity =
  let db,plan = setup (classes 64) [many arity] in
  let rule = List.hd plan.rules and catalog = plan.context.catalog in
  let make () = Raw.prepare (Array.of_list catalog) rule in
  let raw = make () in
  let b = Derive.create_work_budget ~limit:1 () in
  let reads = ref 0 in
  let result = Safe.guard (fun () ->
      saturate b db plan (fun _ visit -> visit (fun _ _ -> incr reads))) in
  check (Result.is_error result && b.remaining=0 && !reads=0) "tiny allowance";
  print ["arity",`Int arity;"product",`Int raw.total;
         "plan_bytes",`Int (extra rule catalog raw);
         "prepare",batch 16384 make]

let () =
  match Sys.argv.(1) with
  | "checks" -> controls ()
  | "scale" -> List.iter scale [1;2;4;6;8]
  | "forward" | "reverse" as order ->
      let reverse = order="reverse" in
      let widths = [1;2;3;4;6;8;12;16] in
      List.iter (measure reverse) (if reverse then List.rev widths else widths)
  | _ -> invalid_arg "mode"
