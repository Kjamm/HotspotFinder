import io
import json
import zipfile
import pytest
from hotspotfinder import store,engines
from hotspotfinder.app import results

def test_upload_selection_and_exports(client,analysis):
    a=analysis
    assert any(r['selected'] for r in a['rows'])
    assert client.get('/api/analyses/'+a['id']+'/pdb').status_code==200
    csv=client.get('/api/analyses/'+a['id']+'/export.csv').text
    assert 'not_selected' in csv
    z=zipfile.ZipFile(io.BytesIO(client.get('/api/analyses/'+a['id']+'/export.zip').content))
    assert {'original.pdb','normalized.pdb','residue_mapping.csv','analysis.json','results.json'}<=set(z.namelist())
    assert json.loads(z.read('results.json'))['rows'][0]['eligible_count']==0

def test_unknown_and_malformed_requests(client):
    assert client.get('/api/analyses/does-not-exist').status_code==404
    assert client.post('/api/structures',json={'name':'x.pdb','pdb':'garbage'}).status_code==422
    assert client.post('/api/example',headers={'X-Hotspot-Client':''}).status_code==403
    assert client.post('/api/example',headers={'Origin':'https://evil.example'}).status_code==403
    assert client.get('/api/health',headers={'Host':'evil.example'}).status_code==403


def test_retired_engine_history_can_be_opened_but_not_retried(client, analysis):
    assert {e['id'] for e in client.get('/api/engines').json()} == {
        'foldx', 'evoef', 'flex_ddg', 'saambe3d',
    }
    retired = 'retired_engine'
    store.save('engine', retired, {'id': retired, 'status': 'ready'})
    job = store.enqueue(analysis['id'], retired, {'fingerprint': 'legacy'}, 'legacy-job')
    store.update_job(job, status='failed')
    assert client.post('/api/jobs/' + job + '/retry').status_code == 422
    assert len(store.jobs(analysis['id'])) == 1
    assert client.get('/api/analyses/' + analysis['id'] + '/results').status_code == 200
    assert client.get('/api/analyses/' + analysis['id'] + '/analytics').status_code == 200
    assert retired not in {e['id'] for e in client.get('/api/engines').json()}
    with pytest.raises(ValueError, match='지원하지 않는'):
        engines.fingerprint({'id': retired})
    with pytest.raises(ValueError, match='지원하지 않는'):
        engines.execute(retired, {}, analysis, [], 1, None)


def test_delete_only_selected_analysis(client, analysis):
    other = client.post('/api/analyses', json=analysis['input']).json()
    id_ = analysis['id']
    job = store.enqueue(id_, 'foldx', {}, 'completed')
    store.update_job(job, status='failed')
    job_folder = store.DATA / 'jobs' / job
    job_folder.mkdir(parents=True)
    (job_folder / 'error.log').write_text('test log')
    for item in (id_, other['id']):
        store.save('score_csv:' + item, 'scores.csv', {'name': 'scores.csv'})
    url = '/api/analyses/' + id_
    assert client.delete(url, headers={'X-Hotspot-Client': ''}).status_code == 403
    assert client.delete(url).status_code == 200
    assert client.delete(url).status_code == 404
    assert client.get(url + '/results').status_code == 404
    assert client.get('/api/jobs/' + job + '/logs').status_code == 404
    assert not (store.DATA / 'analyses' / id_).exists()
    assert not job_folder.exists()
    assert store.listing('score_csv:' + id_) == []
    assert [a['id'] for a in client.get('/api/analyses').json()] == [other['id']]
    assert client.get('/api/analyses/' + other['id'] + '/pdb').status_code == 200
    assert store.listing('score_csv:' + other['id'])
    assert (store.DATA / 'structures' / analysis['input']['structure_id'] / 'original.pdb').is_file()
    with pytest.raises(KeyError):
        store.enqueue(id_, 'foldx', {}, 'late-retry')
    with pytest.raises(KeyError):
        store.save('analysis', id_, analysis, analysis_id=id_)


@pytest.mark.parametrize('status', ['queued', 'running'])
def test_delete_waits_for_jobs(client, analysis, status):
    id_ = analysis['id']
    job = store.enqueue(id_, 'foldx', {}, 'active')
    store.update_job(job, status=status)
    url = '/api/analyses/' + id_
    assert client.delete(url).status_code == 409
    assert client.get(url + '/pdb').status_code == 200
    assert store.job(job)['status'] == status
    client.post('/api/jobs/' + job + '/cancel')
    if status == 'running':
        assert client.delete(url).status_code == 409
        store.update_job(job, status='cancelled')
    assert client.delete(url).status_code == 200

