module F = Source_file

type t = F.loaded
type edit = Add of string | Replace of int * string | Retract of int

let of_loaded loaded = loaded
let compile ?(path="<session>") text = F.compile ~path text
let snapshot session = session
let source = F.source
let runtime = F.runtime

(* Locate LF boundaries in bytes. The compiler computes all public spans
   in code points, including those of lines after the edit. *)
let bounds text target =
  let size = String.length text in
  let rec find line start =
    if start >= size || line > target then None
    else
      let stop = Option.value ~default:size (String.index_from_opt text start '\n') in
      if line = target then Some (start,stop)
      else find (line+1) (stop+1)
  in
  find 1 0

let apply session edit =
  let text = source session and path = F.path session in
  let size = String.length text in
  let fail kind message =
    Error [{ F.kind; path; message; line=None; column=None; span=None; source_line=None }]
  in
  let splice start stop line =
    let length = size - (stop-start) + String.length line in
    if length > Safe.max_program_bytes then
      fail Resource_limit "Edit exceeds the program byte limit"
    else
      let candidate = Buffer.create length in
      Buffer.add_substring candidate text 0 start;
      Buffer.add_string candidate line;
      Buffer.add_substring candidate text stop (size-stop);
      compile ~path (Buffer.contents candidate)
  in
  let at target change =
    match bounds text target with
    | None -> fail Syntactic (Printf.sprintf "No source line %d in this session" target)
    | Some (start,stop) -> change start stop
  in
  match edit with
  | Add line | Replace (_,line) when String.length line > Safe.max_source_bytes ->
      fail Resource_limit "Edit exceeds the program line byte limit"
  | Add line | Replace (_,line) when line = "" || String.contains line '\n' ->
      fail Syntactic "Expected one nonempty physical line"
  | Add line ->
      let prefix = if size = 0 || text.[size-1] = '\n' then "" else "\n" in
      splice size size (prefix ^ line)
  | Replace (target,line) -> at target (fun start stop -> splice start stop line)
  | Retract target -> at target (fun start stop -> splice start (min (stop+1) size) "")
