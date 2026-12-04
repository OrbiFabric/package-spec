#!/usr/bin/env python3
"""Repository asset consistency checks. Not an SDK/conformance implementation."""
from pathlib import Path
import base64
import hashlib
import json
import re
import sys
import zipfile
import io
import unicodedata
from collections import Counter
from urllib.parse import unquote
import jsonschema
from referencing import Registry, Resource
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

ROOT = Path(__file__).resolve().parents[1]

def require(ok, message):
    if not ok:
        raise AssertionError(message)

def pairs(values):
    result = {}
    for key, value in values:
        require(key not in result, f'duplicate JSON key: {key}')
        result[key] = value
    return result

def integer(s):
    require(s != '-0' and abs(int(s)) <= 9007199254740991, 'noncanonical integer domain')
    return int(s)

def forbidden(s):
    raise ValueError('non-integer number: ' + s)

def parse(raw):
    value = json.loads(raw.decode('utf-8') if isinstance(raw, bytes) else raw,
                       object_pairs_hook=pairs, parse_int=integer,
                       parse_float=forbidden, parse_constant=forbidden)
    # UTF-8 encoding rejects isolated surrogate code points.
    canonical(value)
    return value

def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')

def digest(raw):
    return 'sha256:' + hashlib.sha256(raw).hexdigest()

def b64url(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip('=')

def decode_url(s):
    b = base64.urlsafe_b64decode(s + '=' * (-len(s) % 4))
    require(b64url(b) == s, 'noncanonical base64url')
    return b

def relative(base, name):
    p = (base / name).resolve()
    require(p.is_relative_to(ROOT) and p.exists(), f'missing/outside reference {name}')
    return p

def tree(fixture):
    inp = fixture['input']
    if inp['kind'] == 'tree':
        return {e['path']: None if e['kind'] == 'directory' else base64.b64decode(e['bytes_base64'], validate=True)
                for e in inp['entries']}
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(inp['bytes_base64'], validate=True))) as archive:
        return {e.filename: None if e.is_dir() else archive.read(e) for e in archive.infolist()}

def subject(t, version_id):
    v = parse(t[f'.packtell/versions/{version_id}/version.json'])
    m = parse(t[f'.packtell/versions/{version_id}/manifest.json'])
    content = sorted({(e['content_id'], e['size']) for e in m['entries'] if e['kind'] == 'file'})
    keys = ['package_id', 'package_version_id', 'parent_version_id', 'ordinal', 'created_at',
            'protocol', 'protocol_version', 'tree_profile', 'profiles', 'required_capabilities', 'optional_capabilities']
    s = {'schema': 'orbifabric.package.version-subject.v2', 'domain': 'orbifabric.package.version-subject.v2',
         **{k: v[k] for k in keys}, 'package_digest': digest(canonical(parse(t['.packtell/package.json']))),
         'version_digest': digest(canonical(v)), 'manifest_digest': digest(canonical(m)),
         'sealed_metadata_digest': digest(canonical(v['sealed_metadata'])),
         'content_commitment': digest(b'orbifabric.package.content-set.v1\n' + canonical([
             {'content_id': a, 'size': b} for a, b in content]))}
    return s, digest(b'orbifabric.package.version-subject.v2\n' + canonical(s))

def verify_envelope(e, domain):
    pub = decode_url(e['public_key'])
    require(len(pub) == 32 and digest(pub) == e['fingerprint'], 'public key fingerprint')
    sig = decode_url(e['signature'])
    require(len(sig) == 64, 'signature length')
    msg = domain.encode() + b'\n' + canonical({k: v for k, v in e.items() if k != 'signature'})
    Ed25519PublicKey.from_public_bytes(pub).verify(sig, msg)
    return msg

# Version Delivery representation (chapter 12, PKG-VDELIV-*).
VD_CAP = 'orbifabric.package.capability.version-delivery.v1'
VD_PROFILE = 'orbifabric.package.profile.version-delivery.v1'
VD_NS = 'orbifabric.package.version-delivery'
VD_EXT = '.packtell/extensions/' + VD_NS + '/'
VD_LEVEL = 'Version Delivery Verifier'
VD_DIMS = {'representation', 'version_payload', 'representation_signature', 'representation_identity', 'sealed_context',
           'attachment'}
# Signed namespace documents; attachment.json is unsigned and reported separately (PKG-VDELIV-040/073).
VD_DOCS = {'representation.json': 'orbifabric.package.version-delivery.v1',
           'signatures/': 'orbifabric.package.version-delivery-signature.v1'}
VD_ATTACHMENT = VD_EXT + 'attachment.json'
ATTACHMENT_SCHEMA = 'orbifabric.package.version-delivery-attachment.v1'
REP_DOMAIN = b'orbifabric.package.version-delivery.v1\n'
ENVELOPE_DOMAIN = 'orbifabric.package.evidence-envelope.v1'
RECEIPT_LEVEL = 'Version Delivery Receipt Verifier'
RECEIPT_DIMS = {'receipt', 'receipt_representation', 'receipt_artifact', 'reason_codes'}
RECEIPT_SUBJECT = 'orbifabric.package.version-delivery-receipt-subject.v1'
# delivery.v1 display-only fields never enter delivery_digest (PKG-CONTRACT-015, PKG-DELIVERY-010).
DELIVERY_DIGEST_EXCLUDED = ('evidence_refs', 'message', 'sender_profile', 'title')
VS_CAP = 'orbifabric.package.capability.version-signature.v1'
SEALED_CONTEXT = 'orbifabric.package.sealed-context'
UUID7 = r'[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'

