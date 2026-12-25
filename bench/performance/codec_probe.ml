(* Term Logibra 41.6. All timed calls use the linked public API.
   Only the separate allocation and token controls use copies below. *)
module Raw = struct
(* READER *)
end

module Old = struct
  open Raw
(* ORIGINAL *)
end

module No_del = struct
  open Raw
(* NO DEL *)
end

module No_utf8 = struct
  open Raw
(* NO UTF8 *)
end

let strings () =
  let count=ref 0 and accepted=ref 0 in
  let parse read token =
    let s=Raw.input token in
    let result=try Some (read s) with Raw.Invalid -> None in
    result,s.pos in
  let check token =
    incr count;
    let result=parse Raw.read_string token in
    require (result=parse Old.read_string token) "changed string or position";
    if fst result<>None then incr accepted;
    result in
  let canonical s =
    let token=J.to_string (`String s) in
    require (check token=(Some s,String.length token)) "canonical" in
  let quote s="\"" ^ s ^ "\"" in
  for a=0 to 255 do
    let c=Char.chr a in
    let text=String.make 1 c in
    if a<128 then canonical text;
    ignore (check (quote text));
    for b=0 to 255 do
      ignore (check (quote (text ^ String.make 1 (Char.chr b))))
    done
  done;
  List.iter canonical ["";"空";"🦉";"é";"👋🏽";"a/b";"\226\128\168";"\244\143\191\191";"\\\"\127"];
  let invalid=[
    "\127"; "\192\128"; "\237\160\128"; "\240\128\128\128"; "\244\144\128\128";
    "\226\130"; "\128"; "\000"; "\\/"; "\\u0041"; "\\u00e9"; "\\uD83E\\uDD89";
    "\\u007F"; "\\u"; "\\ud800"; "\\udc00"; "\\"; "\\z"; "\\n\255"
  ] in
  List.iter (fun s -> require (fst (check (quote s))=None) "accepted invalid") invalid;
  List.iter (fun mutant ->
      require (List.exists (fun s -> fst (parse mutant (quote s))<>None) invalid) "surviving mutant")
    [No_del.read_string;No_utf8.read_string];
  List.iter (fun s ->
      let text=J.to_string (`String s) in
      for i=0 to String.length text-1 do
        require (fst (check (String.sub text 0 i))=None) "accepted prefix"
      done) ["é🦉";"a\"b\\c";"\000"];
  `Assoc ["tried",`Int !count;"parsed",`Int !accepted;"mutants",`Int 2;
          "invalid",`Int (List.length invalid)]

module Profile = struct
  (* Record position and value once. Repeat the same generated traversal
     with the results supplied, leaving all other readers in place. *)
  let mode=ref 0 and saved=ref [] and cursor=ref []
  module Evidence_json = struct
    include Raw
    let read_string s =
      if !mode=2 then (
        let (first,last,text)=List.hd !cursor in
        require (first=s.pos) "different token";
        cursor:=List.tl !cursor; s.pos<-last; text)
      else (
        let first=s.pos in
        let text=Raw.read_string s in
        if !mode=1 then saved:=(first,s.pos,text)::!saved;
        text)
  end
(* GENERATED *)
end

let allocation q wire =
  let open Profile in
  let s=Raw.input wire in
  Raw.expect s {|{"schema":|};
  require (Raw.read_string s=Evidence.schema) "schema";
  Raw.expect s {|,"source_id":|};
  let id=Raw.read_string s in
  Raw.expect s {|,"request":|};
  require (read_Evidence_data_request s=q) "request";
  Raw.expect s {|,"evidence":|};
  let start=s.pos in
  let parse flag =
    let input={s with pos=start; remaining=Raw.limits ()} in
    mode:=flag;
    let before=Gc.allocated_bytes () in
    let v=read_Evidence_data_evidence input in
    let bytes=int_of_float (Gc.allocated_bytes () -. before) in
    Raw.expect input "}";
    require (input.pos=String.length wire) "suffix";
    v,bytes in
  let expected,_=parse 1 in
  let v,total=parse 0 in
  cursor:=List.rev !saved;
  let copy,without=parse 2 in
  let proof=replay q wire in
  require (v=expected && v=copy && v=Evidence.evidence proof &&
           id=Evidence.source_id proof && !cursor=[]) "allocation control";
  let plain=List.fold_left (fun n (a,b,t) -> n+Bool.to_int (b-a=String.length t+2)) 0 !saved in
  `Assoc ["total",`Int total; "without",`Int without; "plain",`Int plain;
          "strings",`Int (List.length !saved)]

let finite () =
  let names=List.init 4 (fun i -> String.make 59800 (Char.chr (65+i))) in
  let members=List.concat_map (fun s -> List.init 32 (fun i -> (s,false),i)) names in
  let structure=Finite_structure.{size=32;owners=[];members;tuples=[]} in
  let f s=Scoped.Plain ("−Guard+" ^ s) in
  Finite_evaluate (structure,{goal=f (List.hd names);premises=List.map f (List.tl names)})

let produce () =
  match finite () with
  | Finite_evaluate (structure,{premises;goal}) as q ->
      (match Finite_structure.evaluate ~structure ~premises ~goal () with
       | Error f -> failwith f.message
       | Ok r ->
           require (r.premises_hold=[true;true;true] && r.goal_holds) "truth";
           print_string (record q (Finite_values r)))
  | _ -> assert false

let external_request () =
  match read_line () with
  | "finite" -> finite ()
  | "v1" -> Signed_ask {source="±Ada*+(+Reader−Staff)\n±Ben*−Reader\n±Cal*+Staff\n+Reader+Staff\n";
                         query="±Ada*+Reader"}
  | line -> request (J.from_string line)

let label = function
  | Ok v -> "accepted " ^ Evidence.source_id v
  | Error Evidence.Invalid -> "invalid"
  | Error Incompatible -> "schema"
  | Error Different_request -> "different"
  | Error Limit -> failwith "expected detailed error"
  | Error (Failure {kind=Resource_limit;message;_}) -> message
  | Error (Failure f) -> failwith f.message

let measure n q wire =
  let call ()=Evidence.replay_detailed ~expected:q wire in
  let retained () =
    Gc.full_major ();
    let before=(Gc.stat ()).live_words in
    let result=call () in
    Gc.full_major ();
    let live=(Gc.stat ()).live_words in
    ignore (Sys.opaque_identity (result,q,wire));
    live,8*(live-before),label result in
  let live,delta,expected=retained () in
  let result,cost=bench n "replay" call in
  let high=peak () in
  require (label result=expected) "outcome";
  Result.iter (fun v -> require (checked (Evidence.export v)=wire) "round trip") result;
  `Assoc ["outcome",`String expected;"batch",`Int n;"stages",`Assoc [cost];
          "live_words",`Int live;"delta_bytes",`Int delta;"peak_kib",`Int high]

let () =
  let output json=print_endline (J.to_string json) in
  match Sys.argv.(1) with
  | "finite" -> produce ()
  | "strings" -> output (strings ())
  | mode ->
      let q=external_request () in
      let wire=really_input_string stdin (int_of_string Sys.argv.(2)) in
      match mode with
      | "allocation" -> output (allocation q wire)
      | "sample" -> output (measure (int_of_string Sys.argv.(3)) q wire)
      | "check" ->
          let result=Evidence.replay_detailed ~max_work:(int_of_string Sys.argv.(3)) ~expected:q wire in
          Result.iter (fun v -> require (checked (Evidence.export v)=wire) "cross") result;
          output (`String (label result))
      | _ -> failwith "unknown mode"
