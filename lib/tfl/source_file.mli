(** Total, bounded loading of one regular UTF-8 [.tfl] source file. *)

type failure_kind =
  | File
  | Lexical
  | Syntactic
  | Name_resolution
  | Outside_fragment
  | Incomplete_search
  | Resource_limit
  | Internal

type diagnostic = {
  kind : failure_kind;
  message : string;
  path : string;
  line : int option;
  column : int option;
  span : Source.span option;
  source_line : string option;
}

type statement = {
  path : string;
  line : int;
  column : int;
  source : string;
  source_line : string;
  span : Source.span;
  proposition : Runtime.proposition;
}

type loaded

val kind_name : failure_kind -> string
val safe_kind : Safe.failure_kind -> failure_kind

(** Read a regular file from a caller-owned descriptor. Advance by at
    most the smaller of the remaining allowance and the program byte cap.
    At that limit, check for an extra byte without advancing the cursor. *)
val read_bytes : limit:int -> string -> Unix.file_descr -> (string, diagnostic) result

(** As [read_bytes], with UTF-8 validation and located text diagnostics. *)
val read_utf8 : limit:int -> string -> Unix.file_descr -> (string, diagnostic) result

(** Read one regular UTF-8 file within the program byte limit, without
    interpreting it as a program. The caller selects the file format. *)
val read_text : string -> (string, diagnostic) result

val load : string -> (loaded, diagnostic list) result

(** Validate in-memory UTF-8 source using the file limits. The path is
    only a label and is never opened. *)
val compile : path:string -> string -> (loaded, diagnostic list) result

val path : loaded -> string
val source : loaded -> string
val runtime : loaded -> Runtime.program
val statements : loaded -> statement list

(** Synchronization hooks for deterministic filesystem-boundary regression
    tests. This module is not a stable production API. *)
module For_testing : sig
  val load :
    ?after_stat:(unit -> unit) ->
    ?after_open:(Unix.file_descr -> unit) ->
    string ->
    (loaded, diagnostic list) result
end
