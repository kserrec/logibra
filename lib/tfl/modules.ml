open Module_graph
module L = Module_link
type t = L.t

let load ?max_work ~root ~entry () =
  run ?max_work entry (fun budget -> load budget ~root ~entry |> L.link budget)

let files (t:t) = List.map (fun file -> file.header.owner,file.header.path) t.files
let profile (t:t) = Rule_engine.profile t.entry.mode
