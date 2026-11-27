/*
 * zynq_syscalls.c — Redirects newlib's fopen/fread/fwrite/... to the SD card (FatFs/xilffs)
 *
 * The Xilinx standalone BSP defines _open, _read, _write, _lseek, _close,
 * _fstat, _isatty and unlink as __weak__ symbols, so these versions replace
 * them without touching either the BSP or the Doom code.
 *
 *   fd 0,1,2  -> UART console (outbyte)
 *   fd >= 3   -> files on the SD card
 *
 * BSP requirement: xilffs library with use_lfn != 0 (Doom uses names such as
 * ".savegame/" and ".default.cfg" that do not fit in 8.3).
 */

#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <stdio.h>       /* SEEK_SET/CUR/END */

#include "ff.h"
#include "xil_printf.h"     /* outbyte() */

/* Compatibility: SDK 2018.x ships FatFs R0.11 (no FSIZE_t, no f_size);
 * Vitis ships FatFs R0.13+ (FF_DEFINED). */
#if !defined(FF_DEFINED)
typedef DWORD FSIZE_t;
#  ifndef f_size
#    define f_size(fp) ((fp)->fsize)
#  endif
#endif

#define MAX_FILES   8
#define FD_OFFSET   3
#define PATH_MAX_   256

static FATFS fatfs;
static FIL   files[MAX_FILES];
static int   file_used[MAX_FILES];

int zynq_fs_init(void)
{
    FRESULT r = f_mount(&fatfs, "0:/", 1);
    if (r != FR_OK) {
        xil_printf("f_mount error %d\r\n", (int)r);
        return -1;
    }
    return 0;
}

/* --- Helpers -------------------------------------------------------------- */

/* Normalises Doom-style paths: "./a/./b/" -> "a/b" ; "." -> "" */
static const char *norm_path(const char *in, char *out)
{
    size_t o = 0;
    const char *p = in;

    while (*p && o < PATH_MAX_ - 1) {
        if (p[0] == '.' && (p[1] == '/' || p[1] == '\\')) { p += 2; continue; }   /* "./"    */
        if (p[0] == '.' && p[1] == '\0' && (o == 0 || out[o - 1] == '/')) { p++; continue; } /* trailing "." */
        if (*p == '/' || *p == '\\') {
            if (o > 0 && out[o - 1] != '/') out[o++] = '/';                      /* no "//" */
            p++;
            continue;
        }
        while (*p && *p != '/' && *p != '\\' && o < PATH_MAX_ - 1)
            out[o++] = *p++;
    }
    while (o > 0 && out[o - 1] == '/') o--;                                      /* no trailing "/" */
    out[o] = '\0';
    return out;
}

static int fr_to_errno(FRESULT r)
{
    switch (r) {
    case FR_OK:                          return 0;
    case FR_NO_FILE: case FR_NO_PATH:
    case FR_INVALID_NAME:                return ENOENT;
    case FR_EXIST:                       return EEXIST;
    case FR_DENIED: case FR_WRITE_PROTECTED: return EACCES;
    case FR_TOO_MANY_OPEN_FILES:         return EMFILE;
    default:                             return EIO;
    }
}

static FIL *fd_to_fil(int fd)
{
    int i = fd - FD_OFFSET;
    if (i < 0 || i >= MAX_FILES || !file_used[i]) return NULL;
    return &files[i];
}

/* --- newlib syscalls ------------------------------------------------------ */

int _open(const char *path, int flags, int mode)
{
    (void)mode;
    char  buf[PATH_MAX_];
    const char *p = norm_path(path, buf);
    BYTE  fm;
    int   i;

    for (i = 0; i < MAX_FILES && file_used[i]; i++) { }
    if (i == MAX_FILES) { errno = EMFILE; return -1; }

    switch (flags & O_ACCMODE) {
    case O_WRONLY: fm = FA_WRITE; break;
    case O_RDWR:   fm = FA_READ | FA_WRITE; break;
    default:       fm = FA_READ; break;
    }
    if (flags & O_CREAT) {
        if (flags & O_EXCL)       fm |= FA_CREATE_NEW;
        else if (flags & O_TRUNC) fm |= FA_CREATE_ALWAYS;
        else                      fm |= FA_OPEN_ALWAYS;
    }

    FRESULT r = f_open(&files[i], p, fm);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }

    if ((flags & O_TRUNC) && !(flags & O_CREAT) && (fm & FA_WRITE))
        f_truncate(&files[i]);
    if (flags & O_APPEND)
        f_lseek(&files[i], f_size(&files[i]));

    file_used[i] = 1;
    return i + FD_OFFSET;
}