def delivery_digest(delivery):
    return digest(canonical({k: v for k, v in delivery.items() if k not in DELIVERY_DIGEST_EXCLUDED}))

def attachment_state(raw, validate):
    """PKG-VDELIV-073: ABSENT, PRESENT_UNSIGNED (canonical-domain JSON passing its v1 schema) or INVALID."""
    if raw is None: return 'ABSENT'
    try:
        doc = parse(raw)
        require(isinstance(doc, dict) and doc.get('schema') == ATTACHMENT_SCHEMA, 'attachment schema')
        validate(doc)
    except (ValueError, UnicodeError, AssertionError, jsonschema.ValidationError):
        return 'INVALID'
    return 'PRESENT_UNSIGNED'

def manifest_paths(m):
    """Derived payload paths (folders end with /) for a schema-valid manifest."""
    by_id = {e.get('file_id') or e['folder_id']: e for e in m['entries']}
    def path(e):
        parts = [e['name']]
        while e['parent_folder_id'] is not None:
            e = by_id[e['parent_folder_id']]; parts.insert(0, e['name'])
        return '/'.join(parts)
    return {path(e) + ('/' if e['kind'] == 'folder' else ''): e for e in m['entries']}

def root_payload(t):
    """Root payload with implicit parent folders; root .packtell is control, not payload."""
    out = {}
    for path, raw in t.items():
        if path.split('/', 1)[0] == '.packtell': continue
        parts = path.rstrip('/').split('/')
        for i in range(1, len(parts)): out.setdefault('/'.join(parts[:i]) + '/', None)
        out[path] = raw
    return out

def package_root(f):
    """Tree relative to the Package Root; None for an archive that fails the safe preflight here."""
    inp = f['input']
    if inp['kind'] == 'tree': return tree(f)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(inp['bytes_base64'], validate=True))) as archive:
        names = [e.filename for e in archive.infolist()]
    if len(names) != len(set(names)) or any(n.startswith('/') or '..' in n.split('/') for n in names): return None
    t = tree(f)
    if '.packtell/format.json' in t: return t
    tops = {n.split('/', 1)[0] for n in t}
    require(len(tops) == 1, 'single ZIP wrapper')
    top = tops.pop() + '/'
    return {p[len(top):]: r for p, r in t.items() if p != top}

def vd_tree_allowed(path, raw, head):
    rel = path.removeprefix('.packtell/')
    if raw is None and (rel == '' or (rel + '/').startswith('objects/')): return True  # control root; empty object directories
    patterns = ['format.json', 'package.json', 'HEAD', 'versions/', f'versions/{head}/',
                f'versions/{head}/(version|manifest)\\.json', 'verification/', 'verification/versions/',
                f'verification/versions/{head}/', f'verification/versions/{head}/{UUID7}\\.json',
                'extensions/', f'extensions/{re.escape(VD_NS)}/',
                f'extensions/{re.escape(VD_NS)}/(representation|attachment)\\.json',
                f'extensions/{re.escape(VD_NS)}/signatures/', f'extensions/{re.escape(VD_NS)}/signatures/{UUID7}\\.json']
    return any(re.fullmatch(x, rel) for x in patterns)

def identity(states, pinned):
    """PKG-CONTRACT-021 per signature kind: UNKNOWN without signers, TRUSTED only through a pin of that kind's purpose."""
    if not states: return 'UNKNOWN'
    if 'INVALID' not in [s for s, _ in states] and any(s == 'VALID' and fp in pinned for s, fp in states): return 'TRUSTED'
    return 'UNTRUSTED'

def signature_states(t, prefix, domain, check):
    states = []
    for path, raw in sorted(t.items()):
        if not path.startswith(prefix) or raw is None: continue
        e = parse(raw)
        try:
            require(path.endswith('/' + e['signature_id'] + '.json') and check(e), 'signature binding')
            verify_envelope(e, domain); states.append(('VALID', e['fingerprint']))
        except Exception:
            states.append(('INVALID', e.get('fingerprint')))
    return states

