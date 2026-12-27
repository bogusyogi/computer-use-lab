/* LD_PRELOAD fault injector for the store of one device process. EMULATED faults, not real hardware.
 * CU_FAULT_MATCH  only files whose path contains this are touched.
 * CU_FAULT_CTL    file read at every write and sync: "fsync_eio", "fsync_lies", "erofs", "torn N" or "cutat N".
 * CU_FAULT_COUNT  one line is appended here for every fault actually applied, so a run can prove that it happened.
 * SIGUSR2         emulated power cut: every byte written since the last real sync is undone, then SIGKILL.
 * Not modelled: directory entries, reordering inside a write, controller caches, firmware. */
#define _GNU_SOURCE
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#define MAX 20000
static struct undo { char path[256]; off_t at, size; size_t len; unsigned char *old; } log_[MAX];
static int n_, torn_;
static void count(const char *what) {
  const char *p = getenv("CU_FAULT_COUNT");
  if (!p) return;
  int fd = open(p, O_WRONLY | O_APPEND | O_CREAT, 0600);
  if (fd < 0) return;
  if (write(fd, what, strlen(what)) < 0) {}
  close(fd);
}
static pthread_mutex_t lock_ = PTHREAD_MUTEX_INITIALIZER;
static ssize_t (*real_pwrite)(int, const void *, size_t, off_t);
static int (*real_fsync)(int), (*real_fdatasync)(int), (*real_ftruncate)(int, off_t);
static int path_of(int fd, char *out, size_t cap) {
  char link[64];
  snprintf(link, sizeof link, "/proc/self/fd/%d", fd);
  ssize_t k = readlink(link, out, cap - 1);
  if (k < 0) return 0;
  out[k] = 0;
  const char *m = getenv("CU_FAULT_MATCH");
  return m && strstr(out, m) && !strstr(out, "-shm") && !strstr(out, ".lock");
}
static void mode(char *out, size_t cap) {
  out[0] = 0;
  const char *p = getenv("CU_FAULT_CTL");
  if (!p) return;
  int fd = open(p, O_RDONLY);
  if (fd < 0) return;
  ssize_t k = read(fd, out, cap - 1);
  out[k < 0 ? 0 : k] = 0;
  close(fd);
}
static void cut(int sig) {
  count("cut\n");
  for (int i = n_ - 1; i >= 0; i--) {
    int fd = open(log_[i].path, O_WRONLY);
    if (fd < 0) continue;
    if (log_[i].len) real_pwrite(fd, log_[i].old, log_[i].len, log_[i].at);
    real_ftruncate(fd, log_[i].size);
    close(fd);
    count("undone\n");
  }
  kill(getpid(), SIGKILL);
}
__attribute__((constructor)) static void start(void) {
  real_pwrite = dlsym(RTLD_NEXT, "pwrite64");
  real_fsync = dlsym(RTLD_NEXT, "fsync");
  real_fdatasync = dlsym(RTLD_NEXT, "fdatasync");
  real_ftruncate = dlsym(RTLD_NEXT, "ftruncate64");
  signal(SIGUSR2, cut);
}
static void remember(const char *path, int fd, off_t at, size_t len) {
  struct stat s;
  if (n_ == MAX) { count("overflow\n"); return; }
  if (fstat(fd, &s)) return;
  struct undo *u = &log_[n_];
  snprintf(u->path, sizeof u->path, "%s", path);
  u->at = at;
  u->size = s.st_size;
  u->len = at < s.st_size ? (size_t)(s.st_size - at) < len ? (size_t)(s.st_size - at) : len : 0;
  u->old = u->len ? malloc(u->len) : NULL;
  if (u->len) {
    int r = open(path, O_RDONLY);
    if (r >= 0) { if (pread(r, u->old, u->len, at) != (ssize_t)u->len) u->len = 0; close(r); }
  }
  n_++;
}
ssize_t pwrite64(int fd, const void *buf, size_t len, off_t at) {
  char path[256], m[64];
  if (!path_of(fd, path, sizeof path)) return real_pwrite(fd, buf, len, at);
  pthread_mutex_lock(&lock_);
  mode(m, sizeof m);
  if (!strncmp(m, "torn ", 5) && ++torn_ == atoi(m + 5)) { /* half of this write reaches the file, then the process dies */
    real_pwrite(fd, buf, len / 2, at);
    count("torn\n");
    kill(getpid(), SIGKILL);
  }
  if (!strncmp(m, "erofs", 5)) { pthread_mutex_unlock(&lock_); count("erofs\n"); errno = EROFS; return -1; } /* a volume that turned read-only */
  remember(path, fd, at, len);
  ssize_t r = real_pwrite(fd, buf, len, at);
  if (!strncmp(m, "cutat ", 6) && ++torn_ == atoi(m + 6)) cut(0); /* power goes right after this write, before any sync */
  pthread_mutex_unlock(&lock_);
  return r;
}
ssize_t pwrite(int fd, const void *buf, size_t len, off_t at) { return pwrite64(fd, buf, len, at); }
static int sync_(int fd, int (*real)(int)) {
  char path[256], m[64];
  if (!path_of(fd, path, sizeof path)) return real(fd);
  mode(m, sizeof m);
  if (!strncmp(m, "fsync_eio", 9)) { count("eio\n"); errno = EIO; return -1; }
  if (!strncmp(m, "fsync_lies", 10)) { count("skipped_sync\n"); return 0; } /* reports success and keeps nothing */
  int r = real(fd);
  if (!r) { /* these bytes are now durable */
    pthread_mutex_lock(&lock_);
    int k = 0;
    for (int i = 0; i < n_; i++)
      if (strcmp(log_[i].path, path)) log_[k++] = log_[i]; else free(log_[i].old);
    n_ = k;
    pthread_mutex_unlock(&lock_);
  }
  return r;
}
int fsync(int fd) { return sync_(fd, real_fsync); }
int fdatasync(int fd) { return sync_(fd, real_fdatasync); }
