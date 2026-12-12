"""
Minimal ctypes wrapper around CascLib (https://github.com/ladislav-zezula/CascLib).

Build CascLib as a shared library first (see forever/README.md); by default we
look for it in forever/deps/CascLib/build/libcasc.so, or $CASCLIB_PATH.

    with Casc('/path/to/wow_install') as c:
        data = c.read(775971)                       # by FileDataID
        data = c.read('world/maps/azeroth/azeroth.wdt')  # by name (needs listfile)
        for f in c.find('*', listfile='deps/listfile.csv'):
            print(f.file_data_id, f.name, f.size)
"""

import ctypes
import os
from ctypes import (POINTER, Structure, byref, c_bool, c_char, c_char_p,
                    c_int, c_uint32, c_uint64, c_ubyte, c_void_p)

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LIB = os.path.join(HERE, 'deps', 'CascLib', 'build', 'libcasc.so')

CASC_OPEN_BY_NAME = 0
CASC_OPEN_BY_FILEID = 3
CASC_LOCALE_ALL = 0xFFFFFFFF
CASC_LOCALE_ENUS = 0x00000002
CASC_INVALID_ID = 0xFFFFFFFF
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
MAX_PATH = 1024


class CASC_FIND_DATA(Structure):
    _fields_ = [
        ('szFileName', c_char * MAX_PATH),
        ('CKey', c_ubyte * 16),
        ('EKey', c_ubyte * 16),
        ('TagBitMask', c_uint64),
        ('FileSize', c_uint64),
        ('szPlainName', c_void_p),
        ('dwFileDataId', c_uint32),
        ('dwLocaleFlags', c_uint32),
        ('dwContentFlags', c_uint32),
        ('dwSpanCount', c_uint32),
        ('bFileAvailable', c_uint32),   # bitfield :1
        ('NameType', c_int),
    ]


class FoundFile:
    __slots__ = ('name', 'file_data_id', 'size', 'available', 'ckey', 'locale', 'content_flags')

    def __init__(self, fd):
        self.name = fd.szFileName.decode('utf-8', 'replace')
        fid = fd.dwFileDataId
        self.file_data_id = None if fid == CASC_INVALID_ID else fid
        self.size = fd.FileSize
        self.available = bool(fd.bFileAvailable & 1)
        self.ckey = bytes(fd.CKey).hex()
        self.locale = fd.dwLocaleFlags
        self.content_flags = fd.dwContentFlags

    def __repr__(self):
        return f'<FoundFile {self.file_data_id} {self.name} {self.size}>'


class CascError(Exception):
    pass


def _load(path=None):
    path = path or os.environ.get('CASCLIB_PATH') or DEFAULT_LIB
    lib = ctypes.CDLL(path)
    H = c_void_p
    sig = {
        'CascOpenStorage': ([c_char_p, c_uint32, POINTER(H)], c_bool),
        'CascOpenOnlineStorage': ([c_char_p, c_uint32, POINTER(H)], c_bool),
        'CascCloseStorage': ([H], c_bool),
        'CascOpenFile': ([H, c_void_p, c_uint32, c_uint32, POINTER(H)], c_bool),
        'CascGetFileSize64': ([H, POINTER(c_uint64)], c_bool),
        'CascReadFile': ([H, c_void_p, c_uint32, POINTER(c_uint32)], c_bool),
        'CascCloseFile': ([H], c_bool),
        'CascFindFirstFile': ([H, c_char_p, POINTER(CASC_FIND_DATA), c_char_p], H),
        'CascFindNextFile': ([H, POINTER(CASC_FIND_DATA)], c_bool),
        'CascFindClose': ([H], c_bool),
        'CascImportKeysFromFile': ([H, c_char_p], c_bool),
        'GetCascError': ([], c_uint32),
    }
    for name, (args, res) in sig.items():
        fn = getattr(lib, name)
        fn.argtypes = args
        fn.restype = res
    return lib


class Casc:
    def __init__(self, params, locale=CASC_LOCALE_ALL, lib=None, online=False):
        """params: path to the install root (the folder holding .build.info and Data/).
        Append '*product' to pick a product when .build.info lists several, e.g. '/wow*wow_classic'.

        With online=True, params is 'cache_dir*product*region' and files are fetched from
        Blizzard's CDN (and cached in cache_dir), e.g. 'work/cdn*wowf*us'."""
        self.lib = _load(lib)
        self.h = c_void_p()
        opener = self.lib.CascOpenOnlineStorage if online else self.lib.CascOpenStorage
        if not opener(params.encode(), locale, byref(self.h)):
            raise CascError(f'open storage {params!r} failed: error {self.lib.GetCascError()}')

    def close(self):
        if self.h:
            self.lib.CascCloseStorage(self.h)
            self.h = None

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()

    def import_keys(self, path):
        """Load TACT encryption keys ("KeyName Key" per line)."""
        return self.lib.CascImportKeysFromFile(self.h, path.encode())

    def read(self, file, locale=CASC_LOCALE_ALL):
        """Read a whole file, by FileDataID (int) or name (str). Returns bytes, or raises CascError."""
        hf = c_void_p()
        if isinstance(file, int):
            ok = self.lib.CascOpenFile(self.h, c_void_p(file), locale, CASC_OPEN_BY_FILEID, byref(hf))
        else:
            ok = self.lib.CascOpenFile(self.h, file.encode(), locale, CASC_OPEN_BY_NAME, byref(hf))
        if not ok:
            raise CascError(f'open {file!r}: error {self.lib.GetCascError()}')
        try:
            size = c_uint64()
            self.lib.CascGetFileSize64(hf, byref(size))
            buf = ctypes.create_string_buffer(size.value)
            got = c_uint32()
            if not self.lib.CascReadFile(hf, buf, size.value, byref(got)):
                raise CascError(f'read {file!r}: error {self.lib.GetCascError()}')
            if got.value != size.value:
                raise CascError(f'read {file!r}: short read {got.value}/{size.value} '
                                f'(encrypted or missing data? error {self.lib.GetCascError()})')
            return buf.raw
        finally:
            self.lib.CascCloseFile(hf)

    def try_read(self, file):
        try:
            return self.read(file)
        except CascError:
            return None

    def find(self, mask='*', listfile=None):
        fd = CASC_FIND_DATA()
        lf = listfile.encode() if listfile else None
        hfind = self.lib.CascFindFirstFile(self.h, mask.encode(), byref(fd), lf)
        if not hfind or hfind == INVALID_HANDLE_VALUE:
            return
        try:
            yield FoundFile(fd)
            while self.lib.CascFindNextFile(hfind, byref(fd)):
                yield FoundFile(fd)
        finally:
            self.lib.CascFindClose(hfind)