def vd_check(t, validate, pins):
    """Independent fact derivation for one Package Root tree.
    Returns (reason codes, facts); facts holds only dimensions that were actually evaluated."""
    f = parse(t['.packtell/format.json'])
    pinned = lambda purpose: {p['fingerprint'] for p in pins if p['purpose'] == purpose}
    if VD_CAP not in f['required_capabilities']:
        touched = any(p.startswith(VD_EXT) for p in t) or VD_PROFILE in f['profiles'] or \
            any(x['namespace'] == VD_NS for x in f['extensions'])
        if touched: return {'INVALID_REPRESENTATION'}, {}
        # Full-history input: sealed context is an independent dimension only (PKG-VDELIV-052).
        sc = sealed_context_state(t, validate)
        return ({'INVALID_METADATA'} if sc == 'INVALID' else set()), {'sealed_context': sc}
    declaration = {'namespace': VD_NS, 'required_capability': VD_CAP}
    if f['profiles'] != [VD_PROFILE] or declaration not in f['extensions'] or \
            any(x['namespace'] == VD_NS and x != declaration for x in f['extensions']):
        return {'INVALID_REPRESENTATION'}, {}
    head = t['.packtell/HEAD']
    if re.fullmatch((UUID7 + '\n').encode(), head) is None:
        return ({'INVALID_REPRESENTATION'} if head == b'unborn\n' else {'INVALID_HEAD'}), {}
    head = head.decode()[:-1]
    vpath, mpath = f'.packtell/versions/{head}/version.json', f'.packtell/versions/{head}/manifest.json'
    if not all(vd_tree_allowed(p, r, head) for p, r in t.items() if p.startswith('.packtell/')) \
            or not {VD_EXT + 'representation.json', vpath, mpath} <= t.keys():
        return {'INVALID_REPRESENTATION'}, {}
    version = parse(t[vpath])
    vsigs = [p for p in t if p.startswith(f'.packtell/verification/versions/{head}/') and t[p] is not None]
    if not set(version['required_capabilities']) <= set(f['required_capabilities']) or \
            (vsigs and VS_CAP not in f['required_capabilities'] + f['optional_capabilities']):
        return {'INVALID_REPRESENTATION'}, {}
    # Both signed namespace document kinds pass their schema before any binding check.
    for path, raw in t.items():
        if raw is None or not path.startswith(VD_EXT) or path == VD_ATTACHMENT: continue
        kind = next(k for k in VD_DOCS if path[len(VD_EXT):].startswith(k))
        doc = parse(raw)
        try:
            require(doc.get('schema') == VD_DOCS[kind], 'namespace schema'); validate(doc)
        except (AssertionError, jsonschema.ValidationError):
            return {'INVALID_REPRESENTATION', 'INVALID_SCHEMA'}, {}
    sc = sealed_context_state(t, validate)
    if sc == 'INVALID':
        return {'INVALID_METADATA'}, {'sealed_context': sc}
    rep = parse(t[VD_EXT + 'representation.json'])
    s, sd = subject(t, head)
    present_ids = sorted(p.rsplit('/', 1)[1][:-5] for p in vsigs)
    # attachment.json is no input of the descriptor (PKG-VDELIV-031).
    bound = (rep['package_id'] == parse(t['.packtell/package.json'])['package_id'] == version['package_id']
             and rep['package_version_id'] == head == version['package_version_id']
             and rep['version_subject_digest'] == sd and rep['manifest_digest'] == s['manifest_digest']
             and rep['content_commitment'] == s['content_commitment']
             and rep['version_signature_ids'] == present_ids)  # bound by the digest: stripped or added envelopes are tampering
    if not bound:
        # No validity claim: ABSENT when no envelope is present, otherwise not checked.
        return {'REPRESENTATION_BINDING_MISMATCH'}, {'sealed_context': sc, 'signature': 'NOT_CHECKED' if vsigs else 'ABSENT'}
    reasons = set()
    att = attachment_state(t.get(VD_ATTACHMENT), validate)
    if att == 'INVALID': reasons.add('INVALID_ATTACHMENT')  # this dimension only; never structure
    expected, actual = manifest_paths(parse(t[mpath])), root_payload(t)
    integrity = 'VALID'
    for path, e in expected.items():
        if e['kind'] != 'file': continue
        raw = actual.get(path)
        if raw is None: integrity = 'UNAVAILABLE' if integrity == 'VALID' else integrity
        elif digest(raw) != e['content_id'] or len(raw) != e['size']: integrity = 'INVALID'
    exact = expected.keys() == actual.keys() and integrity == 'VALID' and all(
        (actual[p] is None) == (e['kind'] == 'folder') for p, e in expected.items())
    if not exact: reasons.add('VERSION_PAYLOAD_MISMATCH')
    rep_digest = digest(REP_DOMAIN + canonical(rep))
    rstates = signature_states(t, VD_EXT + 'signatures/', 'orbifabric.package.version-delivery-signature.v1',
                               lambda e: e['representation_digest'] == rep_digest and
                               all(e[k] == rep[k] for k in ['representation_id', 'package_id', 'package_version_id']))
    vstates = signature_states(t, f'.packtell/verification/versions/{head}/', 'orbifabric.package.version-signature.v2',
                               lambda e: e['subject_digest'] == sd and e['package_version_id'] == head)
    agg = lambda st: 'ABSENT' if not st else 'INVALID' if any(s == 'INVALID' for s, _ in st) else 'VALID'
    if 'INVALID' in (agg(rstates), agg(vstates)): reasons.add('BAD_SIGNATURE')
    return reasons, {'committed_integrity': integrity, 'version_payload': 'EXACT' if exact else 'MISMATCH',
                     'signature': agg(vstates), 'identity': identity(vstates, pinned('version_signature')),
                     'representation_signature': agg(rstates),
                     'representation_identity': identity(rstates, pinned('representation_signature')),
                     'sealed_context': sc, 'attachment': att}

