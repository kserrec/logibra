/* OCaml 4.14's Unix.gettimeofday follows wall-clock adjustments. */
#include <caml/mlvalues.h>
#include <caml/alloc.h>
#include <caml/unixsupport.h>
#include <errno.h>
#include <time.h>
#ifndef _WIN32
#include <poll.h>
#endif

/* select rejects pipes numbered FD_SETSIZE or higher. Wait on just
   this private descriptor and let the parent recheck on interruption.
   Calls are capped at ten milliseconds by the supervisor. */
CAMLprim value logibra_pipe_ready(value fd, value milliseconds)
{
#ifndef _WIN32
  struct pollfd f = { .fd = Int_val(fd), .events = POLLIN };
  int ready = poll(&f, 1, Int_val(milliseconds));
  if (ready < 0 && errno == EINTR) return Val_false;
  if (ready < 0) uerror("poll", Nothing);
  return Val_bool(ready > 0);
#else
  unix_error(ENOSYS, "poll", Nothing);
#endif
}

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
