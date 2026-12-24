/* Inspect the worker itself without leaving an orphan in the test runner. */
#include <caml/mlvalues.h>
#ifdef __linux__
#include <signal.h>
#include <sys/prctl.h>
#endif

CAMLprim value logibra_test_parent_watch(value unit)
{
  (void)unit;
#ifdef __linux__
  int sig = 0;
  return Val_bool(prctl(PR_GET_PDEATHSIG, &sig, 0, 0, 0) == 0 && sig == SIGKILL);
#else
  /* Other POSIX systems rely on the worker timer alone. */
  return Val_true;
#endif
}
