/* OCaml 4.14's Unix.openfile lacks openat and O_NOFOLLOW. Pin each
   directory before opening the next, including the final component. */
#include <caml/mlvalues.h>
#include <caml/unixsupport.h>
#include <fcntl.h>
#include <sys/stat.h>
#include <errno.h>
#ifndef _WIN32
#include <unistd.h>
#endif

/* The caller may select a symlink to a directory as the trusted root.
   Require a directory at open time, before any device could be opened. */
CAMLprim value logibra_open_root(value path)
{
#if defined(O_DIRECTORY)
  caml_unix_check_path(path, "open");
  int fd = open(String_val(path),
                O_RDONLY | O_DIRECTORY | O_NONBLOCK | O_CLOEXEC | O_NOCTTY);
  if (fd < 0) uerror("open", path);
  return Val_int(fd);
#else
  unix_error(ENOSYS, "open", path);
#endif
}

/* Some regular files supply bytes beyond st_size. Inspect the next
   byte without advancing a descriptor lent to Source_file.read_utf8. */
CAMLprim value logibra_at_eof(value descriptor)
{
#ifndef _WIN32
  int fd = Int_val(descriptor);
  off_t position = lseek(fd, 0, SEEK_CUR);
  if (position == (off_t)-1) uerror("lseek", Nothing);
  char byte;
  ssize_t count = pread(fd, &byte, 1, position);
  if (count < 0) uerror("pread", Nothing);
  return Val_bool(count == 0);
#else
  unix_error(ENOSYS, "pread", Nothing);
#endif
}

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
