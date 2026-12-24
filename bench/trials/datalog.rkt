#lang racket/base
(require datalog/ast datalog/eval datalog/parse datalog/runtime json racket/port)

;; Read only the two fixed Datalog workloads from the driver. Each evaluation
;; gets its own theory. Leave the meaning of missing tuples to the caller.
(define source (port->string (current-input-port)))
(define (solve)
  (parameterize ([current-theory (make-theory)])
    (for/list ([s (parse-program (open-input-string source))]
               #:do [(unless (or (assertion? s) (query? s))
                       (error 'trial "expected fact, rule or query"))
                     (define result (eval-statement s))]
               #:when (query? s))
      (for/list ([row result])
        (for/list ([term (literal-terms row)]) (symbol->string (constant-value term)))))))

(define answer (solve))
(define (sample)
  (define start (current-inexact-monotonic-milliseconds))
  (define batch (for/list ([i (in-range 20)]) (solve)))
  (define elapsed (- (current-inexact-monotonic-milliseconds) start))
  (unless (and (positive? elapsed) (andmap (lambda (result) (equal? result answer)) batch))
    (error 'trial "invalid sample"))
  (/ elapsed 20))

(write-json
 (if (equal? (current-command-line-arguments) #("batch"))
     (hasheq 'answer answer 'samples (for/list ([i (in-range 9)]) (sample)))
     (hasheq 'answer answer)))
(newline)
