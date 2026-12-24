(* One traversal supplies the human text and the structured trace. The
   account belongs to the whole explanation, including all binding rows. *)
open Tfl
open Answer_policy
open Runtime_json
module V = Support_view
module S = Runtime.Signed
module B = Binary_form
module T = Binary_tableau

type mode = Why | Why_not
let command = function Why -> "why" | Why_not -> "why-not"
type t = { mode:mode; budget:Derive.work_budget; mutable rev:string list }

let charge t n =
  if n>t.budget.remaining then
    Safe.refuse_limit ~where:"explanation" "Explanation traversal or display limit reached";
  Derive.consume_work t.budget n
let emit t text =
  charge t (128 + 6 * String.length text);
  t.rev <- text :: t.rev
let say t fmt = Printf.ksprintf (emit t) fmt
let atom = V.show_atom
let map f xs = List.rev (List.rev_map f xs)
let list = V.list

let premise t (p:Runtime.occurrence) =
  say t "Premise %d  line %d  %s" p.id p.span.start_pos.line p.text;
  occurrence_json p

let status = function
  | Yes -> Command_status.Success
  | No | Open -> Non_entailment
  | Conflict -> Conflict

(* Keep the entire decision tree. A single closing branch is insufficient.
   Signed tests visit the false subtree before the true subtree. *)
let signed_proof t names proof =
  let label id =
    if id=0 then "the assumption" else Printf.sprintf "premise %d" id in
  let point id =
    if id<=Array.length names then atom names.(id-1)
    else "witness for " ^ label (id-Array.length names-1) in
  let rec local = function
    | Signed_terms.Fails id -> say t "    Fails %s" (label id)
    | Cases (id,no,yes) ->
        say t "    Test %s, false then true" (atom names.(id-1));
        local no; local yes in
  let rec visit = function
    | Signed_terms.Impossible (id,reason) ->
        say t "  No assignment works at %s" (point id); local reason
    | Join (id,reason,branches) ->
        say t "  Check %s separately, then every possible merge" (point id);
        local reason;
        List.iter (fun (owner,child) ->
            say t "  Merge with %s" (point owner); visit child) branches in
  visit proof;
  signed_proof_json proof

let suggestion t text =
  say t "Suggestion only. %s" text;
  ["suggestions",`List [`Assoc ["kind",`String "suggestion";"text",`String text]]]

(* The positive check adds the denial, so a model on that side is
   a countermodel. The other check witnesses that the question is possible. *)