def test_unavailable_engines_do_not_make_predictions(client,analysis):
    row=next(r for r in analysis['rows'] if r['selected'])
    response=client.post('/api/analyses/'+analysis['id']+'/run',json={'engines':['foldx'],'residues':[row['key']]})
    assert response.status_code==422
    assert store.jobs(analysis['id'])==[]
    assert all(not r['scores'] for r in results(analysis['id'])['rows'])

def test_validation_invalidation(tmp_path,client):
    exe=tmp_path/'engine';exe.write_text('#!/bin/sh\nexit 0\n');exe.chmod(0o755)
    body={'executable':str(exe),'version':'test'}
    assert client.put('/api/engines/foldx',json=body).status_code==200
    c=store.get('engine','foldx');c['status']='ready';store.save('engine','foldx',c)
    assert next(e for e in engines.configs() if e['id']=='foldx')['status']=='ready'
    exe.write_text('#!/bin/sh\nexit 1\n')
    assert next(e for e in engines.configs() if e['id']=='foldx')['status']=='needs_validation'

def payload(row,repeat=1):
    return {'residues':[row],'repeat':repeat,'planned_repeats':2,'fingerprint':'test-fixture','config':{}}

def test_dedup_cancel_and_missing_results(client,analysis):
    row=next(r for r in analysis['rows'] if r['selected'])
    j=store.enqueue(analysis['id'],'foldx',payload(row),'unique')
    assert store.enqueue(analysis['id'],'foldx',payload(row),'unique')==j
    assert client.post('/api/jobs/'+j+'/cancel').json()['status']=='cancelled'
    result=next(r for r in results(analysis['id'])['rows'] if r['key']==row['key'])
    assert result['scores']['foldx']['value'] is None
    assert result['eligible_count']==0 and not result['consensus']

def test_retries_replace_repeat_and_partial_not_vote(client,analysis):
    row=next(r for r in analysis['rows'] if r['selected'])
    a=analysis;a['thresholds']={'foldx':{'value':2,'unit':'kcal/mol','evidence':'fixture','fingerprint':'test-fixture'}};store.save('analysis',a['id'],a)
    j=store.enqueue(a['id'],'foldx',payload(row),'1')
    store.update_job(j,status='succeeded',result=[{'key':row['key'],'value':4,'unit':'kcal/mol'}])
    out=next(r for r in results(a['id'])['rows'] if r['key']==row['key'])
    assert out['scores']['foldx']['value']==4 and out['eligible_count']==0
    j2=store.enqueue(a['id'],'foldx',payload(row,2),'2')
    store.update_job(j2,status='failed',error='fixture')
    j3=store.enqueue(a['id'],'foldx',payload(row,2),'retry')
    store.update_job(j3,status='succeeded',result=[{'key':row['key'],'value':2,'unit':'kcal/mol'}])
    out=next(r for r in results(a['id'])['rows'] if r['key']==row['key'])
    assert out['scores']['foldx']['value']==3 and out['scores']['foldx']['completed']==2
    assert out['support_count']==1 and out['eligible_count']==1 and not out['consensus']

def test_threshold_requires_units_evidence_and_finite(client,analysis):
    url='/api/analyses/'+analysis['id']+'/threshold'
    assert client.put(url,json={'engine':'flex_ddg','value':2,'unit':'kcal/mol','evidence':'x'}).status_code==422
    assert client.put(url,json={'engine':'foldx','value':2,'unit':'kcal/mol','evidence':''}).status_code==422
    assert client.put(url,json={'engine':'foldx','value':2,'unit':'kcal/mol','evidence':'validated local benchmark'}).status_code==422
    row=next(r for r in analysis['rows'] if r['selected'])
    j=store.enqueue(analysis['id'],'foldx',payload(row),'threshold-fixture')
    store.update_job(j,status='succeeded',result=[{'key':row['key'],'value':4,'unit':'kcal/mol'}])
    response=client.put(url,json={'engine':'foldx','value':2,'unit':'kcal/mol','evidence':'validated local benchmark'})
    assert response.status_code==200
    assert response.json()['thresholds']['foldx']['fingerprint']=='test-fixture'
