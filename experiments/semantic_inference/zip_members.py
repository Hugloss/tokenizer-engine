"""Read explicitly selected ZIP members from verified immutable archive bytes."""
from io import BytesIO
from zipfile import ZipFile


def read_members(archive, names, *, max_total_bytes):
    if type(archive) is not bytes:
        raise ValueError("immutable archive bytes required")
    if type(names) is not tuple or not names or any(
            type(name) is not str or not name for name in names):
        raise ValueError("explicit member names required")
    if len(set(names)) != len(names):
        raise ValueError("duplicate requested member")
    if type(max_total_bytes) is not int or max_total_bytes <= 0:
        raise ValueError("positive expansion budget required")
    with ZipFile(BytesIO(archive)) as source:
        entries = source.infolist()
        index = {entry.filename: entry for entry in entries}
        if len(index) != len(entries):
            raise ValueError("duplicate archive member")
        if any(name not in index or index[name].is_dir() for name in names):
            raise ValueError("missing or directory member")
        if sum(index[name].file_size for name in names) > max_total_bytes:
            raise ValueError("declared expansion exceeds budget")
        result = {}
        remaining = max_total_bytes
        for name in names:
            with source.open(index[name]) as member:
                data = member.read(min(remaining, index[name].file_size) + 1)
                if len(data) != index[name].file_size or len(data) > remaining:
                    raise ValueError("member size mismatch")
                result[name] = data
                remaining -= len(data)
        return result