let question t proof model hint answer =
  let result=verdict answer in
  let verdict=Runtime.answer_verdict_name result in
  let reason,detail,fields = match answer with
    | Inconsistent tree ->
        "conflict","Inconsistent premises. Both directions are withheld.",
        (fun () -> ["base",proof tree])
    | Compared {positive;negative;_} ->
        let closed label = function
          | Model _ -> []
          | Closed tree ->
              say t "  Assume %s" (if label="positive" then "the denial" else "the question");
              [label,proof tree] in
        let reason,detail = match result with
          | Yes -> "established","The denial leads to a contradiction."
          | No -> "contrary","The question leads to a contradiction. Its denial follows."
          | Open -> "open","Neither side follows."
          | Conflict -> "conflict","Both directions close. No ordinary answer." in
        reason,detail,(fun () ->
            let a=closed "positive" positive in
            a @ closed "negative" negative) in
  say t "%s  %s" verdict detail;
  let evidence=fields () in
  let extra=match t.mode,answer with
    | Why_not,Compared {positive=Model against;negative;_} ->
        emit t "Countermodel. The premises hold and the question is false.";
        let counter=model against in
        let other=match negative with
          | Closed _ -> []
          | Model possible ->
              emit t "Another model. The premises hold and the question is true.";
              let example=model possible in
              ("model_for_question",example)::suggestion t hint in
        ("countermodel",counter)::other
    | _ -> [] in
  ["verdict",`String verdict;"reason",`String reason;"proof",`Assoc evidence] @ extra

let signed_model t names rows =
  say t "  %d points. Each row lists all true memberships in this model." (List.length rows);
  let index=ref 0 in
  list (fun row ->
      let labels=map (fun id ->
          let a=atom names.(id-1) in
          charge t (16 + String.length a); a) row in
      say t "  Point %d  %s" !index (if labels=[] then "(none)" else String.concat ", " labels);
      incr index;
      ids_json row) rows

let signed_answer t vocabulary (q:S.question) =
  say t "Question %s  Denial %s" q.question.tfl q.denial.tfl;
  let fields=question t (signed_proof t vocabulary) (signed_model t vocabulary)
      "Check for a premise linking the subject and the requested class." q.answer in
  `Assoc (["query",proposition_json q.question;"denial",proposition_json q.denial;
           "goal",occurrence_json q.goal] @ fields)

let signed_base t (r:_ S.report) =
  let premises=list (premise t) r.inputs in
  ["profile",`String r.profile;"premises",premises;
   "vocabulary",list atom_json r.vocabulary]

let signed t (r:S.question S.report) =
  let base=signed_base t r in
  let answer=signed_answer t (Array.of_list r.vocabulary) r.result in
  status (verdict r.result.answer),base @ ["work",`Int r.work;"answer",answer]

let find t (r:S.bindings) =
  let base=signed_base t r.base and names=Array.of_list r.base.vocabulary in
  let conflict=ref false in
  let consistency=match r.base.result with
    | Model _ -> `Assoc ["state",`String "consistent"]
    | Closed proof ->
        conflict:=true;
        emit t "Inconsistent premises. No ordinary binding follows.";
        `Assoc ["state",`String "inconsistent";"proof",signed_proof t names proof] in
  let variable=r.template.variable in
  let candidate (entry:Object_catalog.entry) =
    `Assoc ["variable",`String variable;"value",atom_json entry.key;
            "statement_id",`Int entry.first.statement_id;
            "span",source_span_json entry.first.span] in
  let rows=list (fun (row:S.binding) ->
      say t "Binding %s = %s  first mentioned on line %d" variable
        (atom row.candidate.key) row.candidate.first.span.start_pos.line;
      let q=row.evidence.result in
      if verdict q.answer=Conflict then conflict:=true;
      let answer=signed_answer t names q in
      `Assoc ["binding",candidate row.candidate;"answer",answer]) r.rows in
  let stop,unchecked=match r.coverage with
    | Complete -> None,[]
    | Partial {reason;unchecked} ->
        Some (match reason with Work_limit -> "work_limit" | Ground_size -> "ground_size"),unchecked in
  say t "%d bindings checked  %s" (List.length r.rows)
    (match stop with None -> "complete" | Some s -> "partial, " ^ s);
  (match t.mode,stop with
   | Why_not,Some _ -> emit t "The limit left these bindings undecided."
   | Why_not,None when r.rows=[] && not !conflict ->
       emit t "There are no named candidates. Enumeration checks only named objects."
   | _ -> ());
  let remaining=list (fun (c:Object_catalog.entry) ->
      say t "Unchecked %s = %s" variable (atom c.key); candidate c) unchecked in
  let status=if !conflict then Command_status.Conflict
    else if stop<>None then Incomplete_search else Success in
  status,base @ ["query",`String r.template.source;"variable",`String variable;
                 "consistency",consistency;"rows",rows;"complete",`Bool (stop=None);
                 "stop",option_json (fun s -> `String s) stop;"unchecked",remaining;
                 "work",`Int r.spent;"limit",`Int r.limit]

let verb (v:B.verb) =
  let base=atom (v.base,false) in if v.reverse then "inverse " ^ base else base
let rec term t value =
  charge t 32;
  let show text = charge t (String.length text); text in
  match value with
  | B.Member a -> show (atom a)
  | Not x -> show ("complement of " ^ term t x)
  | All xs -> show ("(" ^ String.concat " and " (map (term t) xs) ^ ")")
  | Diagonal v -> show (verb v ^ " to self")
  | Related (vs,every,x) ->
      let verbs=map (fun v -> show (verb v)) vs in
      show (String.concat " and " verbs ^ (if every then " every " else " some ") ^ term t x)

let fact = function
  | B.Class (a,i) ->
      Printf.sprintf "%s(%d)" (atom a) i,`Assoc ["class",atom_json a;"point",`Int i]
  | Edge (v,i,j) ->
      Printf.sprintf "%s(%d,%d)" (atom (v,false)) i j,
      `Assoc ["relation",`String v;"from",`Int i;"to",`Int j]

let scoped_model t (m:B.model) =
  say t "  %d points, numbered from zero. Only the listed facts hold in this model." m.size;
  let owners=list (fun (name,i) ->
      say t "  %s names point %d" (atom name) i;
      `Assoc ["name",atom_json name;"point",`Int i]) m.owners in
  let facts=list (fun f ->
      let description,value=fact f in say t "  %s" description; value) m.facts in
  `Assoc ["size",`Int m.size;"owners",owners;"facts",facts]

