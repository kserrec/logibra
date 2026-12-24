(* The REPL, file command and JSON-lines process all evaluate an explicit
   question against the program they currently hold. *)
open Tfl
open Rule_syntax
module V = Support_view
module Trace = Explain_trace

module Fields = V.Decode (struct let label = "explanation" end)
open Fields

let text k p = string (field k p)
let optional_array f key p = match List.assoc_opt key p with
  | None -> [] | Some v -> array f v

let shared json : Scoped.shared =
  let p=fields ["binder";"target";"body"] json in
  {binder=text "binder" p;target=text "target" p;body=text "body" p}

let scoped_input : Yojson.Safe.t -> Scoped.t = function
  | `String s -> Plain s
  | `Assoc keys as obj when List.mem_assoc "each" keys ->
      let p=fields ["each";"guard";"same";"test"] obj in
      let effect=match List.assoc_opt "same" p,List.assoc_opt "test" p with
        | Some s,None -> Scoped.Same (shared s)
        | None,Some s -> Test (string s)
        | _ -> bad "Each requires exactly one same or test field" in
      Each {binder=text "each" p;guard=text "guard" p;effect}
  | `Assoc ["shared",s] -> Shared (shared s)
  | obj ->
      let p=fields ["self";"body"] obj in
      Self {binder=text "self" p;body=text "body" p}

(* Recognize just the subject position. Let the selected method report
   the actual predicate error even if the question is outside its fragment. *)
let named_subject s =
  String.contains s '?' && String.length s <= Safe.max_source_bytes &&
  let open Notation in
  try
    let cps=decode s in
    let first=first_token ~start:0 cps in
    let rec variable i =
      i<Array.length cps &&
      (if is_whitespace cps.(i) then variable (i+1) else cps.(i)=0x3F) in
    first.kind=Tok_wild && variable first.end_pos
  with Parse_error _ -> false

let input = function
  | `String s ->
      let method_name=if named_subject s then "signed-find" else "signed-ask" in
      method_name,["goal",`String s]
  | `Assoc pairs as obj ->
      let method_name=text "method" pairs in
      let extras=match method_name with
        | "signed-find" | "signed-ask" -> []
        | "support" -> ["rules"]
        | "scoped" | "scoped-project" -> ["premises"]
        | _ -> bad "Expected signed-ask, signed-find, support, scoped or scoped-project" in
      method_name,fields ("goal"::"method"::"max_work"::extras) obj
  | _ -> bad "Expected a question or explanation object"

(* Scoped parses each plain premise as a separate field. Restore the
   original program coordinates only for fields taken from that program. *)
let scoped_result program origins = function
  | Error ({Safe.where=Some label;_} as failure) ->
      let matches (o:Runtime.occurrence) =
        label=Printf.sprintf "premise %d body" o.id in
      (match List.find_opt matches origins with
       | None -> raise (Reject failure)
       | Some o ->
           let s=List.nth (Runtime.statements program) (o.id-1) in
           let span=match failure.span with
             | None -> s.span
             | Some local ->
                 Source.within_line s.span ~start_offset:local.start_pos.codepoint_offset
                   ~end_offset:local.end_pos.codepoint_offset in
           let shift=Option.map ((+) s.span.start_pos.codepoint_offset) in
           raise (Reject {failure with where=Some (Printf.sprintf "line %d" s.line);
                    pos=shift failure.pos;end_pos=shift failure.end_pos;
                    span=Some span;source_line=Some s.source_line}))
  | result -> get result

let request ?limit ~program_source mode program json =
  run (fun budget ->
      let method_name,p=input json in
      let max_work=match limit,List.assoc_opt "max_work" p with
        | None,None -> Derive.default_max_work
        | Some n,None -> n
        | None,Some (`Int n) when n>0 && n<=Derive.default_max_work -> n
        | _ -> bad "Supply max_work once, between 1 and 8000000" in
      let t=Trace.{mode;budget;rev=[]} in
      let status,fields=match method_name with
        | "signed-ask" ->
            Trace.signed t (get (Runtime.Signed.ask ~max_work program (text "goal" p)))
        | "signed-find" ->
            Trace.find t (get (Runtime.Signed.find ~max_work program (text "goal" p)))
        | "support" ->
            let rules=optional_array rule "rules" p in
            Explain_support.explain t (get (Support.ask ~max_work ~rules program (text "goal" p)))
        | "scoped" | "scoped-project" ->
            (match Runtime.declarations program with
             | [] -> ()
             | d::_ ->
                 reject ~span:d.span (Printf.sprintf "line %d" d.span.start_pos.line)
                   program_source "Scoped arguments require plain statements without declarations");
            let origins=List.map fst (Runtime.premises program) in
            let premises=List.map (fun (o:Runtime.occurrence) -> Scoped.Plain o.text) origins
                         @ optional_array scoped_input "premises" p in
            let goal=scoped_input (field "goal" p) in
            (match method_name,goal with
             | "scoped",_ ->
                 Scoped.ask ~limit:max_work ~premises ~goal ()
                 |> scoped_result program origins |> Trace.scoped t origins
             | _,Shared pattern ->
                 Scoped.project ~limit:max_work ~premises ~pattern ()
                 |> scoped_result program origins |> Trace.projection t origins
             | _ -> bad "A scoped projection needs a shared goal")
        | _ -> assert false in
      let detail=`Assoc (["schema",`String "logibra-explanation-1";
                          "method",`String method_name;"max_work",`Int max_work] @ fields) in
      {V.status;lines=List.rev t.rev;fields=["explanation",detail]})

let from_text ?limit ~program_source mode program source =
  if String.length source>Safe.max_argument_bytes then
    Error (Safe.resource_failure "Explanation input exceeds one MiB")
  else if String.starts_with ~prefix:"{" (String.trim source) then
    match Runtime_json.parse source with
    | exception Runtime_json.Too_deep -> Error (Safe.resource_failure Runtime_json.depth_message)
    | json -> request ?limit ~program_source mode program json
    | exception _ -> run (fun _ -> bad "Expected a JSON explanation request")
  else request ?limit ~program_source mode program (`String source)
