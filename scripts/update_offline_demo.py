"""Refresh only the embedded data in the standalone, network-free results viewer."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from hotspotfinder import analytics, app, store


def snapshot():
    store.init()
    demo_id = app.open_demo()['id']
    demo = app.analysis(demo_id)
    results = app.results(demo_id)
    report = analytics.summarize(demo_id, results, datasets=demo['imports'])
    engines = ['foldx', 'evoef', 'saambe3d']
    assert set(report['engines']) == set(engines)
    means = demo['imports'][0]['series'][0]['values']
    by_key = {r['key']: r for r in results['rows']}
    rows = []
    for ranked in report['rows']:
        row = by_key[ranked['key']]
        rows.append(dict(label=f"{row['chain']}:{row['wt']}{row['number']}{row['icode']}",
                         number=row['number'], name=row['name'], distance=row['distance'],
                         values=[row['scores'][e]['value'] for e in engines],
                         ranks=[ranked['scores'][e]['rank'] for e in engines],
                         mean=ranked['mean_rank'], support=row['support_count'],
                         consensus=row['consensus'], illustration=means[row['key']]))
    pairs = [[engines.index(p['left']), engines.index(p['right']), p['spearman']] for p in report['pairs']]
    trace = []
    for line in (ROOT / 'examples/1JDH/1JDH.pdb').read_text().splitlines():
        if line.startswith('ATOM  ') and line[12:16].strip() == 'CA' and line[16] in ' A':
            trace.append([line[21], int(line[22:26]), *[round(float(line[i:i+8]), 2) for i in (30, 38, 46)]])
    return dict(rows=rows, pairs=pairs, trace=trace)


if __name__ == '__main__':
    page = ROOT / 'HotspotFinder-Demo.html'
    before, rest = page.read_text(encoding='utf-8').split('<script id="snapshot" type="application/json">', 1)
    _, after = rest.split('</script>', 1)
    with TemporaryDirectory() as directory:
        store.DATA = Path(directory)
        data = json.dumps(snapshot(), separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    page.write_text(before + '<script id="snapshot" type="application/json">' + data + '</script>' + after, encoding='utf-8')
