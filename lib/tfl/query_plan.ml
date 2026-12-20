open Ast
open Answer_policy

type condition =
  | Class of string
  | Relation of string
  | Equal of string * string
  | Different of string * string

type test =
  | Membership of string * Named_query.t
  | Edge of Relation_query.t
  | Identity of sign * string * string

let combine a b =
  match a,b with
  | Conflict,_ | _,Conflict -> Conflict
  | No,_ | _,No -> No
  | Open,_ | _,Open -> Open
  | Yes,Yes -> Yes

let hidden = String.starts_with ~prefix:"?_"
let failure where kind message =
  Error {Safe.kind; message; where=Some where; pos=None; end_pos=None;
         span=None; source_line=None}

let ( let* ) = Result.bind
module Names = Set.Make (String)

let compile b k conditions =
  let next = ref 0 in
  let anonymous () = incr next; "?_" ^ string_of_int !next in
  let rec loop index seen variables tests = function
    | [] when index=1 -> failure "query" Syntactic "Expected at least one condition"
    | [] -> Ok (List.rev variables,List.rev tests)
    | _ when index > Safe.max_program_propositions ->
        Error (Safe.resource_failure ~where:(Printf.sprintf "condition %d" index) "Too many conditions")
    | condition::rest ->
        let where = Printf.sprintf "condition %d" index in
        let cost s = min (String.length s) (Safe.max_program_bytes+1) in
        let bytes = match condition with
          | Class s | Relation s -> cost s
          | Equal (x,y) | Different (x,y) -> cost x + cost y
        in
        let* () = Safe.guard ~where (fun () -> Derive.consume_work b (512 + 16*bytes)) in
        let located result = Result.map_error (fun (f:Safe.failure) -> {f with where=Some where}) result in
        let* test, add = match condition with
          | Class s ->
              let* parsed = located (Named_query.parse_condition s) in
              let* t = located (Named_query.resolve (Ground_terms.vocabulary k) parsed) in
              let x = if t.variable="?_" then anonymous () else t.variable in
              Ok (Membership (x,t),[x])
          | Relation s ->
              let* t = located (Relation_query.parse ~anonymous k s) in
              Ok (Edge t,t.variables)
          | Equal (x,y) | Different (x,y) ->
              let bound x = not (hidden x) && Names.mem x seen in
              if not (bound x && bound y) then
                failure where Name_resolution "Use two previously bound visible variables"
              else
                let sign = match condition with Equal _ -> Plus | _ -> Minus in
                Ok (Identity (sign,x,y),[])
        in
        let seen,variables = List.fold_left (fun (seen,vars) x ->
            if Names.mem x seen then seen,vars else Names.add x seen,x::vars)
            (seen,variables) add in
        loop (index+1) seen variables (test::tests) rest
  in loop 1 Names.empty [] [] conditions

let ground b binding test =
  let term var =
    let name,singular = (List.assoc var binding : Object_catalog.entry).key in
    Derive.consume_work b (128 + String.length name);
    Atom {name;singular}
  in
  let print x predicate =
    Notation.print_proposition {subject=Infer.st Wild (term x);predicate}
  in
  match test with
  | Membership (x,t) ->
      Derive.consume_work b (128 + String.length t.source);
      print x t.predicate
  | Edge t -> Relation_query.ground b t binding
  | Identity (sign,x,y) -> print x (Infer.st sign (term y))