(* The preorder plus child counts recovers the branching topology without
   nesting the JSON stream as deeply as the tableau. *)
let tableau t proof =
  let serial=ref 0 in
  let rec walk parent acc tree =
    incr serial;
    let id= !serial in
    let prefix=if parent=0 then "Root" else Printf.sprintf "From %d" parent in
    let node fields= `Assoc (("id",`Int id)::("parent",`Int parent)::fields) in
    match tree with
    | T.Clash conflict ->
        let description,fields=match conflict with
          | Literal_clash f -> let text,value=fact f in text,["fact",value]
          | Opposed (i,test) ->
              let text=term t test in
              Printf.sprintf "%s at %d" text i,["test",`String text;"point",`Int i] in
        say t "  %d  %s  Both signs required for %s" id prefix description;
        node (("clash",`Bool true)::fields)::acc
    | T.Split (rule,children) ->
        let name,arg,detail=match rule with
          | Name a -> "name",atom_json a,"Assign " ^ atom a
          | Witness -> "witness",`Null,"Choose a witness"
          | Universal i -> "universal",`Int i,Printf.sprintf "Apply the universal at %d" i
          | Complement i -> "complement",`Int i,Printf.sprintf "Check alternatives at %d" i in
        let n=List.length children in
        say t "  %d  %s  %s  %d %s" id prefix detail n (if n=1 then "branch" else "branches");
        let entry=node ["split",`String name;"argument",arg;"children",`Int n] in
        List.fold_left (walk id) (entry::acc) children in
  `List (List.rev (walk 0 [] proof))

let scoped_source t label (s:Scoped.source) =
  let kind=match s.written with
    | Plain _ -> "plain" | Shared _ -> "shared" | Self _ -> "self"
    | Each {effect=Same _;_} -> "each-same" | Each _ -> "each-test" in
  let fields=Scoped.fields s.written in
  say t "%s  %s  %s" label kind
    (String.concat "  " (map (fun (k,v) -> k ^ " " ^ v) fields));
  (match s.written with
   | Each {effect=Same obj;_} | Shared obj ->
       say t "  The predicate relations marked %s' use the same object." obj.binder
   | _ -> ());
  `Assoc ["kind",`String kind;"fields",`Assoc (map (fun (k,v) -> k,`String v) fields);
          "spans",`Assoc (map (fun (k,v) -> k,source_span_json v) s.spans)]

let scoped t origins (r:Scoped.report) =
  let origins=Array.of_list origins in
  let index=ref 0 in
  let premises=list (fun source ->
      incr index;
      let occurrence=if !index<=Array.length origins then Some origins.(!index-1) else None in
      let label=match occurrence with
        | Some (o:Runtime.occurrence) -> Printf.sprintf "Premise %d  line %d" !index o.span.start_pos.line
        | None -> Printf.sprintf "Premise %d  supplied" !index in
      let input=scoped_source t label source in
      `Assoc ["id",`Int !index;"origin",option_json occurrence_json occurrence;"input",input]) r.premises in
  let goal=scoped_source t "Goal" r.goal in
  let hint=match r.goal.written with
    | Shared _ -> "Check whether the premises require the marked predicate relations to share an object."
    | _ -> "Check which premise would constrain the differing facts in these models." in
  let answer=question t (tableau t) (scoped_model t) hint r.answer in
  status (verdict r.answer),
  ["profile",`String r.profile;"premises",premises;"goal",goal;"answer",`Assoc answer]

let projection t origins (p:Scoped.projection) =
  let status,fields=scoped t origins p.argument in
  let binder=match p.argument.goal.written with Shared s -> s.binder | _ -> assert false in
  let rows=list (fun (r:Scoped.row) ->
      say t "Candidate for %s  %s" binder (atom r.key);
      let answer=question t (tableau t) (scoped_model t)
          "Check for a premise tying this name to the shared object." r.evidence in
      `Assoc ["value",atom_json r.key;"answer",`Assoc answer]) p.rows in
  let named=List.exists (fun (r:Scoped.row) -> verdict r.evidence=Yes) p.rows in
  if status=Success && not named then
    emit t "A shared object exists. No individual name is established for it.";
  status,fields @ ["binder",`String binder;"rows",rows;"named_witness",`Bool named]