def receipt_check(f, validate):
    """Independent PKG-VDELIV-065/066 derivation for one receipt case. Returns (reason codes, results)."""
    inp = f['input']
    env = parse(base64.b64decode(inp['envelope_base64'], validate=True))
    rejected = {'receipt': 'INVALID', 'receipt_representation': 'NOT_CHECKED', 'receipt_artifact': 'NOT_CHECKED'}
    try:
        validate(env)
        require(env['kind'] == 'version_delivery_receipt' and env['subject']['schema'] == RECEIPT_SUBJECT,
                'single-version receipts use their own kind and subject')
        require(env['subject_digest'] == digest(RECEIPT_SUBJECT.encode() + b'\n' + canonical(env['subject'])), 'subject digest')
    except (AssertionError, jsonschema.ValidationError):
        return {'INVALID_EVIDENCE'}, rejected
    try: verify_envelope(env, ENVELOPE_DOMAIN)
    except Exception: return {'BAD_SIGNATURE'}, rejected
    if 'artifact' not in inp:
        return set(), {'receipt': 'VALID', 'receipt_representation': 'NOT_CHECKED', 'receipt_artifact': 'NOT_CHECKED'}
    s, reasons = env['subject'], set()
    try:  # Not safely readable, or no schema-valid representation.json: the receipt names no representation here.
        t = package_root({'input': inp['artifact']})
        require(t is not None and t.get(VD_EXT + 'representation.json') is not None, 'representation present')
        rep = parse(t[VD_EXT + 'representation.json']); validate(rep)
        same_rep = digest(REP_DOMAIN + canonical(rep)) == s['representation_digest'] and \
            all(rep[k] == s[k] for k in ['representation_id', 'package_id', 'package_version_id'])
    except (AssertionError, jsonschema.ValidationError, ValueError, zipfile.BadZipFile):
        same_rep = False
    same_artifact = digest(base64.b64decode(inp['artifact']['bytes_base64'], validate=True)) == s['artifact_digest']
    if not same_rep: reasons.add('RECEIPT_REPRESENTATION_MISMATCH')
    if not same_artifact: reasons.add('RECEIPT_ARTIFACT_MISMATCH')
    return reasons, {'receipt': 'VALID', 'receipt_representation': 'MATCH' if same_rep else 'MISMATCH',
                     'receipt_artifact': 'MATCH' if same_artifact else 'MISMATCH'}

def sealed_context_state(t, validate):
    """Aggregate over every committed version.json: INVALID > NOT_CHECKED (unknown schema) > VALID > ABSENT."""
    states = set()
    for path, raw in t.items():
        if raw is None or not re.fullmatch(r'\.packtell/versions/[^/]+/version\.json', path): continue
        v = parse(raw); c = v['sealed_metadata'].get('extensions', {}).get(SEALED_CONTEXT)
        if c is None: continue
        if not isinstance(c, dict) or c.get('schema') != 'orbifabric.package.sealed-context.v1':
            states.add('NOT_CHECKED'); continue  # unknown future value: preserved, never a failure
        try:
            check_sealed_context(v, c, parse(t[path.replace('version.json', 'manifest.json')]), validate)
            states.add('VALID')
        except (AssertionError, jsonschema.ValidationError):
            states.add('INVALID')
    return next((s for s in ['INVALID', 'NOT_CHECKED', 'VALID'] if s in states), 'ABSENT')

def check_sealed_context(v, c, manifest, validate):
    """One sealed-context v1 value: schema plus PKG-VDELIV-051 relational rules."""
    validate(c)
    kinds = {(e['kind'], e.get('file_id') or e['folder_id']) for e in manifest_paths(manifest).values()}
    ids = [n['note_id'] for n in c['notes']]
    require(ids == sorted(set(ids)), 'sealed-context notes order')
    for n in c['notes']:
        k, i = n['target']['kind'], n['target']['id']
        resolves = (k, i) in kinds if k in ('file', 'folder') else i == v[{'package': 'package_id', 'version': 'package_version_id'}[k]]
        require(resolves == (n['target']['scope'] == 'internal'), 'sealed-context note target scope')
    require(c['tags'] == sorted(set(c['tags']), key=lambda x: x.encode()) and
            all(unicodedata.normalize('NFC', x) == x for x in c['tags']), 'sealed-context tags')
    refs = [canonical(r) for r in c['references']]
    require(refs == sorted(set(refs)), 'sealed-context references order')
    for r in c['references']:
        internal = r['package_id'] == v['package_id'] and r.get('package_version_id', v['package_version_id']) == v['package_version_id']
        require(r['scope'] == ('internal' if internal else 'external'), 'sealed-context reference scope')

