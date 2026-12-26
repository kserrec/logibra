(* Only linked into the disposable counting build. A site covers the
   entire recursive print. The four most recent visits include repeats. *)
let current = ref "other"
let recent = Array.make 4 (Neg (Compound []))
let cursor = ref 0
let sites = Hashtbl.create 16
let counts () =
  match Hashtbl.find_opt sites !current with
  | Some stats -> stats
  | None ->
      let stats = Array.make 5 0, Hashtbl.create 64 in
      Hashtbl.add sites !current stats;
      stats

let visit t =
  let a, _ = counts () in
  a.(2) <- a.(2) + 1;
  match t with
  | Atom _ ->
      a.(3) <- a.(3) + 1;
      if Array.exists (fun old -> old == t) recent then a.(4) <- a.(4) + 1;
      recent.(!cursor mod 4) <- t;
      incr cursor
  | _ -> ()

let watch site print arg =
  let old = !current in
  current := site;
  let s = print arg in
  let a, seen = counts () in
  a.(0) <- a.(0) + 1;
  a.(1) <- a.(1) + String.length s;
  Hashtbl.replace seen s ();
  current := old;
  s

let report () =
  Hashtbl.iter (fun site (a, seen) ->
    Printf.printf "%s %d %d %d %d %d %d\n" site a.(0) (Hashtbl.length seen)
      a.(1) a.(2) a.(3) a.(4)) sites;
  Hashtbl.clear sites;
  Array.fill recent 0 4 (Neg (Compound []));
  cursor := 0
