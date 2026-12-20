(* Complete enumeration of the fixed vocabulary. No anonymous witness is
   exported as a name. Consistency is checked even for an empty catalog. *)
open Binary_form
open Answer_policy
type binding = (string * Atomic.atom) list
type row = { values:binding; goal:Binary.source; answer:(model,Binary_tableau.proof) answer }
type result = Conflict of Binary_tableau.proof | Rows of model * row list
type report = { profile:string; premises:Binary.source list; query:Relation_query.t; result:result }

let ( let* ) = Result.bind
let find ?(limit=Derive.default_max_work) ~premises ~query () =
  let* ps,()=Statements.inputs_with Binary.parse (fun ~where:_ _ -> Ok ()) premises query in
  if limit<=0 then Error (Safe.resource_failure "No binary work available") else
  let b=Derive.create_work_budget ~limit:(min limit Derive.default_max_work) () in
  let claims=List.map (fun p -> p.Binary.claim) ps in
  let available = List.fold_left (fun n p -> n-String.length p.Binary.text)
      Safe.max_argument_bytes ps |> min Safe.max_source_bytes in
  let* vocab=Safe.guard (fun () -> vocabulary b claims) in
  let* pattern=Relation_query.parse_in
      ~has_relation:(fun (v,n) -> n=2 && List.mem v vocab.verbs)
      ~has_name:(fun a -> List.mem a vocab.names) query in
  let exception Expanded of string in
  let* outcome = Safe.guard (fun () ->
    try
      let check vocab claims =
        let evidence=Binary_tableau.solve b vocab claims in
        if not (Binary_tableau.verify b vocab claims evidence) then
          failwith "Binary binding failed replay";
        evidence in
      let result = match check vocab claims with
        | Closed p -> Conflict p
        | Model base ->
            let rec enumerate acc rev = function
              | v::vs ->
                  List.fold_left (fun acc key ->
                      Derive.consume_work b 32;
                      enumerate acc ((v,key)::rev) vs) acc vocab.names
              | [] ->
                  let values=List.rev rev in
                  let text=Relation_query.substitute b pattern (fun v -> List.assoc v values) in
                  if String.length text>available then
                    raise (Expanded "Ground substitution exceeds the source or argument byte limit");
                  let goal=Result.get_ok (Binary.parse ~where:"query" text) in
                  (* Enforce the same ground input bounds as Binary.verify,
                     including terms introduced by the substitution. *)
                  let ground=goal.claim::claims in
                  let complete=vocabulary b ground in
                  let positive=check complete (deny goal.claim::claims) in
                  let negative=check complete ground in
                  {values;goal;answer=Compared {base;positive;negative}}::acc in
            Rows (base,List.rev (enumerate [] [] pattern.variables))
      in Ok {profile;premises=ps;query=pattern;result}
    with Expanded message -> Error (Safe.resource_failure ~where:"query" message)) in
  outcome
