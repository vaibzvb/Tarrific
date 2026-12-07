from __future__ import annotations

import json
import os
import re
import time
from html.parser import HTMLParser
from urllib.robotparser import RobotFileParser
import httpx
from .domain import canonical, decimal, digest, money
from .store import Conflict, now, uid

OFFICIAL_URL='https://content.govdelivery.com/accounts/USDHSCBP/bulletins/412cc7f'
ACTOR='apify~website-content-crawler'
WATCH_ACTOR='likhith_ramesha~my-actor'
WATCH_BUILD='0.0.1'
WATCH_BUILD_ID='kGYMNXyleQHzPJrOW'
API='https://api.apify.com/v2'


class PageHeadings(HTMLParser):
    def __init__(self):
        super().__init__()
        self.headings=[]
        self.current=None

    def handle_starttag(self,tag,attrs):
        if re.fullmatch(r'h[1-6]',tag):
            self.current={'level':tag,'text':''}

    def handle_data(self,data):
        if self.current is not None:
            self.current['text']+=data

    def handle_endtag(self,tag):
        if self.current is not None and tag==self.current['level']:
            self.current['text']=' '.join(self.current['text'].split())
            self.headings.append(self.current)
            self.current=None


class Sources:
    def __init__(self,store,client_factory=None):
        self.store=store
        self.client_factory=client_factory or (lambda:httpx.Client(timeout=10,follow_redirects=False))

    def status(self):
        with self.store.connect() as db:
            spent=decimal(self.store.get(db,'apify_spent','0'))
            reservation=self.store.get(db,'apify_reservation')
            reserved=decimal(reservation['reserved']) if reservation and reservation['status'] in ('reserved','uncertain','running') else decimal('0')
            snapshots=[json.loads(r[0]) for r in db.execute('SELECT payload FROM sources ORDER BY rowid DESC LIMIT 1')]
            actor=os.getenv('APIFY_ACTOR_ID') or ACTOR
            return {'configured':bool(os.getenv('APIFY_TOKEN')),'last_success':snapshots[0]['retrieved_at'] if snapshots else None,'remaining_budget':str(max(decimal('1')-spent-reserved,decimal('0'))),'budget':'1.00','spent':money(spent),'reservation':{k:v for k,v in reservation.items() if k!='token'} if reservation else None,'latest_snapshot':snapshots[0] if snapshots else None,'approved_url':OFFICIAL_URL,'actor':actor,'scope':'headings-only' if actor==WATCH_ACTOR else 'page-content','note':'Explicit one-page import only. Source snapshots never activate policy or rewrite transaction records.'}

    def watch_preflight(self,client):
        robots=client.get('https://content.govdelivery.com/robots.txt')
        if robots.status_code!=404:
            robots.raise_for_status()
            if robots.status_code!=200 or len(robots.content)>100000:
                raise ValueError('Robots check did not resolve')
            rules=RobotFileParser()
            rules.parse(robots.text.splitlines())
            if not all(rules.can_fetch(agent,OFFICIAL_URL) for agent in ('*','axios/1.5.0')):
                raise ValueError('Robots rules prevent the import')
        response=client.get(OFFICIAL_URL)
        response.raise_for_status()
        if response.status_code!=200 or str(response.url)!=OFFICIAL_URL or len(response.content)>1000000:
            raise ValueError('Redirect or oversized source')
        parser=PageHeadings()
        parser.feed(response.text)
        if not 1<=len(parser.headings)<=200 or any(t in response.text.lower() for t in ('access denied','captcha','verify you are human','cloudflare challenge')):
            raise ValueError('Blocked or empty source')
        return {'headings':parser.headings,'hash':digest(response.text),'retrieved_at':now()}

    def refresh(self):
        token=os.getenv('APIFY_TOKEN')
        if not token:
            raise Conflict('Apify token is not configured; no request was sent')
        actor=os.getenv('APIFY_ACTOR_ID') or ACTOR
        if actor not in (ACTOR,WATCH_ACTOR):
            raise Conflict('Actor has no reviewed bounded input/output profile; no launch was sent')
        with self.store.transaction() as db:
            reservation=self.store.get(db,'apify_reservation')
            if reservation and reservation['status'] in ('reserved','uncertain','running'):
                if reservation['status']=='running':
                    raise Conflict('Source import already running; no concurrent reconciliation or launch')
                if not reservation.get('run_id'):
                    raise Conflict('Previous launch outcome is uncertain. Stored launch identity requires operator reconciliation; no relaunch is allowed.')
                reservation['status']='running'
                self.store.set(db,'apify_reservation',reservation)
            else:
                remaining=decimal('1')-decimal(self.store.get(db,'apify_spent','0'))
                if remaining<=0:
                    raise Conflict('Apify budget exhausted')
                reservation={'id':uid('launch'),'reserved':str(remaining),'status':'reserved','created_at':now(),'run_id':None,'actor':actor,'url':OFFICIAL_URL}
                self.store.set(db,'apify_reservation',reservation)
                self.store.event(db,None,'Human CFO','source_reserved','Apify budget reserved before explicit launch',{'launch_id':reservation['id'],'reserved':reservation['reserved']})
        try:
            with self.client_factory() as client:
                headers={'Authorization':'Bearer '+token}
                actor=reservation['actor']
                if not reservation['run_id']:
                    if actor==WATCH_ACTOR:
                        try:
                            reservation['preflight']=self.watch_preflight(client)
                        except Exception:
                            reservation.update(status='rejected',cost='0')
                            with self.store.transaction() as db:
                                self.store.set(db,'apify_reservation',reservation)
                                self.store.event(db,None,'Sources','source_rejected','Source preflight failed. No Actor launch; budget released and last snapshot preserved.',{'launch_id':reservation['id']})
                            raise
                    params={'timeout':60,'maxTotalChargeUsd':reservation['reserved'],'memory':256,'restartOnError':'false'}
                    payload={'startUrls':[{'url':OFFICIAL_URL}],'maxCrawlPages':1,'maxCrawlDepth':0,'respectRobotsTxtFile':True,'maxConcurrency':1,'maxRequestRetries':0,'requestTimeoutSecs':30,'useSitemaps':False,'saveHtml':False}
                    if actor==WATCH_ACTOR:
                        params['build']=WATCH_BUILD
                        payload={'url':OFFICIAL_URL}
                        with self.store.transaction() as db:
                            self.store.set(db,'apify_reservation',reservation)
                    response=client.post(f'{API}/acts/{actor}/runs',params=params,headers=headers,json=payload)
                    response.raise_for_status()
                    data=response.json()['data']
                    if not isinstance(data.get('id'),str) or not re.fullmatch(r'[A-Za-z0-9]{1,100}',data['id']):
                        raise ValueError('Malformed launch response')
                    reservation.update(run_id=data['id'],status='running')
                    with self.store.transaction() as db:
                        self.store.set(db,'apify_reservation',reservation)
                deadline=time.monotonic()+60
                result=None
                for _ in range(6):
                    if time.monotonic()>=deadline:
                        raise TimeoutError('Bounded source import timed out')
                    response=client.get(f'{API}/actor-runs/{reservation["run_id"]}',headers=headers,params={'waitForFinish':8})
                    response.raise_for_status();result=response.json()['data']
                    if result.get('status') in ('SUCCEEDED','FAILED','ABORTED','TIMED-OUT'):
                        break
                if not result or result.get('status') not in ('SUCCEEDED','FAILED','ABORTED','TIMED-OUT'):
                    raise TimeoutError('Run remains uncertain; reconcile stored run ID before another launch')
                cost=decimal(str(result.get('usageTotalUsd',reservation['reserved'])))
                # Missing or excessive cost is charged at the reserved cap and blocks further launches.
                cost=min(cost,decimal(reservation['reserved']))
                reservation.update(status='finished',cost=str(cost),dataset_id=result.get('defaultDatasetId'))
                with self.store.transaction() as db:
                    self.store.set(db,'apify_spent',str(decimal(self.store.get(db,'apify_spent','0'))+cost))
                    self.store.set(db,'apify_reservation',reservation)
                if result['status']!='SUCCEEDED':
                    raise ValueError('Source actor failed; last good snapshot preserved')
                dataset=result.get('defaultDatasetId')
                if not isinstance(dataset,str) or not re.fullmatch(r'[A-Za-z0-9]{1,100}',dataset):
                    raise ValueError('Missing dataset')
                response=client.get(f'{API}/datasets/{dataset}/items',headers=headers,params={'format':'json','clean':'true','limit':201 if actor==WATCH_ACTOR else 2})
                response.raise_for_status();items=response.json()
                if actor==WATCH_ACTOR:
                    if result.get('buildId')!=WATCH_BUILD_ID or not isinstance(items,list) or not 1<=len(items)<=200:
                        raise ValueError('Unreviewed build or malformed headings')
                    if any(not isinstance(h,dict) or not isinstance(h.get('text'),str) or not 1<=len(h['text'])<=2000 or h.get('level') not in ('h1','h2','h3','h4','h5','h6') for h in items):
                        raise ValueError('Malformed heading')
                    items=[{'level':h['level'],'text':' '.join(h['text'].split())} for h in items]
                    if items!=reservation.get('preflight',{}).get('headings'):
                        raise ValueError('Actor headings differ from the checked official page')
                    text='\n\n'.join('#'*int(h['level'][1])+' '+h['text'] for h in items)
                    if not any(t in text.lower() for t in ('customs and border protection','u.s. customs','csms')):
                        raise ValueError('Non-bulletin headings')
                    snapshot={'id':uid('source'),'title':items[0]['text'][:300],'kind':'policy-watch','party':'U.S. Customs and Border Protection','version':1,'content':text,'url':OFFICIAL_URL,'publication':None,'retrieved_at':now(),'actor':actor,'build':result.get('buildId'),'run_id':reservation['run_id'],'dataset_id':dataset,'launch_id':reservation['id'],'hash':digest(items),'scope':'headings-only','preflight_hash':reservation['preflight']['hash'],'note':'Discovery observation only. Headings matched a direct no-redirect preflight; the Actor does not report its final URL or full policy text. Review the original bulletin before changing a policy.'}
                    with self.store.transaction() as db:
                        previous=[json.loads(r[0]) for r in db.execute('SELECT payload FROM sources ORDER BY rowid DESC')]
                        previous=next((s for s in previous if s.get('actor')==actor),None)
                        snapshot['change']='first-import' if not previous else 'unchanged' if previous['hash']==snapshot['hash'] else 'changed'
                        db.execute('INSERT INTO sources VALUES (?,?)',(snapshot['id'],canonical(snapshot)))
                        self.store.event(db,None,'Sources','source_imported','Policy bulletin headings saved: '+snapshot['change']+'. Review the original text before changing policy.',{'snapshot_id':snapshot['id'],'hash':snapshot['hash'],'url':OFFICIAL_URL,'scope':'headings-only','change':snapshot['change']})
                    return self.status()
                if not isinstance(items,list) or len(items)!=1 or not isinstance(items[0],dict):
                    raise ValueError('Expected exactly one bounded page')
                item=items[0]
                if item.get('url')!=OFFICIAL_URL or item.get('loadedUrl',OFFICIAL_URL)!=OFFICIAL_URL:
                    raise ValueError('Redirect or unexpected source URL')
                text=item.get('text') or item.get('markdown')
                title=item.get('title')
                if not isinstance(text,str) or not 100<=len(text)<=1000000 or not isinstance(title,str) or not title.strip():
                    raise ValueError('Empty or malformed source')
                if any(t in text.lower() for t in ('access denied','captcha','verify you are human','cloudflare challenge')) or not any(t in text.lower() for t in ('customs and border protection','u.s. customs','csms')):
                    raise ValueError('Blocked or non-bulletin source')
                snapshot={'id':uid('source'),'title':title[:300],'kind':'official-bulletin','party':'U.S. Customs and Border Protection','version':1,'content':text,'url':OFFICIAL_URL,'publication':item.get('metadata',{}).get('publishedTime'),'retrieved_at':now(),'actor':actor,'build':result.get('buildId'),'run_id':reservation['run_id'],'dataset_id':dataset,'launch_id':reservation['id'],'hash':digest({'url':OFFICIAL_URL,'text':text,'title':title})}
                with self.store.transaction() as db:
                    db.execute('INSERT INTO sources VALUES (?,?)',(snapshot['id'],canonical(snapshot)))
                    self.store.event(db,None,'Sources','source_imported','Immutable official bulletin snapshot saved; financial records and rules unchanged.',{'snapshot_id':snapshot['id'],'hash':snapshot['hash'],'url':OFFICIAL_URL})
                return self.status()
        except Exception:
            if reservation['status'] in ('reserved','running'):
                reservation['status']='uncertain'
                with self.store.transaction() as db:
                    self.store.set(db,'apify_reservation',reservation)
                    self.store.event(db,None,'Sources','source_uncertain','Import failed or timed out; reservation retained and launch retry blocked.',{'launch_id':reservation['id'],'run_id':reservation.get('run_id')})
            raise Conflict('Source import did not yield a validated bulletin. Last good snapshot preserved; inspect stored reservation before retry.') from None
