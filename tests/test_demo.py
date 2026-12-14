import csv
import io
import json
import zipfile

from hotspotfinder import store


def test_demo_opens_without_engines_and_exports_saved_results(client):
    assert client.get('/api/analyses').json() == []
    demo = client.post('/api/demo').json()
    url = '/api/analyses/' + demo['id']
    assert client.get(url + '/pdb').content.startswith(b'ATOM')
    assert client.get('/api/jobs').json() == []
    assert not store.listing('engine')
    assert store.claim() is None
    data = client.get(url + '/results').json()
    assert len(data['jobs']) == 107
    assert all(job['status'] == 'succeeded' and 'config' not in job['payload'] for job in data['jobs'])
    measured = [row for row in data['rows'] if row['scores']]
    assert len(measured) == 53
    for row in measured:
        assert set(row['scores']) == {'foldx', 'evoef', 'saambe3d'}
        assert row['eligible_count'] == 2
        assert all(not score['jobs'] and score['details'] for score in row['scores'].values())
    scores = next(row['scores'] for row in measured if row['key'] == '0|A|219|')
    assert [scores[e]['value'] for e in ('foldx', 'evoef', 'saambe3d')] == [0.4686, 0.28, 1.05]
    comparison = client.get(url + '/analytics').json()
    assert comparison['common_count'] == 53
    assert set(comparison['engines']) == {'foldx', 'evoef', 'saambe3d'}
    illustrated = client.get(url + '/analytics?engines=flex_ddg&engines=evoef').json()
    assert illustrated['common_count'] == 53
    with zipfile.ZipFile(io.BytesIO(client.get(url + '/export.zip').content)) as bundle:
        assert json.loads(bundle.read('external_scores.json'))[0]['illustrative']
        assert not any(path.startswith('jobs/') for path in bundle.namelist())
        rows = list(csv.DictReader(io.StringIO(bundle.read('results.csv').decode('utf-8-sig'))))
        assert sum(r['source'] == '1JDH demo' for r in rows) == 159
        assert sum(r['unit'] == 'mixed-score demo' for r in rows) == 53


def test_demo_reopen_preserves_edits_and_delete_allows_restore(client, analysis):
    demo = client.post('/api/demo').json()
    url = '/api/analyses/' + demo['id']
    updated = {'engine': 'foldx', 'value': 2, 'unit': 'kcal/mol', 'evidence': 'Edited'}
    assert client.put(url + '/threshold', json=updated).is_success
    assert client.post('/api/demo').json() == demo
    assert client.get(url).json()['thresholds']['foldx']['value'] == 2
    assert len(client.get('/api/analyses').json()) == 2
    assert client.delete(url).is_success
    assert client.get(url).status_code == 404
    restored = client.post('/api/demo').json()
    assert restored != demo
    assert client.get('/api/analyses/' + restored['id']).json()['thresholds']['foldx']['value'] == 1
    assert client.get('/api/analyses/' + analysis['id']).json()['imports'] == []
    assert store.jobs(analysis['id']) == []
