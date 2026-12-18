"""Read selected paths from three exact PDFs in the Dongguan notices.

Run python3 extract.py <directory of original PDFs>. Checks all digests first.
No general PDF parser is intended. Only known, fingerprinted streams and
operators are read. No documents are fetched, rendered or redistributed.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import sys
import zlib

ROOT = Path(__file__).resolve().parent
# /Contents byte spans verified against the PDF object dictionaries.
SPANS = {
    '245535': [(108, 6705727)],
    '248288': [(104, 7093), (7840, 32732), (40855, 661568), (703076, 406),
               (704033, 2935941), (3640491, 233), (3641366, 237), (3642127, 78543),
               (3721193, 441), (3722051, 1648695), (5371319, 107178)],
    '283322': [(281, 19421227)],
}

def find_pdfs(folder):
    with (ROOT / 'source/documents.csv').open(encoding='utf-8-sig') as f:
        targets = {r['sha256']:r['pmid'] for r in csv.DictReader(f) if r['pmid'] in SPANS}
    result = {}
    for path in folder.iterdir():
        if path.suffix.lower()=='.pdf' and path.is_file() and path.stat().st_size < 21000000:
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            if sha in targets:
                result[targets[sha]] = path
    if set(result) != set(SPANS):
        raise SystemExit('Missing original PDF or SHA-256 mismatch for notice(s) ' +
                         ', '.join(sorted(set(SPANS)-result.keys())))
    return result

def stream(file, doc):
    raw = file.read_bytes()
    out = []
    for start, size in SPANS[doc]:
        part = raw[start:start+size]
        if doc == '283322':
            part = bytes.fromhex(part[:-1].decode('ascii'))
        out.append(zlib.decompress(part))
    return b'\n'.join(out).replace(b'\r', b'')

def layer(data, key):
    return b'\n'.join(re.findall(rb'/OC\s+/' + key + rb'\s+BDC(.*?)EMC', data, re.S))

def parse(path):
    return [[int(x), int(y)] for x,y in re.findall(rb'(?m)^(\d+) (\d+) [ml]', path)]

def strokes(data):
    return [parse(p) for p in re.findall(rb'(?m)^\d+ \d+ m\s+(?:\d+ \d+ l\s+)+S',data)]

def one(items):
    if len(items)!=1:
        raise ValueError('Unexpected path count ' + str(len(items)))
    return items[0]

def extract(folder):
    files = find_pdfs(folder)
    result = {}
    for doc,red,roof,first in [('245535', b'oc58', b'oc71', [12583,4602]),
                               ('248288', b'oc68', b'oc18', [12938,17787])]:
        data = stream(files[doc], doc)
        boundary = max(strokes(layer(data,red)), key=len)
        roofs = strokes(layer(data,roof))
        result[doc] = dict(boundary=boundary,
                           admin=one([p for p in roofs if p[0]==first and len(p)==5]))
        if doc == '248288':
            # South, centre and north strips in the residence complex.
            result[doc]['dormRoofs'] = [one([p for p in roofs if p[0]==a and len(p)==5])
                                       for a in [[9299,10750],[9545,12375],[9791,13988]]]
            result[doc]['hall11Roof'] = one([p for p in roofs if p[0]==[7818,8813] and len(p)==5])
            result[doc]['road'] = road_segments(layer(data,b'oc26'))
    data = stream(files['283322'], '283322')
    red = re.findall(rb'(?m)^2172 1512 m\n(?:\d+ \d+ l\n){41}S',data)
    if len(red)!=3 or len(set(red))!=1:
        raise ValueError('Unexpected boundary strokes')
    # The 2024 export uses contiguous fill-colour runs, with b* closing each path.
    colors = list(re.finditer(rb'(?m)^[\d.]+ [\d.]+ [\d.]+ rg\n',data))
    blue = b'\n'.join(data[m.end():colors[i+1].start()] for i,m in enumerate(colors)
                      if m[0].startswith(b'0 0.160784 0.647059 rg'))
    fills = [parse(a) for a in blue.split(b'\nb*') if parse(a)]
    if len(fills)!=25 or fills[-1][0]!=[3792,1539]:
        raise ValueError('Fill or legend changed')
    # The final colour swatch belongs to the legend. The PDF arrows are
    # annotations. Deliberately never turn them into routable door features.
    arrows = [parse(one(re.findall(rb'(?m)^'+key+rb' m\n(?:\d+ \d+ l\n){5}S',data)))
              for key in [b'3604 4979',b'3505 4686']]
    result['283322'] = dict(boundary=parse(red[0]), fills=fills[:-1], adminSymbols=arrows)
    return result

def road_segments(data):
    # Lines and cubic curves use local transforms in this particular layer.
    pat = re.compile(rb'(?m)^((?:[-\d.]+ ){2,6})(cm|m|c|l)\b|^([qQ])\b')
    stack = []
    mat = (1,0,0,1,0,0)
    result = []
    point = None
    for m in pat.finditer(data):
        if m[3]==b'q':
            stack.append(mat)
            continue
        if m[3]==b'Q':
            mat = stack.pop()
            continue
        vals = list(map(float,m[1].split()))
        if m[2]==b'cm':
            if mat!=(1,0,0,1,0,0):
                raise ValueError('Unexpected nested transform')
            mat = tuple(vals)
            continue
        a,b,c,d,e,f = mat
        pts = [[round(a*x+c*y+e,3),round(b*x+d*y+f,3)] for x,y in zip(vals[::2],vals[1::2])]
        if m[2]!=b'm':
            result.append([point,*pts])
        point = pts[-1]
    return result

if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python3 extract.py PDF_DIRECTORY')
    payload = extract(Path(sys.argv[1]))
    f=ROOT / 'source/vectors.json'
    if f.exists():
        if payload != json.loads(f.read_text(encoding='utf-8')):
            raise SystemExit('Extraction differs from source/vectors.json')
        print('Original drawings match the stored vector sample.')
    else:
        f.write_text(json.dumps(payload,separators=(',',':'))+'\n', encoding='utf-8')
        print('Extracted drawing coordinates.')
