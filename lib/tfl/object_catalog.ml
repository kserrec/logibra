open Ast

type mention = { statement_id : int; span : Source.span }
type entry = { key : Atomic.atom; first : mention; later : mention list }

type t = {
  count : int;
  order_rev : Atomic.atom list;
  mentions_rev : mention list Atomic.Atoms.t;
}

let empty = { count = 0; order_rev = []; mentions_rev = Atomic.Atoms.empty }

let record catalog key span =
  let mention = { statement_id = catalog.count; span } in
  let order_rev, previous =
    match Atomic.Atoms.find_opt key catalog.mentions_rev with
    | Some mentions -> (catalog.order_rev, mentions)
    | None -> (key :: catalog.order_rev, [])
  in
  { catalog with order_rev;
    mentions_rev = Atomic.Atoms.add key (mention :: previous) catalog.mentions_rev }

let next_id catalog = catalog.count + 1
let advance catalog = { catalog with count = next_id catalog }
let declare catalog key span = record (advance catalog) key span

(* The parser preserves atom order and multiplicity, including through
   transparent parentheses. Use the syntax tree for roles, and advance
   over every name token, even when the role excludes it. Never match
   source substrings or re-tokenize printed canonical forms. *)
let add ?(on_relation = fun _ _ _ -> ()) catalog (entry : Program.program_entry) tokens =
  let current = ref (advance catalog) in
  let index = ref 0 in
  let rec next () =
    let token = tokens.(!index) in
    incr index;
    match token.Notation.kind with
    | Tok_name _ | Tok_eof -> token
    | _ -> next ()
  in
  let atom role name singular =
    let token = next () in
    match token.kind with
    | Tok_name key when key.text = name && key.singular = singular ->
        let span () =
          Source.within_line entry.span ~start_offset:token.pos ~end_offset:token.end_pos
        in
        (match role with
        | Individual when Infer.is_fixed_ref (Atom { name; singular }) ->
            current := record !current (name, singular) (span ())
        | Relation_head arity -> on_relation (name, singular) arity (span ())
        | Individual | Other -> ())
    | _ -> failwith "Catalog atom does not match the parsed token"
  in
  iter_prop_atoms atom entry.prop;
  if (next ()).kind <> Tok_eof then failwith "Catalog has unconsumed names";
  !current

let entries catalog =
  List.rev_map (fun key ->
      match List.rev (Atomic.Atoms.find key catalog.mentions_rev) with
      | first :: later -> { key; first; later }
      | [] -> assert false)
    catalog.order_rev
