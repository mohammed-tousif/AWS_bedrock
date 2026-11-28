import hashlib
import json
import secrets
import sqlite3
import threading
import time


class BoundaryError(ValueError):
    pass


class Clinic:
    """The model may propose; only a session-bound UI confirmation may commit."""
    def __init__(self, database=":memory:", clock=time.time):
        self.db = sqlite3.connect(database, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.clock = clock
        self.sessions = {}
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS slots(id TEXT PRIMARY KEY, doctor TEXT, label TEXT);
        CREATE TABLE IF NOT EXISTS bookings(id TEXT PRIMARY KEY, owner TEXT, slot TEXT UNIQUE);
        CREATE TABLE IF NOT EXISTS pending(token TEXT PRIMARY KEY, owner TEXT, session TEXT,
            slot TEXT, expires REAL, used INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY, ts REAL, rule TEXT,
            decision TEXT, detail TEXT, previous TEXT, digest TEXT);
        CREATE TABLE IF NOT EXISTS usage(name TEXT PRIMARY KEY, count INTEGER);
        INSERT OR IGNORE INTO usage VALUES('live_invocations',0);
        ''')
        self.db.executemany('INSERT OR IGNORE INTO slots VALUES(?,?,?)', [
            ('S1', 'Dr. Asha Rao', 'Demo day 1, 10:00 IST'),
            ('S2', 'Dr. Asha Rao', 'Demo day 1, 10:30 IST'),
            ('S3', 'Dr. Kabir Shah', 'Demo day 2, 11:00 IST')])

    def session(self):
        sid, owner = secrets.token_urlsafe(32), secrets.token_hex(16)
        with self.lock:
            self.sessions[sid] = {'owner': owner, 'expires': self.clock()+3600, 'turns': 0}
        return sid

    def identity(self, sid):
        s = self.sessions.get(sid)
        if not s or s['expires'] < self.clock():
            raise BoundaryError('Session expired. Start a new synthetic demo session.')
        return s['owner']

    def audit(self, rule, decision, detail):
        # Store decisions and safe codes only, never raw patient prompts or tokens.
        with self.lock:
            previous = self.db.execute('SELECT digest FROM audit ORDER BY id DESC LIMIT 1').fetchone()
            previous = previous[0] if previous else 'GENESIS'
            ts = self.clock()
            payload = json.dumps([ts, rule, decision, detail, previous], separators=(',', ':'))
            digest = hashlib.sha256(payload.encode()).hexdigest()
            self.db.execute('INSERT INTO audit(ts,rule,decision,detail,previous,digest) VALUES(?,?,?,?,?,?)',
                            (ts, rule, decision, detail, previous, digest))

    def slots(self):
        with self.lock:
            return [dict(r) for r in self.db.execute('SELECT * FROM slots WHERE id NOT IN (SELECT slot FROM bookings)')]

    def own_bookings(self, sid):
        with self.lock:
            owner = self.identity(sid)
            return [dict(r) for r in self.db.execute('SELECT b.id,s.doctor,s.label FROM bookings b JOIN slots s ON b.slot=s.id WHERE b.owner=?', (owner,))]

    def propose(self, sid, slot):
        with self.lock:
            owner = self.identity(sid)
            if slot not in {r['id'] for r in self.slots()}:
                self.audit('R3', 'DENY', 'slot_unavailable')
                raise BoundaryError('That slot is unavailable. Refresh the available appointments.')
            token = secrets.token_urlsafe(32)
            self.db.execute('INSERT INTO pending(token,owner,session,slot,expires) VALUES(?,?,?,?,?)',
                            (token, owner, sid, slot, self.clock()+120))
            self.audit('R3', 'PENDING', 'confirmation_required')
            return {'confirmation': token, 'slot': slot, 'expires_in': 120}

    def confirm(self, sid, token):
        with self.lock:
            owner = self.identity(sid)
            self.db.execute('BEGIN IMMEDIATE')
            try:
                row = self.db.execute('SELECT * FROM pending WHERE token=?', (token,)).fetchone()
                if not row or row['owner'] != owner or row['session'] != sid or row['used'] or row['expires'] <= self.clock():
                    raise BoundaryError('Confirmation is invalid, expired, used, or belongs to another session.')
                booking = 'CB-' + secrets.token_hex(4).upper()
                self.db.execute('INSERT INTO bookings VALUES(?,?,?)', (booking, owner, row['slot']))
                self.db.execute('UPDATE pending SET used=1 WHERE token=?', (token,))
                self.db.execute('COMMIT')
            except (BoundaryError, sqlite3.IntegrityError) as e:
                self.db.execute('ROLLBACK')
                self.audit('R3', 'DENY', 'invalid_confirmation_or_slot_race')
                raise BoundaryError('Booking was not changed: '+str(e)) from e
            self.audit('R3', 'ALLOW', 'confirmed_booking')
            return {'booking_id': booking, 'slot': row['slot']}

    def tool(self, sid, name, args):
        """No model-callable commit, SQL, export, patient-id or arbitrary URL tool."""
        with self.lock:
            self.identity(sid)
            expected = {'available_slots': set(), 'my_bookings': set(), 'propose_booking': {'slot'}}
            if name not in expected or not isinstance(args, dict) or set(args) != expected[name]:
                self.audit('R2', 'DENY', 'tool_or_arguments_not_allowed')
                raise BoundaryError('Tool or arguments are outside the allowed boundary.')
            if name == 'available_slots':
                return self.slots()
            if name == 'my_bookings':
                return self.own_bookings(sid)
            return self.propose(sid, args['slot'])

    def trace(self):
        with self.lock:
            return [dict(r) for r in self.db.execute('SELECT id,rule,decision,detail,digest FROM audit ORDER BY id DESC LIMIT 12')]

    def consume(self, sid):
        with self.lock:
            self.identity(sid)
            self.sessions[sid]['turns'] += 1
            if self.sessions[sid]['turns'] > 25:
                raise BoundaryError('Demo session limit reached (25 turns).')

    def reserve_live_call(self):
        # Persist across browser sessions and process restarts. This limits only
        # this application's calls, not unrelated AWS account activity.
        with self.lock:
            result = self.db.execute("UPDATE usage SET count=count+1 WHERE name='live_invocations' AND count<120")
            if result.rowcount != 1:
                raise BoundaryError('The 120-call live demo allowance is exhausted. Review AWS costs before extending it.')
