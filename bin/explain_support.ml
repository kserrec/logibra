(* Choose among recorded support roots. Each application already cites
   particular parents, which must never be replaced by a cheaper sibling. *)
open Tfl
open Rule_syntax
open Support
open Explain_trace
module Ids = Set.Make(Int)

type path = { steps:Ids.t; premises:Ids.t; aliases:Ids.t; rules:Ids.t }
let empty = {steps=Ids.empty;premises=Ids.empty;aliases=Ids.empty;rules=Ids.empty}

let explain t (r:report) =
  let e=r.evidence in
  let steps=Array.of_list e.steps and rules=Array.of_list e.rules in
  let links=List.fold_left (fun m (x,v) -> Atomic.Atoms.add x v m)
      Atomic.Atoms.empty e.identities in
  let rec alias path x =
    charge t (64 + String.length (fst x));
    match (Atomic.Atoms.find x links).Support_identity.via with
    | None -> path
    | Some (_,id) when Ids.mem id path.aliases -> path
    | Some (parent,id) ->
        alias {path with aliases=Ids.add id path.aliases;
                        premises=Ids.add id path.premises} parent in
  let rec visit path = function
    | [] -> path
    | (key,id)::rest ->
        let step=steps.(id-1) in
        charge t (weight key + weight step.conclusion);
        let path=if key=step.conclusion then path else
            List.fold_left alias (List.fold_left alias path key.names) step.conclusion.names in
        if Ids.mem id path.steps then visit path rest else
        let path={path with steps=Ids.add id path.steps} in
        match step.reason with
        | Written p -> visit {path with premises=Ids.add p.id path.premises} rest
        | Reflexive _ -> visit path rest
        | Applied a ->
            charge t (32 * List.length a.parents);
            visit {path with rules=Ids.add a.rule_id path.rules} (List.rev_append a.parents rest) in
  let choose key roots =
    List.fold_left (fun best id ->
        let path=visit empty [key,id] in
        let cost=Ids.cardinal path.steps + Ids.cardinal path.aliases in
        match best with
        | Some (n,_,_) when n<=cost -> best
        | _ -> Some (cost,id,path)) None roots in
  let a=r.result in
  say t "%s  %s" r.query (name a.state);
  let side label key roots = match choose key roots with
    | None ->
        say t "%s  No derivation" label;
        `Assoc ["root",`Null;"alternatives",`Int 0]
    | Some (size,id,path) ->
        say t "%s  #%d chosen from %d recorded roots" label id (List.length roots);
        let premises=list (premise t)
            (List.filter (fun (o:Runtime.occurrence) -> Ids.mem o.id path.premises) e.inputs) in
        let rules=list (fun i ->
            let rule=rules.(i-1) in
            say t "Rule %d  %s  implies  %s" i (String.concat " and " rule.body) rule.head;
            `Assoc ["id",`Int i;"body",V.strings rule.body;"head",`String rule.head])
            (Ids.elements path.rules) in
        let steps=list (fun i ->
            let s=steps.(i-1) in
            (match s.reason with
             | Written o -> say t "#%d  %s  premise %d" i (print_key s.conclusion) o.id
             | Reflexive x -> say t "#%d  reflexivity of %s" i (atom x)
             | Applied app ->
                 say t "#%d  %s  rule %d  round %d  assignment %d  %s" i
                   (print_key s.conclusion) app.rule_id app.round app.assignment (V.show_binding app.binding);
                 List.iter (fun (k,parent) ->
                     say t "  Parent #%d  %s" parent (print_key k)) app.parents);
            V.step s) (Ids.elements path.steps) in
        let identities=list (fun (x,(link:Support_identity.link)) ->
            (match link.via with
             | Some (y,p) -> say t "  %s = %s by premise %d" (atom x) (atom y) p
             | None -> ());
            V.identity (x,link))
            (List.filter (fun (_, (l:Support_identity.link)) ->
                 match l.via with Some (_,p) -> Ids.mem p path.aliases | None -> false) e.identities) in
        `Assoc ["root",`Int id;"size",`Int size;"alternatives",`Int (List.length roots);
                "premises",premises;"rules",rules;"steps",steps;"identities",identities] in
  let support=side "Support" a.question a.support in
  let opposition=side "Opposition" (opposite a.question) a.opposition in
  let status=match a.state with
    | Supported_only -> Command_status.Success | Both -> Conflict
    | Opposed_only | Neither -> Non_entailment in
  let extra=match t.mode with
    | Why -> []
    | Why_not ->
        let reason,detail=match a.state with
          | Supported_only -> "established","Only the requested sign has support."
          | Opposed_only -> "contrary","Only the opposite sign has support."
          | Both -> "conflict","Both signs have support. Both derivations are retained."
          | Neither -> "open","Neither sign is derivable. Absence leaves the question open." in
        emit t detail;
        let suggestions=if a.state<>Neither then [] else
            suggestion t "Check for a missing fact or an applicable rule with this conclusion." in
        ("reason",`String reason)::suggestions in
  status,["profile",`String e.profile;"query",`String r.query;"question",V.key a.question;
          "state",`String (name a.state);"support",support;"opposition",opposition;"work",`Int r.work] @ extra
