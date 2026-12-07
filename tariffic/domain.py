from __future__ import annotations

import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal('0.01')
ZERO = Decimal('0.00')
TODAY = '2026-10-25'
FIXTURE = Path(__file__).resolve().parent.parent / 'fixtures' / 'world.json'


def decimal(value, *, signed=False):
    if isinstance(value, (bool, float)):
        raise ValueError('Use a finite decimal string; floats and booleans are not financial inputs')
    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError('Invalid decimal') from None
    if not result.is_finite() or (not signed and result < 0) or abs(result) > Decimal('1000000000000'):
        raise ValueError('Amount must be finite, nonnegative and within supported limits')
    return result


def money(value):
    return format(decimal(value, signed=True).quantize(CENT, rounding=ROUND_HALF_UP), '.2f')


def refund_allocation(principal, consumed, received):
    if any(isinstance(v,bool) or not isinstance(v,int) for v in (consumed,received)) or received<=0 or not 0<=consumed<=received:
        raise ValueError('Consumption counts must be valid integers')
    principal=decimal(principal)
    cogs=(principal*Decimal(consumed)/Decimal(received)).quantize(CENT,rounding=ROUND_HALF_UP)
    return {'principal':money(principal),'cogs_benefit':money(cogs),'inventory_reduction':money(principal-cogs),'consumed':consumed,'received':received}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def world_data():
    return json.loads(FIXTURE.read_text())


def preview(request, approved='battery-a'):
    world = world_data()
    choices, overrides = request.get('suppliers', {}), request.get('fob', {})
    if set(choices) - {c['id'] for c in world['components']}:
        raise ValueError('Unknown component')
    scenario = request.get('scenario', 'baseline')
    if scenario not in ('baseline', 'increase', 'refund'):
        raise ValueError('Unknown scenario')
    volume = request.get('annual_volume', 1000)
    if isinstance(volume, bool) or not isinstance(volume, int) or not 0 <= volume <= 1000000:
        raise ValueError('Annual volume must be an integer from 0 to 1000000 vehicles')
    selected = []
    for component in world['components']:
        supplier_id = choices.get(component['id'], approved if component['id'] == 'battery' else component['id'] + '-a')
        supplier = next((s for s in component['suppliers'] if s['id'] == supplier_id), None)
        if not supplier or not supplier['qualified']:
            raise ValueError('Supplier is unknown or fails V1 qualification')
        if not supplier['valid_from'] <= TODAY <= supplier['valid_to']:
            raise ValueError('Quote is not currently valid')
        quantity = Decimal(component['quantity'])
        fob = decimal(overrides.get(supplier_id, supplier['fob'])) * quantity
        rate = decimal(supplier['rate'])
        if scenario == 'increase' and supplier_id == 'battery-a':
            rate = Decimal('0.20')
        duty = (fob * rate).quantize(CENT, rounding=ROUND_HALF_UP)
        freight = decimal(supplier['freight']) * quantity
        selected.append(dict(id=component['id'], supplier_id=supplier_id, quantity=component['quantity'], fob=money(fob), duty=money(duty), freight=money(freight), landed=money(fob + duty + freight), rate=str(rate)))
    if set(overrides) - {c['supplier_id'] for c in selected}:
        raise ValueError('FOB override must target a selected supplier')
    totals = {key: sum((decimal(c[key]) for c in selected), ZERO) for key in ('fob','duty','freight')}
    landed = sum(totals.values(), Decimal('4000'))
    reference = Decimal('17350') if scenario == 'increase' else Decimal('16550')
    return {**{k:money(v) for k,v in totals.items()}, 'assembly':'4000.00', 'landed':money(landed), 'margin':money(Decimal('20000')-landed), 'margin_basis':'20000.00', 'annual_duty':money(totals['duty']*volume), 'projected_savings':money((reference-landed)*volume), 'projected_savings_per_vehicle':money(reference-landed), 'components':selected, 'assumptions':bool(choices or overrides or volume != 1000), 'annual_volume':volume, 'scenario':scenario}


def supplier_comparison(component_id,request,approved='battery-a'):
    component=next((c for c in world_data()['components'] if c['id']==component_id),None)
    if not component:
        raise KeyError('Component not found')
    preview(request,approved)
    component_suppliers={s['id'] for s in component['suppliers']}
    reference_id=approved if component_id=='battery' else component_id+'-a'
    clean_overrides={key:value for key,value in request.get('fob',{}).items() if key not in component_suppliers}
    reference_request={**request,'suppliers':{**request.get('suppliers',{}),component_id:reference_id},'fob':clean_overrides}
    reference=preview(reference_request,approved)
    reference_row=next(c for c in reference['components'] if c['id']==component_id)
    rows=[]
    for supplier in component['suppliers']:
        row={**supplier,'available':supplier['qualified'],'landed':None}
        if supplier['qualified']:
            overrides={**clean_overrides}
            if supplier['id'] in request.get('fob',{}):
                overrides[supplier['id']]=request['fob'][supplier['id']]
            candidate=preview({**request,'suppliers':{**request.get('suppliers',{}),component_id:supplier['id']},'fob':overrides},approved)
            calculated=next(c for c in candidate['components'] if c['id']==component_id)
            savings=decimal(reference_row['landed'])-decimal(calculated['landed'])
            row.update({key:calculated[key] for key in ('freight','duty','landed','rate')},unit_fob=money(decimal(calculated['fob'])/component['quantity']),assumed=supplier['id'] in overrides,savings_per_vehicle=money(savings),annual_savings=money(savings*request.get('annual_volume',1000)),vehicle_cost=candidate['landed'])
        rows.append(row)
    return {'basis':'Approved supplier in the same scenario','reference_supplier_id':reference_id,'component_id':component_id,'suppliers':rows}


def document_check(document, *, party, contract, coverage):
    checks = [
        ('Matching party', document.get('party') == party),
        ('Matching contract', document.get('contract') == contract),
        ('Exact invoice coverage', coverage in document.get('coverage', [])),
        ('Current document version', document.get('version') == 1),
        ('Applicable date', document.get('effective_from','9999') <= TODAY <= document.get('effective_to','0000')),
        ('Recorded signed document', document.get('signed') is True),
    ]
    return [{'label':label,'passed':passed,'detail':'Verified against fixture metadata; signature authenticity is not asserted.' if passed else 'Document does not apply.'} for label,passed in checks]


def line(account, amount):
    return {'account':account,'amount':money(amount)}
