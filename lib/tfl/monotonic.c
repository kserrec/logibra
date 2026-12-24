/* OCaml 4.14's Unix.gettimeofday follows wall-clock adjustments. */
#include <caml/mlvalues.h>
#include <caml/alloc.h>
#include <caml/unixsupport.h>
#include <errno.h>
#include <time.h>

CAMLprim value logibra_monotonic(value unit)
{
  (void)unit;
#if defined(CLOCK_MONOTONIC)
  struct timespec t;
  if (clock_gettime(CLOCK_MONOTONIC, &t) < 0) uerror("clock_gettime", Nothing);
  return caml_copy_double((double)t.tv_sec + (double)t.tv_nsec / 1e9);
#else
  unix_error(ENOSYS, "clock_gettime", Nothing);
#endif
}
