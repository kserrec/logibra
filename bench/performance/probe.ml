(* Private client, linked separately against each native library. *)
open Tfl
open Evidence_data
module J = Yojson.Basic
open J.Util

external now : unit -> float = "logibra_monotonic"

let require b what = if not b then failwith what
let checked = function Ok x -> x | Error _ -> failwith "expected checked evidence"
let compile text = Result.get_ok (Runtime.compile text)

let request j =
  let str k j = member k j |> to_string in
  let strings k j = member k j |> to_list |> List.map to_string in
  let source = str "source" j in
  match str "task" j with
  | "classes" -> Signed_find {source; query=str "query" j; limit=Derive.default_max_work}
  | "routes" ->
      let rules = member "rules" j |> to_list |> List.map (fun r ->
          Rule_syntax.{body=strings "body" r; head=str "head" r}) in
      Selection (source,rules,strings "conditions" j,strings "columns" j)
  | _ -> invalid_arg "fixture"

let solve req program =
  match req with
  | Selection (_,rules,conditions,columns) ->
      Support_query.select ~rules program conditions ~columns |> Result.map (fun r -> Groups r)
  | Signed_find {limit;query;_} ->
      Runtime.Signed.find ~max_work:limit program query |> Result.map (fun r -> Signed_rows r)
  | _ -> invalid_arg "operation"

let describe = function
  | Error (f:Safe.failure) ->
      let opt fn = function None -> `Null | Some x -> fn x in
      let int n = `Int n and str s = `String s in
      let pos (p:Source.position) = `List [int p.codepoint_offset; int p.line; int p.column] in
      let span (s:Source.span) = `List [pos s.start_pos; pos s.end_pos] in
      ["status",str (Safe.kind_name f.kind); "message",str f.message; "where",opt str f.where;
       "line",opt str f.source_line; "span",opt span f.span; "pos",opt int f.pos;
       "end_pos",opt int f.end_pos]
  | Ok (Groups r) ->
      let rows = List.map (fun (g:Support_query.group) ->
          `List [`String (String.concat " " (List.map fst g.values)); `String (Support.name g.state)])
          r.groups in
      ["status",`String "ok"; "rows",`List rows; "work",`Int r.work;
       "steps",`Int (List.length r.evidence.steps)]
  | Ok (Signed_rows r) ->
      let name (c:Object_catalog.entry) = `String (fst c.key) in
      let rows = List.map (fun (b:Runtime.Signed.binding) ->
          let v = Answer_policy.verdict b.evidence.result.answer in
          `List [name b.candidate; `String (Runtime.answer_verdict_name v)]) r.rows in
      let state,rest = match r.coverage with
        | Complete -> "ok",[]
        | Partial {reason=Work_limit;unchecked} -> "partial-work",unchecked
        | Partial {reason=Ground_size;unchecked} -> "partial-ground",unchecked in
      ["status",`String state; "rows",`List rows; "work",`Int r.spent;
       "unchecked",`List (List.map name rest)]
  | Ok _ -> invalid_arg "result"

let bench n name f =
  let expected = f () in
  let results = Array.make n expected in
  Gc.full_major ();
  let gc = Gc.quick_stat () in
  let bytes = Gc.allocated_bytes () in
  let cpu = Sys.time () in
  let start = now () in
  for i = 0 to n-1 do results.(i) <- f () done;
  let elapsed = now () -. start in
  let used = Sys.time () -. cpu in
  let allocated = Gc.allocated_bytes () -. bytes in
  let after = Gc.quick_stat () in
  Array.iter (fun v -> require (v=expected) ("unstable " ^ name)) results;
  let per x = `Float (x /. float n) in
  expected, (name, `Assoc ["wall_ms",per (elapsed *. 1000.); "cpu_ms",per (used *. 1000.);
                         "allocated",per allocated;
                         "minor_gc",`Int (after.minor_collections - gc.minor_collections);
                         "major_gc",`Int (after.major_collections - gc.major_collections)])

let record req proof = checked (Evidence.export (checked (Evidence.check req proof)))
let replay req wire = checked (Evidence.replay ~expected:req wire)

let cross req wire =
  let proof = replay req wire in
  require (checked (Evidence.export proof) = wire) "changed re-export";
  let other = match req with
    | Selection (s,r,c,cols) -> Selection (s,r,c,List.rev cols)
    | Signed_find q -> Signed_find {q with source=q.source ^ "\n"}
    | _ -> invalid_arg "cross" in
  require (Evidence.replay ~expected:other wire = Error Evidence.Different_request) "substitution";
  require (Evidence.replay ~expected:req ~max_work:1 wire = Error Evidence.Limit) "low budget"

let frozen () =
  let check n file =
    In_channel.with_open_bin file (fun ic ->
        let rec loop count = match input_line ic with
          | wire ->
              let proof = checked (Evidence.replay wire) in
              require (checked (Evidence.export proof) = wire) "frozen record changed";
              loop (count+1)
          | exception End_of_file -> require (n=count) file in
        loop 0) in
  check 1 "test/evidence-v1.record";
  check 52 "test/evidence-v1.records"

let boundaries req program = function
  | Ok (Groups r) ->
      (match req with
       | Selection (_,rules,conditions,columns) ->
           let run max_work = Support_query.select ~max_work ~rules program conditions ~columns in
           require (run r.work=Ok r && run (r.work+1)=Ok r) "completion boundary";
           (match run (r.work-1) with
            | Error ({kind=Resource_limit;_} as f) -> `Assoc (describe (Error f))
            | _ -> failwith "missing refusal")
       | _ -> invalid_arg "boundaries")
  | _ -> `Null

let peak () =
  In_channel.with_open_text "/proc/self/status" (fun ic ->
      let rec scan () =
        let s = input_line ic in
        if String.starts_with ~prefix:"VmHWM:" s then Scanf.sscanf s "VmHWM: %d kB" Fun.id
        else scan () in
      scan ())

let sample j req =
  let n = member "batch" j |> to_int in
  let source = member "source" j |> to_string in
  let program,compilation = bench n "compile" (fun () -> compile source) in
  let answer,solve_time = bench n "solve" (fun () -> solve req program) in
  let wire,stages = match answer with
    | Error _ -> `Null,[]
    | Ok proof ->
        let t,verify = bench n "check" (fun () -> checked (Evidence.check req proof)) in
        let wire,export = bench n "export" (fun () -> checked (Evidence.export t)) in
        let _,read = bench n "replay" (fun () -> replay req wire) in
        let whole () =
          let proof = Result.get_ok (solve req (compile source)) in
          let bytes = record req proof in
          ignore (replay req bytes);
          bytes in
        let bytes,full = bench n "full" whole in
        require (bytes=wire) "pipeline disagreement";
        `String wire,[verify;export;read;full] in
  let below = boundaries req program answer in
  let result = `Assoc (describe answer) in
  Gc.full_major ();
  let live = (Gc.stat ()).live_words in
  `Assoc ["result",result; "wire",wire; "below",below; "live_words",`Int live;
          "peak_kib",`Int (peak ()); "stages",`Assoc (compilation::solve_time::stages)]

