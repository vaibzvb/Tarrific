from __future__ import annotations

import json
import os
import sqlite3
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from beancount import loader
from .domain import canonical, decimal, line, money, world_data


def now():
    return datetime.now(timezone.utc).isoformat()


def uid(prefix):
    return prefix + '-' + uuid.uuid4().hex[:16]


class Conflict(ValueError):
    pass


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / 'tariffic.sqlite3'
        with self.connect() as db:
            db.executescript('''
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, epoch TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS decisions (id TEXT PRIMARY KEY, epoch TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, epoch TEXT NOT NULL, case_id TEXT, actor TEXT NOT NULL, kind TEXT NOT NULL, message TEXT NOT NULL, created_at TEXT NOT NULL, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS actions (id TEXT PRIMARY KEY, epoch TEXT NOT NULL, action_key TEXT NOT NULL, decision_id TEXT NOT NULL UNIQUE, payload TEXT NOT NULL, UNIQUE(epoch, action_key));
                CREATE TABLE IF NOT EXISTS journal (id TEXT PRIMARY KEY, epoch TEXT NOT NULL, action_id TEXT NOT NULL UNIQUE, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS rules (id TEXT PRIMARY KEY, payload TEXT NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE IF NOT EXISTS observations (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY, payload TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append-only audit'); END;
                CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append-only audit'); END;
                CREATE TRIGGER IF NOT EXISTS journal_no_update BEFORE UPDATE ON journal BEGIN SELECT RAISE(ABORT,'append-only journal'); END;
                CREATE TRIGGER IF NOT EXISTS journal_no_delete BEFORE DELETE ON journal BEGIN SELECT RAISE(ABORT,'append-only journal'); END;
                CREATE TRIGGER IF NOT EXISTS proposal_no_update BEFORE UPDATE OF payload ON decisions BEGIN SELECT RAISE(ABORT,'immutable proposal'); END;
                CREATE TRIGGER IF NOT EXISTS proposal_no_delete BEFORE DELETE ON decisions BEGIN SELECT RAISE(ABORT,'immutable proposal'); END;
                CREATE TRIGGER IF NOT EXISTS action_no_update BEFORE UPDATE ON actions BEGIN SELECT RAISE(ABORT,'immutable action'); END;
                CREATE TRIGGER IF NOT EXISTS action_no_delete BEFORE DELETE ON actions BEGIN SELECT RAISE(ABORT,'immutable action'); END;
                CREATE TRIGGER IF NOT EXISTS rule_no_update BEFORE UPDATE OF payload ON rules BEGIN SELECT RAISE(ABORT,'immutable authorization'); END;
                CREATE TRIGGER IF NOT EXISTS rule_no_delete BEFORE DELETE ON rules BEGIN SELECT RAISE(ABORT,'immutable authorization'); END;
                CREATE TRIGGER IF NOT EXISTS observation_no_update BEFORE UPDATE ON observations BEGIN SELECT RAISE(ABORT,'immutable observation'); END;
                CREATE TRIGGER IF NOT EXISTS observation_no_delete BEFORE DELETE ON observations BEGIN SELECT RAISE(ABORT,'immutable observation'); END;
                CREATE TRIGGER IF NOT EXISTS source_no_update BEFORE UPDATE ON sources BEGIN SELECT RAISE(ABORT,'immutable source'); END;
                CREATE TRIGGER IF NOT EXISTS source_no_delete BEFORE DELETE ON sources BEGIN SELECT RAISE(ABORT,'immutable source'); END;
            ''')
        with self.transaction() as db:
            if self.get(db,'epoch') is None:
                self.reset(db, learned=False)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA busy_timeout=15000')
        return db

    @contextmanager
    def transaction(self):
        db = self.connect()
        try:
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def get(self,db,key,default=None):
        row=db.execute('SELECT value FROM meta WHERE key=?',(key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self,db,key,value):
        db.execute('INSERT INTO meta VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',(key,canonical(value)))

    def epoch(self,db):
        return self.get(db,'epoch')

    def bump(self,db):
        self.set(db,'revision',self.get(db,'revision',0)+1)

    def event(self,db,case_id,actor,kind,message,data=None, id=None):
        id=id or uid('evt')
        db.execute('INSERT INTO events VALUES (?,?,?,?,?,?,?,?)',(id,self.epoch(db),case_id,actor,kind,message,now(),canonical(data or {})))
        self.bump(db)
        return id

    def reset(self,db,learned):
        self.set(db,'epoch',uid('world'))
        self.set(db,'approved_supplier','battery-a')
        self.set(db,'supplier_version',1)
        self.set(db,'learned',learned)
        self.set(db,'evidence_overrides',{})
        self.set(db,'revision',self.get(db,'revision',0)+1)
        self.set(db,'export_error',None)
        self.event(db,None,'System','replay','Fresh recorded world; durable authorization rules and observations retained.',{'learned':learned})
        action=uid('act')
        entry={'id':uid('jrn'),'case_id':None,'action':'historical-booking','description':'Historical booked refund receivable: 10000 credited to tariff COGS','lines':[line('Assets:RefundReceivable','10000'),line('Expenses:TariffCOGS','-10000')]}
        db.execute('INSERT INTO actions VALUES (?,?,?,?,?)',(action,self.epoch(db),'historical-booking','seed-'+self.epoch(db),canonical(entry)))
        db.execute('INSERT INTO journal VALUES (?,?,?,?)',(entry['id'],self.epoch(db),action,canonical(entry)))

    def clean_start(self,db):
        previous=self.epoch(db)
        if db.execute('SELECT 1 FROM cases WHERE epoch=? AND status IN ("running","queued")',(previous,)).fetchone():
            raise Conflict('Wait for the current agent run before starting fresh')
        for row in db.execute('SELECT id FROM rules WHERE revoked=0').fetchall():
            db.execute('UPDATE rules SET revoked=1 WHERE id=?',(row['id'],))
            self.event(db,None,'Human CFO','rule_revoked','Start fresh revoked this prior automatic permission',{'rule_id':row['id']})
        cutoff=db.execute('SELECT COALESCE(MAX(rowid),0) FROM rules').fetchone()[0]
        self.reset(db,learned=False)
        self.set(db,'rules_after_rowid',cutoff)
        self.event(db,None,'Human CFO','clean_start','Clean demo ready. Earlier runs archived, prior automatic permissions revoked, China supplier restored.',{'previous_epoch':previous,'retained':'Sources, budget history and earlier audit records'})

    def decision(self,db,id):
        row=db.execute('SELECT payload,status FROM decisions WHERE id=? AND epoch=?',(id,self.epoch(db))).fetchone()
        if not row:
            raise KeyError('Decision not found in the current world')
        result={**json.loads(row['payload']),'status':row['status']}
        action=db.execute('SELECT payload FROM actions WHERE decision_id=?',(id,)).fetchone()
        if action:
            committed=json.loads(action[0])
            result.update(automatic=committed.get('automatic',False),rule_id=committed.get('rule_id'))
        return result

    def case(self,db,id):
        row=db.execute('SELECT payload,status FROM cases WHERE id=? AND epoch=?',(id,self.epoch(db))).fetchone()
        if not row:
            raise KeyError('Case not found')
        return {**json.loads(row['payload']),'status':row['status']}

    def save_decision(self,db,decision):
        payload={k:v for k,v in decision.items() if k!='status'}
        db.execute('INSERT INTO decisions VALUES (?,?,?,?)',(decision['id'],self.epoch(db),canonical(payload),decision['status']))

    def state(self):
        with self.connect() as db:
            epoch=self.epoch(db)
            cases=[{**json.loads(r['payload']),'status':r['status']} for r in db.execute('SELECT * FROM cases WHERE epoch=? ORDER BY rowid DESC',(epoch,))]
            decisions=[self.decision(db,r['id']) for r in db.execute('SELECT id FROM decisions WHERE epoch=? ORDER BY rowid',(epoch,))]
            events=[{**dict(r),'data':json.loads(r['data'])} for r in db.execute('SELECT id,case_id,actor,kind,message,created_at,data FROM events WHERE epoch=? ORDER BY rowid',(epoch,))]
            rules=[{**json.loads(r['payload']),'revoked':bool(r['revoked'])} for r in db.execute('SELECT * FROM rules WHERE rowid>? ORDER BY rowid',(self.get(db,'rules_after_rowid',0),))]
            journal=[json.loads(r['payload']) for r in db.execute('SELECT * FROM journal WHERE epoch=? ORDER BY rowid',(epoch,))]
            return dict(cases=cases,decisions=decisions,events=events,rules=rules,journal=journal,revision=self.get(db,'revision',0))

    def export(self):
        # The journal commits first. Export failure cannot undo or duplicate a posted action.
        with self.transaction() as db:
            rows=[json.loads(r[0]) for r in db.execute('SELECT payload FROM journal WHERE epoch=? ORDER BY rowid',(self.epoch(db),))]
            accounts=sorted({p['account'] for row in rows for p in row['lines']})
            text='option "title" "Tariffic fictional V1 books"\noption "operating_currency" "USD"\n\n'
            text+='\n'.join(f'2026-01-01 open {a} USD' for a in accounts)+'\n\n'
            for row in rows:
                if sum((decimal(p['amount'],signed=True) for p in row['lines']),decimal('0')) != 0:
                    raise ValueError('Committed journal does not balance')
                text+=f'2026-10-25 * {json.dumps(row["description"])}\n  action_id: "{row["id"]}"\n'
                text+=''.join(f'  {p["account"]}  {p["amount"]} USD\n' for p in row['lines'])+'\n'
            temporary=None
            try:
                _, errors, _=loader.load_string(text)
                if errors:
                    raise ValueError('; '.join(str(e) for e in errors))
                with tempfile.NamedTemporaryFile(mode='w',dir=self.root,suffix='.bean.tmp',delete=False) as stream:
                    temporary=Path(stream.name)
                    stream.write(text)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.replace(temporary,self.root/'books.beancount')
                self.set(db,'export_error',None)
                return {'text':text,'valid':True,'export_error':None}
            except Exception as exc:
                if temporary and temporary.exists():
                    temporary.unlink()
                self.set(db,'export_error',f'Export pending retry: {type(exc).__name__}')
                return {'text':text,'valid':False,'export_error':self.get(db,'export_error')}
