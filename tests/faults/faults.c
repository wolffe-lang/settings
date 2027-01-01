/* Bad days for a program, on purpose. Loaded before the C library (LD_PRELOAD, or DYLD_INSERT_LIBRARIES on macOS), it counts the calls
 * that change a disk and does something at one of them. No part of settings: the rows build it and give it to a program.
 *
 *     SETTINGS_FAULT="CALL N WHAT [M]"
 *
 * CALL is a name below, or `any` for all of them. N is which one, from 1. WHAT is a number of <errno.h> to fail with, `kill` to end
 * the process before the call is made, `short` to let a write do only M bytes, `slow` to let this one wait M milliseconds first, or
 * `run` to let the shell do what SETTINGS_RUN says first, as another program would at that moment.
 * SETTINGS_COUNT names a file into which the names of all calls are written, one a line, in the order in which they were made. */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <unistd.h>
#ifdef __APPLE__
/* Calls from here are not replaced, so the real one is called by its name. */
#define REAL(name) name
#define NEW(name) bad_##name
#define TAKE(name) __attribute__((used)) static struct { const void *a, *b; } take_##name __attribute__((section("__DATA,__interpose"))) = {(const void *)bad_##name, (const void *)name};
#else
#include <dlfcn.h>
#define REAL(name) ((__typeof__(&name))dlsym(RTLD_NEXT, #name))
#define NEW(name) name
#define TAKE(name)
#endif

static int made;
static long shorter;

/* Whether this call is to fail, with errno set. */
static int fails(const char *name) {
    const char *list = getenv("SETTINGS_COUNT"), *say = getenv("SETTINGS_FAULT"), *run = getenv("SETTINGS_RUN");
    char call[32], what[32];
    int n = 0;
    long m = 0;
    shorter = -1;
    if (list) {
        int f = REAL(open)(list, O_WRONLY | O_APPEND);
        if (f >= 0) { dprintf(f, "%s\n", name); close(f); }
    }
    if (!say || sscanf(say, "%31s %d %31s %ld", call, &n, what, &m) < 3) return 0;
    if (strcmp(call, "any") && strcmp(call, name)) return 0;
    if (++made != n) return 0;
    if (!strcmp(what, "kill")) { kill(getpid(), SIGKILL); for (;;) pause(); }
    if (!strcmp(what, "short")) { shorter = m; return 0; }
    if (!strcmp(what, "slow")) { usleep(m * 1000); return 0; }
    if (!strcmp(what, "run")) {
        unsetenv("LD_PRELOAD");
        unsetenv("DYLD_INSERT_LIBRARIES");
        if (run && system(run)) _exit(99);
        return 0;
    }
    errno = atoi(what);
    return 1;
}

static int is_file(int f) { struct stat s; return !fstat(f, &s) && S_ISREG(s.st_mode); }

int NEW(mkdir)(const char *p, mode_t m) { return fails("mkdir") ? -1 : REAL(mkdir)(p, m); }
TAKE(mkdir)
int NEW(unlink)(const char *p) { return fails("unlink") ? -1 : REAL(unlink)(p); }
TAKE(unlink)
int NEW(rename)(const char *a, const char *b) { return fails("rename") ? -1 : REAL(rename)(a, b); }
TAKE(rename)
int NEW(fsync)(int f) { return fails("fsync") ? -1 : REAL(fsync)(f); }
TAKE(fsync)
int NEW(fchmod)(int f, mode_t m) { return fails("fchmod") ? -1 : REAL(fchmod)(f, m); }
TAKE(fchmod)
ssize_t NEW(write)(int f, const void *b, size_t n) {
    if (!is_file(f)) return REAL(write)(f, b, n);
    if (fails("write")) return -1;
    return REAL(write)(f, b, shorter >= 0 && (size_t)shorter < n ? (size_t)shorter : n);
}
TAKE(write)
#define OPENS(name)                                                                  \
    int NEW(name)(const char *p, int how, ...) {                                     \
        mode_t m = 0;                                                                \
        if (how & O_CREAT) {                                                         \
            va_list v;                                                               \
            va_start(v, how);                                                        \
            m = va_arg(v, int);                                                      \
            va_end(v);                                                               \
            if (fails("create")) return -1;                                          \
        }                                                                            \
        return REAL(name)(p, how, m);                                                \
    }                                                                                \
    TAKE(name)
OPENS(open)
#ifdef __APPLE__
int bad_fcntl(int f, int what, ...) {
    va_list v;
    va_start(v, what);
    void *a = va_arg(v, void *);
    va_end(v);
    if (what == F_FULLFSYNC && fails("fsync")) return -1;
    return fcntl(f, what, a);
}
TAKE(fcntl)
#else
OPENS(open64)
#endif