int _close(int fd)
{
    FIL *f = fd_to_fil(fd);
    if (!f) return (fd >= 0 && fd < FD_OFFSET) ? 0 : (errno = EBADF, -1);
    FRESULT r = f_close(f);
    file_used[fd - FD_OFFSET] = 0;
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return 0;
}

int _read(int fd, char *ptr, int len)
{
    FIL *f = fd_to_fil(fd);
    if (!f) return 0;                       /* stdin: no data (keys are read separately) */
    UINT br;
    FRESULT r = f_read(f, ptr, (UINT)len, &br);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return (int)br;
}

int _write(int fd, const char *ptr, int len)
{
    if (fd == 1 || fd == 2) {
        for (int i = 0; i < len; i++) {
            if (ptr[i] == '\n') outbyte('\r');
            outbyte(ptr[i]);
        }
        return len;
    }
    FIL *f = fd_to_fil(fd);
    if (!f) { errno = EBADF; return -1; }
    UINT bw;
    FRESULT r = f_write(f, ptr, (UINT)len, &bw);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return (int)bw;
}

off_t _lseek(int fd, off_t off, int whence)
{
    FIL *f = fd_to_fil(fd);
    if (!f) { errno = ESPIPE; return -1; }
    FSIZE_t base = 0;
    if (whence == SEEK_CUR)      base = f_tell(f);
    else if (whence == SEEK_END) base = f_size(f);
    FRESULT r = f_lseek(f, (FSIZE_t)(base + off));
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return (off_t)f_tell(f);
}

int _fstat(int fd, struct stat *st)
{
    memset(st, 0, sizeof(*st));
    if (fd >= 0 && fd < FD_OFFSET) { st->st_mode = S_IFCHR; return 0; }
    FIL *f = fd_to_fil(fd);
    if (!f) { errno = EBADF; return -1; }
    st->st_mode = S_IFREG | 0644;
    st->st_size = (off_t)f_size(f);
    st->st_blksize = 512;
    return 0;
}

int _isatty(int fd) { return (fd >= 0 && fd < FD_OFFSET); }

int _stat(const char *path, struct stat *st)
{
    char buf[PATH_MAX_];
    FILINFO fi;
    memset(&fi, 0, sizeof(fi));          /* R0.11: lfname must be NULL or valid */
    memset(st, 0, sizeof(*st));
    const char *p = norm_path(path, buf);
    if (p[0] == '\0') { st->st_mode = S_IFDIR; return 0; }   /* root */
    FRESULT r = f_stat(p, &fi);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    st->st_mode = (fi.fattrib & AM_DIR) ? (S_IFDIR | 0755) : (S_IFREG | 0644);
    st->st_size = (off_t)fi.fsize;
    return 0;
}

/* rename(): newlib may implement it with _rename or with _link + _unlink.
 * Both are covered: _link performs the actual rename and "absorbs" the
 * subsequent _unlink of the old name. */
static char renamed_from[PATH_MAX_];

int _rename(const char *oldp, const char *newp)
{
    char a[PATH_MAX_], b[PATH_MAX_];
    norm_path(oldp, a);
    norm_path(newp, b);
    f_unlink(b);                                  /* FatFs does not overwrite */
    FRESULT r = f_rename(a, b);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return 0;
}

int _link(const char *oldp, const char *newp)
{
    if (_rename(oldp, newp) != 0) return -1;
    norm_path(oldp, renamed_from);
    return 0;
}

int _unlink(const char *path)
{
    char buf[PATH_MAX_];
    const char *p = norm_path(path, buf);
    if (renamed_from[0] && strcmp(p, renamed_from) == 0) { renamed_from[0] = '\0'; return 0; }
    FRESULT r = f_unlink(p);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return 0;
}

int unlink(const char *path) { return _unlink(path); }

int mkdir(const char *path, mode_t mode)
{
    (void)mode;
    char buf[PATH_MAX_];
    const char *p = norm_path(path, buf);
    if (p[0] == '\0') return 0;                   /* "." = root, already exists */
    FRESULT r = f_mkdir(p);
    if (r != FR_OK) { errno = fr_to_errno(r); return -1; }
    return 0;
}
