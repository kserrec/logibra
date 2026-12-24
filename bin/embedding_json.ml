(* One explicitly versioned, private session per engine. A worker returns
   a candidate only after it has completely serialized the reply. *)
open Tfl
open Runtime_json
module E=Embedding.V1
module D=Data_import
type change = Keep | Replace of E.t option
type json = Yojson.Safe.t

let strings xs=`List (List.map (fun x->`String x) xs)
let int_opt=option_json (fun i -> `Int i)
let envelope op ok fields =
  `Assoc (["schema",`String E.version;"op",`String op;"ok",`Bool ok] @ fields)
let failed op kind message details =
  to_string (envelope op false (["class",`String kind;"error",`String message] @ details)),Keep
let stopped op reason =
  failed op (Operation.class_name reason) (Operation.message reason) []

let diagnostic (d:Source_file.diagnostic) =
  `Assoc ["class",`String (Source_file.kind_name d.kind);"message",`String d.message;
          "line",int_opt d.line;"column",int_opt d.column;
          "span",option_json source_span_json d.span]
let failure op = function
  | Embedding.Incompatible ->
      failed op "incompatible" "No compatible embedding version" ["supported",strings [E.version]]
  | Stale_snapshot -> failed op "stale_snapshot" "Expected the current snapshot" []
  | Diagnostics (first::_ as ds) ->
      failed op (Source_file.kind_name first.kind) "Source rejected"
        ["errors",`List (List.map diagnostic ds)]
  | Import e ->
      failed op (Safe.kind_name e.kind) e.message
        ["record",int_opt e.record;"field",option_json (fun s->`String s) e.field;
         "line",int_opt e.line;"column",int_opt e.column]
  | Query f | Proof (Failure f) ->
      failed op (Safe.kind_name f.kind) f.message ["errors",`List [`Assoc (failure_fields f)]]
  | Proof Invalid -> failed op "invalid_evidence" "Invalid evidence record" []
  | Proof Incompatible -> failed op "incompatible" "Incompatible evidence version" []
  | Proof Different_request -> failed op "different_request" "Evidence is for a different request" []
  | Proof Limit -> failed op "resource_limit" "Evidence exceeds its allowance" []
  | Diagnostics [] -> stopped op Worker_failed

exception Refused of Embedding.error
exception Protocol of string * string
let get = function Ok v->v | Error e->raise (Refused e)
let reject message=raise (Protocol ("syntactic",message))
let object_fields allowed = function
  | `Assoc pairs ->
      List.fold_left (fun found (k,v) ->
          if not (List.mem k allowed) || List.mem_assoc k found then
            reject "Unexpected or duplicate field";
          (k,v)::found) [] pairs
  | _ -> reject "Expected an object"
let field name pairs=match List.assoc_opt name pairs with
  | Some value->value | None->reject ("Missing "^name)
let string = function
  | `String s when String.is_valid_utf_8 s -> s
  | _ -> reject "Expected a UTF-8 string"
let text name pairs=string (field name pairs)
let list limit f = function
  | `List xs when List.length xs<=limit -> List.map f xs
  | `List _ -> raise (Protocol ("resource_limit","Too many elements"))
  | _ -> reject "Expected an array"

let mapping obj =
  let m=object_fields ["key";"columns"] obj in
  let column item =
    let p=object_fields ["field";"term";"relation";"sign"] item in
    let target=match List.assoc_opt "term" p,List.assoc_opt "relation" p,List.assoc_opt "sign" p with
      | Some t,None,None -> D.Flag (string t)
      | None,Some r,Some (`String "positive") -> Link (string r,Positive)
      | None,Some r,Some (`String "negative") -> Link (string r,Negative)
      | _ -> reject "Expected a term or a relation and sign" in
    text "field" p,target in
  D.{key=text "key" m;columns=list (Limits.import_fields-1) column (field "columns" m)}

let edit obj =
  let p=object_fields ["action";"line";"text"] obj in
  match text "action" p,List.assoc_opt "line" p,List.assoc_opt "text" p with
  | "add",None,Some s -> Session.Add (string s)
  | "replace",Some (`Int n),Some s -> Replace (n,string s)
  | "retract",Some (`Int n),None -> Retract n
  | _ -> reject "Expected an add, replace or retract edit"

let cell (c:D.cell)=`Assoc ["field",`String c.field;"line",int_opt c.line;"column",int_opt c.column]
let origin (o:D.origin)=
  `Assoc ["premise",`Int o.premise;"label",`String o.label;"record",`Int o.record;
          "key",`String o.key;"subject",cell o.subject;"value",cell o.value]
let info s =
  ["snapshot",`String (E.snapshot s);"records",`Int (E.records s);
   "premises",`Int (List.length (Runtime.premises (Session.runtime (E.session s))));
   "origins",`List (List.map origin (E.origins s))]
let answer (r:Support.report) =
  ["goal",`String r.query;"work",`Int r.work] @
  Support_view.sides r.result @ Support_view.proof r.evidence

let operations=["compile";"import";"edit";"inspect";"ask";"evidence";"replay";"close"]
let execute op current pairs =
  let success ?(change=Keep) fields=to_string (envelope op true fields),change in
  let publish s=success ~change:(Replace (Some s)) (info s) in
  let fields extra=object_fields ("cmd"::"op"::extra) (`Assoc pairs) in
  if op="negotiate" then (
    let p=fields ["versions"] in
    let Embedding.V1=get (Embedding.negotiate (list 32 string (field "versions" p))) in
    success ["version",`String E.version;"operations",strings operations])
  else (
    if text "version" pairs<>E.version then raise (Refused Incompatible);
    if op="compile" then
      publish (get (E.compile (text "program" (fields ["version";"program"]))))
    else
      let extra=match op with
        | "inspect" | "close" -> []
        | "import" -> ["format";"label";"mapping";"contents"]
        | "edit" -> ["edit"]
        | "ask" | "evidence" -> ["goal";"rules";"max_work"]
        | "replay" -> ["goal";"rules";"max_work";"proof"]
        | _ -> reject "Unknown embedding operation" in
      let p=fields ("version"::"snapshot"::extra) in
      let id=text "snapshot" p in
      let s=match current with
        | Some s when E.snapshot s=id -> s
        | None -> raise (Protocol ("no_session","Compile a base first"))
        | Some _ -> raise (Refused Stale_snapshot) in
      match op with
      | "inspect" -> success (info s)
      | "close" -> success ~change:(Replace None) []
      | "edit" -> publish (get (E.edit s (edit (field "edit" p))))
      | "import" ->
          let format=match text "format" p with
            | "csv" -> E.Csv | "json" -> Json | _ -> reject "Expected csv or json" in
          publish (get (E.load s {format;label=text "label" p;mapping=mapping (field "mapping" p);
                                  contents=text "contents" p}))
      | _ ->
          let goal=text "goal" p in
          let rules=match List.assoc_opt "rules" p with
            | None -> []
            | Some rs ->
                let rule obj =
                  let f=object_fields ["head";"body"] obj in
                  Rule_syntax.{head=text "head" f;
                               body=list Limits.argument_premises string (field "body" f)} in
                list Limits.argument_premises rule rs in
          let max_work=match List.assoc_opt "max_work" p with
            | None->Limits.work | Some (`Int n)->n | _->reject "Expected integer max_work" in
          let report r=success (info s @ answer (get r)) in
          match op with
          | "ask" -> report (E.ask ~max_work ~rules s goal)
          | "replay" ->
              let proof=object_fields ["snapshot";"record"] (field "proof" p) in
              report (E.replay ~max_work ~rules s goal
                  {snapshot=text "snapshot" proof;record=text "record" proof})
          | _ ->
              let saved=get (E.evidence ~max_work ~rules s goal) in
              let proof=`Assoc ["snapshot",`String saved.snapshot;"record",`String saved.record] in
              (* Guarantee that the compact replay request can come back
                 through the same capped input channel. *)
              let replay=`Assoc (("op",`String "replay")::("proof",proof)::List.remove_assoc "op" p) in
              (try ignore (to_string ~max_bytes:Limits.request_bytes replay)
               with Output_limit -> raise (Protocol ("resource_limit","Replay request exceeds 1 MiB")));
              success ["snapshot",`String id;"proof",proof])

let handle current line fields =
  let op=match List.assoc_opt "op" fields with
    | Some (`String op) when List.mem op ("negotiate"::operations) -> op
    | _ -> "unknown" in
  let options,pairs=List.partition (fun (name,_) -> name="timeout_ms") fields in
  let compute () =
    try
      (match Json_input.check ~depth:Limits.request_depth line with
       | Ok () -> () | Error _ -> reject "Expected strict JSON");
      execute op current pairs
    with
    | Refused e -> failure op e
    | Protocol (kind,message) -> failed op kind message []
    | Output_limit -> failed op "resource_limit" output_message []
    | _ -> stopped op Worker_failed in
  try match options with
    | [] -> compute ()
    | [_,`Int timeout_ms] ->
        (match Process_control.run ~timeout_ms compute with
         | Ok result->result | Error e->stopped op e)
    | _ -> stopped op Invalid_limit
  with _ -> stopped op Worker_failed
