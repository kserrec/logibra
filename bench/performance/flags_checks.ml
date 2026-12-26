(* Untimed controls. Verify each supplied proof without enumerating
   alternatives, then check the entire claimed report separately. *)
open Tfl
open Evidence_data
open Relevance
module J = Yojson.Basic
open J.Util
let require b s = if not b then failwith s
let ok = function Ok x -> x | Error _ -> failwith "expected success"
let limit = Derive.default_max_work
let proofs r = match r.validity with Valid p->p::r.alternatives | _->[]

let check j =
  let premises=member "premises" j |> to_list |> List.map to_string in
  let goal=member "goal" j |> to_string and max_proofs=member "n" j |> to_int in
  let wire=read_line () in
  let ask max_work=analyze ~max_proofs ~max_work ~premises ~goal () in
  let r=ok (ask limit) in
  let req=Relevance (max_proofs,{premises;goal}) in
  let record=Relevance_report r in
  let replay max_work=Evidence.replay ~max_work ~expected:req wire in
  let export e=ok (Evidence.export e) in
  let test bound f =
    List.iter (fun k -> match f k with
      | Error {Safe.kind=Resource_limit;_} when k<bound -> ()
      | Ok true when k>=bound -> ()
      | _ -> failwith "incorrect work boundary") [1;bound-1;bound;bound+1] in
  test r.work (fun k->Result.map ((=) r) (ask k));
  test r.work (fun max_work->verify ~max_work ~premises ~goal r);
  List.iter (fun k ->
      let same = function
        | Error Evidence.Limit when k<r.work -> ()
        | Ok e when k>=r.work && export e=wire -> ()
        | _ -> failwith "evidence boundary" in
      same (Evidence.check ~max_work:k req record); same (replay k))
    [1;r.work-1;r.work;r.work+1];
  let alone p max_work=verify_proof ~max_work ~premises ~goal r.argument p in
  let proof_work p =
    let rec minimum lo hi =
      if hi-lo=1 then hi else
      let mid=(hi+lo)/2 in
      match alone p mid with
      | Ok true -> minimum lo mid
      | Error {Safe.kind=Resource_limit;_} -> minimum mid hi
      | _ -> failwith "invalid genuine proof" in
    let n=minimum 0 r.work in
    test n (alone p); `Int n in
  let costs=List.map proof_work (proofs r) in
  let rejected=ref 0 in
  let reject p =
    require (not (ok (alone p limit))) "accepted damaged proof"; incr rejected in
  (match proofs r with
   | [] -> ()
   | p::_ ->
       reject {p with flags=List.tl p.flags};
       reject {p with flags=Premise 65::p.flags};
       reject {p with defects=Explosion::p.defects};
       if List.rev p.defects<>p.defects then reject {p with defects=List.rev p.defects};
       reject {p with tips=List.tl p.tips};
       let _,last=List.hd p.tips and rest=List.tl p.tips in
       List.iter (fun i -> reject {p with tips=((Premise i,Left),last)::rest})
         [min_int;-1;0;65;max_int];
       List.iteri (fun i (active,closed) ->
           let flip (f,s)=f,(if s=Left then Right else Left) in
           let wrong t = reject {p with tips=List.mapi (fun k x->if k=i then t else x) p.tips} in
           wrong (flip active,closed);
           wrong (active,(Premise 0,Left));
           if i+1<List.length p.tips then wrong (active,flip closed)) p.tips);
  let omitted=match r.coverage with
    | Partial when max_proofs<1024 ->
        let bigger=ok (analyze ~max_proofs:(max_proofs+1) ~premises ~goal ()) in
        let next=List.nth (proofs bigger) max_proofs in
        require (not (List.mem next (proofs r)) && ok (alone next limit)) "omitted proof";
        true
    | _ -> false in
  let other=Relevance ((if max_proofs=1 then 2 else 1),{premises;goal}) in
  require (Evidence.replay ~expected:other wire=Error Evidence.Different_request) "proof cap";
  let changed=Relevance (max_proofs,{premises;goal=goal^" "}) in
  require (Evidence.replay ~expected:changed wire=Error Evidence.Different_request) "goal";
  for _=1 to member "damaged" j |> to_int do
    require (Evidence.replay ~expected:req (read_line ())=Error Evidence.Invalid) "mutation"
  done;
  require (ok (ask limit)=r && export (ok (replay limit))=wire) "recovery";
  print_endline (J.to_string (`Assoc ["work",`Int r.work;"proof_work",`List costs;
    "rejected",`Int !rejected;"omitted",`Bool omitted]))

let () = check (J.from_string (read_line ()))
