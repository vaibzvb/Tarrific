import pytest
from fastapi.testclient import TestClient
from tariffic.app import create_app

@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(tmp_path))

def test_expected_landed_costs(client):
    for scenario, total in [('baseline', '16550.00'), ('increase', '17350.00')]:
        result = client.post('/api/preview', json={'scenario': scenario}).json()
        assert result['landed'] == total
    result = client.post('/api/preview', json={'scenario':'increase','suppliers':{'battery':'battery-b'}}).json()
    assert result['landed'] == '16365.00'
    assert result['components'][1]['landed'] == '8915.00'

def test_refund_workflow_balances(client):
    client.post('/api/cases',json={'kind':'refund','mode':'recorded'})
    decisions = client.get('/api/state').json()['decisions']
    assert len(decisions) == 5
    for decision in decisions:
        if decision['kind'] == 'dealer-b':
            continue
        response = client.post(f"/api/decisions/{decision['id']}/respond",json={'action':'approve','version':decision['version']})
        assert response.status_code == 200, response.text
    books = client.get('/api/books').json()
    assert books['valid'], books
    state = client.get('/api/state').json()
    from decimal import Decimal
    assert all(sum(Decimal(line['amount']) for line in entry['lines']) == 0 for entry in state['journal'])

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import json
import sqlite3
from tariffic.domain import canonical
from tariffic.store import Conflict


def start(client,kind='refund',**options):
    response=client.post('/api/cases',json={'kind':kind,'mode':'recorded',**options})
    assert response.status_code==200,response.text
    return response.json()


def decisions(client,kind=None):
    rows=client.get('/api/state').json()['decisions']
    return [d for d in rows if kind is None or d['kind']==kind]


def reply(client,d,action='approve',**kwargs):
    return client.post(f"/api/decisions/{d['id']}/respond",json={'action':action,'version':d['version'],**kwargs})


