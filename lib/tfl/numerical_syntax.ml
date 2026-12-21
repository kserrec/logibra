(* Counted dyads and their interpretation on one supplied model. The
   value is a separate field, so a quantity level is never read as one. *)
open Ast
let ( let* ) = Result.bind
let pay = Derive.consume_work

let profile = "numerical-terms-0.1"

let max_value = 1_000_000_000_000

(* A proof can use a line any number of times, so the number of premises
   does not bound a sum. The sum of two values up to this one still fits
   in 63 bits. *)
let max_bound = 1_000_000_000_000_000_000

type statement =
  | Count of { value:int; body:string; denied:bool }
  | Exactly of { value:int; body:string }
let count ?(denied=false) value body = Count {value;body;denied}
let exactly value body = Exactly {value;body}

(* An intersection is one class. Its parts are sorted, without repeats
   or nested intersections, so spelling order does not matter. *)
type cls = Class of string | Both of literal list
and literal = { cls:cls; positive:bool }
type side = At_least | At_most

(* The number of things in both classes. Conversion and obversion leave
   this intersection unchanged, so the pair is stored in sorted order. *)
type claim = { side:side; value:int; left:literal; right:literal }
type source = { id:int; written:statement; span:Source.span; claims:claim list }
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

let body = function Count {body;_} | Exactly {body;_} -> body

let rec weight l = match l.cls with
  | Class name -> 1 + String.length name
  | Both parts -> List.fold_left (fun n l -> n + weight l) 1 parts

let rec literal b = function
  | Neg t -> pay b 1; complement (literal b t)
  | Atom {name;singular=false} when not (Infer.is_proterm_name name) ->
      {cls=Class name;positive=true}
  | Compound parts ->
      let parts=List.concat_map (fun (s:signed_term) ->
          if s.sign=Wild || s.level<>0 then
            Infer.engine_error "An intersection needs + or − parts without levels";
          match literal b s.term with
          | {cls=Both parts;positive} when positive=(s.sign=Plus) -> parts
          | l -> [if s.sign=Plus then l else complement l]) parts in
      pay b (8 * List.fold_left (fun n l -> n + weight l) 0 parts);
      (match List.sort_uniq compare parts with
       | [l] -> l
       | parts -> {cls=Both parts;positive=true})
  | _ -> Infer.engine_error "Counts require general classes, intersections or complements"

(* An exact count asserts a minimum and a maximum of one intersection.
   At least zero says nothing, so an exact zero is only the maximum. *)
let interpret b written (p:prop) =
  Infer.validate_prop p;
  if p.subject.level<>0 || p.predicate.level<>0 then
    Infer.engine_error "A quantity level is not a count";
  let s=literal b p.subject.term and t=literal b p.predicate.term in
  let t=if p.predicate.sign=Plus then t else complement t in
  match written,p.subject.sign with
  | _,Wild -> Infer.engine_error "A counted subject needs + or −"
  | Exactly _,Minus -> Infer.engine_error "Write an exact count with a + subject"
  | Exactly {value=0;_},Plus -> [claim At_most 0 s t]
  | Exactly {value;_},Plus -> [claim At_least value s t;claim At_most value s t]
  | Count {value=0;_},Plus ->
      Infer.engine_error "At least zero is true of every class. Use a value of 1 or more"
  | Count {value;denied;_},sign ->
      let c=if sign=Minus then claim At_most value s (complement t)
        else claim At_least value s t in
      [if denied then deny c else c]

let parse b ~where written =
  let s=body written in
  let* {Source.value=prop;range}=Safe.parse_located ~where s in
  Safe.guard ~where (fun () ->
      pay b (128 + 4 * String.length s);
      let value=match written with Count {value;_} | Exactly {value;_} -> value in
      if value<0 then Infer.engine_error "A count cannot be negative";
      if value>max_value then
        Safe.refuse_limit (Printf.sprintf "A count cannot exceed %d" max_value);
      written,Source.span_of_range s range,interpret b written prop)
  |> Result.map_error (Safe.locate s range)

let prepare b ~premises ~goal =
  let* ps,q=Statements.read_inputs ~bytes:(fun s -> String.length (body s))
      ~overflow:"Numerical argument exceeds one MiB" (parse b) (parse b) premises goal in
  let source id (written,span,claims)={id;written;span;claims} in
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

(* Both claims of an exact count concern the same two classes. *)
let mentioned a =
  List.concat_map (fun s -> let c=List.hd s.claims in [c.left;c.right]) (a.premises @ [a.goal])

let index b a regions =
  let rec names set l = match l.cls with
    | Class name -> pay b (16 + String.length name); Names.add name set
    | Both parts -> List.fold_left names set parts in
  let known=List.fold_left names Names.empty (mentioned a) in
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
  let rec mem names l =
    let inside=match l.cls with
      | Class name -> pay b (4 + String.length name); Names.mem name names
      | Both parts -> pay b 4; List.for_all (mem names) parts in
    inside=l.positive in
  let c=List.hd s.claims in
  let total=List.fold_left (fun n (names,size) ->
      if mem names c.left && mem names c.right then n+size else n) 0 regions in
  List.for_all (fun c -> match c.side with
      | At_least -> total>=c.value | At_most -> total<=c.value) s.claims

let evaluate ?max_work ~model ~premises ~goal () =
  run ?max_work ~premises ~goal (fun b argument ->
      let regions=index b argument model in
      {argument;premises_hold=List.map (holds b regions) argument.premises;
       goal_holds=holds b regions argument.goal})
