import httpx
import pytest
from fastapi.testclient import TestClient
from tariffic.app import create_app
from tariffic.sources import OFFICIAL_URL, ACTOR


@pytest.fixture
def setup(tmp_path,monkeypatch):
    monkeypatch.setenv('APIFY_ACTOR_ID',ACTOR)
    requests=[]
    mode={'status':'SUCCEEDED','cost':0.125,'bad':None}
    def handler(request):
        requests.append(request)
        if mode['bad']=='network':
            raise httpx.ReadTimeout('offline timeout')
        if request.method=='POST':
            assert request.url.path.endswith('/runs')
            assert request.url.params['timeout']=='60'
            import json
            payload=json.loads(request.content)
            assert payload['startUrls']==[{'url':OFFICIAL_URL}]
            assert payload['maxCrawlPages']==1 and payload['maxCrawlDepth']==0
            assert payload['maxRequestRetries']==0 and payload['respectRobotsTxtFile'] is True
            return httpx.Response(201,json={'data':{'id':'run123'}})
        if '/actor-runs/' in request.url.path:
            return httpx.Response(200,json={'data':{'status':mode['status'],'defaultDatasetId':'dataset123','buildId':'build123','usageTotalUsd':mode['cost']}})
        item={'url':OFFICIAL_URL,'title':'Official CSMS bulletin','text':'U.S. Customs and Border Protection bulletin. '+('Fictional offline response for source validation. '*5),'metadata':{'publishedTime':'2026-10-21T12:00:00Z'}}
        if mode['bad']=='empty':
            return httpx.Response(200,json=[])
        if mode['bad']=='redirect':
            item['loadedUrl']='https://example.com/other'
        if mode['bad']=='captcha':
            item['text']='Please verify you are human. '+('CAPTCHA '*30)
        if mode['bad']=='malformed':
            item['text']=42
        return httpx.Response(200,json=[item])
    app=create_app(tmp_path,source_client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler)))
    monkeypatch.setenv('APIFY_TOKEN','test-token-not-real')
    return TestClient(app),requests,mode


def test_source_success_preserves_provenance_and_budget(setup):
    client,requests,mode=setup
    response=client.post('/api/sources/refresh')
    assert response.status_code==200,response.text
    status=response.json()
    snapshot=status['latest_snapshot']
    assert status['remaining_budget']=='0.875'
    assert snapshot['publication']=='2026-10-21T12:00:00Z'
    assert snapshot['run_id']=='run123' and snapshot['dataset_id']=='dataset123' and snapshot['build']=='build123'
    assert snapshot['hash'] and snapshot['url']==OFFICIAL_URL
    assert client.get('/api/evidence/'+snapshot['id']).json()==snapshot
    assert client.get('/api/state').json()['rules']==[]
    assert len(client.get('/api/state').json()['journal'])==1


@pytest.mark.parametrize('bad',['empty','redirect','captcha','malformed'])
def test_reject_bad_source_preserving_last_good(setup,bad):
    client,requests,mode=setup
    first=client.post('/api/sources/refresh').json()['latest_snapshot']
    mode['bad']=bad
    response=client.post('/api/sources/refresh')
    assert response.status_code==409
    assert client.get('/api/world').json()['sources']['latest_snapshot']==first
    assert len([r for r in requests if r.method=='POST'])==2


def test_uncertain_start_reserves_budget_and_never_relaunches(setup):
    client,requests,mode=setup
    mode['bad']='network'
    assert client.post('/api/sources/refresh').status_code==409
    assert client.post('/api/sources/refresh').status_code==409
    assert len(requests)==1
    status=client.get('/api/world').json()['sources']
    assert float(status['remaining_budget'])==0
    assert status['reservation']['status']=='uncertain' and status['reservation']['id']


def test_known_run_timeout_reconciles_without_new_launch(setup):
    client,requests,mode=setup
    mode['status']='RUNNING'
    assert client.post('/api/sources/refresh').status_code==409
    assert len([r for r in requests if r.method=='POST'])==1
    assert len([r for r in requests if '/actor-runs/' in r.url.path])==6
    mode['status']='SUCCEEDED'
    assert client.post('/api/sources/refresh').status_code==200
    assert len([r for r in requests if r.method=='POST'])==1
    assert client.get('/api/world').json()['sources']['remaining_budget']=='0.875'


def test_failed_actor_consumes_reported_cost_without_snapshot(setup):
    client,requests,mode=setup
    mode['status']='FAILED';mode['cost']=1.0
    assert client.post('/api/sources/refresh').status_code==409
    assert client.post('/api/sources/refresh').status_code==409
    assert len([r for r in requests if r.method=='POST'])==1
    assert not client.get('/api/world').json()['sources']['last_success']


