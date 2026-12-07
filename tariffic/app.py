from __future__ import annotations

import os
import json
from pathlib import Path
from typing import Literal
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, field_validator
from dotenv import load_dotenv
from .agents import Runner, model_name
from .domain import decimal, preview, supplier_comparison, world_data
from .sources import Sources
from .store import Conflict, Store
from .workflows import Workflows

ROOT=Path(__file__).resolve().parent.parent


class StrictModel(BaseModel):
    model_config=ConfigDict(extra='forbid')


class PreviewRequest(StrictModel):
    scenario:Literal['baseline','increase','refund']='baseline'
    suppliers:dict[StrictStr,StrictStr]=Field(default_factory=dict)
    fob:dict[StrictStr,StrictStr]=Field(default_factory=dict)
    annual_volume:StrictInt=Field(default=1000,ge=0,le=1000000)

    @field_validator('fob')
    @classmethod
    def finite_amounts(cls,value):
        for amount in value.values():
            decimal(amount)
        return value


class CaseRequest(StrictModel):
    kind:Literal['tariff','sourcing','refund','repeat']
    mode:Literal['recorded','live']='recorded'
    snapshot:PreviewRequest|None=None
    learned:StrictBool|None=None
    intent:Literal['investigate','record_audit','mark_review']='investigate'
    component_id:Literal['steel','battery','tires','glass']|None=None


class RespondRequest(StrictModel):
    action:Literal['approve','revise','close','accept_explanation']
    version:StrictInt=Field(ge=1)
    objection:StrictStr|None=Field(default=None,max_length=2000)
    evidence_id:StrictStr|None=Field(default=None,max_length=80,pattern=r'^[a-z0-9-]+$')
    allow_rule:StrictBool=False
    rule_fingerprint:StrictStr|None=Field(default=None,max_length=64)


class ReplayRequest(StrictModel):
    learned:StrictBool=False


def create_app(data_dir=None,*,anthropic_factory=None,source_client_factory=None):
    load_dotenv(ROOT/'.env',override=False)
    app=FastAPI(title='Tariffic',description='Fictional V1 vehicle finance simulation. Human CFO controls all approvals.')
    store=Store(data_dir or os.getenv('TARIFFIC_DATA_DIR',ROOT/'.local'/'tariffic'))
    workflows=Workflows(store)
    runner=Runner(workflows,anthropic_factory)
    sources=Sources(store,source_client_factory)
    app.state.store=store;app.state.workflows=workflows;app.state.runner=runner;app.state.sources=sources

    @app.exception_handler(Conflict)
    async def conflict(_,exc):
        return JSONResponse({'detail':str(exc)},status_code=409)

    @app.exception_handler(KeyError)
    async def missing(_,exc):
        return JSONResponse({'detail':str(exc).strip("'")},status_code=404)

    @app.exception_handler(ValueError)
    async def invalid(_,exc):
        return JSONResponse({'detail':str(exc)},status_code=422)

    @app.get('/api/health')
    def health():
        return {'ok':True,'service':'Tariffic','recorded_available':True}

    @app.get('/api/world')
    def world():
        data=world_data()
        with store.connect() as db:
            data['approved_supplier']=store.get(db,'approved_supplier')
            data['revision']=store.get(db,'revision')
            data['evidence']=[workflows.evidence(db,d['id']) for d in data['evidence']]
        data['live']={'configured':bool(os.getenv('ANTHROPIC_API_KEY') and model_name()),'model':model_name()}
        data['sources']=sources.status()
        return data

    @app.post('/api/preview')
    def calculate(request:PreviewRequest):
        with store.connect() as db:
            return preview(request.model_dump(),store.get(db,'approved_supplier'))

    @app.post('/api/cases')
    def create_case(request:CaseRequest,tasks:BackgroundTasks):
        snapshot=request.snapshot.model_dump() if request.snapshot else None
        if snapshot:
            with store.connect() as db:
                preview(snapshot,store.get(db,'approved_supplier'))
        case=workflows.create_case(request.kind,request.mode,snapshot,request.learned,intent=request.intent,component_id=request.component_id)
        tasks.add_task(runner.run,case['id'])
        return case

    @app.post('/api/components/{id}/suppliers')
    def compare_suppliers(id:str,request:PreviewRequest):
        with store.connect() as db:
            return supplier_comparison(id,request.model_dump(),store.get(db,'approved_supplier'))

    @app.get('/api/state')
    def state():
        return {**store.state(),'sources':sources.status()}

    @app.get('/api/history')
    def history():
        with store.connect() as db:
            events=[{**dict(r),'data':json.loads(r['data'])} for r in db.execute('SELECT id,epoch,case_id,actor,kind,message,created_at,data FROM events ORDER BY rowid')]
            decisions=[{**json.loads(r['payload']),'status':r['status'],'epoch':r['epoch']} for r in db.execute('SELECT epoch,payload,status FROM decisions ORDER BY rowid')]
            return {'events':events,'decisions':decisions,'current_epoch':store.epoch(db)}

    @app.get('/api/decisions/{id}/rule-preview')
    def rule_preview(id:str):
        with store.connect() as db:
            decision=store.decision(db,id)
            return workflows.rule_preview(db,decision)

    @app.post('/api/decisions/{id}/respond')
    def respond(id:str,request:RespondRequest):
        return workflows.respond(id,request.model_dump())

    @app.post('/api/rules/{id}/revoke')
    def revoke(id:str):
        with store.transaction() as db:
            row=db.execute('SELECT payload FROM rules WHERE id=?',(id,)).fetchone()
            if not row:
                raise KeyError('Rule not found')
            db.execute('UPDATE rules SET revoked=1 WHERE id=?',(id,))
            store.event(db,None,'Human CFO','rule_revoked','Rule revoked in the same serialized store used by automatic posting',{'rule_id':id})
        return {'id':id,'revoked':True}

    @app.get('/api/evidence/{id}')
    def evidence(id:str):
        with store.connect() as db:
            return workflows.evidence(db,id)

    @app.get('/api/books')
    def books():
        return store.export()

    @app.post('/api/replay')
    def replay(request:ReplayRequest):
        with store.transaction() as db:
            if db.execute('SELECT 1 FROM cases WHERE epoch=? AND status IN ("running","queued")',(store.epoch(db),)).fetchone():
                raise Conflict('Wait for the current worker run before replaying')
            store.reset(db,request.learned)
        store.export()
        return {**store.state(),'sources':sources.status()}

    @app.post('/api/sources/refresh')
    def refresh():
        return sources.refresh()

    @app.post('/api/demo/reset')
    def clean_start(request:StrictModel):
        with store.transaction() as db:
            store.clean_start(db)
        store.export()
        return {**store.state(),'sources':sources.status()}

    @app.get('/{path:path}',include_in_schema=False)
    def frontend(path:str):
        if path.startswith('api/'):
            raise HTTPException(404,'API endpoint not found')
        dist=ROOT/'frontend'/'dist'
        asset=(dist/path).resolve()
        if asset.is_relative_to(dist.resolve()) and asset.is_file():
            return FileResponse(asset)
        if (dist/'index.html').exists():
            return FileResponse(dist/'index.html')
        return JSONResponse({'service':'Tariffic','frontend':'Build frontend/dist to serve the workspace.','api':'/api/world'})
    return app
