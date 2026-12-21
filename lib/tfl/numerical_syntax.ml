(* Counted dyads and their interpretation on one supplied model. The
   value is a separate field, so a quantity level is never read as one. *)
open Ast
let ( let* ) = Result.bind
let pay = Derive.consume_work

let profile = "numerical-terms-0.1"

(* Sums of 1,024 admitted values stay far below max_int on 64 bits. *)
let max_value = 1_000_000_000_000

type statement = Count of { value:int; body:string; denied:bool }
let count ?(denied=false) value body = Count {value;body;denied}

type cls = Class of string
type literal = { cls:cls; positive:bool }
type side = At_least | At_most

(* The number of things in both classes. Conversion and obversion leave
   this intersection unchanged, so the pair is stored in sorted order. *)
type claim = { side:side; value:int; left:literal; right:literal }
type source = { id:int; written:statement; span:Source.span; claim:claim }
type argument = { profile:string; premises:source list; goal:source }

type region = { classes:string list; size:int }
type evaluation = { argument:argument; premises_hold:bool list; goal_holds:bool }

let complement l = {l with positive=not l.positive}
let claim side value a b =
  let left,right=if compare a b<=0 then a,b else b,a in
  {side;value;left;right}

let deny c = match c.side with
  | At_most -> {c with side=At_least;value=c.value+1}
  | At_least -> {c with side=At_most;value=c.value-1}

let body = function Count c -> c.body

let rec literal = function
  | Neg t -> complement (literal t)
  | Atom {name;singular=false} when not (Infer.is_proterm_name name) ->
      {cls=Class name;positive=true}
  | _ -> Infer.engine_error "Counts require general classes or their complements"

let interpret (Count c) (p:prop) =
  Infer.validate_prop p;
  if p.subject.level<>0 || p.predicate.level<>0 then
    Infer.engine_error "A quantity level is not a count";
  let s=literal p.subject.term and t=literal p.predicate.term in
  let t=if p.predicate.sign=Plus then t else complement t in
  let claim=match p.subject.sign with
    | Wild -> Infer.engine_error "A counted subject needs + or −"
    | Minus -> claim At_most c.value s (complement t)
    | Plus ->
        if c.value=0 then
          Infer.engine_error "At least zero is true of every class. Use a value of 1 or more";
        claim At_least c.value s t in
  if c.denied then deny claim else claim

let parse b ~where written =
  let s=body written in
  let* {Source.value=prop;range}=Safe.parse_located ~where s in
  Safe.guard ~where (fun () ->
      pay b (128 + 4 * String.length s);
      let (Count {value;_})=written in
      if value<0 then Infer.engine_error "A count cannot be negative";
      if value>max_value then
        Safe.refuse_limit (Printf.sprintf "A count cannot exceed %d" max_value);
      written,Source.span_of_range s range,interpret written prop)
  |> Result.map_error (Safe.locate s range)

let prepare b ~premises ~goal =
  let* ps,q=Statements.read_inputs ~bytes:(fun s -> String.length (body s))
      ~overflow:"Numerical argument exceeds one MiB" (parse b) (parse b) premises goal in
  let source id (written,span,claim)={id;written;span;claim} in
  Ok {profile;premises=List.mapi (fun i p -> source (i+1) p) ps;goal=source 0 q}

let run ?(max_work=Derive.default_max_work) ~premises ~goal f =
  if max_work<=0 then Error (Safe.resource_failure "No numerical work available")
  else Safe.guard ~where:"numerical" (fun () ->
      let b=Derive.create_work_budget ~limit:(min max_work Derive.default_max_work) () in
      let* a=prepare b ~premises ~goal in
      Ok (f b a)) |> Result.join

let compile ?max_work ~premises ~goal () = run ?max_work ~premises ~goal (fun _ a -> a)

(* A model lists how many things have exactly the given classes. Anything
   unlisted is empty. Counting reads the regions directly. No rule of the
   proof system is used here. *)
module Names = Set.Make(String)
let region_limit = 1024

let index b a regions =
  let known=List.fold_left (fun set s ->
      List.fold_left (fun set {cls=Class name;_} ->
          pay b (16 + String.length name); Names.add name set) set [s.claim.left;s.claim.right])
      Names.empty (a.goal :: a.premises) in
  if List.compare_length_with regions region_limit>0 then
    Safe.refuse_limit (Printf.sprintf "A model cannot exceed %d regions" region_limit);
  let module Regions=Set.Make(Names) in
  let _,regions=List.fold_left (fun (seen,rows) r ->
      if r.size<0 then Infer.engine_error "A region size cannot be negative";
      if r.size>max_value then
        Safe.refuse_limit (Printf.sprintf "A region cannot exceed %d" max_value);
      let names=List.fold_left (fun set name ->
          pay b (16 + String.length name);
          if not (Names.mem name known) then
            Infer.engine_error "A region names a class outside the argument";
          if Names.mem name set then Infer.engine_error "Repeated class in a region";
          Names.add name set) Names.empty r.classes in
      pay b (16 + 8 * Names.cardinal names);
      if Regions.mem names seen then Infer.engine_error "Repeated region";
      Regions.add names seen,(names,r.size)::rows) (Regions.empty,[]) regions in
  regions

let holds b regions s =
  let mem names l =
    let {cls=Class name;positive}=l in
    pay b (4 + String.length name);
    Names.mem name names=positive in
  let c=s.claim in
  let total=List.fold_left (fun n (names,size) ->
      if mem names c.left && mem names c.right then n+size else n) 0 regions in
  match c.side with At_least -> total>=c.value | At_most -> total<=c.value

let evaluate ?max_work ~model ~premises ~goal () =
  run ?max_work ~premises ~goal (fun b argument ->
      let regions=index b argument model in
      {argument;premises_hold=List.map (holds b regions) argument.premises;
       goal_holds=holds b regions argument.goal})
