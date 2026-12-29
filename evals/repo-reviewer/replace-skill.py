"""Make a new version of a case archive that differs only in the review skill, after Hari keeps a new skill. No model is run.

Usage: python3 -I evals/repo-reviewer/replace-skill.py <old archive> <skill file> <new archive>
Each case's 01.txt and its hash change, and the top folder takes the new archive's name. Every other file is copied as it is.
The same input gives the same archive, so anyone can repeat this and compare the hash.
"""
import hashlib, io, os, sys, tarfile

OLD, SKILL, NEW = sys.argv[1:]
if os.path.exists(NEW): sys.exit(NEW + ' exists; give a new version')
name = os.path.basename(NEW).removesuffix('.tar.xz')
skill = open(SKILL, 'rb').read()
with tarfile.open(OLD) as tar: entries = [(e, tar.extractfile(e).read() if e.isfile() else None) for e in tar]
swapped = {e.name.split('/', 1)[1] for e, _ in entries if e.name.endswith('/01.txt')}
def new_text(path, data):
    if path in swapped: return skill
    if path != 'SHA256SUMS': return data
    lines = [line.split('  ', 1) for line in data.decode().splitlines()]
    assert swapped <= {p for _, p in lines}, 'a skill copy has no hash'
    return ''.join(f'{hashlib.sha256(skill).hexdigest() if p in swapped else h}  {p}\n' for h, p in lines).encode()
with tarfile.open(NEW, 'w:xz', preset=9) as tar:
    for entry, data in entries:
        path = entry.name.partition('/')[2]
        entry.name = name + ('/' + path if path else '')
        if data is not None:
            data = new_text(path, data); entry.size = len(data)
        tar.addfile(entry, None if data is None else io.BytesIO(data))
print(len(swapped), 'copies of the skill replaced;', hashlib.sha256(open(NEW, 'rb').read()).hexdigest())
