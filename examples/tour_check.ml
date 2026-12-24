(* All examples use the public checker. Only --records writes full sources. *)
open Tfl

let records = ref false
let say line = if not !records then print_endline line
let require condition message = if not condition then failwith message
let ok = function
  | Ok value -> value
  | Error e -> failwith (Safe.kind_name e.Safe.kind ^ "  " ^ e.message)

let loaded = function
  | Ok value -> value
  | Error (d:Source_file.diagnostic) -> failwith (d.path ^ "  " ^ d.message)

let program name =
  let path = "examples/" ^ name ^ ".tfl" in
  match Source_file.load path with
  | Ok file -> Source_file.source file, Source_file.runtime file
  | Error (d::_) -> failwith (path ^ "  " ^ d.message)
  | Error [] -> failwith path

let checked = function
  | Ok value -> value
  | Error (Evidence.Failure e) -> failwith e.message
  | Error Invalid -> failwith "Invalid evidence"
  | Error Limit -> failwith "Evidence limit"
  | Error Incompatible -> failwith "Incompatible evidence"
  | Error Different_request -> failwith "Evidence for a different request"

let replay label request evidence expected =
  let record = checked (Evidence.check request evidence) in
  let json = checked (Evidence.export record) in
  let result = checked (Evidence.replay ~expected:request json) in
  let {Evidence.operation;outcome;_} = Evidence.summary result in
  if outcome <> expected then
    failwith (Printf.sprintf "%s (%s) expected %s, got %s" label operation expected outcome);
  if !records then print_endline json
  else Printf.printf "  %s  →  %s  [%s replayed]\n" label outcome operation

let refusal label kind reason = function
  | Error e when e.Safe.kind = kind && e.message = reason ->
      say ("  " ^ label ^ "  →  refused (" ^ Safe.kind_name kind ^ ")  " ^ reason)
  | Error e -> failwith (label ^ "  " ^ e.message)
  | Ok _ -> failwith ("Expected a refusal for " ^ label)
