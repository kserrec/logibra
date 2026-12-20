(* The classical decision table in docs/database-answers.md. A failed check
   supplies no evidence. Never consult either side on an inconsistent base. *)

type obligation = Base | With_denial | With_query
type ('model, 'proof) check = Model of 'model | Closed of 'proof

type ('model, 'proof) answer =
  | Inconsistent of 'proof
  | Compared of {
      base : 'model;
      positive : ('model, 'proof) check;
      negative : ('model, 'proof) check;
    }

type verdict = Yes | No | Open | Conflict

let verdict = function
  | Inconsistent _ -> Conflict
  | Compared { positive; negative; _ } -> (
      match (positive, negative) with
      | Closed _, Model _ -> Yes
      | Model _, Closed _ -> No
      | Model _, Model _ -> Open
      | Closed _, Closed _ -> Conflict)

let decide check =
  let ( let* ) = Result.bind in
  let* base = check Base in
  match base with
  | Closed proof -> Ok (Inconsistent proof)
  | Model base ->
      let* positive = check With_denial in
      let* negative = check With_query in
      Ok (Compared { base; positive; negative })
