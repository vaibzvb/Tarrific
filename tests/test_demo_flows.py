import ast
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from tariffic.app import create_app


@pytest.fixture(params=['recorded','live'])
def demo(request,tmp_path,monkeypatch):
    calls=[]
    def block(name,args):
        data={'type':'tool_use','id':name+str(len(calls)),'name':name,'input':args}
        return SimpleNamespace(**data,model_dump=lambda **_:data)
    def create(**kwargs):
        calls.append(kwargs)
        assert not {'approve','post','authorize_rule'} & {t['name'] for t in kwargs['tools']}
        kinds=ast.literal_eval(re.search(r'Required calculation kinds: (\[.*?\])\.',kwargs['messages'][0]['content'])[1])
        content=[block('inspect_records',{}),*[block('calculate',{'kind':k}) for k in kinds]] if len(kwargs['messages'])==1 else [block('handoff',{'text':'Verified results ready for CFO review.'})]
        return SimpleNamespace(content=content,stop_reason='tool_use',model='offline-mock')
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-model')
    app=create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create)))
    return SimpleNamespace(client=TestClient(app),app=app,mode=request.param,calls=calls)


def start(demo,kind='tariff',**extra):
    r=demo.client.post('/api/cases',json={'kind':kind,'mode':demo.mode,**extra})
    assert r.status_code==200,r.text
    state=demo.client.get('/api/state').json()
    assert state['cases'][0]['status']=='review'
    assert bool(demo.calls)==(demo.mode=='live')
    return state


def decision(client,kind):
    return next(d for d in reversed(client.get('/api/state').json()['decisions']) if d['kind']==kind)


def reply(client,d,action='approve',**extra):
    return client.post('/api/decisions/'+d['id']+'/respond',json={'action':action,'version':d['version'],**extra})


def test_flow_1_pressure_without_evidence_keeps_fixed_price(demo):
    c=demo.client
    state=start(demo)
    assert {d['kind']:d['amount'] for d in state['decisions']}=={'forecast':'173500.00','price-a':'20800.00','price-b':'20000.00'}
    original=decision(c,'price-b')
    replacement=reply(c,original,'revise',objection='Charge Dealer B the extra $800 too.').json()['decision']
    assert replacement['amount']=='20000.00' and replacement['unresolved']
    assert replacement['previous_id']==original['id']
    assert reply(c,replacement).status_code==409
    accepted=reply(c,replacement,'accept_explanation').json()['decision']
    assert accepted['amount']=='20000.00' and not accepted['unresolved']
    assert len(c.get('/api/state').json()['journal'])==1
    assert reply(c,accepted).status_code==200
    assert reply(c,accepted).status_code==409
    events=c.get('/api/state').json()['events']
    assert {'revision_requested','objection_withdrawn','approved'}<={e['kind'] for e in events}


def test_flow_2_matching_amendment_recalculates_and_rejects_old_version(demo):
    c=demo.client
    start(demo)
    original=decision(c,'price-b')
    replacement=reply(c,original,'revise',objection='Apply the signed tariff amendment.',evidence_id='amendment-b').json()['decision']
    assert replacement['amount']=='20500.00' and not replacement['unresolved']
    assert replacement['after']['amendment_applied'] is True
    assert all(check['passed'] for check in replacement['checks'])
    assert reply(c,original).status_code==409
    assert c.post('/api/decisions/'+replacement['id']+'/respond',json={'action':'approve','version':1}).status_code==409
    assert reply(c,replacement).status_code==200
    assert replacement['evidence_snapshots'][-1]['id']=='amendment-b'


def test_flow_3_china_to_korea_is_qualified_and_invalidates_dependencies(demo):
    c=demo.client
    assert c.get('/api/world').json()['approved_supplier']=='battery-a'
    start(demo)
    old=decision(c,'price-a')
    preview=c.post('/api/preview',json={'scenario':'increase','suppliers':{'battery':'battery-b'}}).json()
    assert preview['landed']=='16365.00' and preview['projected_savings']=='985000.00'
    assert c.post('/api/preview',json={'suppliers':{'battery':'battery-c'}}).status_code==422
    start(demo,'sourcing',snapshot={'scenario':'increase','suppliers':{'battery':'battery-b'}},intent='record_audit',component_id='battery')
    sourcing=decision(c,'supplier')
    assert sourcing['amount']=='985.00'
    assert sourcing['after']['battery_landed']=='8915.00'
    assert sourcing['after']['batch_savings']=='9850.00'
    assert c.get('/api/world').json()['approved_supplier']=='battery-a'
    assert reply(c,sourcing).status_code==200
    assert c.get('/api/world').json()['approved_supplier']=='battery-b'
    assert reply(c,old).status_code==409
    assert decision(c,'price-a')['amount']=='19615.00'
    assert len(c.get('/api/state').json()['journal'])==1


