"""Durable nonce allocation and replay high-water marks. Never reset under a key."""
import hashlib
from pathlib import Path
import sqlite3
from .protocol import MAX_SEQUENCE


class State:
    def __init__(self,path):
        path=Path(path).resolve()
        if not path.is_file():
            raise ValueError('Missing state database: provision NEW keys before initialization')
        self.path=path
        self.db=sqlite3.connect(str(path),timeout=10)
        self.db.execute('PRAGMA synchronous=FULL')
        if self.db.execute('PRAGMA quick_check').fetchone()[0]!='ok':
            raise ValueError('Corrupt state; stop and provision new keys')
        self.db.execute('SELECT scope,value FROM counters LIMIT 1')

    @classmethod
    def initialize(cls,path):
        path=Path(path)
        # Exclusive create: an existing database must never be overwritten.
        with path.open('xb'):
            pass
        db=sqlite3.connect(str(path))
        db.execute('CREATE TABLE counters(scope TEXT PRIMARY KEY,value INTEGER NOT NULL)')
        db.commit();db.close()
        return cls(path)

    @staticmethod
    def scope(direction,key,sender):
        if len(key)!=16:
            raise ValueError('AES-128 key required')
        return '{}:{}:{}'.format(direction,hashlib.sha256(key).hexdigest(),sender)

    def reserve(self,key,sender):
        scope=self.scope('tx',key,sender)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT value FROM counters WHERE scope=?',(scope,)).fetchone()
            seq=(row[0] if row else 0)+1
            if seq>MAX_SEQUENCE:
                raise ValueError('Sequence exhausted; rotate key')
            self.db.execute('INSERT OR REPLACE INTO counters VALUES (?,?)',(scope,seq))
            self.db.commit()  # Commit BEFORE encryption, even if encryption later fails.
            return seq
        except Exception:
            self.db.rollback();raise

    def accept(self,key,sender,sequence):
        """Call only AFTER tag, payload and freshness validation."""
        scope=self.scope('rx',key,sender)
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row=self.db.execute('SELECT value FROM counters WHERE scope=?',(scope,)).fetchone()
            if row and sequence<=row[0]:
                raise ValueError('Replay or out-of-order message')
            self.db.execute('INSERT OR REPLACE INTO counters VALUES (?,?)',(scope,sequence))
            self.db.commit()
        except Exception:
            self.db.rollback();raise

    def close(self):
        self.db.close()