def learn(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    assert reply(client,d,allow_rule=True).status_code==409
    rule=client.get(f"/api/decisions/{d['id']}/rule-preview").json()
    assert rule['eligible']
    assert all(t['passed'] for t in rule['tests'])
    response=reply(client,d,allow_rule=True,rule_fingerprint=rule['fingerprint'])
    assert response.status_code==200,response.text
    return response.json()['rule']


@pytest.mark.parametrize('bad', ['NaN','Infinity','-1','1e999999','abc'])
def test_invalid_money(client,bad):
    assert client.post('/api/preview',json={'fob':{'battery-a':bad}}).status_code==422


@pytest.mark.parametrize('bad',[1.5,True,'10',-1])
def test_integer_vehicle_volume(client,bad):
    assert client.post('/api/preview',json={'annual_volume':bad}).status_code==422


def test_quantity_fob_scope_and_preview_isolation(client):
    result=client.post('/api/preview',json={'annual_volume':10,'fob':{'tires-a':'200'}}).json()
    tires=next(c for c in result['components'] if c['id']=='tires')
    assert tires['quantity']==4 and tires['fob']=='800.00' and tires['duty']=='40.00' and tires['freight']=='40.00'
    assert result['margin_basis']=='20000.00'
    assert result['annual_duty']=='10700.00'
    assert client.post('/api/preview',json={'fob':{'battery-b':'1'}}).status_code==422
    assert client.post('/api/preview',json={'suppliers':{'battery':'battery-c'}}).status_code==422
    start(client,snapshot={'scenario':'increase','fob':{'battery-a':'1'},'annual_volume':1})
    assert decisions(client,'dealer-a')[0]['amount']=='1600.00'
    assert decisions(client,'nonrefundable')[0]['amount']=='2000.00'


def test_full_accounting_exact_effects(client):
    start(client)
    for d in decisions(client):
        if d['kind']!='dealer-b':
            assert reply(client,d).status_code==200
    totals={}
    for entry in client.get('/api/state').json()['journal']:
        for p in entry['lines']:
            totals[p['account']]=totals.get(p['account'],Decimal('0'))+Decimal(p['amount'])
    assert totals['Expenses:TariffCOGS']==Decimal('-4800')
    assert totals['Assets:Inventory']==Decimal('-3200')
    assert totals['Assets:RefundReceivable']==0
    assert totals['Assets:Cash']==8200
    assert totals['Income:Interest']==-200
    assert totals['Liabilities:CustomerCredits']==-1600


def test_gateway_rejects_wrong_model_amount(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    d['amount']='1.00'
    with client.app.state.store.transaction() as db:
        with pytest.raises(Conflict,match='exact recomputation'):
            client.app.state.workflows.approve(db,d)
    assert len(client.get('/api/state').json()['journal'])==1


def test_versions_duplicate_approval_and_audit_are_immutable(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    assert client.post(f"/api/decisions/{d['id']}/respond",json={'action':'approve','version':99}).status_code==409
    with ThreadPoolExecutor(max_workers=2) as pool:
        statuses=list(pool.map(lambda _:reply(client,d).status_code,range(2)))
    assert sorted(statuses)==[200,409]
    state=client.get('/api/state').json()
    assert len([e for e in state['journal'] if e['action']=='dealer-a'])==1
    assert len([e for e in state['events'] if e['kind']=='approved'])==1
    with client.app.state.store.connect() as db:
        for sql in ('DELETE FROM events','UPDATE events SET message="x"','DELETE FROM journal','UPDATE decisions SET payload="{}"','UPDATE actions SET payload="{}"'):
            with pytest.raises(sqlite3.IntegrityError):
                db.execute(sql)


def test_objection_wrong_party_revision_and_reviewed_zero(client):
    start(client)
    original=decisions(client,'dealer-b')[0]
    assert original['unresolved'] and original['amount']=='800.00'
    assert reply(client,original).status_code==409
    first=reply(client,original,'revise',objection='I disagree').json()['decision']
    assert first['previous_id']==original['id'] and first['version']==2 and first['amount']=='800.00' and first['unresolved']
    wrong=reply(client,first,'revise',objection='Here is a waiver',evidence_id='wrong-party-waiver').json()['decision']
    assert wrong['amount']=='800.00' and wrong['unresolved']
    assert reply(client,wrong).status_code==409
    valid=reply(client,wrong,'revise',objection='Exact B waiver',evidence_id='waiver-b').json()['decision']
    assert valid['amount']=='0.00' and not valid['unresolved'] and valid['version']==4
    assert reply(client,valid).status_code==409
    closed=reply(client,valid,'close')
    assert closed.status_code==200 and closed.json()['decision']['status']=='closed'
    history=decisions(client,'dealer-b')
    assert history[0]['evidence']==original['evidence'] and history[0]['objection'] is None
    assert len(history)==4
    assert client.get('/api/state').json()['cases'][0]['status']=='review'


@pytest.mark.parametrize('field,value',[('party','Other'),('version',2),('effective_to','2020-01-01'),('effective_from','2027-01-01'),('coverage',['OTHER']),('contract','wrong'),('signed',False)])
def test_document_checks_are_not_narrative(client,field,value):
    store=client.app.state.store
    with store.transaction() as db:
        document=client.app.state.workflows.evidence(db,'waiver-b')
        document[field]=value
        store.set(db,'evidence_overrides',{'waiver-b':document})
    start(client)
    d=decisions(client,'dealer-b')[0]
    revised=reply(client,d,'revise',evidence_id='waiver-b').json()['decision']
    assert revised['amount']=='800.00' and revised['unresolved']
    assert reply(client,revised).status_code==409


def test_evidence_change_invalidates_approval(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    store=client.app.state.store
    with store.transaction() as db:
        document=client.app.state.workflows.evidence(db,'contract-a')
        document['content']+=' New contract revision arrived.'
        store.set(db,'evidence_overrides',{'contract-a':document})
    assert reply(client,d).status_code==409


def test_supplier_invalidates_prices_and_recomputes(client):
    start(client,'tariff')
    a,b=decisions(client,'price-a')[0],decisions(client,'price-b')[0]
    assert a['amount']=='20800.00' and b['amount']=='20000.00'
    amended=reply(client,b,'revise',evidence_id='amendment-b').json()['decision']
    assert amended['amount']=='20500.00'
    start(client,'sourcing')
    supplier=decisions(client,'supplier')[0]
    assert supplier['amount']=='985.00'
    response=reply(client,supplier)
    assert response.status_code==200 and response.json()['decision']['status']=='closed'
    assert reply(client,a).status_code==409 and reply(client,amended).status_code==409
    a2=[d for d in decisions(client,'price-a') if d['status']=='pending'][0]
    b2=[d for d in decisions(client,'price-b') if d['status']=='pending'][0]
    assert a2['amount']=='19615.00' and b2['amount']=='20000.00'
    assert a2['previous_id']==a['id'] and b2['previous_id']==amended['id']
    assert client.get('/api/world').json()['approved_supplier']=='battery-b'


def test_correcting_entry_does_not_rewrite_posted_journal(client):
    start(client)
    d=decisions(client,'reclass')[0]
    assert reply(client,d).status_code==200
    original=client.get('/api/state').json()['journal'][-1]
    revised=reply(client,d,'revise',evidence_id='corrected-consumption').json()['decision']
    assert revised['after']['cogs_benefit']=='5600.00' and revised['after']['inventory_reduction']=='2400.00'
    assert reply(client,revised).status_code==200
    entries=client.get('/api/state').json()['journal']
    assert entries[-2]==original
    assert entries[-1]['corrects']==d['id']
    assert entries[-1]['lines']==[{'account':'Expenses:TariffCOGS','amount':'-800.00'},{'account':'Assets:Inventory','amount':'800.00'}]
    assert client.get('/api/books').json()['valid']


def test_durable_explicit_learning_first_mode_and_restart(client,tmp_path):
    assert client.get('/api/state').json()['rules']==[]
    rule=learn(client)
    assert rule['limit']=='2000.00'
    assert client.post('/api/replay',json={'learned':False}).status_code==200
    start(client,'repeat',learned=True)
    assert decisions(client,'repeat-credit')[0]['status']=='pending'
    assert not decisions(client,'repeat-credit')[0]['automatic']
    assert client.post('/api/replay',json={'learned':True}).status_code==200
    restarted=TestClient(create_app(tmp_path))
    start(restarted,'repeat')
    d=decisions(restarted,'repeat-credit')[0]
    assert d['status']=='approved' and d['automatic'] and d['rule_id']==rule['id']
    assert reply(restarted,d).status_code==409
    assert restarted.post(f"/api/rules/{rule['id']}/revoke").status_code==200
    restarted.post('/api/replay',json={'learned':True})
    start(restarted,'repeat')
    assert decisions(restarted,'repeat-credit')[0]['status']=='pending'
    with restarted.app.state.store.connect() as db:
        assert db.execute('SELECT COUNT(*) FROM observations').fetchone()[0]>=2
        assert db.execute('SELECT COUNT(DISTINCT epoch) FROM journal').fetchone()[0]>=4


def test_rule_fingerprint_and_cap_cannot_be_invented(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    assert reply(client,d,allow_rule=True,rule_fingerprint='fake').status_code==409
    assert client.get('/api/state').json()['rules']==[]
    b=decisions(client,'dealer-b')[0]
    assert not client.get(f"/api/decisions/{b['id']}/rule-preview").json()['eligible']


def test_serialized_revocation_wins_before_auto_gateway(client):
    rule=learn(client)
    client.post('/api/replay',json={'learned':True})
    flow=client.app.state.workflows;store=client.app.state.store
    case=flow.create_case('repeat','recorded')
    with store.transaction() as db:
        d=flow.propose(db,case['id'],'repeat-credit')
    assert client.post(f"/api/rules/{rule['id']}/revoke").status_code==200
    with store.transaction() as db:
        with pytest.raises(Conflict,match='revoked'):
            flow.approve(db,d,automatic_rule=rule['id'])
    assert len(client.get('/api/state').json()['journal'])==1


def test_export_failure_recovers_without_duplicate_post(client,monkeypatch):
    import tariffic.store as module
    start(client)
    d=decisions(client,'dealer-a')[0]
    original_replace=module.os.replace
    monkeypatch.setattr(module.os,'replace',lambda *_:(_ for _ in ()).throw(OSError('disk unavailable')))
    assert reply(client,d).status_code==200
    assert client.get('/api/books').json()['export_error']
    monkeypatch.setattr(module.os,'replace',original_replace)
    books=client.get('/api/books').json()
    assert books['valid'] and not books['export_error']
    assert len([r for r in client.get('/api/state').json()['journal'] if r['action']=='dealer-a'])==1


def test_recorded_runs_make_zero_network_calls(client,monkeypatch):
    import httpx
    from anthropic import Anthropic
    def denied(*args,**kwargs):
        raise AssertionError('Network accessed in recorded run')
    monkeypatch.setattr(httpx.Client,'send',denied)
    # The in-process test transport also uses send; call runner directly.
    monkeypatch.setattr(Anthropic,'__init__',denied)
    flow=client.app.state.workflows
    case=flow.create_case('refund','recorded')
    client.app.state.runner.run(case['id'])
    state=client.app.state.store.state()
    assert state['cases'][0]['status']=='review' and len(state['decisions'])==5
    assert any('Recorded simulation' in e['message'] for e in state['events'])


def test_missing_live_configuration_is_blocked_not_faked(client,monkeypatch):
    monkeypatch.delenv('ANTHROPIC_API_KEY',raising=False)
    response=client.post('/api/cases',json={'kind':'tariff','mode':'live'})
    assert response.status_code==200
    state=client.get('/api/state').json()
    assert state['cases'][0]['status']=='blocked' and state['decisions']==[]


def test_agent_tool_scope_and_no_posting_access(client):
    from tariffic.agents import TOOLS
    names={t['name'] for t in TOOLS}
    assert not names & {'approve','post','authorize_rule'}
    flow=client.app.state.workflows;store=client.app.state.store
    case=flow.create_case('sourcing','recorded')
    with store.transaction() as db:
        with pytest.raises(ValueError):
            client.app.state.runner.tool(db,case['id'],'Sourcing','calculate',{'kind':'receipt'})
        with pytest.raises(ValueError):
            client.app.state.runner.tool(db,case['id'],'Sourcing','approve',{})
        with pytest.raises(ValueError):
            client.app.state.runner.tool(db,case['id'],'Sourcing','calculate',{'kind':'supplier','amount':'1'})


def test_correction_cannot_branch_from_already_revised_posting(client):
    start(client)
    d=decisions(client,'reclass')[0]
    assert reply(client,d).status_code==200
    revised=reply(client,d,'revise',evidence_id='corrected-consumption').json()['decision']
    assert reply(client,revised).status_code==200
    assert reply(client,d,'revise',evidence_id='corrected-consumption').status_code==409


@pytest.mark.parametrize('bad',[{'limit':'2001.00'},{'version':2},{'document_versions':{'contract-a':2}}])
def test_rule_limits_and_versions_are_enforced_again_at_gateway(client,bad):
    rule=learn(client)
    store=client.app.state.store
    client.post('/api/replay',json={'learned':False})
    start(client,'repeat')
    d=decisions(client,'repeat-credit')[0]
    with store.transaction() as db:
        modified={**rule,**bad}
        assert not client.app.state.workflows.rule_matches(db,modified,d)
        with pytest.raises(sqlite3.IntegrityError,match='immutable authorization'):
            db.execute('UPDATE rules SET payload=? WHERE id=?',(canonical(modified),rule['id']))
    assert d['status']=='pending' and not d['automatic']


def test_duplicate_cases_cannot_credit_same_historical_invoice(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    assert reply(client,d).status_code==200
    start(client)
    second=decisions(client,'dealer-a')[-1]
    assert reply(client,second).status_code==409
    assert len([j for j in client.get('/api/state').json()['journal'] if j['action']=='dealer-a'])==1


def test_gateway_crash_rolls_back_action_journal_event_and_rule(client,monkeypatch):
    start(client)
    d=decisions(client,'dealer-a')[0]
    previewed=client.get(f"/api/decisions/{d['id']}/rule-preview").json()
    store=client.app.state.store
    original_event=store.event
    def crash(db,case_id,actor,kind,message,data=None,id=None):
        if kind=='approved':
            raise sqlite3.OperationalError('simulated crash before commit')
        return original_event(db,case_id,actor,kind,message,data,id)
    monkeypatch.setattr(store,'event',crash)
    with pytest.raises(sqlite3.OperationalError):
        client.app.state.workflows.respond(d['id'],{'action':'approve','version':1,'allow_rule':True,'rule_fingerprint':previewed['fingerprint']})
    state=store.state()
    assert len(state['journal'])==1 and state['rules']==[]
    assert next(row for row in state['decisions'] if row['id']==d['id'])['status']=='pending'
    assert not any(e['kind']=='approved' for e in state['events'])
    monkeypatch.setattr(store,'event',original_event)
    assert reply(client,d).status_code==200


def test_concurrent_revoke_and_auto_are_serialized(client):
    from threading import Barrier
    rule=learn(client)
    client.post('/api/replay',json={'learned':True})
    store=client.app.state.store;flow=client.app.state.workflows
    case=flow.create_case('repeat','recorded')
    with store.transaction() as db:
        d=flow.propose(db,case['id'],'repeat-credit')
    barrier=Barrier(2)
    def approve_auto():
        barrier.wait()
        try:
            with store.transaction() as db:
                flow.approve(db,d,automatic_rule=rule['id'])
            return 'approved'
        except Conflict:
            return 'blocked'
    def revoke():
        barrier.wait()
        return client.post(f"/api/rules/{rule['id']}/revoke").status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        first=pool.submit(approve_auto);second=pool.submit(revoke)
        result=first.result();assert second.result()==200
    state=store.state()
    automatic=[e for e in state['events'] if e['kind']=='approved']
    if result=='approved':
        assert len(automatic)==1
        assert [e['kind'] for e in state['events']].index('approved') < [e['kind'] for e in state['events']].index('rule_revoked')
    else:
        assert automatic==[]
    assert state['rules'][0]['revoked']


def test_model_financial_fields_and_string_booleans_are_rejected(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    assert reply(client,d,amount='0').status_code==422
    assert reply(client,d,allow_rule='true').status_code==422
    assert client.post('/api/replay',json={'learned':'true'}).status_code==422


def test_bad_historical_source_cannot_create_approvable_proposal(client):
    store=client.app.state.store
    with store.transaction() as db:
        document=client.app.state.workflows.evidence(db,'refund-remittance')
        document['party']='Unrelated organization'
        store.set(db,'evidence_overrides',{'refund-remittance':document})
    start(client)
    d=decisions(client,'receipt')[0]
    assert d['unresolved'] and reply(client,d).status_code==409


def test_pinned_alternate_quote_forecast_matches_preview(client):
    snapshot={'scenario':'increase','suppliers':{'battery':'battery-b'},'annual_volume':250}
    expected=client.post('/api/preview',json=snapshot).json()
    start(client,'tariff',snapshot=snapshot)
    d=decisions(client,'forecast')[0]
    assert d['after']['per_vehicle']==expected['landed']=='16365.00'
    assert d['after']['annual_volume']==250 and d['after']['annual_cost']=='4091250.00'
    assert d['after']['quote_ids']['battery']=='Q-BATTERY-B-v1'
    assert reply(client,d).status_code==200


def test_sourcing_honors_selected_quote_and_scenario(client):
    snapshot={'scenario':'baseline','suppliers':{'battery':'battery-b'}}
    expected=client.post('/api/preview',json=snapshot).json()
    start(client,'sourcing',snapshot=snapshot)
    d=decisions(client,'supplier')[0]
    assert d['after']['vehicle_cost']==expected['landed'] and d['after']['supplier']=='battery-b'
    assert d['after']['scenario']=='baseline' and not d['unresolved']
    assert reply(client,d).status_code==200


def test_manual_fob_is_hypothetical_forecast_and_never_purchase_authority(client):
    snapshot={'scenario':'increase','suppliers':{'battery':'battery-b'},'fob':{'battery-b':'7000'}}
    expected=client.post('/api/preview',json=snapshot).json()
    start(client,'tariff',snapshot=snapshot)
    forecast=decisions(client,'forecast')[0]
    assert forecast['after']['per_vehicle']==expected['landed']
    assert forecast['after']['hypothetical']
    assert reply(client,forecast).status_code==200
    start(client,'sourcing',snapshot=snapshot)
    purchase=decisions(client,'supplier')[0]
    assert purchase['unresolved'] and purchase['after']['purchase_request'] is None
    assert reply(client,purchase).status_code==409
    assert client.get('/api/world').json()['approved_supplier']=='battery-a'
    assert len(client.get('/api/state').json()['journal'])==1


def test_supplier_change_carries_unresolved_price_objection(client):
    start(client,'tariff')
    original=decisions(client,'price-a')[0]
    disputed=reply(client,original,'revise',objection='Do not approve this price without contract evidence').json()['decision']
    assert disputed['unresolved']
    start(client,'sourcing')
    supplier=decisions(client,'supplier')[0]
    assert reply(client,supplier).status_code==200
    replacement=[d for d in decisions(client,'price-a') if d['status']=='pending'][0]
    assert replacement['amount']=='19615.00'
    assert replacement['objection']==disputed['objection'] and replacement['unresolved']
    assert reply(client,replacement).status_code==409


def test_closed_posting_can_have_linked_correcting_proposal(client):
    start(client)
    original=decisions(client,'reclass')[0]
    assert reply(client,original).status_code==200
    assert reply(client,original,'close').status_code==200
    response=reply(client,original,'revise',evidence_id='corrected-consumption')
    assert response.status_code==200,response.text
    correction=response.json()['decision']
    assert correction['previous_id']==original['id'] and correction['amount']=='2400.00'
    assert next(d for d in decisions(client,'reclass') if d['id']==original['id'])['status']=='closed'
    assert reply(client,correction).status_code==200
    entries=client.get('/api/state').json()['journal']
    assert entries[-2]['lines'][0]['amount']=='3200.00'
    assert entries[-1]['lines'][0]['amount']=='-800.00'
    assert entries[-1]['corrects']==original['id']


def test_preview_savings_per_vehicle_and_zero_annual_volume(client):
    body={'scenario':'increase','suppliers':{'battery':'battery-b'},'annual_volume':1000}
    result=client.post('/api/preview',json=body).json()
    assert result['projected_savings_per_vehicle']=='985.00'
    assert result['projected_savings']=='985000.00'
    result=client.post('/api/preview',json={**body,'annual_volume':0}).json()
    assert result['projected_savings_per_vehicle']=='985.00'
    assert result['projected_savings']=='0.00' and result['annual_duty']=='0.00'


def test_original_proposal_retains_evidence_after_source_changes(client):
    start(client,'tariff')
    original=decisions(client,'price-a')[0]
    snapshot=next(d for d in original['evidence_snapshots'] if d['id']=='contract-a')
    store=client.app.state.store
    with store.transaction() as db:
        changed=client.app.state.workflows.evidence(db,'contract-a')
        changed={**changed,'version':2,'content':'Changed contract wording after review.'}
        store.set(db,'evidence_overrides',{'contract-a':changed})
    historical=next(d for d in decisions(client,'price-a') if d['id']==original['id'])
    assert next(d for d in historical['evidence_snapshots'] if d['id']=='contract-a')==snapshot
    assert snapshot['version']==1 and snapshot['content']!='Changed contract wording after review.'
    assert reply(client,historical).status_code==409


def test_closed_pending_proposal_never_executes_or_grants_permission(client):
    start(client)
    d=decisions(client,'dealer-a')[0]
    assert reply(client,d,'close').status_code==200
    state=client.get('/api/state').json()
    assert len(state['journal'])==1 and state['rules']==[]
    assert any(e['kind']=='closed' and e['data']['without_execution'] for e in state['events'])


def test_independent_invoice_uses_its_own_refund_record(client):
    store=client.app.state.store
    with store.transaction() as db:
        invoice=client.app.state.workflows.evidence(db,'repeat-invoice')
        store.set(db,'evidence_overrides',{'repeat-invoice':{**invoice,'eligible_refund':'450.25'}})
    start(client,'repeat')
    d=decisions(client,'repeat-credit')[0]
    assert d['amount']=='450.25'
    assert reply(client,d).status_code==200


def test_erp_correction_cannot_replace_customs_principal(client):
    start(client)
    d=decisions(client,'reclass')[0]
    assert reply(client,d).status_code==200
    store=client.app.state.store
    with store.transaction() as db:
        doc=client.app.state.workflows.evidence(db,'corrected-consumption')
        store.set(db,'evidence_overrides',{'corrected-consumption':{**doc,'principal':'1000','consumed':30,'received':100}})
    correction=reply(client,d,'revise',evidence_id='corrected-consumption').json()['decision']
    assert correction['amount']=='3200.00' and correction['unresolved']
    assert reply(client,correction).status_code==409


def test_allocation_example_and_repeat_calculate_from_inputs():
    from tariffic.domain import refund_allocation
    assert refund_allocation('1000',20,100)['cogs_benefit']=='200.00'
    assert refund_allocation('1000',30,100)['inventory_reduction']=='700.00'
    assert refund_allocation('2000',50,200)['cogs_benefit']=='500.00'


def test_history_retains_old_encounter_sources_after_replay(client):
    start(client,'tariff')
    d=decisions(client,'price-a')[0]
    assert client.post('/api/replay',json={'learned':False}).status_code==200
    assert client.get('/api/state').json()['decisions']==[]
    archive=client.get('/api/history').json()
    saved=next(p for p in archive['decisions'] if p['id']==d['id'])
    assert saved['evidence_snapshots']==d['evidence_snapshots']
    assert len({e['epoch'] for e in archive['events']})==2


def test_cfo_can_accept_supported_explanation_then_approve_once(client):
    start(client,'tariff')
    original=decisions(client,'price-b')[0]
    disputed=reply(client,original,'revise',objection='Add800 to Dealer B too').json()['decision']
    assert disputed['amount']=='20000.00' and reply(client,disputed).status_code==409
    accepted=reply(client,disputed,'accept_explanation').json()['decision']
    assert accepted['previous_id']==disputed['id'] and accepted['amount']=='20000.00'
    assert not accepted['unresolved'] and reply(client,accepted).status_code==200
    assert client.get('/api/state').json()['rules']==[]


def test_accepting_explanation_cannot_resolve_ambiguous_contract(client):
    start(client)
    original=decisions(client,'dealer-b')[0]
    disputed=reply(client,original,'revise',objection='Explain why this is unresolved').json()['decision']
    assert reply(client,disputed,'accept_explanation').status_code==409


def test_authorized_contract_does_not_pin_a_future_invoice_hash(client):
    rule=learn(client)
    assert set(rule['scope']['document_hashes'])=={'contract-a'}
    client.post('/api/replay',json={'learned':True})
    store=client.app.state.store
    with store.transaction() as db:
        invoice=client.app.state.workflows.evidence(db,'repeat-invoice')
        store.set(db,'evidence_overrides',{'repeat-invoice':{**invoice,'eligible_refund':'450.25','content':'New independent verified refund record450.25'}})
    start(client,'repeat')
    d=decisions(client,'repeat-credit')[0]
    assert d['amount']=='450.25' and d['automatic'] and d['status']=='approved'
