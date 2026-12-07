from __future__ import annotations

import json
from decimal import Decimal
from .domain import TODAY, canonical, decimal, digest, document_check, line, money, preview, refund_allocation, world_data
from .store import Conflict, now, uid

TITLES={
 'forecast':'Approve the next ten-vehicle forecast', 'supplier':'Approve qualified Battery B purchase request',
 'price-a':'Dealer A: apply actual remaining duty', 'price-b':'Dealer B: respect the fixed-price contract',
 'nonrefundable':'Correct the nonrefundable portion', 'reclass':'Allocate the refund to inventory',
 'receipt':'Reconcile the customs cash receipt', 'dealer-a':'Credit Dealer A’s two sold vehicles',
 'dealer-b':'Resolve Dealer B’s ambiguous refund clause', 'repeat-credit':'Dealer A: independent invoice refund',
}
BASE_EVIDENCE={
 'forecast':['tariff-notice'], 'supplier':['quote-b','tariff-notice'], 'price-a':['contract-a','tariff-notice'],
 'price-b':['contract-b','tariff-notice'], 'nonrefundable':['historical-books','refund-remittance'],
 'reclass':['historical-books','refund-remittance'], 'receipt':['refund-remittance'],
 'dealer-a':['contract-a','historical-books','refund-remittance'], 'dealer-b':['contract-b','historical-books'],
 'repeat-credit':['contract-a','repeat-invoice'],
}
ROLES={'Tariffs & Accounting':['forecast','nonrefundable','reclass','receipt'], 'Sourcing':['supplier'], 'Contract Review':['price-a','price-b','dealer-a','dealer-b','repeat-credit']}


