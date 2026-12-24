/* OCaml 4.14's Unix.gettimeofday follows wall-clock adjustments. */
#include <caml/mlvalues.h>
#include <caml/alloc.h>
#include <caml/unixsupport.h>
#include <errno.h>
#include <time.h>
#ifndef _WIN32
#include <poll.h>
#include <unistd.h>
#endif
#ifdef __linux__
#include <sys/prctl.h>
#include <signal.h>
#endif

/* Linux can also stop the worker immediately when its supervisor
   disappears. Check the parent after arming to cover death during fork.
   A private interval timer bounds the worker on all supported systems. */
CAMLprim value logibra_watch_parent(value parent)
{
#ifdef __linux__
  if (prctl(PR_SET_PDEATHSIG, SIGKILL, 0, 0, 0) != 0)
    uerror("prctl", Nothing);
#endif
#ifndef _WIN32
  return Val_bool(getppid() == Long_val(parent));
#else
  unix_error(ENOSYS, "getppid", Nothing);
#endif
}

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
