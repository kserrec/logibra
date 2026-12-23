(* Only the public evidence types are shared with the analyzer. *)
open Tfl.Relevance
open Harness

(* There are eight membership patterns over three classes. A domain
   is a nonempty subset of these patterns. For statements choose one
   valuation. Neither computation below uses the tableau algorithm. *)
let names=["S";"M";"P"]
let signed label (name,mask) =
  let s=if label then "["^name^"]" else name in
  ["+"^s,mask; "-"^s,255 lxor mask]

type item = {input:string; every:bool; bits:int; literals:int list}
let forms label =
  let atoms=List.combine names [170;204;240] in
  let literals=List.concat_map (signed label) atoms in
  let singles =
    if label then List.map (fun (input,bits) ->
        {input;bits;every=true;literals=[bits]}) literals
    else [] in
  let pairs=List.concat_map (fun (left,a) ->
      List.map (fun (right,b)->
          let every=left.[0]='-' in
          {input=left^right;every;literals=[a;b];bits=if every then a lor b else a land b})
        literals) literals in
  singles @ pairs

let population label rows =
  check (rows<>[] && (not label || List.length rows=1)) "empty or multi-valuation model";
  List.fold_left (fun set row ->
      let bit n i=if List.mem n row then 1 lsl i else 0 in
      let pattern=bit "S" 0 + bit "M" 1 + bit "P" 2 in
      set lor (1 lsl pattern)) 0 rows

(* Independent reference for the three-name generator. Represent each
   literal by its eight-bit truth table. Build chains backwards from
   the last split, before choosing a starting fact or a witness. Three
   names permit at most three splits: each nonterminal active literal
   needs a distinct name, or it has repeated or already closed. *)
let reference label premises goal =
  let opposite x = 255 lxor x in
  let roots = List.mapi (fun i f -> Premise (i+1),f.literals) premises @
              [Conclusion,List.map opposite goal.literals] in
  let entries (flag,lits) =
    List.mapi (fun i value -> (flag,if i=0 then Left else Right),value) lits in
  (* Bit zero is the valuation with every name false. Only a negative
     literal has that bit set. *)
  let split = function _,[l;_] -> l land 1 <> 0 | _ -> false in
  let branches,starts = List.partition split roots in
  let edges = List.concat_map (fun root -> match entries root with
      | [a;b] -> [a,b; b,a]
      | _ -> assert false) branches in
  let points =
    if label then [Valuation,List.concat_map entries starts]
    else List.map (fun root -> Witness (fst root),entries root) starts in
  let required = List.map fst roots in
  let indices pred = List.filter_map (function
      | Premise i as flag when pred flag -> Some i | _ -> None) required in
  let copies = indices (fun flag -> List.assoc flag roots=goal.literals) in
  let signs = List.concat_map snd roots in
  let balanced = List.sort compare signs=List.sort compare (List.map opposite signs) in
  let record point tips =
    let cited = List.concat_map (fun ((p,_),(q,_)) -> [p;q]) tips in
    let flags = List.filter (fun f -> List.mem f cited) required in
    let missing = indices (fun f -> not (List.mem f cited)) in
    let defects = List.filter_map (fun (bad,d) -> if bad then Some d else None) [
        copies<>[],Petition copies;
        List.length premises<2,Too_few_premises;
        not (List.mem Conclusion cited),Explosion;
        flags=[Conclusion],Verum_ad;
        missing<>[],Missing missing;
        List.exists (fun ((p,_),(q,_)) -> p=q) tips,Same_origin;
        not label && not balanced,Unbalanced_terms;
        not label && List.length starts<>1,Particular_count] in
    {point;tips;flags;defects=List.sort compare defects} in
  let found = ref [] in
  let join chain (point,facts) (((root,_),x) as seed) =
    let closes = function [] -> true | ((_,first),_)::_ -> first=opposite x in
    if closes chain then (
      let outputs = List.map snd chain in
      let active = seed::outputs in
      let rec possible prior = function
        | [] -> false
        | [_,last] -> not (List.mem last prior)
        | (_,v)::rest ->
            not (List.mem v prior || List.mem (opposite v) prior) &&
            possible (v::prior) rest in
      (* Both halves of the initial fact are live, even when equal.
         Regard its other half as prior only after choosing the seed. *)
      let own = List.filter_map (fun ((f,_),v) -> if f=root then Some v else None) facts in
      if chain=[] || (not (List.mem (opposite x) own) && possible own outputs) then
        let last = snd (List.hd (List.rev active)) in
        List.iter (fun (other,y) ->
            if last=opposite y then
              let ends = List.map (fun (a,_) -> fst a) chain @ [other] in
              found:=record point (List.map2 (fun (a,_) b -> a,b) active ends):: !found)
          (facts @ outputs)) in
  let rec prepend depth chain =
    List.iter (fun ((_,facts) as point) -> List.iter (join chain point) facts) points;
    if depth<List.length names then
      List.iter (fun ((_,(_,out)) as edge) ->
          match chain with
          | ((_,next),_)::_ when next<>opposite out -> ()
          | _ -> prepend (depth+1) (edge::chain)) edges in
  prepend 0 [];
  required,!found

let check_reference label premises goal r =
  let require ok reason =
    if not ok then failwith (String.concat ", " (List.map (fun f->f.input) premises) ^
                             " => " ^ goal.input ^ ": " ^ reason) in
  let counterexample row =
    let holds t=if t.every then row land t.bits=row else row land t.bits<>0 in
    List.for_all holds premises && not (holds goal) in
  let refuted=ref false in
  for i=1 to (if label then 8 else 255) do
    if counterexample (if label then 1 lsl (i-1) else i) then refuted:=true
  done;
  let proofs = match r.validity with
    | Valid p ->
        require (not !refuted) "proof despite a counterexample";
        p::r.alternatives
    | Countermodel rows ->
        require (!refuted && counterexample (population label rows)) "invalid countermodel";
        require (r.alternatives=[]) "proof attached to a countermodel";
        [] in
  let required,expected = reference label premises goal in
  let actual = List.map (fun p -> {p with defects=List.sort compare p.defects}) proofs in
  require (r.coverage=Complete) "incomplete small search";
  require (List.sort compare actual=List.sort compare expected) "different proof sets";
  let indexed = List.mapi (fun i p -> i+1,p) actual in
  let first pred = List.find_map (fun (i,p) -> if pred p then Some i else None) indexed in
  let verdict = match first (fun p->p.defects=[]) with
    | Some i -> Relevant i | None -> if expected=[] then Non_sequitur else Irrelevant in
  require (r.relevance=verdict) "wrong relevance or proof number";
  let usage flag = match first (fun p->List.mem flag p.flags) with
    | Some i -> flag,Used_in i | None -> flag,Unused in
  require (r.usage=(if expected=[] then [] else List.map usage required)) "wrong occurrence use"