def test_subcent_budget_is_never_rounded_up(setup):
    client,requests,mode=setup
    mode['cost']=0.004
    assert client.post('/api/sources/refresh').status_code==200
    assert client.get('/api/world').json()['sources']['remaining_budget']=='0.996'
    mode['cost']=0.996
    assert client.post('/api/sources/refresh').status_code==200
    starts=[r for r in requests if r.method=='POST']
    assert starts[1].url.params['maxTotalChargeUsd']=='0.996'
    assert client.post('/api/sources/refresh').status_code==409


def test_missing_token_never_touches_provider(setup,monkeypatch):
    client,requests,_=setup
    monkeypatch.delenv('APIFY_TOKEN',raising=False)
    assert client.post('/api/sources/refresh').status_code==409
    assert requests==[]


def test_personal_actor_is_a_bounded_heading_watch(tmp_path,monkeypatch):
    import json
    from tariffic.sources import WATCH_ACTOR, WATCH_BUILD, WATCH_BUILD_ID
    monkeypatch.setenv('APIFY_ACTOR_ID',WATCH_ACTOR)
    monkeypatch.setenv('APIFY_TOKEN','test-token-not-real')
    requests=[]
    mode={'heading':'CSMS #123 - Refund update','redirect':False,'robot':False,'bad':False}
    def handler(request):
        requests.append(request)
        if request.url.host=='content.govdelivery.com':
            if request.url.path=='/robots.txt':
                return httpx.Response(200,text='User-agent: *\nDisallow: /' if mode['robot'] else 'User-agent: *\nAllow: /')
            if mode['redirect']:
                return httpx.Response(302,headers={'location':'https://example.com'})
            return httpx.Response(200,text='<html><h1>'+mode['heading']+'</h1><h2>U.S. Customs and Border Protection</h2></html>',headers={'content-type':'text/html'})
        if request.method=='POST':
            assert request.url.path=='/v2/acts/'+WATCH_ACTOR+'/runs'
            assert request.url.params['build']==WATCH_BUILD
            assert request.url.params['timeout']=='60'
            assert request.url.params['maxTotalChargeUsd']
            assert request.url.params['restartOnError']=='false'
            assert json.loads(request.content)=={'url':OFFICIAL_URL}
            assert request.headers['authorization']=='Bearer test-token-not-real'
            assert 'token' not in request.url.params
            return httpx.Response(201,json={'data':{'id':'watch123'}})
        if '/actor-runs/' in request.url.path:
            return httpx.Response(200,json={'data':{'status':'SUCCEEDED','defaultDatasetId':'watchdata','buildId':WATCH_BUILD_ID,'usageTotalUsd':0.001}})
        return httpx.Response(200,json=[{'level':'h1','text':'Wrong heading' if mode['bad'] else mode['heading']},{'level':'h2','text':'U.S. Customs and Border Protection'}])
    app=create_app(tmp_path,source_client_factory=lambda:httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=False))
    client=TestClient(app)
    first=client.post('/api/sources/refresh')
    assert first.status_code==200,first.text
    snapshot=first.json()['latest_snapshot']
    assert snapshot['kind']=='policy-watch'
    assert snapshot['scope']=='headings-only'
    assert snapshot['change']=='first-import'
    assert snapshot['publication'] is None
    assert snapshot['actor']==WATCH_ACTOR and snapshot['build']==WATCH_BUILD_ID
    assert snapshot['preflight_hash'] and snapshot['run_id']=='watch123'
    assert first.json()['remaining_budget']=='0.999'
    assert client.get('/api/evidence/'+snapshot['id']).json()==snapshot
    assert client.post('/api/sources/refresh').json()['latest_snapshot']['change']=='unchanged'
    mode['heading']='CSMS #124 - New update'
    assert client.post('/api/sources/refresh').json()['latest_snapshot']['change']=='changed'
    good=client.get('/api/world').json()['sources']['latest_snapshot']
    mode['bad']=True
    assert client.post('/api/sources/refresh').status_code==409
    assert client.get('/api/world').json()['sources']['latest_snapshot']==good
    launches=len([r for r in requests if r.method=='POST'])
    mode['bad']=False;mode['robot']=True
    assert client.post('/api/sources/refresh').status_code==409
    mode['robot']=False;mode['redirect']=True
    assert client.post('/api/sources/refresh').status_code==409
    assert len([r for r in requests if r.method=='POST'])==launches
    assert client.get('/api/state').json()['rules']==[]
    assert len(client.get('/api/state').json()['journal'])==1
