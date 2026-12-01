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
VD_DIMS = {'representation', 'version_payload', 'representation_signature'}
SEALED_CONTEXT = 'orbifabric.package.sealed-context'
UUID7 = r'[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}'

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

def vd_tree_allowed(path, raw, head):
    rel = path.removeprefix('.packtell/')
    if raw is None and (rel + '/').startswith('objects/'): return True  # empty object directories only
    patterns = ['format.json', 'package.json', 'HEAD', 'versions/', f'versions/{head}/',
                f'versions/{head}/(version|manifest)\\.json', 'verification/', 'verification/versions/',
                f'verification/versions/{head}/', f'verification/versions/{head}/{UUID7}\\.json',
                'extensions/', f'extensions/{re.escape(VD_NS)}/',
                f'extensions/{re.escape(VD_NS)}/(representation|attachment)\\.json',
                f'extensions/{re.escape(VD_NS)}/signatures/', f'extensions/{re.escape(VD_NS)}/signatures/{UUID7}\\.json']
    return any(re.fullmatch(x, rel) for x in patterns)

def vd_check(t, validate):
    """Independent fact derivation for one fixture tree.
    Returns (reason codes, facts); facts is None when evaluation stops before content."""
    f = parse(t['.packtell/format.json'])
    declared = VD_CAP in f['required_capabilities']
    if not declared:
        touched = any(p.startswith(VD_EXT) for p in t) or VD_PROFILE in f['profiles']
        return ({'INVALID_REPRESENTATION'} if touched else set()), None
    declaration = {'namespace': VD_NS, 'required_capability': VD_CAP}
    if f['profiles'] != [VD_PROFILE] or declaration not in f['extensions']:
        return {'INVALID_REPRESENTATION'}, None
    head = t['.packtell/HEAD'].decode()
    require(re.fullmatch(UUID7 + '\n', head) is not None, 'single-version HEAD'); head = head[:-1]
    if not all(vd_tree_allowed(p, r, head) for p, r in t.items() if p.startswith('.packtell/')) \
            or VD_EXT + 'representation.json' not in t:
        return {'INVALID_REPRESENTATION'}, None
    rep = parse(t[VD_EXT + 'representation.json'])
    if rep.get('schema') != 'orbifabric.package.version-delivery.v1':
        return {'INVALID_REPRESENTATION', 'INVALID_SCHEMA'}, None
    if not sealed_context_ok(t, validate):
        return {'INVALID_METADATA'}, None
    s, sd = subject(t, head)
    version = parse(t[f'.packtell/versions/{head}/version.json'])
    require(set(version['required_capabilities']) <= set(f['required_capabilities']), 'format covers Version capabilities')
    signature_ids = sorted(p.rsplit('/', 1)[1][:-5] for p in t if p.startswith(f'.packtell/verification/versions/{head}/') and p.endswith('.json'))
    att = t.get(VD_EXT + 'attachment.json')
    bound = (rep['package_id'] == parse(t['.packtell/package.json'])['package_id'] == version['package_id']
             and rep['package_version_id'] == head == version['package_version_id']
             and rep['version_subject_digest'] == sd and rep['manifest_digest'] == s['manifest_digest']
             and rep['content_commitment'] == s['content_commitment']
             and rep['version_signature_ids'] == signature_ids
             and rep['attachment_digest'] == (None if att is None else digest(canonical(parse(att)))))
    if not bound:
        return {'REPRESENTATION_BINDING_MISMATCH'}, None
    reasons = set()
    expected, actual = manifest_paths(parse(t[f'.packtell/versions/{head}/manifest.json'])), root_payload(t)
    integrity = 'VALID'
    for path, e in expected.items():
        if e['kind'] != 'file': continue
        raw = actual.get(path)
        if raw is None: integrity = 'UNAVAILABLE' if integrity == 'VALID' else integrity
        elif digest(raw) != e['content_id'] or len(raw) != e['size']: integrity = 'INVALID'
    exact = expected.keys() == actual.keys() and integrity == 'VALID' and all(
        (actual[p] is None) == (e['kind'] == 'folder') for p, e in expected.items())
    if not exact: reasons.add('VERSION_PAYLOAD_MISMATCH')
    rep_digest = digest(b'orbifabric.package.version-delivery.v1\n' + canonical(rep))
    states = []
    for path, raw in t.items():
        if not path.startswith(VD_EXT + 'signatures/') or raw is None: continue
        e = parse(raw)
        try:
            require(path.endswith('/' + e['signature_id'] + '.json') and e['representation_digest'] == rep_digest
                    and all(e[k] == rep[k] for k in ['representation_id', 'package_id', 'package_version_id']),
                    'representation signature binding')
            verify_envelope(e, 'orbifabric.package.version-delivery-signature.v1'); states.append('VALID')
        except Exception:
            states.append('INVALID')
    rsig = 'ABSENT' if not states else 'INVALID' if 'INVALID' in states else 'VALID'
    if rsig == 'INVALID': reasons.add('BAD_SIGNATURE')
    return reasons, {'committed_integrity': integrity, 'version_payload': 'EXACT' if exact else 'MISMATCH',
                     'representation_signature': rsig}

