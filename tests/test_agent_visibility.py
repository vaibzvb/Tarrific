from types import SimpleNamespace
from fastapi.testclient import TestClient
from tariffic.app import create_app


def test_supplier_comparison_uses_shared_costs_and_bom_units(tmp_path):
    client=TestClient(create_app(tmp_path))
    response=client.post('/api/components/battery/suppliers',json={'scenario':'increase','annual_volume':1000})
    assert response.status_code==200
    data=response.json()
    assert data['basis']=='Approved supplier in the same scenario'
    rows={row['id']:row for row in data['suppliers']}
    assert rows['battery-a']['landed']=='9900.00'
    assert rows['battery-b']['landed']=='8915.00'
    assert rows['battery-b']['savings_per_vehicle']=='985.00'
    assert rows['battery-b']['annual_savings']=='985000.00'
    assert rows['battery-b']['vehicle_cost']=='16365.00'
    assert not rows['battery-c']['available'] and rows['battery-c']['landed'] is None
    tires=client.post('/api/components/tires/suppliers',json={'scenario':'increase'}).json()
    assert tires['suppliers'][0]['landed']=='460.00'
    assert len(client.get('/api/state').json()['journal'])==1


def test_supplier_simulation_drops_only_displaced_supplier_assumptions(tmp_path):
    client=TestClient(create_app(tmp_path))
    body={'scenario':'increase','fob':{'battery-a':'9000','steel-a':'2500'}}
    rows=client.post('/api/components/battery/suppliers',json=body).json()['suppliers']
    b=next(r for r in rows if r['id']=='battery-b')
    assert b['landed']=='8915.00' and b['vehicle_cost']=='16915.00'
    assert client.post('/api/components/unknown/suppliers',json={}).status_code==404


def test_review_intent_and_component_are_recorded_without_execution(tmp_path):
    client=TestClient(create_app(tmp_path))
    response=client.post('/api/cases',json={'kind':'sourcing','mode':'recorded','intent':'mark_review','component_id':'battery','snapshot':{'scenario':'increase','suppliers':{'battery':'battery-b'}}})
    assert response.status_code==200
    state=client.get('/api/state').json()
    case=state['cases'][0]
    assert case['intent']=='mark_review' and case['component_id']=='battery'
    assert len(state['journal'])==1 and state['decisions'][0]['status']=='pending'
    events=[e for e in state['events'] if e['case_id']==case['id']]
    assert any(e['kind']=='worker_started' and e['actor']=='Sourcing' for e in events)
    assert any(e['kind']=='worker_completed' and e['actor']=='Sourcing' for e in events)
    tools=[e['data']['tool'] for e in events if e['kind']=='tool']
    assert tools==['inspect_records','calculate','handoff']


def test_live_status_is_committed_before_waiting_for_provider(tmp_path,monkeypatch):
    seen=[]
    app=None
    def create(**kwargs):
        state=app.state.store.state()
        seen.append([e['kind'] for e in state['events']])
        raise RuntimeError('offline provider rejection')
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-test-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-test-model')
    app=create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create)))
    client=TestClient(app)
    client.post('/api/cases',json={'kind':'sourcing','mode':'live'})
    assert len(seen)==1 and 'worker_started' in seen[0] and 'model_started' in seen[0]
    state=client.get('/api/state').json()
    assert state['cases'][0]['status']=='blocked' and state['decisions']==[]
