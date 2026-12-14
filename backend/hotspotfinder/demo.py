"""Restore the bundled 1JDH results without running or configuring engines."""
import json

from . import analytics, store


def restore(record, snapshot, folder):
    if any(record[k] != snapshot[k] for k in ('source_sha256', 'normalized_hash')):
        raise ValueError('1JDH 구조가 저장된 결과와 일치하지 않습니다.')
    rows = {row['key']: row for row in record['rows'] if row['selected']}
    seen = {engine: set() for engine in ('foldx', 'evoef', 'saambe3d')}
    record.update(demo='1JDH', name='1JDH · Demo')
    archived = []
    for job in snapshot['jobs']:
        engine = job['engine']
        residues = []
        for value in job['result']:
            key = value['key']
            if key not in rows or key in seen[engine] or value['unit'] != analytics.UNITS[engine]:
                raise ValueError('1JDH 결과의 잔기 또는 단위를 확인하세요.')
            seen[engine].add(key)
            residues.append(rows[key])
        payload = {'archived': True, 'residues': residues, 'repeat': 1, 'planned_repeats': 1,
                   'fingerprint': 'demo:1JDH:' + engine}
        archived.append((store.uid(), record['id'], engine, record['created'], record['created'],
                         json.dumps(payload), json.dumps(job['result'], allow_nan=False)))
    illustration = {**snapshot['illustration'], 'illustrative': True}
    if any(keys != rows.keys() for keys in seen.values()) or illustration['series'][0]['values'].keys() != rows.keys():
        raise ValueError('1JDH 결과가 일부 누락되었습니다.')
    for engine, value in snapshot['thresholds'].items():
        record['thresholds'][engine] = {
            'engine': engine, 'value': value, 'unit': analytics.UNITS[engine],
            'evidence': 'Demo only (unvalidated)', 'fingerprint': 'demo:1JDH:' + engine,
        }
    (folder / 'manifest.json').write_text(json.dumps(record, indent=2, ensure_ascii=False))
    # Publish the analysis, its completed jobs and the CSV as a single transaction.
    # Nothing enters the worker queue or carries paths/configuration from the source PC.
    with store.connect() as db:
        db.executemany('INSERT INTO documents VALUES (?,?,?)', [
            ('analysis', record['id'], json.dumps(record, allow_nan=False)),
            ('score_csv:' + record['id'], illustration['name'], json.dumps(illustration, allow_nan=False)),
        ])
        db.executemany("""INSERT INTO jobs(id,analysis_id,engine,status,created,updated,payload,result)
                          VALUES (?,?,?,'succeeded',?,?,?,?)""", archived)
