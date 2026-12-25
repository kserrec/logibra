(* Inserted only in the disposable reference copy of Support.
   The original operations still run, including rendering and payment. *)
let rounds = ref 0 and visits = ref 0 and probes = ref 0 and misses = ref 0
let renders = ref 0 and text_bytes = ref 0
let render_cpu = ref 0. and render_alloc = ref 0.
let closure_cpu = ref 0. and closure_alloc = ref 0.

let measured cpu alloc f =
  let start = Sys.time () in
  let before = Gc.allocated_bytes () in
  let result = f () in
  let delta = Gc.allocated_bytes () -. before in
  let time = Sys.time () -. start in
  cpu := !cpu +. time;
  alloc := !alloc +. delta;
  result

let measured_render budget key =
  let text = measured render_cpu render_alloc (fun () -> render budget key) in
  incr renders;
  text_bytes := !text_bytes + String.length text

let measured_solve f =
  let cpu = ref 0. and alloc = ref 0. in
  let result = measured cpu alloc f in
  let blank_cpu = ref 0. and blank_alloc = ref 0. in
  for _ = 1 to !renders do
    measured blank_cpu blank_alloc (fun () -> Sys.opaque_identity ())
  done;
  let ms x = `Float (!x *. 1000.) and bytes x = `Int (int_of_float !x) in
  prerr_endline (Yojson.Basic.to_string (`Assoc [
    "rounds",`Int !rounds; "visits",`Int !visits;
    "parents",`Int !probes; "missing",`Int !misses;
    "renders",`Int !renders; "text_bytes",`Int !text_bytes;
    "solve_ms",ms cpu; "solve_alloc",bytes alloc;
    "closure_ms",ms closure_cpu; "closure_alloc",bytes closure_alloc;
    "render_ms",ms render_cpu; "render_alloc",bytes render_alloc;
    "blank_ms",ms blank_cpu; "blank_alloc",bytes blank_alloc]));
  result
