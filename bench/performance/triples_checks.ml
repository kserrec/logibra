(* Untimed controls. Verify each supplied proof without enumerating
   alternatives, then check the entire claimed report separately. *)
open Tfl
open Evidence_data
open Synthetic
module J = Yojson.Basic
open J.Util
let require b s = if not b then failwith s
let ok = function Ok x -> x | Error _ -> failwith "expected success"
let limit = Derive.default_max_work
let check j =
  let premises=member "premises" j |> to_list |> List.map to_string in
  let goal=member "goal" j |> to_string and profile=List.nth profiles (member "n" j |> to_int) in
  let ask max_work=derive ~profile ~max_work ~premises ~goal () in
  if Sys.argv.(1)="trace" then (
    match ask (member "cutoff" j |> to_int) with
    | Error {Safe.kind=Resource_limit;_} -> print_endline "limit"
    | _ -> failwith "expected refusal inside search")
  else
  let wire=read_line () in
  let r=ok (ask limit) in
  let req=Synthetic (profile,{premises;goal}) in
  let record=Synthetic_report r in
  let replay max_work=Evidence.replay ~max_work ~expected:req wire in
  let export e=ok (Evidence.export e) in
  let test bound f =
    List.iter (fun k -> match f k with
      | Error {Safe.kind=Resource_limit;_} when k<bound -> ()
      | Ok true when k>=bound -> ()
      | _ -> failwith "incorrect work boundary") [1;bound-1;bound;bound+1] in
  test r.work (fun k->Result.map ((=) r) (ask k));
  test r.work (fun max_work->verify ~profile ~max_work ~premises ~goal r);
  List.iter (fun k ->
      let same = function
        | Error Evidence.Limit when k<r.work -> ()
        | Ok e when k>=r.work && export e=wire -> ()
        | _ -> failwith "evidence boundary" in
      same (Evidence.check ~max_work:k req record); same (replay k))
    [1;r.work-1;r.work;r.work+1];
  let alone p max_work=verify_proof ~profile ~max_work ~premises ~goal r.argument p in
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
  let rejected=ref 0 in
  let reject p =
    require (not (ok (alone p limit))) "accepted damaged proof"; incr rejected in
  let cost=match r.outcome with
  | Not_derived -> `Null
  | Derived p ->
      reject {p with major=p.minor;minor=p.major};
      reject {p with minor=p.major};
      List.iter (fun n -> reject {p with major=n}) [min_int;-1;0;65;max_int];
      reject {p with substitution=Some p.minor};
      if p.substitution<>None then reject {p with substitution=None};
      reject {p with flags=List.tl p.flags};
      reject {p with flags=Relevance.Premise 65::p.flags};
      reject {p with participation=(if p.participation=Relevant then Untracked else Relevant)};
      reject {p with tips=List.tl p.tips};
      List.iteri (fun i t ->
          let wrong v=reject {p with tips=List.mapi (fun k x->if i=k then v else x) p.tips} in
          wrong {t with left=t.right};
          wrong {t with world=Common Relevance.Conclusion}) p.tips;
      if p.indices<>None then reject {p with indices=None};
      if p.vector<>[] then reject {p with vector=List.tl p.vector};
      proof_work p in
  let wrong profile premises goal =
    let other=Synthetic (profile,{premises;goal}) in
    require (Evidence.replay ~expected:other wire=Error Evidence.Different_request) "request" in
  wrong (if profile=Alpha then Nu else Alpha) premises goal;
  wrong profile (premises@["-X+Y"]) goal;
  wrong profile premises (goal^" ");
  for _=1 to member "damaged" j |> to_int do
    require (Evidence.replay ~expected:req (read_line ())=Error Evidence.Invalid) "mutation"
  done;
  require (ok (ask limit)=r && export (ok (replay limit))=wire) "recovery";
  print_endline (J.to_string (`Assoc ["work",`Int r.work;"proof_work",cost;
                                      "rejected",`Int !rejected]))

let () = check (J.from_string (read_line ()))
