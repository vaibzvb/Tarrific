from types import SimpleNamespace
from fastapi.testclient import TestClient
from tariffic.app import create_app


def test_live_model_is_bounded_and_never_gets_posting_tool(tmp_path,monkeypatch):
    requests=[]
    def create(**kwargs):
        requests.append(kwargs)
        assert not {'approve','post'} & {t['name'] for t in kwargs['tools']}
        if len(requests) in (1,3):
            kinds=['nonrefundable','reclass','receipt'] if len(requests)==1 else ['dealer-a','dealer-b']
            class Block:
                type='tool_use';name='calculate'
                def __init__(self,kind):self.id=kind;self.input={'kind':kind}
                def model_dump(self,**kwargs):return {'type':self.type,'id':self.id,'name':self.name,'input':self.input}
            return SimpleNamespace(content=[Block(kind) for kind in kinds],stop_reason='tool_use',model='mock-model')
        return SimpleNamespace(content=[],stop_reason='end_turn',model='mock-model')
    client=TestClient(create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create))))
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-test-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-test-model')
    client.post('/api/cases',json={'kind':'refund','mode':'live'})
    state=client.get('/api/state').json()
    assert len(requests)==4 and len(state['decisions'])==5
    assert state['cases'][0]['status']=='review'
    assert len(state['journal'])==1


def test_tool_loop_exhaustion_blocks_without_proposals(tmp_path,monkeypatch):
    requests=[]
    class Block:
        type='tool_use';id='tool-call';name='inspect_records';input={}
        def model_dump(self,**kwargs):
            return {'type':self.type,'id':self.id,'name':self.name,'input':self.input}
    def create(**kwargs):
        requests.append(kwargs)
        return SimpleNamespace(content=[Block()],stop_reason='tool_use',model='mock-model')
    client=TestClient(create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create))))
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-test-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-test-model')
    client.post('/api/cases',json={'kind':'tariff','mode':'live'})
    state=client.get('/api/state').json()
    assert len(requests)==2 and state['cases'][0]['status']=='blocked'
    assert state['decisions']==[] and len(state['journal'])==1


def test_provider_failure_has_no_automatic_retries_or_key_leak(tmp_path,monkeypatch):
    requests=[]
    def create(**kwargs):
        requests.append(kwargs)
        raise RuntimeError('private-test-key should never be echoed')
    client=TestClient(create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create))))
    monkeypatch.setenv('ANTHROPIC_API_KEY','private-test-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-test-model')
    client.post('/api/cases',json={'kind':'sourcing','mode':'live'})
    state=client.get('/api/state').json()
    assert len(requests)==1 and state['cases'][0]['status']=='blocked'
    assert 'private-test-key' not in str(state)


def test_live_cannot_claim_success_without_required_calculations(tmp_path,monkeypatch):
    requests=[]
    def create(**kwargs):
        requests.append(kwargs)
        return SimpleNamespace(content=[],stop_reason='end_turn',model='mock-model')
    client=TestClient(create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create))))
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-test-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-test-model')
    client.post('/api/cases',json={'kind':'refund','mode':'live'})
    state=client.get('/api/state').json()
    assert state['cases'][0]['status']=='blocked'
    assert state['decisions']==[] and len(state['journal'])==1


def test_nonbinding_handoff_is_bounded_without_discarding_valid_calculation(tmp_path,monkeypatch):
    requests=[]
    class Block:
        type='tool_use'
        def __init__(self,name,args):self.id=name;self.name=name;self.input=args
        def model_dump(self,**kwargs):return {'type':self.type,'id':self.id,'name':self.name,'input':self.input}
    def create(**kwargs):
        requests.append(kwargs)
        blocks=[Block('calculate',{'kind':'supplier'})] if len(requests)==1 else [Block('handoff',{'text':'Review the qualified quote. '*150})]
        return SimpleNamespace(content=blocks,stop_reason='tool_use',model='mock-model')
    client=TestClient(create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create))))
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-test-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-test-model')
    client.post('/api/cases',json={'kind':'sourcing','mode':'live'})
    state=client.get('/api/state').json()
    assert state['cases'][0]['status']=='review' and len(requests)==2
    handoff=next(e for e in state['events'] if e['kind']=='tool' and e['data']['tool']=='handoff')
    assert handoff['data']['result']['truncated'] and len(handoff['data']['arguments']['text'])==1000


def test_last_response_calculation_can_handoff_without_a_third_model_call(tmp_path,monkeypatch):
    requests=[]
    class Block:
        type='tool_use'
        def __init__(self,name,args):self.id=name;self.name=name;self.input=args
        def model_dump(self,**kwargs):return {'type':self.type,'id':self.id,'name':self.name,'input':self.input}
    def create(**kwargs):
        requests.append(kwargs)
        block=Block('inspect_records',{}) if len(requests)==1 else Block('calculate',{'kind':'supplier'})
        return SimpleNamespace(content=[block],stop_reason='tool_use',model='mock-model')
    monkeypatch.setenv('ANTHROPIC_API_KEY','offline-key')
    monkeypatch.setenv('ANTHROPIC_MODEL','offline-model')
    client=TestClient(create_app(tmp_path,anthropic_factory=lambda:SimpleNamespace(messages=SimpleNamespace(create=create))))
    client.post('/api/cases',json={'kind':'sourcing','mode':'live','snapshot':{'scenario':'increase','suppliers':{'battery':'battery-b'}}})
    state=client.get('/api/state').json()
    assert len(requests)==2 and state['cases'][0]['status']=='review'
    assert state['decisions'][0]['amount']=='985.00' and state['decisions'][0]['status']=='pending'
    assert any(e['kind']=='bounded_handoff' for e in state['events'])
    assert len(state['journal'])==1