(* A separate allocation study on the unmodified library. No timer or
   accounting hook inside render. Count each sampled word only once. *)
let allocation_profile j req =
  let program = compile (member "source" j |> to_string) in
  let ask () = solve req program in
  let expected = ask () in
  let total = ref 0 and renders = ref 0 and unknown = ref 0 in
  let observe (a:Gc.Memprof.allocation) =
    let add sum = sum := !sum + a.n_samples in
    add total;
    (match Printexc.backtrace_slots a.callstack with
     | None -> add unknown
     | Some frames ->
         let named suffix frame = match Printexc.Slot.name frame with
           | Some name -> String.ends_with ~suffix name
           | None -> false in
         if Array.exists (named "Rule_syntax.render") frames then add renders
         else if not (Array.exists (named "") frames) then add unknown);
    None in
  let answers = Array.make 10 expected in
  Gc.full_major ();
  Gc.Memprof.start ~sampling_rate:0.002 ~callstack_size:64
    {Gc.Memprof.null_tracker with alloc_minor=observe; alloc_major=observe};
  Fun.protect ~finally:Gc.Memprof.stop (fun () ->
      for i=0 to Array.length answers-1 do answers.(i) <- ask () done);
  Array.iter (fun a -> require (a=expected) "unstable profiled answer") answers;
  let wire = record req (Result.get_ok expected) in
  `Assoc ["result",`Assoc (describe expected); "wire",`String wire;
          "words",`Int !total; "render",`Int !renders; "unknown",`Int !unknown]

let () =
  if Sys.argv.(1)="frozen" then frozen ()
  else
    let j = J.from_string (read_line ()) in
    let req = request j in
    match Sys.argv.(1) with
    | "allocation" -> print_endline (J.to_string (allocation_profile j req))
    | "cross" -> cross req (read_line ())
    | "sample" -> print_endline (J.to_string (sample j req))
    | "profile" ->
        let p = compile (member "source" j |> to_string) in
        let r = solve req p in
        let wire = record req (Result.get_ok r) in
        print_endline (J.to_string (`Assoc ["result",`Assoc (describe r); "wire",`String wire]))
    | _ -> invalid_arg "mode"
