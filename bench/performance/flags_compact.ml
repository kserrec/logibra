  (* Only generated or successfully reconstructed origins enter classify.
     Slot zero belongs to the conclusion. Premise positions start at one. *)
  let used=Bytes.make (List.length ctx.required) '0' in
  let index=function Conclusion->0 | Premise i->i in
  let has_premise=ref false in
  let mark flag =
    let i=index flag in
    if i<>0 then has_premise:=true;
    Bytes.set used i '1' in
  let mem f=Bytes.get used (index f)='1' in
  List.iter (fun ((p,_),(q,_)) ->
      pay b 32;
      mark q; mark p) tips;