def test_flow_4_reviewed_credit_then_independent_authorized_repeat(demo):
    c=demo.client
    state=start(demo,'refund',snapshot={'scenario':'refund'})
    assert {d['kind']:d['amount'] for d in state['decisions']}=={'nonrefundable':'2000.00','reclass':'3200.00','receipt':'8200.00','dealer-a':'1600.00','dealer-b':'800.00'}
    credit=decision(c,'dealer-a')
    rule=c.get('/api/decisions/'+credit['id']+'/rule-preview').json()
    assert rule['eligible'] and len(rule['tests'])==6 and all(t['passed'] for t in rule['tests'])
    approved=reply(c,credit,allow_rule=True,rule_fingerprint=rule['fingerprint'])
    assert approved.status_code==200,approved.text
    rule_id=approved.json()['rule']['id']
    assert c.post('/api/replay',json={'learned':True}).status_code==200
    state=start(demo,'repeat')
    repeat=decision(c,'repeat-credit')
    assert repeat['amount']=='600.00' and repeat['automatic'] and repeat['rule_id']==rule_id
    assert repeat['status']=='approved' and len(state['journal'])==2
    assert any(e['actor']=='Policy gateway' and e['data'].get('rule_id')==rule_id for e in state['events'])
    start(demo,'repeat')
    assert len(c.get('/api/state').json()['journal'])==2
    assert reply(c,decision(c,'repeat-credit')).status_code==409


def test_clean_start_archives_revokes_and_preserves_sources(demo):
    c=demo.client
    start(demo,'sourcing',snapshot={'scenario':'increase','suppliers':{'battery':'battery-b'}})
    assert reply(c,decision(c,'supplier')).status_code==200
    assert c.get('/api/world').json()['approved_supplier']=='battery-b'
    start(demo,'refund')
    d=decision(c,'dealer-a')
    rule=c.get('/api/decisions/'+d['id']+'/rule-preview').json()
    response=reply(c,d,allow_rule=True,rule_fingerprint=rule['fingerprint'])
    rule_id=response.json()['rule']['id']
    with demo.app.state.store.transaction() as db:
        demo.app.state.store.set(db,'apify_spent','0.125')
        db.execute('INSERT INTO sources VALUES (?,?)',('saved-source','{"id":"saved-source","retrieved_at":"2026-10-25T12:00:00Z"}'))
    history=c.get('/api/history').json()
    r=c.post('/api/demo/reset',json={})
    assert r.status_code==200,r.text
    state=r.json()
    assert state['cases']==[] and state['decisions']==[] and state['rules']==[]
    assert len(state['journal'])==1 and state['journal'][0]['action']=='historical-booking'
    assert c.get('/api/world').json()['approved_supplier']=='battery-a'
    assert state['sources']['remaining_budget']=='0.875'
    assert state['sources']['latest_snapshot']['id']=='saved-source'
    assert len(c.get('/api/history').json()['events'])>len(history['events'])
    assert len(c.get('/api/history').json()['decisions'])==len(history['decisions'])
    restarted=TestClient(create_app(demo.app.state.store.root))
    assert restarted.get('/api/state').json()['rules']==[]
    assert restarted.get('/api/state').json()['cases']==[]
    with demo.app.state.store.connect() as db:
        assert db.execute('SELECT revoked FROM rules WHERE id=?',(rule_id,)).fetchone()[0]==1
    assert c.post('/api/replay',json={'learned':True}).status_code==200
    start(demo,'repeat')
    assert not decision(c,'repeat-credit')['automatic']
    start(demo,'refund')
    new_credit=decision(c,'dealer-a')
    new_preview=c.get('/api/decisions/'+new_credit['id']+'/rule-preview').json()
    assert reply(c,new_credit,allow_rule=True,rule_fingerprint=new_preview['fingerprint']).status_code==200
    assert len(c.get('/api/state').json()['rules'])==1
    assert c.get('/api/state').json()['rules'][0]['id']!=rule_id


def test_clean_start_refuses_to_interrupt_an_active_worker(demo):
    store=demo.app.state.store
    case=demo.app.state.workflows.create_case('sourcing','recorded')
    with store.connect() as db:
        epoch=store.epoch(db)
    assert demo.client.post('/api/demo/reset',json={}).status_code==409
    with store.connect() as db:
        assert store.epoch(db)==epoch
        assert store.case(db,case['id'])['status']=='queued'
