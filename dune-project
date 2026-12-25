(lang dune 3.6)

(name logibra)
(version 1.0.0)

(authors "Kyle Serrecchia <kserrec@gmail.com>")
(maintainers "Kyle Serrecchia <kserrec@gmail.com>")
(license MIT)
(homepage https://github.com/kserrec/logibra)
(bug_reports https://github.com/kserrec/logibra/issues)
(source
 (github kserrec/logibra))

(generate_opam_files true)

(package
 (name logibra)
 (synopsis "A proof-producing logic programming language based on term logic (TFL)")
 (depends
  (ocaml
   (and
    (>= 4.14.5)
    (< 5.0)))
  dune
  (qcheck-core :with-test)
  yojson
  ;; Incremental SHA-256 over the exact project inputs and compiler sources.
  (digestif (>= 1.4.2))
  ;; The retained translation client is historical development code, not an
  ;; installed Term Logibra runtime. Keep its network/TLS graph behind [with-test] so
  ;; a normal [tfl] installation has no network stack.
  (lwt :with-test)
  (cohttp-lwt-unix (and :with-test (>= 6.3.0)))
  ;; Security floors for transitive development dependencies (OSEC-2026-16/32).
  (cohttp (and :with-test (>= 6.3.0)))
  (asn1-combinators (and :with-test (>= 0.4.0)))
  (tls-lwt :with-test)
  ;; TLS reaches these packages transitively. Keep the fixed security release
  ;; in the development solver contract; releases are available in the
  ;; official opam index.
  (mirage-crypto (and :with-test (>= 2.4.0)))
  (mirage-crypto-rng (and :with-test (>= 2.4.0)))
  (mirage-crypto-pk (and :with-test (>= 2.4.0)))
  (mirage-crypto-ec (and :with-test (>= 2.4.0)))))