class Workflows:
    def __init__(self,store):
        self.store=store

    def evidence(self,db,id):
        docs=self.store.get(db,'evidence_overrides',{})
        document=docs.get(id) or next((d for d in world_data()['evidence'] if d['id']==id),None)
        if not document:
            row=db.execute('SELECT payload FROM sources WHERE id=?',(id,)).fetchone()
            document=json.loads(row[0]) if row else None
        if not document:
            raise KeyError('Evidence not found')
        return document

    def calculate(self,db,kind,attached=None,snapshot=None):
        if kind not in TITLES:
            raise ValueError('Unsupported deterministic action')
        ids=BASE_EVIDENCE[kind]+([attached] if attached and attached not in BASE_EVIDENCE[kind] else [])
        documents=[self.evidence(db,id) for id in ids]
        checks=[dict(label='Deterministic calculation',passed=True,detail='Computed from recorded records with Decimal; preview and model amounts are excluded.')]
        for id in BASE_EVIDENCE[kind]:
            expected=next(d for d in world_data()['evidence'] if d['id']==id)
            self.validate_document(db,id,expected['party'],expected['contract'],expected['coverage'][0],checks)
        selected=self.store.get(db,'approved_supplier','battery-a')
        historical=world_data()['historical']
        principal=decimal(historical['principal'])
        booked=decimal(historical['booked_receivable'])
        interest=decimal(historical['interest'])
        current=preview({'scenario':'increase'},selected)
        before={}; after={}; lines=[]; unresolved=False
        if kind=='forecast':
            current=preview(snapshot or {'scenario':'increase'},selected)
            baseline=preview({'scenario':'baseline'})
            amount=decimal(current['landed'])*10
            before={'per_vehicle':baseline['landed'],'batch':'165500.00'}
            after={'per_vehicle':current['landed'],'batch':money(amount),'batch_increase':money(amount-Decimal('165500')),'quantity':10,'wholesale_basis':'20000.00','annual_volume':current['annual_volume'],'annual_cost':money(decimal(current['landed'])*current['annual_volume']),'hypothetical':bool(snapshot and snapshot.get('fob')),'quote_ids':self.selected_quotes(current)}
            explanation='Pinned '+current['scenario']+' forecast for ten planned vehicles; annual volume and manual FOB assumptions are recorded separately. Recorded incumbent duty rises800 per vehicle. Forecast approval never changes historical books.'
        elif kind=='supplier':
            request={**(snapshot or {'scenario':'increase'}),'suppliers':{**(snapshot or {}).get('suppliers',{})}}
            target=request['suppliers'].get('battery','battery-b')
            request['suppliers']['battery']=target
            candidate=preview(request,selected)
            baseline_request={'scenario':request.get('scenario','increase')}
            current=preview(baseline_request,selected)
            amount=decimal(current['landed'])-decimal(candidate['landed'])
            battery=next(c for c in candidate['components'] if c['id']=='battery')
            supported=True
            for component in world_data()['components']:
                for supplier in component['suppliers']:
                    assumption=request.get('fob',{}).get(supplier['id'])
                    if assumption is not None and decimal(assumption)!=decimal(supplier['fob']):
                        supported=False
            if any(component!='battery' and supplier!=component+'-a' for component,supplier in request['suppliers'].items()):
                supported=False
            checks.append(dict(label='Authoritative purchase quote',passed=supported,detail='Selected valid quote IDs support this battery purchase.' if supported else 'Manual FOB or another-component sourcing assumption is hypothetical. A matching authoritative quote is required before a purchase request can be approved.'))
            unresolved=not supported
            quote_id=self.selected_quotes(candidate)['battery']
            before={'supplier':selected,'vehicle_cost':current['landed']}
            after={'supplier':target,'vehicle_cost':candidate['landed'],'battery_landed':battery['landed'],'batch_savings':money(amount*10),'purchase_request':'10 qualified V1 battery packs, quote '+quote_id if supported else None,'quote_ids':self.selected_quotes(candidate),'hypothetical':not supported,'scenario':candidate['scenario']}
            explanation='Investigate the pinned selected battery quote and preview scenario. Only an authoritative qualified quote supports a purchase request. Battery B is8915 under its5% rate; incompatible Battery C is excluded.'
        elif kind in ('price-a','price-b'):
            duty=decimal(current['duty'])-Decimal('1050')
            price=Decimal('20000')+duty if kind=='price-a' else Decimal('20000')
            applicable=False
            if attached=='amendment-b' and kind=='price-b':
                applicable=self.validate_document(db,attached,'Dealer B','DEALER-B-V1','batch-10',checks)
                if applicable:
                    price+=min(max(duty,Decimal('0')),decimal(self.evidence(db,attached)['cap']))
            elif attached:
                checks.append(dict(label='Applicable amendment',passed=False,detail='Only the exact Dealer B amendment may change this fixed-price proposal.'))
            amount=price
            before={'wholesale':'20000.00','supplier':selected}
            after={'wholesale':money(price),'duty_delta':money(duty),'amendment_applied':applicable,'supplier':selected}
            if kind=='price-a':
                explanation=f"Dealer A's contract follows actual duty. Current duty differs from the original 1050.00 by {money(duty)} per vehicle, giving a dealer price of {money(price)}. This creates a local pricing record; no invoice is sent."
            elif applicable:
                explanation=f"Dealer B's matching amendment permits the smaller of the positive remaining duty increase and its cap. Verified duty change is {money(duty)}; the resulting price is {money(price)}."
            else:
                explanation="Dealer B's agreement fixes the wholesale price at $20,000. No matching amendment permits an extra tariff charge. An instruction to charge more does not change the contract."
            unresolved=bool(attached and not applicable)
        elif kind=='nonrefundable':
            amount=booked-principal; lines=[line('Expenses:TariffCOGS',amount),line('Assets:RefundReceivable',-amount)]
            before={'receivable':money(booked)};after={'receivable':money(principal),'nonrefundable':money(amount)}
            explanation='Reverse the2000 nonrefundable principal from the10000 booked receivable by debiting tariff COGS and crediting receivable.'
        elif kind=='reclass':
            consumed=historical['sold']; received=historical['quantity']
            applicable=False
            if attached=='corrected-consumption':
                applicable=self.validate_document(db,attached,'Voltline Motors','V1-HISTORY','historical-10',checks)
                if applicable:
                    document=self.evidence(db,attached)
                    same_principal=decimal(document['principal'])==principal
                    checks.append(dict(label='Original refund principal',passed=same_principal,detail='An ERP consumption correction cannot change Customs principal.'))
                    if same_principal:
                        consumed=document['consumed'];received=document['received']
                    else:
                        applicable=False
            elif attached:
                checks.append(dict(label='Applicable consumption evidence',passed=False,detail='Unrelated evidence cannot change allocations.'))
            allocation=refund_allocation(principal,consumed,received)
            amount=decimal(allocation['inventory_reduction'])
            lines=[line('Expenses:TariffCOGS',amount),line('Assets:Inventory',-amount)]
            before={'allocation':'Entire refund credited to COGS'}
            after=allocation
            explanation=f"Allocate {money(principal)} eligible principal using {consumed} of {received} vehicles sold: {allocation['cogs_benefit']} COGS benefit and {allocation['inventory_reduction']} inventory reduction. A consumption correction preserves Customs principal."
            unresolved=bool(attached and not applicable)
        elif kind=='receipt':
            amount=principal+interest;lines=[line('Assets:Cash',amount),line('Assets:RefundReceivable',-principal),line('Income:Interest',-interest)]
            before={'eligible_receivable':money(principal)};after={'cash':money(amount),'principal':money(principal),'interest':money(interest)}
            explanation='8200 cash clears8000 eligible refund principal;200 is interest income, never tariff savings.'
        else:
            if kind=='dealer-a':
                amount=principal/Decimal(historical['quantity'])*historical['dealer_a_sold'];coverage='A-SOLD-1';party='Dealer A';contract='DEALER-A-V1'
                for invoice in ('A-SOLD-1','A-SOLD-2'):
                    self.validate_document(db,'contract-a',party,contract,invoice,checks)
                explanation='Dealer A’s explicit refund clause covers two sold V1 vehicles at800 each. Credit1600 to customer credits liability.'
            elif kind=='repeat-credit':
                amount=decimal(self.evidence(db,'repeat-invoice')['eligible_refund']);coverage='A-REPEAT-1';party='Dealer A';contract='DEALER-A-V1'
                self.validate_document(db,'contract-a',party,contract,coverage,checks)
                self.validate_document(db,'repeat-invoice',party,contract,coverage,checks)
                explanation='Independent A-REPEAT-1 carries a verified600 refund. Automation requires a separately authorized matching rule and a fresh exact calculation.'
            else:
                amount=principal/Decimal(historical['quantity']);coverage='B-SOLD-1';party='Dealer B';contract='DEALER-B-V1';unresolved=True
                explanation='Dealer B’s refund language is ambiguous.800 remains calculated and unresolved until the exact applicable B waiver supports reviewed zero closure.'
            if attached:
                applies=self.validate_document(db,attached,party,contract,coverage,checks)
                if kind=='dealer-b' and attached=='waiver-b' and applies:
                    amount=Decimal('0');unresolved=False
                else:
                    checks.append(dict(label='Recognized effect',passed=False,detail='Evidence does not support changing this calculation.'))
                    unresolved=True
            before={'party':party,'coverage':coverage}
            after={'credit':money(amount),'party':party,'coverage':coverage}
            if amount:
                lines=[line('Expenses:DealerRefunds',amount),line('Liabilities:CustomerCredits',-amount)]
        if any(not c['passed'] for c in checks):
            unresolved=True
        context={'documents':documents}
        if kind in ('forecast','supplier','price-a','price-b'):
            context.update(supplier=selected,supplier_version=self.store.get(db,'supplier_version',1),quotes=world_data()['components'])
        if kind in ('forecast','supplier'):
            context['snapshot']=snapshot
        return dict(amount=money(amount),before=before,after=after,lines=lines,explanation=explanation,evidence=ids,evidence_snapshots=documents,checks=checks,unresolved=unresolved,context=digest(context))

    def selected_quotes(self,result):
        return {component['id']:next(s['quote_id'] for c in world_data()['components'] if c['id']==component['id'] for s in c['suppliers'] if s['id']==component['supplier_id']) for component in result['components']}

    def validate_document(self,db,id,party,contract,coverage,checks):
        result=document_check(self.evidence(db,id),party=party,contract=contract,coverage=coverage)
        checks.extend(result)
        return all(c['passed'] for c in result)

    def propose(self,db,case_id,kind,*,previous=None,objection=None,attached=None,keep_objection=False):
        snapshot=self.store.case(db,case_id).get('snapshot') if kind in ('forecast','supplier') else None
        calculated=self.calculate(db,kind,attached,snapshot)
        if (objection and not attached) or keep_objection:
            calculated['unresolved']=True
            calculated['checks'].append(dict(label='Objection resolution',passed=False,detail='Objection retained. No applicable evidence supplied; amount is unchanged.'))
        title=TITLES[kind]
        if kind=='supplier':
            name=next(s['name'] for c in world_data()['components'] if c['id']=='battery' for s in c['suppliers'] if s['id']==calculated['after']['supplier'])
            title='Review '+name+' purchase request'
        decision=dict(id=uid('dec'),case_id=case_id,kind=kind,title=title,description=calculated['explanation'],version=(previous['version']+1 if previous else 1),status='pending',previous_id=previous['id'] if previous else None,objection=objection,automatic=False,rule_id=None,attached=attached,snapshot=snapshot,**calculated)
        self.store.save_decision(db,decision)
        self.store.event(db,case_id,'System','proposal',f'Proposal v{decision["version"]}: {decision["title"]}',{'decision_id':decision['id'],'amount':decision['amount']})
        return decision

    def create_case(self,kind,mode,snapshot=None,learned=None,*,intent='investigate',component_id=None):
        with self.store.transaction() as db:
            # A second encounter cannot accidentally duplicate a booked economic action.
            epoch=self.store.epoch(db)
            if db.execute('SELECT 1 FROM cases WHERE epoch=? AND status IN ("running","queued")',(epoch,)).fetchone():
                raise Conflict('Another case is running')
            case=dict(id=uid('case'),kind=kind,mode=mode,status='queued',title={'tariff':'Battery tariff increase','sourcing':'Qualified sourcing response','refund':'Historical refund reconciliation','repeat':'Independent Dealer A repeat'}[kind],created_at=now(),snapshot=snapshot,learned=bool(self.store.get(db,'learned',False) and learned is not False),epoch=epoch,intent=intent,component_id=component_id)
            case['required_kinds']=self.case_kinds(kind)
            case['agents']=[role for role,kinds in ROLES.items() if set(kinds)&set(case['required_kinds'])]
            db.execute('INSERT INTO cases VALUES (?,?,?,?)',(case['id'],epoch,canonical({k:v for k,v in case.items() if k!='status'}),'queued'))
            self.store.event(db,case['id'],'Human CFO','case_created',f'{mode.title()} {case["title"]}',{'mode':mode,'intent':intent,'component_id':component_id})
            return case

    def case_kinds(self,kind):
        return {'tariff':['forecast','price-a','price-b'],'sourcing':['supplier'],'refund':['nonrefundable','reclass','receipt','dealer-a','dealer-b'],'repeat':['repeat-credit']}[kind]

    def authorization_scope(self,db):
        return {'party':'Dealer A','contract':'DEALER-A-V1','kind':'repeat-credit','formula':'verified refund per independent invoice; exact Decimal calculation','currency':'USD','max_per_invoice':'2000.00','document_versions':{'contract-a':1},'evidence_requirements':['contract-a','repeat-invoice'],'valid_from':'2026-10-01','valid_to':'2026-12-31','document_hashes':{'contract-a':digest(self.evidence(db,'contract-a'))}}

    def rule_preview(self,db,decision):
        fresh=self.calculate(db,decision['kind'],decision.get('attached'),decision.get('snapshot'))
        eligible=decision['status']=='pending' and fresh['context']==decision['context'] and decision['kind'] in ('dealer-a','repeat-credit') and not decision['unresolved'] and all(c['passed'] for c in decision['checks']) and decimal(decision['amount'])<=Decimal('2000')
        scope=self.authorization_scope(db)
        candidate={'version':1,'scope':scope,'formula':scope['formula'],'document_versions':scope['document_versions'],'evidence_requirements':scope['evidence_requirements'],'limit':'2000.00','revoked':False}
        repeat={'kind':'repeat-credit',**self.calculate(db,'repeat-credit')}
        trials=[
            ('Independent verified invoice',candidate,repeat,True),
            ('Wrong customer stops',candidate,{**repeat,'after':{**repeat['after'],'party':'Dealer B'}},False),
            ('Above2000 stops',candidate,{**repeat,'amount':'2000.01'},False),
            ('Unresolved objection stops',candidate,{**repeat,'unresolved':True},False),
            ('Revoked authorization stops',{**candidate,'revoked':True},repeat,False),
            ('Changed evidence stops',candidate,{**repeat,'context':'changed-source'},False),
        ]
        tests=[{'name':name,'passed':self.rule_matches(db,rule,case)==expected} for name,rule,case,expected in trials]
        eligible=eligible and all(t['passed'] for t in tests)
        fingerprint=digest({'decision':decision['id'],'version':decision['version'],'context':decision['context'],'scope':scope,'limit':'2000.00'})
        return {'eligible':eligible,'scope':scope,'limit':'2000.00','tests':tests,'fingerprint':fingerprint}

    def rule_matches(self,db,rule,decision):
        calculated=self.calculate(db,decision['kind'],decision.get('attached'),decision.get('snapshot'))
        expected=self.authorization_scope(db)
        exact=all(decision.get(key)==calculated[key] for key in ('amount','after','lines','evidence','context'))
        duplicate=db.execute('SELECT 1 FROM actions WHERE epoch=? AND action_key="repeat-credit"',(self.store.epoch(db),)).fetchone()
        return (not rule.get('revoked') and rule.get('version')==1 and rule.get('scope')==expected and rule.get('formula')==expected['formula'] and rule.get('document_versions')==expected['document_versions'] and rule.get('evidence_requirements')==expected['evidence_requirements'] and decimal(rule['limit'])==Decimal('2000') and expected['valid_from']<=TODAY<=expected['valid_to'] and decision['kind']=='repeat-credit' and not decision['unresolved'] and exact and all(c['passed'] for c in calculated['checks']) and decimal(calculated['amount'])<=decimal(rule['limit']) and not duplicate)

    def approve(self,db,decision,*,allow_rule=False,fingerprint=None,automatic_rule=None):
        if decision['status']!='pending':
            raise Conflict('Decision is not pending; an action cannot execute twice')
        actual=self.calculate(db,decision['kind'],decision.get('attached'),decision.get('snapshot'))
        if decision['context']!=actual['context']:
            raise Conflict('Evidence or current state changed. Request a new revision before approval.')
        if decision['unresolved'] or actual['unresolved']:
            raise Conflict('Unresolved objection or document checks block approval')
        for key in ('amount','before','after','lines','evidence'):
            if decision[key]!=actual[key]:
                raise Conflict('Stored proposal differs from exact recomputation; posting refused')
        rule=None
        if automatic_rule:
            if not self.store.case(db,decision['case_id'])['learned']:
                raise Conflict('First encounters cannot use durable automatic permissions')
            row=db.execute('SELECT payload,revoked FROM rules WHERE id=?',(automatic_rule,)).fetchone()
            if not row:
                raise Conflict('Rule missing')
            rule={**json.loads(row['payload']),'revoked':bool(row['revoked'])}
            if not self.rule_matches(db,rule,decision):
                raise Conflict('Automatic rule is revoked or does not match evidence, versions, amount or scope')
        if allow_rule:
            previewed=self.rule_preview(db,decision)
            if not previewed['eligible'] or fingerprint!=previewed['fingerprint']:
                raise Conflict('Review the current eligible rule preview and submit its fingerprint')
            rule=dict(id=uid('rule'),version=1,scope=previewed['scope'],formula=previewed['scope']['formula'],limit=previewed['limit'],document_versions=previewed['scope']['document_versions'],evidence_requirements=previewed['scope']['evidence_requirements'],revoked=False,created_at=now(),authorized_by='Human CFO',authorization_decision=decision['id'])
            db.execute('INSERT INTO rules VALUES (?,?,0)',(rule['id'],canonical(rule)))
            self.store.event(db,decision['case_id'],'Human CFO','rule_authorized','Explicit Dealer A rule authorized after rule preview',rule)
        if not decimal(decision['amount']) and not decision['lines'] and decision['kind']=='dealer-b':
            raise Conflict('Reviewed zero proposal has no posting; use Close to record zero closure')
        action_key=decision['kind'] if decision['lines'] else decision['kind']+':'+decision['id']
        postings=decision['lines']
        # A revised posted entry creates a delta correcting entry, preserving the original forever.
        previous=decision.get('previous_id')
        posted=None
        while previous:
            row=db.execute('SELECT payload FROM actions WHERE decision_id=?',(previous,)).fetchone()
            if row:
                posted=json.loads(row[0]);break
            previous=self.store.decision(db,previous).get('previous_id')
        if posted and postings:
            previous_decision=self.store.decision(db,posted['decision_id'])
            amounts={p['account']:decimal(p['amount'],signed=True) for p in postings}
            for p in previous_decision['lines']:
                amounts[p['account']]=amounts.get(p['account'],Decimal('0'))-decimal(p['amount'],signed=True)
            postings=[line(a,v) for a,v in amounts.items() if v]
            action_key+=':correction:'+decision['id']
        if sum((decimal(p['amount'],signed=True) for p in postings),Decimal('0'))!=0:
            raise Conflict('Journal is unbalanced')
        action_id=uid('act')
        payload={'decision_id':decision['id'],'kind':decision['kind'],'amount':decision['amount'],'result':decision['after'],'automatic':bool(automatic_rule),'rule_id':automatic_rule}
        try:
            db.execute('INSERT INTO actions VALUES (?,?,?,?,?)',(action_id,self.store.epoch(db),action_key,decision['id'],canonical(payload)))
        except Exception as exc:
            import sqlite3
            if isinstance(exc,sqlite3.IntegrityError):
                raise Conflict('This economic action already exists in the current world') from None
            raise
        if postings:
            journal=dict(id=uid('jrn'),case_id=decision['case_id'],action=action_key,description=('Correction: ' if posted else '')+decision['title'],lines=postings,corrects=posted['decision_id'] if posted else None)
            db.execute('INSERT INTO journal VALUES (?,?,?,?)',(journal['id'],self.store.epoch(db),action_id,canonical(journal)))
        status='approved' if postings else 'closed'
        db.execute('UPDATE decisions SET status=? WHERE id=?',(status,decision['id']))
        if decision['kind']=='supplier':
            self.store.set(db,'approved_supplier',decision['after']['supplier'])
            self.store.set(db,'supplier_version',self.store.get(db,'supplier_version',1)+1)
            pending=[self.store.decision(db,r[0]) for r in db.execute('SELECT id FROM decisions WHERE epoch=? AND status="pending"',(self.store.epoch(db),))]
            for old in pending:
                if old['kind'] in ('price-a','price-b','forecast'):
                    db.execute('UPDATE decisions SET status="stale" WHERE id=?',(old['id'],))
                    self.propose(db,old['case_id'],old['kind'],previous=old,attached=old.get('attached'),objection=old.get('objection'),keep_objection=old['unresolved'])
        actor='Policy gateway' if automatic_rule else 'Human CFO'
        self.store.event(db,decision['case_id'],actor,'approved','Exact calculation and approval committed atomically',{'action_id':action_id,'decision_id':decision['id'],'amount':decision['amount'],'automatic':bool(automatic_rule),'rule_id':automatic_rule},id='approved-'+action_id)
        db.execute('INSERT INTO observations VALUES (?,?)',(uid('obs'),canonical({'kind':decision['kind'],'decision_id':decision['id'],'amount':decision['amount'],'automatic':bool(automatic_rule),'created_at':now()})))
        self.update_case(db,decision['case_id'])
        return {**decision,'status':status,'automatic':bool(automatic_rule),'rule_id':automatic_rule},rule

    def update_case(self,db,id):
        states=[r[0] for r in db.execute('SELECT status FROM decisions WHERE epoch=? AND json_extract(payload,"$.case_id")=?',(self.store.epoch(db),id))]
        if states and all(s in ('closed','superseded','stale') for s in states):
            db.execute('UPDATE cases SET status="closed" WHERE id=?',(id,))
        elif states:
            db.execute('UPDATE cases SET status="review" WHERE id=?',(id,))

    def respond(self,id,request):
        with self.store.transaction() as db:
            d=self.store.decision(db,id)
            if request['version']!=d['version']:
                raise Conflict('Decision version changed')
            action=request['action']
            if action=='approve':
                decision,rule=self.approve(db,d,allow_rule=request.get('allow_rule',False),fingerprint=request.get('rule_fingerprint'))
            elif action=='accept_explanation':
                if d['status']!='pending' or not d.get('objection'):
                    raise Conflict('Only a pending human objection can be withdrawn')
                supported=self.calculate(db,d['kind'],snapshot=d.get('snapshot'))
                if supported['unresolved']:
                    raise Conflict('The underlying evidence still needs resolution; accepting an explanation cannot replace it')
                db.execute('UPDATE decisions SET status="superseded" WHERE id=?',(id,))
                decision=self.propose(db,d['case_id'],d['kind'],previous=d)
                self.store.event(db,d['case_id'],'Human CFO','objection_withdrawn','CFO accepted the supported explanation and withdrew the objection; separate approval still required',{'previous_id':id,'replacement_id':decision['id']})
                self.update_case(db,d['case_id']);rule=None
            elif action=='revise':
                posted=db.execute('SELECT 1 FROM actions WHERE decision_id=?',(id,)).fetchone()
                if d['status'] not in ('pending','approved','stale') and not(d['status']=='closed' and posted):
                    raise Conflict('Decision is not revisable')
                if db.execute('SELECT 1 FROM decisions WHERE epoch=? AND json_extract(payload,"$.previous_id")=?',(self.store.epoch(db),id)).fetchone():
                    raise Conflict('A linked replacement already exists; revise its latest version instead')
                attached=request.get('evidence_id')
                if attached:
                    self.evidence(db,attached)
                if d['status'] not in ('approved','closed'):
                    db.execute('UPDATE decisions SET status="superseded" WHERE id=?',(id,))
                decision=self.propose(db,d['case_id'],d['kind'],previous=d,objection=request.get('objection'),attached=attached)
                self.store.event(db,d['case_id'],'Human CFO','revision_requested','Original proposal retained; linked replacement requires review',{'previous_id':id,'replacement_id':decision['id'],'evidence_id':attached,'objection':request.get('objection')})
                self.update_case(db,d['case_id']);rule=None
            else:
                if d['status'] not in ('approved','pending'):
                    raise Conflict('Only a pending or approved item can be closed')
                fresh=self.calculate(db,d['kind'],d.get('attached'),d.get('snapshot'))
                if d['status']=='pending' and d['amount']=='0.00' and fresh['context']!=d['context']:
                    raise Conflict('Evidence changed before zero closure')
                db.execute('UPDATE decisions SET status="closed" WHERE id=?',(id,))
                self.store.event(db,d['case_id'],'Human CFO','closed','Human closed the reviewed item; no new financial action executed',{'decision_id':id,'amount':d['amount'],'without_execution':d['status']=='pending'})
                self.update_case(db,d['case_id']);decision={**d,'status':'closed'};rule=None
        self.store.export()
        return {'decision':decision,**({'rule':rule} if rule else {})}

    def generate(self,id):
        with self.store.transaction() as db:
            case=self.store.case(db,id)
            for kind in self.case_kinds(case['kind']):
                d=self.propose(db,id,kind)
                if kind=='repeat-credit' and case['learned']:
                    for row in db.execute('SELECT payload,revoked FROM rules ORDER BY rowid'):
                        rule={**json.loads(row['payload']),'revoked':bool(row['revoked'])}
                        if self.rule_matches(db,rule,d):
                            self.approve(db,d,automatic_rule=rule['id'])
                            break
            self.update_case(db,id)
            self.store.event(db,id,'System','run_complete','Worker tools finished. Human approval is required for every pending item.',{'mode':case['mode']})
        self.store.export()
