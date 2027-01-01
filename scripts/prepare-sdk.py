"""Generate a static ZIP index reusing the public sample files on Pages."""
import hashlib
import io
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

archive, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)
# Only the public demonstrations are stored separately, byte for byte.
buffer = io.BytesIO()
parts = []
with ZipFile(archive) as source, ZipFile(buffer, 'w') as dest:
    for entry in source.infolist():
        if entry.is_dir():
            continue
        data = source.read(entry)
        name = entry.filename.split('/', 1)[1]
        sample = name.startswith('suites/public/')
        dest.writestr(entry, data, compress_type=ZIP_STORED if sample else ZIP_DEFLATED)
        if sample:
            path = output / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
            parts.append([name, buffer.tell() - len(data), len(data), hashlib.sha256(data).hexdigest()])

data = buffer.getvalue()
cursor = 0
with (output / 'archive.bin').open('wb') as framing:
    for _, offset, size, _ in parts:
        framing.write(data[cursor:offset])
        cursor = offset + size
    framing.write(data[cursor:])
framing_hash = hashlib.sha256((output / 'archive.bin').read_bytes()).hexdigest()
index = dict(name=archive.name, size=len(data), parts=parts, framingHash=framing_hash)
(output / 'index.json').write_text(json.dumps(index, separators=(',', ':')) + '\n')
print(archive.name, len(parts), len(data), hashlib.sha256(data).hexdigest())
