(* Shared process adapter. Keep raw terminal fields separate until the
   human command can escape them. All evidence references are numeric. *)
open Tfl
open Rule_syntax
open Support
open Runtime_json
module Q = Support_query
module I = Integrity

type view = {
  status:Command_status.t; lines:string list; fields:(string * Yojson.Safe.t) list
}
let list f xs = `List (List.rev (List.rev_map f xs))
let strings = list (fun s -> `String s)
let ids = list (fun i -> `Int i)
let binding xs = list (fun (x,k) -> `Assoc ["variable",`String x;"value",atom_json k]) xs
let show_atom (name,singular) = Notation.print_term (Atom {name;singular})
let show_binding xs =
  String.concat " " (List.map (fun (v,k) -> v^"="^show_atom k) xs)
let key k =
  let kind,base = match k.symbol with
    | Edge n -> "relation",`String n | Class n -> "class",`String n
    | Identity -> "identity",`Null in
  `Assoc ["kind",`String kind;"name",base;"positive",`Bool k.positive;
          "arguments",list atom_json k.names]

let step (s:step) =
  let origin = match s.reason with
    | Written o -> ["premise",`Int o.id]
    | Reflexive x -> ["reflexivity",atom_json x]
    | Applied r ->
        ["rule",`Int r.rule_id;"round",`Int r.round;"assignment",`Int r.assignment;
         "binding",binding r.binding;
         "parents",list (fun (k,i) -> `Assoc ["key",key k;"step",`Int i]) r.parents] in
  `Assoc (("id",`Int s.id)::("key",key s.conclusion)::origin)

let identity (x,(link:Support_identity.link)) =
  let via = option_json (fun (y,i) -> `Assoc ["parent",atom_json y;"premise",`Int i])
      link.via in
  `Assoc ["name",atom_json x;"representative",atom_json link.root;"via",via]

let proof (e:evidence) =
  ["profile",`String e.profile;"inputs",list occurrence_json e.inputs;
   "declarations",list declaration_json e.declarations;
   "rules",list (fun r -> `Assoc ["body",strings r.body;"head",`String r.head]) e.rules;
   "identities",list identity e.identities;"steps",list step e.steps]

let side reasons =
  `Assoc ["reason",`String (if reasons=[] then "no-derivation" else "derived");
          "steps",ids reasons]
let sides (a:answer) =
  ["question",key a.question;"state",`String (name a.state);
   "support",side a.support;"opposition",side a.opposition]
let checks xs = list (fun a -> `Assoc (sides a)) xs
let row (r:Q.row) =
  `Assoc ["index",`Int r.index;"binding",binding r.binding;"state",`String (name r.state);
          "checks",checks r.checks]
let group (g:Q.group) =
  `Assoc ["values",list atom_json g.values;"members",ids g.members;
          "state",`String (name g.state);"witnesses",ids g.witnesses;
          "opponents",ids g.opponents]

let references = function
  | [] -> "no derivation"
  | xs -> String.concat ", " (List.map (fun id -> "#"^string_of_int id) xs)
let explain (a:answer) =
  Printf.sprintf "%s  Support %s  Opposition %s"
    (name a.state) (references a.support) (references a.opposition)
let why (s:step) =
  let origin = match s.reason with
    | Written o -> Printf.sprintf "line %d  %s" o.span.start_pos.line o.text
    | Reflexive x -> "reflexivity of "^show_atom x
    | Applied r -> Printf.sprintf "rule %d  %s  from %s" r.rule_id
        (show_binding r.binding) (references (List.map snd r.parents)) in
  let fact = match s.reason with
    | Applied _ -> print_key s.conclusion ^ "  "
    | _ -> "" in
  Printf.sprintf "#%d  %s%s" s.id fact origin
let row_text (r:Q.row) =
  let condition i a = Printf.sprintf "Condition %d  %s" (i+1) (explain a) in
  Printf.sprintf "Row %d  %s  %s  %s" r.index (show_binding r.binding) (name r.state)
    (String.concat " | " (List.mapi condition r.checks))
let group_text (g:Q.group) =
  Printf.sprintf "Group (%s)  %s  rows %s"
    (String.concat ", " (List.map show_atom g.values)) (name g.state)
    (String.concat ", " (List.map string_of_int g.members))

let view status lines fields evidence work =
  let lines = List.rev_append (List.rev lines) (List.rev (List.rev_map why evidence.steps)) in
  {status;lines;fields=("work",`Int work)::fields @ proof evidence}
let direct (r:report) =
  let status = match r.result.state with
    | Supported_only -> Command_status.Success | Both -> Conflict
    | Opposed_only | Neither -> Non_entailment in
  view status [explain r.result] (("query",`String r.query)::sides r.result) r.evidence r.work
let selection (s:Q.selection) =
  let lines = List.rev_append (List.rev_map group_text s.groups) (List.rev (List.rev_map row_text s.rows)) in
  view Success ("Complete named selection"::lines)
    ["conditions",strings s.conditions;"columns",strings s.columns;
     "rows",list row s.rows;"groups",list group s.groups;"complete",`Bool true]
    s.evidence s.work

let integrity (r:I.report) =
  let status,result,next,detail = match r.coverage with
    | Complete ->
        let status,label = if r.violations=[] then Command_status.Success,"clear"
          else Command_status.Conflict,"violations" in
        status,label,`Null,[]
    | Incomplete s ->
        let next = `Assoc ["constraint",`Int s.constraint_id;"assignment",`Int s.assignment;
                           "reason",`Assoc (failure_fields s.reason)] in
        let note = Printf.sprintf "Unchecked from constraint %d, assignment %d  %s"
            s.constraint_id s.assignment s.reason.message in
        Command_status.Incomplete_search,"incomplete",next,[note] in
  let summary = Printf.sprintf "Integrity %s  checked %d of %d assignments  violations found %d"
      result r.checked r.total (List.length r.violations) in
  let violation (v:I.violation) =
    `Assoc ["constraint",`Int v.constraint_id;"row",row v.row] in
  let describe (v:I.violation) =
    Printf.sprintf "Violation of constraint %d  %s" v.constraint_id (row_text v.row) in
  view status (summary :: detail @ List.rev (List.rev_map describe r.violations))
    ["integrity",`String result;"constraints",list strings r.constraints;
     "complete",`Bool (r.coverage=Complete);"checked",`Int r.checked;"total",`Int r.total;
     "next",next;"violations",list violation r.violations] r.evidence r.work

module Decode (Input : sig val label : string end) = struct
  let bad message = reject ~kind:Syntactic (Input.label ^ " request") "" message
  let fields allowed = function
    | `Assoc pairs ->
        List.fold_left (fun found (k,v) ->
            if not (List.mem k allowed) || List.mem_assoc k found then
              bad ("Unexpected or duplicate " ^ Input.label ^ " field");
            (k,v)::found) [] pairs
    | _ -> bad ("Expected a " ^ Input.label ^ " request object")
  let string = function `String s -> s | _ -> bad "Expected a string"
  let array f = function
    | `List xs when List.length xs <= Safe.max_argument_premises -> List.map f xs
    | `List _ -> Safe.refuse_limit ("Too many " ^ Input.label ^ " fields")
    | _ -> bad "Expected an array"
  let field k pairs = match List.assoc_opt k pairs with
    | Some v -> v | None -> bad ("Missing "^k)
  let rule value =
    let p = fields ["head";"body"] value in
    {body=array string (field "body" p);head=string (field "head" p)}
end

module Support_fields = Decode (struct let label = "support" end)

type input = Program of Runtime.program | Session of Session.t

let request input (json:Yojson.Safe.t) =
  let open Support_fields in
  let program = match input with Program p -> p | Session s -> Session.runtime s in
  run (fun _ ->
      let p = match json with
        | `String _ -> ["goal",json]
        | _ -> fields ["goal";"rules";"conditions";"columns";"constraints";"max_work"] json in
      let rules = match List.assoc_opt "rules" p with
        | None -> [] | Some v -> array rule v in
      let max_work = match List.assoc_opt "max_work" p with
        | None -> Derive.default_max_work
        | Some (`Int n) when n>0 && n<=Derive.default_max_work -> n
        | _ -> bad "Expected max_work between 1 and 8000000" in
      let projection = List.mem_assoc "conditions" p || List.mem_assoc "columns" p in
      match List.assoc_opt "goal" p,List.assoc_opt "constraints" p,projection with
      | Some q,None,false ->
          direct (get (ask ~max_work ~rules program (string q)))
      | None,Some cs,false ->
          let constraints = array (array string) cs in
          integrity (get (match input with
              | Program p -> I.check ~max_work ~rules p constraints
              | Session s -> Session.integrity ~max_work ~rules s constraints))
      | None,None,true ->
          let conditions = array string (field "conditions" p) in
          let columns = array string (field "columns" p) in
          selection (get (Q.select ~max_work ~rules program conditions ~columns))
      | _ -> bad "Expected one support goal, selection or list of constraints")

let text input source =
  if String.length source > Safe.max_argument_bytes then
    Error (Safe.resource_failure "Support request exceeds one MiB")
  else if String.starts_with ~prefix:"{" (String.trim source) then
    match Runtime_json.parse source with
    | exception Runtime_json.Too_deep -> Error (Safe.resource_failure Runtime_json.depth_message)
    | json -> request input json
    | exception _ -> Error {Safe.kind=Syntactic;message="Expected a JSON support request";
          pos=None;end_pos=None;span=None;where=Some "support request";source_line=None}
  else request input (`String source)