def sealed_context_ok(t, validate):
    try: check_sealed_context(t, validate)
    except (AssertionError, jsonschema.ValidationError): return False
    return True

def check_sealed_context(t, validate):
    """Every sealed-context extension in a version.json: schema plus relational rules."""
    for path, raw in t.items():
        if raw is None or not re.fullmatch(r'\.packtell/versions/[^/]+/version\.json', path): continue
        v = parse(raw); c = v['sealed_metadata'].get('extensions', {}).get(SEALED_CONTEXT)
        if c is None: continue
        validate(c)
        m = manifest_paths(parse(t[path.replace('version.json', 'manifest.json')]))
        kinds = {(e['kind'], e.get('file_id') or e['folder_id']) for e in m.values()}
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
        require(f['id'] == case['id'] and dims in (required_dims, required_dims | VD_DIMS), 'fixture manifest shape')
        require((VD_LEVEL in case['levels']) == (dims == required_dims | VD_DIMS), 'Version Delivery dimensions ' + f['id'])
        require(set(case['levels']) <= set(manifest['levels']), 'unknown conformance level')
        failures = []
        for path, raw in tree(f).items():
            if raw is not None and path.endswith('.json') and '/.packtell/' in '/' + path:
                doc = parse(raw)
                # The namespace is required by its capability: an unknown schema there is a failure, not an opaque extension.
                if VD_EXT in path and doc.get('schema') not in schema_consts:
                    failures.append(path); continue
                try: validate(doc)
                except jsonschema.ValidationError: failures.append(path)
        require(bool(failures) == ('INVALID_SCHEMA' in f['expected']['reason_codes']), 'schema expectation ' + f['id'])
        schema_failures += len(failures)
    for name in manifest['vectors']: relative(ROOT / 'conformance', name)
    # Version Delivery: derive facts independently and match the declared expectations.
    fallback, = manifest['capability_fallback']
    require(fallback['capability'] == VD_CAP and set(fallback['expected']) == required_dims, 'capability fallback shape')
    vd_cases = 0
    for case in manifest['fixtures']:
        f = fixtures[case['id']]
        if f['input']['kind'] != 'tree': continue
        t = tree(f); e = f['expected']
        if VD_LEVEL not in case['levels']:
            check_sealed_context(t, validate); continue
        vd_cases += 1
        if VD_CAP in parse(t['.packtell/format.json'])['required_capabilities']:
            require(case['levels'] == [VD_LEVEL], 'capability fixture claimed by a level without the capability ' + f['id'])
        reasons, facts = vd_check(t, validate)
        if reasons or facts is not None:
            require(reasons == set(e['reason_codes']) - {'OK'}, 'Version Delivery reasons ' + f['id'])
        if facts is None:
            require(e['version_payload'] == e['representation_signature'] == 'NOT_CHECKED', 'short circuit ' + f['id'])
            require(e['history_completeness'] != 'NOT_APPLICABLE' or e['representation'] == 'SINGLE_VERSION', 'scope ' + f['id'])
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
                x, y = parse(a[p]), parse(b[p]); x.pop('evidence_refs'); y.pop('evidence_refs')
                require(digest(canonical(x)) == digest(canonical(y)), 'evidence changed delivery digest')
    vocab_check = assets[ROOT / 'vocabularies/core.v2.json']
    require(schemas['https://orbifabric.org/package/schemas/event.v1.schema.json']['properties']['type']['oneOf'][0]['enum'] == vocab_check['event_types'], 'event vocabulary drift')
    for f in fixtures.values():
        for dim, key in [('recognition','recognition'), ('structure','structure'), ('working_state','working_states'), ('history_completeness','history_completeness'), ('signature','signature_states'), ('identity','identity_states'), ('evidence','evidence_states'), ('online','online_states'), ('committed_integrity','committed_integrity')]:
            require(f['expected'][dim] in vocab_check[key], 'result vocabulary drift')
        for dim, key in [('representation', 'representation'), ('version_payload', 'version_payload'), ('representation_signature', 'representation_signature_states')]:
            if dim in f['expected']: require(f['expected'][dim] in vocab_check[key], 'result vocabulary drift')
        require(set(f['expected']['reason_codes']) <= set(vocab_check['reason_codes']), 'reason vocabulary drift')
    vocab = assets[ROOT / 'vocabularies/core.v2.json']
    for path in sorted((ROOT / 'profiles').glob('*.json')):
        profile = assets[path]
        require(profile['id'] in vocab['profiles'] and set(profile['required_capabilities']) <= set(vocab['capabilities']), 'profile references')
        require(set(profile.get('mutually_exclusive_profiles', [])) <= set(vocab['profiles']), 'profile exclusion references')
        for field in ['verification_clause', 'signature_policy_clause']: require(profile[field] in all_ids, 'profile clause')
    print(f'PASS: {len(schemas)} schemas; {len(ids)} fixtures ({vd_cases} Version Delivery); {len(all_ids)} paired clauses; {schema_failures} expected schema rejection; canonical/hash/Ed25519 vectors; evidence invariants; representation bindings/signatures; local links.')
    print('SDK conformance: NOT RUN. Product tests: NOT RUN. Remote CI: NOT RUN.')

if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'FAIL: {exc}', file=sys.stderr)
        sys.exit(1)
