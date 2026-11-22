import csv
import io
import json
import zipfile

import pytest

from hotspotfinder import csv_import, store


HEADER = 'chain,number,icode,wt,engine,value,unit\n'


def test_import_beside_local_results_and_archive(client, analysis):
    url = '/api/analyses/' + analysis['id']
    template = client.get(url + '/import-template.csv').text.lstrip('\ufeff')
    row = next(csv.DictReader(io.StringIO(template)))
    residue = next(r for r in analysis['rows'] if r['number'] == int(row['number']) and r['icode'] == row['icode'])
    before = client.get(url + '/results').json()
    fields = [row[k] for k in ('chain', 'number', 'icode', 'wt')]
    def upload(value):
        text = '\ufeff' + HEADER + ','.join(fields + ['flex_ddg', value, 'REU']) + '\n'
        return client.post(url + '/imports', json={'name': 'server.csv', 'content': text})
    assert upload('2.5').status_code == 200
    assert upload('0').status_code == 200
    assert upload('nan').status_code == 422
    datasets = client.get(url).json()['imports']
    assert len(datasets) == 1
    assert datasets[0]['series'][0]['values'] == {residue['key']: 0}
    assert client.get(url + '/results').json() == before
    with zipfile.ZipFile(io.BytesIO(client.get(url + '/export.zip').content)) as archive:
        assert json.loads(archive.read('external_scores.json')) == datasets


def test_import_matches_insertion_codes_and_skips_partial_export(client):
    rows = [{'chain': ' ', 'number': -1, 'icode': code, 'wt': 'Y', 'key': 'res' + code} for code in ('', 'A')]
    content = HEADER.strip() + ',status,completed,planned\n' + '\n'.join([
        ',-1,,Y,flex_ddg,0,REU,succeeded,1,1',
        ',-1,A,Y,flex_ddg,-1,REU,succeeded,1,1',
        ',-1,,Y,FoldX,,kcal/mol,not_selected,,',
        ',-1,,Y,FoldX,1,kcal/mol,succeeded/running,1,2',
        ',-1,A,Y,FoldX,2,kcal/mol,succeeded,1,1',
    ])
    analysis = {'id': 'scan', 'rows': rows}
    store.save('analysis', analysis['id'], analysis)
    result = csv_import.import_scores(analysis, 'external.csv', content)
    assert [s['values'] for s in result['series']] == [{'res': 0, 'resA': -1}, {'resA': 2}]


@pytest.mark.parametrize('bad', [
    'B,5,,Y,flex_ddg,1,REU', 'A,5,B,Y,flex_ddg,1,REU', 'A,5,,G,flex_ddg,1,REU',
    'A,5,,Y,flex_ddg,inf,REU', 'A,5,,Y,flex_ddg,2,REU', 'A,6,,K,flex_ddg,2,kcal/mol',
    'A,5,,Y,flex_ddg,2', 'A,5,,Y,flex_ddg,"unterminated,REU',
])
def test_invalid_file_is_atomic(client, bad):
    analysis = {'id': 'scan', 'rows': [
        {'chain': 'A', 'number': n, 'icode': '', 'wt': wt, 'key': str(n)} for n, wt in [(5, 'Y'), (6, 'K')]
    ]}
    with pytest.raises(ValueError):
        csv_import.import_scores(analysis, 'server.csv', HEADER + 'A,5,,Y,flex_ddg,0,REU\n' + bad)
    assert csv_import.datasets('scan') == []


def test_generic_preview_and_mapped_import(client, analysis):
    row = next(r for r in analysis['rows'] if r['selected'])
    site = f"{row['chain']}:{row['wt']}{row['number']}{row['icode']}"
    url = '/api/analyses/' + analysis['id'] + '/imports'
    body = {'name': 'server.csv', 'content': f'\ufeffResidue;my measurement;note\n{site};0;"x;y"'}
    preview = client.post(url + '/preview', json=body).json()
    assert preview['columns'] == {'number': 'Residue'}
    assert preview['sample'] == [[site, '0', 'x;y']]
    assert csv_import.datasets(analysis['id']) == []
    response = client.post(url, json={**body, 'columns': {**preview['columns'], 'value': 'my measurement'},
                                      'engine': 'flex_ddg', 'unit': 'REU'})
    assert response.status_code == 200
    assert response.json()['series'] == [{'engine': 'flex_ddg', 'unit': 'REU', 'values': {row['key']: 0}}]


def test_generic_site_requires_unique_match(client):
    analysis = {'id': 'scan', 'rows': [
        {'chain': chain, 'number': -5, 'icode': code, 'wt': 'Y', 'key': chain+code}
        for chain, code in [('A', ''), ('A', 'B'), ('C', '')]]}
    store.save('analysis', analysis['id'], analysis)
    for label in ('-5', 'A:Y-5'):
        with pytest.raises(ValueError, match='여러 개'):
            csv_import.import_scores(analysis, 'x', f'residue,ddg\n{label},1', engine='flex_ddg', unit='REU')
    data = 'position\t체인\twt\tScore\n-5B\tA\tTYR\t-2.5'
    imported = csv_import.import_scores(analysis, 'x', data, engine='other', unit='X')
    assert imported['series'][0]['values'] == {'AB': -2.5}


def test_multiple_tools_and_unit_provenance(client):
    analysis = {'id': 'scan', 'rows': [{'chain': 'A', 'number': 2, 'icode': '', 'wt': 'Y', 'key': 'one'}]}
    store.save('analysis', analysis['id'], analysis)
    text = 'position,score,tool,units\n2,3,custom,custom scale\n2,1,other,REU'
    with pytest.raises(ValueError, match='여러 도구'):
        csv_import.import_scores(analysis, 'x', text, engine='foldx', unit='kcal/mol')
    grouped = csv_import.import_scores(analysis, 'x', text, unit='kcal/mol')
    assert [(s['engine'], s['unit']) for s in grouped['series']] == [('custom', 'custom scale'), ('other', 'REU')]
