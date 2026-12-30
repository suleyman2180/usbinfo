"""Shared, read-only Linux storage helpers."""
import re
import psutil


def bytes_to_gib(value):
    return round(value / (1024 ** 3), 2)


def _unescape(field):
    return re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), field)


def mount_identity(part):
    """Return an exact mount identity, or None if absent/ambiguous.

    Do not infer a filesystem's identity from its block node's st_dev:
    e.g. a filesystem can span multiple devices.
    """
    matches = []
    try:
        with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as stream:
            for line in stream:
                left, separator, right = line.partition(" - ")
                fields, extra = left.split(), right.split()
                if not separator or len(fields) < 6 or len(extra) < 2:
                    continue
                if _unescape(fields[4]) == part.mountpoint:
                    matches.append((fields[0], fields[2], fields[3], extra[0], _unescape(extra[1])))
    except OSError:
        return None
    if len(matches) == 1 and matches[0][-1] == part.device:
        return matches[0]
    return None


def read_capacity(device_node):
    """Read only a stable exact mount, never the parent filesystem."""
    if not device_node:
        return None
    try:
        for part in psutil.disk_partitions(all=True):
            if part.device != device_node:
                continue
            before = mount_identity(part)
            if before is None:
                continue
            usage = psutil.disk_usage(part.mountpoint)
            if mount_identity(part) == before and part in psutil.disk_partitions(all=True):
                return part, usage
    except (OSError, RuntimeError):
        pass
    return None
