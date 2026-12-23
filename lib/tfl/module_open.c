/* OCaml 4.14's Unix.openfile lacks openat and O_NOFOLLOW. Pin each
   directory before opening the next, including the final component. */
#include <caml/mlvalues.h>
#include <caml/unixsupport.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>

CAMLprim value logibra_open_child(value parent, value name, value directory)
{
#if defined(O_NOFOLLOW) && defined(O_DIRECTORY) && defined(AT_SYMLINK_NOFOLLOW)
  caml_unix_check_path(name, "openat");
  const char *child = String_val(name);
  int flags = O_RDONLY | O_NONBLOCK | O_CLOEXEC | O_NOFOLLOW | O_NOCTTY;
  if (Bool_val(directory)) {
    flags |= O_DIRECTORY;
  } else {
    /* Avoid even opening a known device or pipe. The caller also
       verifies the opened descriptor before reading any bytes. */
    struct stat st;
    if (fstatat(Int_val(parent), child, &st, AT_SYMLINK_NOFOLLOW) < 0)
      uerror("fstatat", name);
    if (!S_ISREG(st.st_mode))
      unix_error(EINVAL, "expected regular module file", name);
  }
  int fd = openat(Int_val(parent), child, flags);
  if (fd < 0) uerror("openat", name);
  return Val_int(fd);
#else
  unix_error(ENOSYS, "openat", name);
#endif
}
