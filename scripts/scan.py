"""Read-only allocated-space inventory. Writes JSON lines to standard output."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import stat


def emit(kind, **values):
    print(json.dumps(dict(kind=kind, **values), ensure_ascii=True))


if os.name == "nt":
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    disk_size = kernel.GetCompressedFileSizeW
    disk_size.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
    disk_size.restype = wintypes.DWORD


def allocated(path, info):
    if os.name != "nt":
        return info.st_blocks * 512
    high = wintypes.DWORD()
    ctypes.set_last_error(0)
    low = disk_size(str(path), ctypes.byref(high))
    if low == 0xffffffff and ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
    return high.value << 32 | low


def scan(root, threshold):
    folder_sizes = {}
    links = {}
    device = root.stat().st_dev
    counters = dict(files=0, directories=0, skipped=0, errors=0)

    def walk(folder):
        counters["directories"] += 1
        folder_sizes[folder] = 0
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    path = Path(entry.path)
                    try:
                        info = os.stat(path, follow_symlinks=False)
                        if (info.st_dev != device or stat.S_ISLNK(info.st_mode)
                                or getattr(info, "st_file_attributes", 0) & 1024):
                            counters["skipped"] += 1
                            continue
                        if stat.S_ISDIR(info.st_mode):
                            walk(path)
                        elif stat.S_ISREG(info.st_mode):
                            counters["files"] += 1
                            size = allocated(path, info)
                            if info.st_nlink <= 1:
                                folder_sizes[folder] += size
                            else:
                                key = (info.st_dev, info.st_ino)
                                owner, found, _, _ = links.get(key, (folder, 0, size, info.st_nlink))
                                owner = Path(os.path.commonpath((folder, owner)))
                                links[key] = (owner, found + 1, size, info.st_nlink)
                            if size >= threshold:
                                emit("file", path=str(path), allocated=size, logical=info.st_size,
                                     links=info.st_nlink, modified=info.st_mtime)
                    except OSError as error:
                        counters["errors"] += 1
                        emit("error", path=str(path), reason=str(error))
        except OSError as error:
            counters["errors"] += 1
            emit("error", path=str(folder), reason=str(error))

    walk(root)
    for owner, observed, size, expected in links.values():
        if observed == expected:
            folder_sizes[owner] += size
    for folder in reversed(folder_sizes):
        size = folder_sizes[folder]
        if folder != root:
            folder_sizes[folder.parent] += size
        if size >= threshold or folder == root:
            emit("directory", path=str(folder), exclusive=size)
    emit("summary", path=str(root), **counters)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--min-gib", type=float, default=1)
    args = parser.parse_args()
    if (args.min_gib < 0 or not args.root.is_dir() or args.root.is_symlink()
            or getattr(args.root.lstat(), "st_file_attributes", 0) & 1024):
        parser.error("expected a directory and a nonnegative threshold")
    scan(args.root.resolve(), args.min_gib * 2**30)
