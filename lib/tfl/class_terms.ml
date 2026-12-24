(* General classes, their complements and intersections, shared by the
   quantity systems, with models that list the size of each region. *)
open Ast
let ( let* ) = Result.bind
let pay = Derive.consume_work

(* An intersection is one class. Its parts are sorted, without repeats
   or nested intersections, so spelling order does not matter. *)
type cls = Class of string | Both of literal list
and literal = { cls:cls; positive:bool }

let complement l = {l with positive=not l.positive}

let rec weight l = match l.cls with
  | Class name -> 1 + String.length name
  | Both parts -> List.fold_left (fun n l -> n + weight l) 1 parts

let parts l = match l with {cls=Both parts;positive=true} -> parts | _ -> []

(* Pay for a class while walking it and return its size. A supplied
   certificate can share or nest values without limit, so the size must
   never be computed first and charged afterwards. *)
let measure b l =
  let rec walk depth l =
    if depth>Safe.max_depth then Infer.engine_error "A class in the certificate is nested too deeply";
    match l.cls with
    | Class name -> let n=1+String.length name in pay b (8*n); n
    | Both parts -> pay b 8; List.fold_left (fun n l -> n+walk (depth+1) l) 1 parts in
  walk 0 l

(* Every member of the intersection is in the second class, because that
   is one of its parts or an intersection of some of them. *)
let includes whole part =
  let rec subset xs ys = match xs,ys with
    | [],_ -> true
    | _,[] -> false
    | x::xs',y::ys' ->
        let order=compare x y in
        if order=0 then subset xs' ys' else order>0 && subset xs ys' in
  match parts whole with
  | [] -> false
  | all -> List.mem part all || parts part<>[] && subset (parts part) all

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
  | _ -> Infer.engine_error "Expected general classes, intersections or complements"

(* Region and statement values. Region totals stay below 63 bits. *)
let max_value = 1_000_000_000_000
let region_limit = Limits.model_regions

type region = { classes:string list; size:int }
module Names = Set.Make(String)
module Regions = Set.Make(Names)

(* A model lists how many things have exactly the given classes. Anything
   unlisted is empty. *)
let index b literals regions =
  let rec names set l = match l.cls with
    | Class name -> pay b (16 + String.length name); Names.add name set
    | Both parts -> List.fold_left names set parts in
  let known=List.fold_left names Names.empty literals in
  if List.compare_length_with regions region_limit>0 then
    Safe.refuse_limit (Printf.sprintf "A model cannot exceed %d regions" region_limit);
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

(* How many things are in all the given classes. *)
let count_regions b regions literals =
  let rec mem names l =
    let inside=match l.cls with
      | Class name -> pay b (4 + String.length name); Names.mem name names
      | Both parts -> pay b 4; List.for_all (mem names) parts in
    inside=l.positive in
  List.fold_left (fun n (names,size) ->
      if List.for_all (mem names) literals then n+size else n) 0 regions

module Classes = Map.Make(struct type t=cls let compare=compare end)

(* Number classes and the parts of intersections in order of appearance.
   A complement differs in the last bit, so a search works on numbers. *)
let number b literals =
  let rec add map l =
    pay b (32 + 8 * weight l);
    if Classes.mem l.cls map then map
    else
      let map=Classes.add l.cls (2 * Classes.cardinal map) map in
      match l.cls with Class _ -> map | Both parts -> List.fold_left add map parts in
  let map=List.fold_left add Classes.empty literals in
  let names=Array.of_list (Classes.fold (fun cls i xs -> (i,cls)::xs) map []) in
  Array.sort (fun (i,_) (j,_) -> Int.compare i j) names;
  let code l=pay b (8 * weight l); Classes.find l.cls map + if l.positive then 0 else 1 in
  let literal i={cls=snd names.(i/2);positive=i land 1=0} in
  2 * Array.length names,code,literal

(* Pairs of a numbered intersection and a class that includes it. *)
let inclusions b size code literal =
  let whole=List.filter (fun i -> parts (literal i)<>[]) (List.init (size/2) (fun i -> 2*i)) in
  List.concat_map (fun i ->
      let l=literal i in
      List.map (fun p -> i,code p) (parts l) @
      List.filter_map (fun j ->
          let l'=literal j in
          pay b (weight l + weight l');
          if i<>j && includes l l' then Some (i,j) else None) whole) whole

(* Keep only the ancestors of the cited lines and number them again. The
   lines are complete and in order, starting at one. *)
let trim b ~number ~parents ~renumber lines roots =
  let table=Array.of_list lines in
  let used=Array.make (Array.length table+1) false in
  List.iter (fun i -> used.(i) <- true) roots;
  for i=Array.length table downto 1 do
    pay b 1;
    if used.(i) then List.iter (fun j -> used.(j) <- true) (parents table.(i-1))
  done;
  let rename=Array.make (Array.length table+1) 0 and next=ref 0 in
  let kept=List.filter_map (fun l ->
      let i=number l in
      if not used.(i) then None
      else (
        pay b 32;
        incr next; rename.(i) <- !next;
        Some (renumber (fun j -> rename.(j)) l))) lines in
  kept,fun i -> rename.(i)
