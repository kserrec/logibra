module M = Tfl.Regions_meter
let n = 10000
let run f =
  let loop () =
    for i=1 to n do
      if f i<>i then failwith "changed identity"
    done in
  loop ();
  Gc.full_major ();
  M.reset ();
  let a=Gc.allocated_bytes () and t=Sys.time () in
  loop ();
  let us=(Sys.time ()-.t)*.1e6/.float n and bytes=(Gc.allocated_bytes ()-.a)/.float n in
  let inside=M.cpu.(0)*.1e6/.float n in
  ignore (M.read n);
  `Assoc ["us",`Float us;"bytes",`Float bytes;"inside_us",`Float inside]

let () =
  let plain () = run Sys.opaque_identity in
  let wrapped () = run (fun i -> M.phase 0 (fun () -> Sys.opaque_identity i)) in
  let a,b =
    if Sys.argv.(1)="plain" then (let p=plain () in p,wrapped ())
    else (let w=wrapped () in plain (),w) in
  print_endline (Yojson.Basic.to_string (`Assoc ["plain",a;"wrapped",b]))
