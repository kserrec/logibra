(* Batch the same ordered proof list. The creator of the list is
   outside these spans. Each traversal has a new ordinary budget. *)
let profile_checks ctx proofs =
  if Trace.mode="split" && not !Trace.done_split then (
    Trace.done_split:=true;
    let n=int_of_string Sys.argv.(2) in
    let require ok=if not ok then failwith "split verification" in
    let pass check =
      let b=Derive.create_work_budget () in
      List.iter (fun p -> require (check b ctx p)) proofs;
      b.limit-b.remaining in
    let measure name check =
      let work=pass check in
      Gc.full_major ();
      let start=Sys.time () and base=Gc.allocated_bytes () in
      for _=1 to n do require (pass check=work) done;
      let bytes=Gc.allocated_bytes () -. base and cpu=Sys.time () -. start in
      name,`Assoc ["work",`Int work;"cpu_ms",`Float (1000. *. cpu);
                   "allocated",`Float bytes] in
    let blank=measure "blank" (fun _ _ p -> ignore (Sys.opaque_identity p); true) in
    let path=measure "path" validate_path in
    let flags=measure "classify" (fun b ctx p -> classify b ctx p.point p.tips=p) in
    let both=measure "replay" replay in
    let summary=`Assoc [blank;path;flags;both] in
    prerr_endline (Yojson.Basic.to_string summary))
