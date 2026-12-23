(* A compiler rebuilt in another directory must identify itself identically.
   Use declared source inputs and tool versions, never a working tree,
   absolute pathname, executable image, timestamp or Git reference. *)
module Hash = Digestif.SHA256

let feed ctx s =
  Hash.feed_string (Hash.feed_string ctx (string_of_int (String.length s) ^ ":")) s

let () =
  let ctx = feed (Hash.init ()) Sys.ocaml_version in
  let ctx = feed (feed ctx Sys.argv.(1)) Sys.argv.(2) in
  (* Dune may spell a local dependency with an explicit ./ prefix. *)
  let relative path =
    if String.starts_with ~prefix:"./" path then String.sub path 2 (String.length path-2)
    else path in
  let sources = Array.sub Sys.argv 3 (Array.length Sys.argv - 3) |> Array.map relative in
  Array.sort String.compare sources;
  let digest = Array.fold_left (fun ctx path ->
      let contents = In_channel.with_open_bin path In_channel.input_all in
      feed (feed ctx path) contents) ctx sources in
  Printf.printf "let identity = %S\n" ("logibra-sha256:" ^ Hash.to_hex (Hash.get digest))
