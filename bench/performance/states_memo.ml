(* Private Step 43.3 trial. None denotes a known state. A miss must
   consult the original ordered index, including all comparison charges. *)
type entry = { key:int array; generation:int; charge:int }

let unseen b rhs sums ~search lookup =
  let m=Array.length rhs in
  if m>16 || List.compare_length_with sums 16<0 then
    fun state sum ->
      let v=successor b state sum in
      if lookup v then Some v else None
  else
    let vacant={key=[||];generation=(-1);charge=0} in
    let slots=Array.make 256 vacant and epoch=ref 0 in
    let scratch=ref (Array.make m 0) in
    fun state sum ->
      pay b (4+3*m);
      let v= !scratch in
      for i=0 to m-1 do v.(i)<-(state.(i)-sum.(i)) asr 1 done;
      let pos=Hashtbl.hash v land 255 in
      let item=slots.(pos) in
      if item.generation= !epoch && item.key=v then (
        pay b item.charge;
        None)
      else (
        let before=b.remaining in
        if lookup v then (
          (* The search tree now owns v and may have rebalanced.
             A verifier miss instead stops checking immediately. *)
          if search then (incr epoch; scratch:=Array.make m 0);
          Some v)
        else (
          slots.(pos)<-{key=v;generation= !epoch;charge=before-b.remaining};
          scratch:=Array.make m 0;
          None))