def main():
    require('date-time' in jsonschema.FormatChecker.checkers,
            'date-time validation unavailable; install jsonschema[format] (see conformance/README.md)')
    assets = {p: parse(p.read_bytes()) for directory in ['schemas', 'profiles', 'vocabularies', 'fixtures', 'vectors', 'conformance']
              for p in (ROOT / directory).glob('*.json')}
    schemas = {v['$id']: v for p, v in assets.items() if p.parent.name == 'schemas'}
    v = assets[ROOT / 'vectors/crypto.v2.json']
    require(len(schemas) == len(list((ROOT / 'schemas').glob('*.json'))), 'duplicate schema ID')
    registry = Registry().with_resources((k, Resource.from_contents(v)) for k, v in schemas.items())
    for schema in schemas.values():
        jsonschema.Draft202012Validator.check_schema(schema)
        def refs(v):
            if isinstance(v, dict):
                if '$ref' in v:
                    require(v['$ref'].split('#')[0] in schemas, 'missing schema reference')
                for x in v.values(): refs(x)
            elif isinstance(v, list):
                for x in v: refs(x)
        refs(schema)
    def validate(doc):
        key = 'https://orbifabric.org/package/schemas/' + doc['schema'].removeprefix('orbifabric.package.') + '.schema.json'
        require(key in schemas, 'missing schema: ' + key)
        jsonschema.Draft202012Validator(schemas[key], registry=registry,
                                       format_checker=jsonschema.FormatChecker()).validate(doc)
    # Pre-release timestamp clean break: all portable date-times are six UTC
    # microseconds and literal +00:00, never the earlier Z spelling.
    # JSON Schema's generic date-time format alone is insufficient.
    def check_utc_patterns(node, location):
        if isinstance(node, dict):
            if node.get("format") == "date-time":
                pattern = node.get("pattern")
                require(isinstance(pattern, str), "missing canonical time pattern " + location)
                validator = jsonschema.Draft202012Validator(node, format_checker=jsonschema.FormatChecker())
                for valid in v['canonical_timestamps']['valid']:
                    require(validator.is_valid(valid), "new UTC timestamp rejected " + location)
                for invalid in v['canonical_timestamps']['invalid']:
                    require(not validator.is_valid(invalid), "noncanonical UTC timestamp accepted " + location)
            for key, value in node.items():
                check_utc_patterns(value, location + "/" + key)
        elif isinstance(node, list):
            for index, value in enumerate(node):
                check_utc_patterns(value, location + "/" + str(index))
    for schema in schemas.values():
        check_utc_patterns(schema, schema["$id"])

    # All paired normative clauses, not merely the new chapter.
    clause = re.compile(r'`(PKG-[A-Z]+-\d+)`\s*[:：]')
    strength = re.compile(r'\b(MUST NOT|SHOULD NOT|MUST|SHOULD|MAY)\b')
    all_ids = []
    for zh in sorted((ROOT / 'specification/zh-CN').glob('*.md')):
        en = ROOT / 'specification/en' / zh.name
        require(en.exists(), 'missing English counterpart')
        a, b = zh.read_text(), en.read_text()
        require(clause.findall(a) == clause.findall(b), 'Clause parity: ' + zh.name)
        all_ids.extend(clause.findall(a))
        if zh.name.startswith('10-'):
            require(re.findall(r'^## .*', a, re.M) == re.findall(r'^## .*', b, re.M), 'section parity')
        for ca, cb in zip(clause.split(a)[2::2], clause.split(b)[2::2]):
            require(Counter(strength.findall(ca)) == Counter(strength.findall(cb)), 'strength parity: ' + zh.name)
    require(len(all_ids) == len(set(all_ids)), 'duplicate normative clause ID')
    # Local Markdown targets; fragments are document navigation, not filesystem names.
    for p in ROOT.rglob('*.md'):
        if '.git' in p.parts: continue
        for link in re.findall(r'\]\(([^)]+)\)', p.read_text()):
            link = link.split('#', 1)[0]
            if not link or re.match(r'[a-z]+:', link): continue
            relative(p.parent, unquote(link))
    manifest = assets[ROOT / 'conformance/manifest.v2.json']
    ids = [x['id'] for x in manifest['fixtures']]
    require(len(ids) == len(set(ids)), 'duplicate fixture ID')
    require(set(ids) == {p.stem for p in (ROOT / 'fixtures').glob('*.json')}, 'fixture inventory')
    required_dims = {'recognition', 'structure', 'working_state', 'committed_integrity', 'history_completeness',
                     'signature', 'identity', 'evidence', 'online', 'reason_codes'}
    schema_consts = {s['properties']['schema']['const'] for s in schemas.values()}
    fixtures = {}
    schema_failures = 0
    for case in manifest['fixtures']:
        p = relative(ROOT / 'conformance', case['path'])
        require(digest(p.read_bytes()) == case['sha256'], 'fixture hash ' + case['id'])
        f = assets[p]; fixtures[f['id']] = f
        dims = set(f['expected'])
        require(set(case['levels']) <= set(manifest['levels']), 'unknown conformance level')
        if f['input']['kind'] == 'version_delivery_receipt':
            require(f['id'] == case['id'] and dims == RECEIPT_DIMS and case['levels'] == [RECEIPT_LEVEL], 'receipt case shape ' + f['id'])
            continue
        require(f['id'] == case['id'] and dims in (required_dims, required_dims | VD_DIMS), 'fixture manifest shape')
        require((VD_LEVEL in case['levels']) == (dims == required_dims | VD_DIMS), 'Version Delivery dimensions ' + f['id'])
        require('runs' not in case or (case['levels'] == [VD_LEVEL] and isinstance(case['runs'], int) and case['runs'] >= 2), 'runs ' + f['id'])
        failures, attachment_failures = [], []
        for path, raw in tree(f).items():
            if raw is None or not path.endswith('.json') or '/.packtell/' not in '/' + path: continue
            if path.endswith('/' + VD_ATTACHMENT) or path == VD_ATTACHMENT:
                # Unsigned attachment: its failure is its own dimension, never INVALID_SCHEMA (PKG-VDELIV-073).
                if attachment_state(raw, validate) == 'INVALID': attachment_failures.append(path)
                continue
            doc = parse(raw)
            # The namespace is required by its capability: an unknown schema there is a failure, not an opaque extension.
            if VD_EXT in path and doc.get('schema') not in schema_consts:
                failures.append(path); continue
            try: validate(doc)
            except jsonschema.ValidationError: failures.append(path)
        require(bool(failures) == ('INVALID_SCHEMA' in f['expected']['reason_codes']), 'schema expectation ' + f['id'])
        if f['expected'].get('attachment', 'NOT_CHECKED') != 'NOT_CHECKED':
            require(bool(attachment_failures) == (f['expected']['attachment'] == 'INVALID'), 'attachment expectation ' + f['id'])
        schema_failures += len(failures)
    for name in manifest['vectors']: relative(ROOT / 'conformance', name)
    # Version Delivery: derive facts independently and match the declared expectations.
    fallback, = manifest['capability_fallback']
    require(fallback['capability'] == VD_CAP and set(fallback['expected']) == required_dims, 'capability fallback shape')
    vdv = assets[ROOT / 'vectors/version-delivery.v1.json']
    require(vdv['warning'] == 'TEST ONLY — NEVER PRODUCTION', 'test key warning')
    key2 = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(vdv['representation_key']['seed_hex']))
    pub2 = key2.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    require(b64url(pub2) == vdv['representation_key']['public_key_base64url'] and digest(pub2) == vdv['representation_key']['fingerprint']
            and digest(pub2) != v['fingerprint'], 'second test key vector')
    gv = vdv['golden']; gt = package_root(fixtures[gv['fixture']])
    grep = parse(gt[VD_EXT + 'representation.json'])
    require(canonical(grep).hex() == gv['representation_canonical_hex'] and
            digest(b'orbifabric.package.version-delivery.v1\n' + canonical(grep)) == gv['representation_digest'], 'representation digest vector')
    genv = parse(gt[VD_EXT + f"signatures/{gv['signature_id']}.json"])
    require(verify_envelope(genv, 'orbifabric.package.version-delivery-signature.v1').hex() == gv['signing_input_hex'], 'representation signing vector')
    # Third TEST ONLY key: the receipt issuer, distinct from both signers.
    key3 = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(vdv['receipt_key']['seed_hex']))
    pub3 = key3.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    require(bytes.fromhex(vdv['receipt_key']['seed_hex']) == hashlib.sha256(vdv['receipt_key']['seed_label'].encode()).digest()
            and b64url(pub3) == vdv['receipt_key']['public_key_base64url'] and digest(pub3) == vdv['receipt_key']['fingerprint']
            and digest(pub3) not in (v['fingerprint'], digest(pub2)), 'receipt test key vector')
    rg = vdv['receipt_golden']
    renv = parse(base64.b64decode(fixtures[rg['fixture']]['input']['envelope_base64'], validate=True))
    require(renv['kind'] == rg['kind'] == 'version_delivery_receipt' and renv['fingerprint'] == vdv['receipt_key']['fingerprint']
            and canonical(renv['subject']).hex() == rg['subject_canonical_hex']
            and digest(RECEIPT_SUBJECT.encode() + b'\n' + canonical(renv['subject'])) == rg['subject_digest'] == renv['subject_digest']
            and verify_envelope(renv, ENVELOPE_DOMAIN).hex() == rg['signing_input_hex'], 'receipt subject/signing vector')
    # One representation, two ZIP writings: equal representation, different artifact bytes (PKG-VDELIV-081).
    sv = vdv['shared_representation']
    shared_roots = [package_root(fixtures[i]) for i in sv['fixtures']]
    shared_reps = [parse(r[VD_EXT + 'representation.json']) for r in shared_roots]
    zips = [base64.b64decode(fixtures[i]['input']['bytes_base64'], validate=True) for i in sv['fixtures']]
    require(len(sv['fixtures']) == 2 and shared_roots[0] == shared_roots[1]
            and all(r['representation_id'] == sv['representation_id'] and
                    digest(REP_DOMAIN + canonical(r)) == sv['representation_digest'] for r in shared_reps)
            and [digest(z) for z in zips] == sv['artifact_digests'] and zips[0] != zips[1]
            and [n for n in (fixtures[i]['input']['kind'] for i in sv['fixtures'])] == ['zip', 'zip']
            and next(c for c in manifest['fixtures'] if c['id'] == sv['fixtures'][0]).get('runs') == sv['runs'],
            'shared representation vector')
    dv = vdv['delivery_digest']
    validate(dv['delivery'])
    stripped = {k: x for k, x in dv['delivery'].items() if k not in DELIVERY_DIGEST_EXCLUDED}
    require(dv['excluded_fields'] == sorted(DELIVERY_DIGEST_EXCLUDED) and all(k in dv['delivery'] for k in DELIVERY_DIGEST_EXCLUDED)
            and canonical(stripped).hex() == dv['digest_input_canonical_hex']
            and delivery_digest(dv['delivery']) == dv['delivery_digest'] == digest(canonical(stripped)), 'delivery digest vector')
    # sender_profile has exactly one definition in both documents that carry it.
    sp = [schemas[f'https://orbifabric.org/package/schemas/{n}.schema.json']['properties']['sender_profile']
          for n in ('version-delivery-attachment.v1', 'delivery.v1')]
    require(sp[0] == sp[1], 'sender_profile definition drift')
    vd_cases = receipt_cases = 0
    for case in manifest['fixtures']:
        f = fixtures[case['id']]; e = f['expected']
        if RECEIPT_LEVEL in case['levels']:
            receipt_cases += 1
            reasons, facts = receipt_check(f, validate)
            require(reasons == set(e['reason_codes']) - {'OK'} and ('OK' in e['reason_codes']) == (not reasons)
                    and all(e[k] == x for k, x in facts.items()), 'receipt result ' + f['id'])
            continue
        pins = case.get('trust_pins', [])
        require(all(p['purpose'] in ('version_signature', 'representation_signature') for p in pins), 'trust pin purpose')
        t = package_root(f)
        if VD_LEVEL not in case['levels']:
            if t is not None: require(sealed_context_state(t, validate) in ('ABSENT', 'VALID'), 'sealed context ' + f['id'])
            continue
        vd_cases += 1
        if t is None:  # unsafe archive: rejected before recognition of the representation
            require(e['structure'] == 'INVALID' and e['representation'] == 'NOT_CHECKED' and
                    e['reason_codes'] == ['UNSAFE_ARCHIVE'], 'unsafe archive ' + f['id']); continue
        if VD_CAP in parse(t['.packtell/format.json'])['required_capabilities']:
            require(case['levels'] == [VD_LEVEL], 'capability fixture claimed by a level without the capability ' + f['id'])
        reasons, facts = vd_check(t, validate, pins)
        if reasons or 'version_payload' in facts:
            require(reasons == set(e['reason_codes']) - {'OK'}, 'Version Delivery reasons ' + f['id'])
        if 'version_payload' not in facts:
            require(e['version_payload'] == e['representation_signature'] == e['attachment'] == 'NOT_CHECKED'
                    and e['representation_identity'] == 'UNKNOWN', 'short circuit ' + f['id'])
            require(e['history_completeness'] != 'NOT_APPLICABLE' or e['representation'] == 'SINGLE_VERSION', 'scope ' + f['id'])
            if e['structure'] == 'INVALID' and e['representation'] != 'SINGLE_VERSION':
                require(e['sealed_context'] == 'NOT_CHECKED', 'sealed context short circuit ' + f['id'])
            elif e['representation'] == 'SINGLE_VERSION' and 'sealed_context' not in facts:
                require(e['sealed_context'] == 'NOT_CHECKED', 'sealed context short circuit ' + f['id'])
            else:
                require(all(e[k] == v for k, v in facts.items()), 'sealed context/signature ' + f['id'])
        else:
            require(e['representation'] == 'SINGLE_VERSION' and e['history_completeness'] == 'NOT_APPLICABLE'
                    and e['working_state'] == 'NOT_CHECKED' and e['structure'] == 'VALID', 'single-version result ' + f['id'])
            require(all(e[k] == v for k, v in facts.items()), 'Version Delivery facts ' + f['id'])
        require(not (e['representation'] == 'SINGLE_VERSION' and e['history_completeness'] == 'FULL'), 'single version FULL')
    # A one-Version Complete Package and the single-version V1 share committed facts, not representation.
    a, b = tree(fixtures['vd-complete-one-version']), tree(fixtures['vd-single-version-v1'])
    shared = [p for p in a if p.startswith('.packtell/versions/') and a[p] is not None]
    require(shared and all(a[p] == b[p] for p in shared) and a['.packtell/HEAD'] == b['.packtell/HEAD']
            and a['.packtell/format.json'] != b['.packtell/format.json']
            and fixtures['vd-complete-one-version']['expected']['representation'] == 'COMPLETE_PACKAGE'
            and fixtures['vd-single-version-v1']['expected']['representation'] == 'SINGLE_VERSION', 'complete/single distinction')
    # Time negatives apply at Core as well as Complete levels. Keep their
    # inputs identical to core-minimal except the single invalid timestamp.
    base = tree(fixtures['core-minimal'])
    for index, timestamp in enumerate(v['canonical_timestamps']['invalid'], 1):
        f = fixtures[f'noncanonical-time-{index:02d}']
        t = tree(f)
        require(t.keys() == base.keys(), 'timestamp fixture is not Core input')
        require(all(raw == base[path] for path, raw in t.items() if path != '.packtell/package.json'),
                'timestamp fixture changed unrelated Core facts')
        package = parse(t['.packtell/package.json'])
        require(package['created_at'] == timestamp, 'timestamp fixture sample mismatch')
        package['created_at'] = parse(base['.packtell/package.json'])['created_at']
        require(canonical(package) == base['.packtell/package.json'], 'timestamp fixture changed package facts')
    require(v['warning'] == 'TEST ONLY — NEVER PRODUCTION', 'test key warning')
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(v['seed_hex']))
    pub = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    require(b64url(pub) == v['public_key_base64url'] and digest(pub) == v['fingerprint'], 'fixed key vector')
    for c in v['canonical_json']:
        out = canonical(c['input'])
        require(out.hex() == c['expected_utf8_hex'] and digest(out) == c['expected_digest'], 'canonical vector')
    for bad in v['invalid_json']:
        try: parse(bad)
        except (ValueError, AssertionError, UnicodeError): pass
        else: raise AssertionError('accepted invalid canonical-domain input')
    require(digest(canonical(v['manifest'])) == v['manifest_digest'], 'manifest digest')
    derived, sd = subject(tree(fixtures['valid-signature']), v['version']['package_version_id'])
    require(derived == v['subject'] and canonical(derived).hex() == v['subject_canonical_hex'] and sd == v['subject_digest'], 'subject vector')
    for name in ['package', 'version', 'manifest', 'subject', 'signature_envelope']: validate(v[name])
    msg = verify_envelope(v['signature_envelope'], 'orbifabric.package.version-signature.v2')
    require(msg.hex() == v['signing_input_hex'] and b64url(key.sign(msg)) == v['signature_envelope']['signature'], 'signature vector')
    # A spelling change is a signed-byte change, not normalization on read.
    altered = dict(v['signature_envelope'])
    altered['signed_at'] = altered['signed_at'].removesuffix('+00:00') + 'Z'
    try: verify_envelope(altered, 'orbifabric.package.version-signature.v2')
    except Exception: pass
    else: raise AssertionError('timestamp substitution retained signature validity')
    for f in fixtures.values():
        if f['input']['kind'] != 'tree': continue
        t = tree(f)
        for path, raw in t.items():
            if raw is None or '/verification/versions/' not in path: continue
            e = parse(raw)
            _, expected = subject(t, e['package_version_id'])
            require(e['subject_digest'] == expected, 'fixture signature subject')
            try: verify_envelope(e, 'orbifabric.package.version-signature.v2')
            except Exception:
                require(f['id'] == 'bad-signature', 'unexpected bad signature')
            else: require(f['id'] != 'bad-signature', 'negative signature verifies')
            require(v['signature_verify'] is True, 'signature verify expectation')
        for path, raw in t.items():
            if raw is not None and '/evidence/objects/' in path:
                e = parse(raw);s = e['subject']
                if e['kind'] == 'version_delivery_receipt':  # never embedded (PKG-VDELIV-065)
                    require(f['expected']['evidence'] == 'INVALID' and 'INVALID_EVIDENCE' in f['expected']['reason_codes'],
                            'embedded version_delivery_receipt must be evidence=INVALID')
                    continue
                _, expected = subject(t, s['package_version_id'])
                require(s['version_subject_digest'] == expected, 'evidence version subject')
                require(e['subject_digest'] == digest(s['schema'].encode() + b'\n' + canonical(s)), 'evidence digest')
                verify_envelope(e, 'orbifabric.package.evidence-envelope.v1')
    for inv in v['invariants']:
        a = tree(parse(relative(ROOT / 'vectors', inv['before']).read_bytes()))
        b = tree(parse(relative(ROOT / 'vectors', inv['after']).read_bytes()))
        require(subject(a, inv['package_version_id']) == subject(b, inv['package_version_id']), 'evidence changed subject')
        require(subject(a, inv['package_version_id'])[1] == inv['subject_digest'], 'invariant subject digest')
        for p in a:
            if '/verification/versions/' in p: require(a[p] == b[p], 'evidence changed signature')
            if '/evidence/deliveries/' in p:
                require(delivery_digest(parse(a[p])) == delivery_digest(parse(b[p])), 'evidence changed delivery digest')
    vocab_check = assets[ROOT / 'vocabularies/core.v2.json']
    require(schemas['https://orbifabric.org/package/schemas/event.v1.schema.json']['properties']['type']['oneOf'][0]['enum'] == vocab_check['event_types'], 'event vocabulary drift')
    require(schemas['https://orbifabric.org/package/schemas/evidence-envelope.v1.schema.json']['properties']['kind']['enum'] == vocab_check['evidence_kinds'], 'evidence kind vocabulary drift')
    for f in fixtures.values():
        if f['input']['kind'] == 'version_delivery_receipt':
            for dim, key in [('receipt', 'receipt'), ('receipt_representation', 'receipt_match'), ('receipt_artifact', 'receipt_match')]:
                require(f['expected'][dim] in vocab_check[key], 'result vocabulary drift')
            require(set(f['expected']['reason_codes']) <= set(vocab_check['reason_codes']), 'reason vocabulary drift')
            continue
        for dim, key in [('recognition','recognition'), ('structure','structure'), ('working_state','working_states'), ('history_completeness','history_completeness'), ('signature','signature_states'), ('identity','identity_states'), ('evidence','evidence_states'), ('online','online_states'), ('committed_integrity','committed_integrity')]:
            require(f['expected'][dim] in vocab_check[key], 'result vocabulary drift')
        for dim, key in [('representation', 'representation'), ('version_payload', 'version_payload'), ('representation_signature', 'representation_signature_states'), ('representation_identity', 'identity_states'), ('sealed_context', 'sealed_context'), ('attachment', 'attachment')]:
            if dim in f['expected']: require(f['expected'][dim] in vocab_check[key], 'result vocabulary drift')
        require(set(f['expected']['reason_codes']) <= set(vocab_check['reason_codes']), 'reason vocabulary drift')
    vocab = assets[ROOT / 'vocabularies/core.v2.json']
    for path in sorted((ROOT / 'profiles').glob('*.json')):
        profile = assets[path]
        require(profile['id'] in vocab['profiles'] and set(profile['required_capabilities']) <= set(vocab['capabilities']), 'profile references')
        require(set(profile.get('mutually_exclusive_profiles', [])) <= set(vocab['profiles']), 'profile exclusion references')
        for field in ['verification_clause', 'signature_policy_clause']: require(profile[field] in all_ids, 'profile clause')
    print(f'PASS: {len(schemas)} schemas; {len(ids)} fixtures ({vd_cases} Version Delivery, {receipt_cases} receipt); {len(all_ids)} paired clauses; {schema_failures} expected schema rejection; canonical/hash/Ed25519 vectors; evidence invariants; representation bindings/signatures; unsigned attachments; receipts; delivery digest; local links.')
    print('SDK conformance: NOT RUN. Product tests: NOT RUN. Remote CI: NOT RUN.')

if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        sys.exit(1)
