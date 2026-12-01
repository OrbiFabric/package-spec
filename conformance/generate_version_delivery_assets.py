#!/usr/bin/env python3
"""Version Delivery conformance assets (PKG-VDELIV-*). Public TEST ONLY key; no product input.

Builds one synthetic three-Version Complete source Package in memory and derives
single-version representations, complete/stripped comparisons and single-fault
negatives from it. IDs and times are fixed and RFC 8032 Ed25519 is
deterministic, so re-running produces byte-identical fixtures. It writes only
fixtures/vd-*.json and the vd-* entries/level/fallback of conformance/manifest.v2.json;
every pre-existing fixture, vector and schema byte is left untouched. Run
conformance/check.py afterwards. This is not a Package export tool.
"""
import base64
import copy
import json

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from check import ROOT, b64url, canonical, digest, parse, require, subject

LEVEL = 'Version Delivery Verifier'
CAP = 'orbifabric.package.capability.version-delivery.v1'
PROFILE = 'orbifabric.package.profile.version-delivery.v1'
COMPLETE = 'orbifabric.package.profile.complete.v1'
NS = 'orbifabric.package.version-delivery'
EXT = f'.packtell/extensions/{NS}/'
REP_DOMAIN = b'orbifabric.package.version-delivery.v1\n'
SIG_DOMAIN = 'orbifabric.package.version-delivery-signature.v1'
CS = 'orbifabric.package.capability.content-sha256.v1'
LH = 'orbifabric.package.capability.linear-history.v1'
PM = 'orbifabric.package.capability.portable-memory.v1'
VS = 'orbifabric.package.capability.version-signature.v1'
DE = 'orbifabric.package.capability.delivery-evidence.v1'


def uid(n):
    return f'019b0000-0000-7000-8000-{n:012x}'


def at(hour, second=0):
    return f'2026-12-01T{hour:02d}:00:{second:02d}.000000+00:00'


P = uid(0x1)
V1, V2, V3, V4 = uid(0x10), uid(0x20), uid(0x30), uid(0x40)
FA, FB, DOCS, EMPTY, FC = uid(0x101), uid(0x102), uid(0x103), uid(0x104), uid(0x105)
Q, QV = uid(0x901), uid(0x902)
ALPHA, BRAVO1, BRAVO2, CHARLIE = b'alpha\n', b'bravo v1\n', b'bravo v2\n', b'charlie\n'

PACKAGE = {'schema': 'orbifabric.package.package.v2', 'package_id': P, 'created_at': at(0)}

SEALED_CONTEXT = {
    'schema': 'orbifabric.package.sealed-context.v1',
    'notes': [
        {'note_id': uid(0x201), 'target': {'kind': 'package', 'id': P, 'scope': 'internal'}, 'body': 'Quarterly filing set'},
        {'note_id': uid(0x202), 'target': {'kind': 'file', 'id': FB, 'scope': 'internal'}, 'body': 'Countersigned copy'},
    ],
    'tags': ['2026', 'finance'],
    'references': [
        {'kind': 'derived_from', 'package_id': Q, 'package_version_id': QV, 'scope': 'external'},
        {'kind': 'reuses', 'package_id': Q, 'scope': 'external'},
    ],
}
# V4 deletes c.txt; notes about the deleted file and an earlier Version stay as external facts.
EXTERNAL_CONTEXT = {
    'schema': 'orbifabric.package.sealed-context.v1',
    'notes': [
        {'note_id': uid(0x203), 'target': {'kind': 'package', 'id': P, 'scope': 'internal'}, 'body': 'Final filing'},
        {'note_id': uid(0x204), 'target': {'kind': 'file', 'id': FC, 'scope': 'external'}, 'body': 'Charlie draft withdrawn'},
        {'note_id': uid(0x205), 'target': {'kind': 'version', 'id': V2, 'scope': 'external'}, 'body': 'Countersigned in V2'},
    ],
    'tags': ['final'],
    'references': [],
}


def file_entry(fid, parent, name, raw):
    return {'kind': 'file', 'file_id': fid, 'parent_folder_id': parent, 'name': name,
            'content_id': digest(raw), 'size': len(raw)}


def folder_entry(fid, parent, name):
    return {'kind': 'folder', 'folder_id': fid, 'parent_folder_id': parent, 'name': name}


# (version, parent, ordinal, created_at, sealed_metadata, [(entry, payload path, bytes|None)])
SOURCE = [
    (V1, None, 1, at(1), {'title': 'Filing'}, [
        (file_entry(FA, None, 'a.txt', ALPHA), 'a.txt', ALPHA),
        (file_entry(FB, None, 'b.txt', BRAVO1), 'b.txt', BRAVO1),
    ]),
    (V2, V1, 2, at(2), {'title': 'Filing', 'extensions': {'orbifabric.package.sealed-context': SEALED_CONTEXT}}, [
        (file_entry(FA, None, 'a.txt', ALPHA), 'a.txt', ALPHA),
        (file_entry(FB, DOCS, 'b.txt', BRAVO2), 'docs/b.txt', BRAVO2),
        (folder_entry(DOCS, None, 'docs'), 'docs/', None),
    ]),
    # V3 reuses the V1 a.txt and V2 docs/b.txt content and adds an empty folder.
    (V3, V2, 3, at(3), {'title': 'Filing'}, [
        (file_entry(FA, None, 'a.txt', ALPHA), 'a.txt', ALPHA),
        (file_entry(FB, DOCS, 'b.txt', BRAVO2), 'docs/b.txt', BRAVO2),
        (folder_entry(DOCS, None, 'docs'), 'docs/', None),
        (folder_entry(EMPTY, None, 'Empty'), 'Empty/', None),
        (file_entry(FC, None, 'c.txt', CHARLIE), 'c.txt', CHARLIE),
    ]),
    (V4, V3, 4, at(3, 30), {'title': 'Filing', 'extensions': {'orbifabric.package.sealed-context': EXTERNAL_CONTEXT}}, [
        (file_entry(FA, None, 'a.txt', ALPHA), 'a.txt', ALPHA),
        (file_entry(FB, DOCS, 'b.txt', BRAVO2), 'docs/b.txt', BRAVO2),
        (folder_entry(DOCS, None, 'docs'), 'docs/', None),
        (folder_entry(EMPTY, None, 'Empty'), 'Empty/', None),
    ]),
]
VERSIONS, MANIFESTS, PAYLOADS = {}, {}, {}
for vid, parent, ordinal, created, sealed, items in SOURCE:
    VERSIONS[vid] = {
        'schema': 'orbifabric.package.version.v2', 'package_id': P, 'package_version_id': vid,
        'parent_version_id': parent, 'ordinal': ordinal, 'created_at': created,
        'protocol': 'orbifabric.package', 'protocol_version': '2.0', 'tree_profile': 'orbifabric.package-tree.v1',
        'profiles': [COMPLETE], 'required_capabilities': [CS, LH, PM], 'optional_capabilities': [DE, VS],
        'sealed_metadata': sealed,
    }
    entries = sorted((e for e, _, _ in items), key=lambda e: e.get('file_id') or e['folder_id'])
    MANIFESTS[vid] = {'schema': 'orbifabric.package.manifest.v2', 'package_id': P,
                      'package_version_id': vid, 'entries': entries}
    PAYLOADS[vid] = {path: raw for _, path, raw in items}


def fmt(profiles, required, extensions):
    return {'schema': 'orbifabric.package.format.v2', 'protocol': 'orbifabric.package', 'protocol_version': '2.0',
            'tree_profile': 'orbifabric.package-tree.v1', 'profiles': profiles,
            'required_capabilities': sorted(required), 'optional_capabilities': [DE, VS], 'extensions': extensions}


VD_FORMAT = fmt([PROFILE], [CS, LH, PM, CAP], [{'namespace': NS, 'required_capability': CAP}])
CORE_FORMAT = fmt([], [CS, LH, PM], [])
COMPLETE_FORMAT = fmt([COMPLETE], [CS, LH, PM], [])


def envelope(schema, signature_id, signed_at, **facts):
    return {'schema': schema, 'signature_id': signature_id, **facts, 'signer_type': 'local_device',
            'key_id': 'test-only-key', 'algorithm': 'ed25519', 'public_key': VECTOR['public_key_base64url'],
            'fingerprint': VECTOR['fingerprint'], 'signed_at': signed_at}


def sign(env, domain):
    require(env['key_id'].startswith('test-only-') and env['public_key'] == VECTOR['public_key_base64url'],
            'not a public test-key fixture')
    env['signature'] = b64url(KEY.sign(domain.encode() + b'\n' + canonical(env)))
    return env


def version_tree(vid, format_doc, version_doc=None):
    tree = {'.packtell/HEAD': (vid + '\n').encode(), '.packtell/format.json': canonical(format_doc),
            '.packtell/package.json': canonical(PACKAGE), '.packtell/versions/': None,
            f'.packtell/versions/{vid}/version.json': canonical(version_doc or VERSIONS[vid]),
            f'.packtell/versions/{vid}/manifest.json': canonical(MANIFESTS[vid])}
    tree.update(PAYLOADS[vid])
    return tree


def version_signature(tree, vid, n):
    env = envelope('orbifabric.package.version-signature.v2', uid(n), at(4),
                   package_id=P, package_version_id=vid, subject_digest=subject(tree, vid)[1])
    sign(env, 'orbifabric.package.version-signature.v2')
    tree[f'.packtell/verification/versions/{vid}/{env["signature_id"]}.json'] = canonical(env)
    return env['signature_id']


def single_version(vid, n, *, version_signed=False, attachment=None, rep_edit=None, format_doc=VD_FORMAT,
                   version_doc=None):
    """A signed single-version representation; rep_edit applies before signing."""
    tree = version_tree(vid, format_doc, version_doc)
    signature_ids = [version_signature(tree, vid, 0x300 + n)] if version_signed else []
    subj, subject_digest = subject(tree, vid)
    if attachment is not None:
        tree[EXT + 'attachment.json'] = canonical(attachment)
    rep = {'schema': 'orbifabric.package.version-delivery.v1', 'representation_id': uid(0x400 + n),
           'scope': 'single_version', 'package_id': P, 'package_version_id': vid,
           'version_subject_digest': subject_digest, 'manifest_digest': subj['manifest_digest'],
           'content_commitment': subj['content_commitment'], 'payload_carrier': 'root_payload',
           'version_signature_ids': sorted(signature_ids),
           'attachment_digest': None if attachment is None else digest(canonical(attachment)),
           'created_at': at(5)}
    if rep_edit:
        rep_edit(rep)
    tree[EXT + 'representation.json'] = canonical(rep)
    env = envelope(SIG_DOMAIN, uid(0x500 + n), at(5, 1), representation_id=rep['representation_id'],
                   package_id=rep['package_id'], package_version_id=rep['package_version_id'],
                   representation_digest=digest(REP_DOMAIN + canonical(rep)))
    tree[EXT + f'signatures/{env["signature_id"]}.json'] = canonical(sign(env, SIG_DOMAIN))
    return tree


ATTACHMENT = {'schema': 'orbifabric.package.version-delivery-attachment.v1', 'attachment_id': uid(0x601),
              'created_at': at(5), 'title': 'Filing for review', 'message': 'Please countersign by Friday.',
              'recipient_label': 'Reviewer', 'purpose': 'review'}

OK = dict(recognition='RECOGNIZED', structure='VALID', working_state='NOT_CHECKED', committed_integrity='VALID',
          history_completeness='NOT_APPLICABLE', signature='ABSENT', identity='UNTRUSTED', evidence='ABSENT',
          online='NOT_REQUESTED', reason_codes=['OK'], representation='SINGLE_VERSION', version_payload='EXACT',
          representation_signature='VALID')
SIGNED = dict(OK, signature='VALID')
# Declared single version whose tree/schema/binding fails before content and signatures.
REJECT = dict(OK, structure='INVALID', committed_integrity='NOT_CHECKED', signature='NOT_CHECKED',
              identity='UNKNOWN', version_payload='NOT_CHECKED', representation_signature='NOT_CHECKED')
# Contradictory declaration: no representation can be established.
CONTRADICTORY = dict(REJECT, representation='NOT_CHECKED', history_completeness='INVALID',
                     reason_codes=['INVALID_REPRESENTATION'])
LEGACY_LEVELS = ['Complete Reader', 'Verifier', LEVEL]


def without(tree, *prefixes):
    return {p: r for p, r in tree.items() if not p.startswith(prefixes)}


def edit_json(tree, path, change):
    doc = parse(tree[path])
    change(doc)
    tree[path] = canonical(doc)
    return tree


def build():
    cases = []

    def add(fid, tree, expected, levels=(LEVEL,)):
        cases.append((fid, tree, expected, list(levels)))

    v3 = single_version(V3, 1, version_signed=True)
    v1 = single_version(V1, 2)
    v1a = single_version(V1, 3, attachment=ATTACHMENT)
    v2 = single_version(V2, 4)
    add('vd-single-version-v3', v3, SIGNED)
    add('vd-single-version-v1', v1, OK)
    add('vd-single-version-attachment', v1a, OK)
    add('vd-sealed-context', v2, OK)
    add('vd-sealed-context-external-target', single_version(V4, 8), OK)
    unresolved = copy.deepcopy(VERSIONS[V4])
    unresolved['sealed_metadata']['extensions']['orbifabric.package.sealed-context']['notes'][1]['target']['scope'] = 'internal'
    add('vd-sealed-context-internal-unresolved', single_version(V4, 9, version_doc=unresolved),
        dict(REJECT, reason_codes=['INVALID_METADATA']))

    # Same V1 committed facts as vd-single-version-v1, but a Complete one-Version Package.
    complete = version_tree(V1, COMPLETE_FORMAT)
    complete.update({
        '.packtell/objects/sha256/': None,
        '.packtell/metadata/package.json': canonical({'schema': 'orbifabric.package.metadata.v1',
                                                       'package_id': P, 'title': 'Filing'}),
        '.packtell/metadata/notes.json': canonical({'schema': 'orbifabric.package.notes.v1',
                                                     'package_id': P, 'revisions': []}),
        '.packtell/metadata/tags.json': canonical({'schema': 'orbifabric.package.tags.v1',
                                                    'package_id': P, 'revisions': []}),
        '.packtell/metadata/provenance.json': canonical({'schema': 'orbifabric.package.provenance.v1',
                                                          'package_id': P, 'records': []}),
        '.packtell/history/events.ndjson': b'',
    })
    for raw in (ALPHA, BRAVO1):
        h = digest(raw).removeprefix('sha256:')
        complete[f'.packtell/objects/sha256/{h[:2]}/{h}'] = raw
    add('vd-complete-one-version', complete,
        dict(OK, working_state='CLEAN', history_completeness='FULL', identity='UNKNOWN',
             representation='COMPLETE_PACKAGE', version_payload='NOT_CHECKED',
             representation_signature='NOT_CHECKED'), LEGACY_LEVELS)

    # Root payload is the content carrier.
    payload_fault = dict(SIGNED, version_payload='MISMATCH', reason_codes=['VERSION_PAYLOAD_MISMATCH'])
    add('vd-payload-tampered', {**v3, 'c.txt': b'charliE\n'}, dict(payload_fault, committed_integrity='INVALID'))
    add('vd-payload-missing-file', without(v3, 'c.txt'), dict(payload_fault, committed_integrity='UNAVAILABLE'))
    add('vd-payload-extra-file', {**v3, 'extra.txt': b'extra\n'}, payload_fault)
    add('vd-payload-extra-empty-directory', {**v3, 'Extra/': None}, payload_fault)

    # Exact tree.
    shape = dict(REJECT, reason_codes=['INVALID_REPRESENTATION'])
    h = digest(ALPHA).removeprefix('sha256:')
    add('vd-objects-present', {**v3, f'.packtell/objects/sha256/{h[:2]}/{h}': ALPHA}, shape)
    add('vd-metadata-present', {**v3, '.packtell/metadata/package.json': canonical(
        {'schema': 'orbifabric.package.metadata.v1', 'package_id': P, 'title': 'Filing'})}, shape)
    add('vd-extra-version', {**v3, f'.packtell/versions/{V2}/version.json': canonical(VERSIONS[V2]),
                             f'.packtell/versions/{V2}/manifest.json': canonical(MANIFESTS[V2])}, shape)

    # Descriptor binding (each representation is validly re-signed by the test key).
    binding = dict(REJECT, reason_codes=['REPRESENTATION_BINDING_MISMATCH'])
    add('vd-wrong-version-id', single_version(V3, 5, version_signed=True,
        rep_edit=lambda r: r.update(package_version_id=V2)), binding)
    other_subject = subject(version_tree(V2, VD_FORMAT), V2)[1]
    add('vd-wrong-subject-digest', single_version(V3, 6, version_signed=True,
        rep_edit=lambda r: r.update(version_subject_digest=other_subject)), binding)
    add('vd-attachment-modified', edit_json(dict(v1a), EXT + 'attachment.json',
        lambda a: a.update(message='Please countersign by Monday.')), binding)

    def note_body(v):
        v['sealed_metadata']['extensions']['orbifabric.package.sealed-context']['notes'][1]['body'] = 'Unsigned copy'
    add('vd-sealed-context-modified', edit_json(dict(v2), f'.packtell/versions/{V2}/version.json', note_body), binding)

    # Representation signatures.
    bad = dict(v1)
    sig_path = next(p for p in bad if p.startswith(EXT + 'signatures/'))
    env = parse(bad[sig_path])
    raw_sig = bytearray(base64.urlsafe_b64decode(env['signature'] + '=='))
    raw_sig[0] ^= 1  # A real corrupt Ed25519 signature, not a stale digest.
    env['signature'] = b64url(raw_sig)
    bad[sig_path] = canonical(env)
    add('vd-representation-signature-invalid', bad,
        dict(OK, representation_signature='INVALID', reason_codes=['BAD_SIGNATURE']))
    add('vd-representation-signature-absent', without(v1, EXT + 'signatures/'),
        dict(OK, identity='UNKNOWN', representation_signature='ABSENT'))

    # Declarations, downgrade and unknown schema.
    add('vd-both-profiles', edit_json(dict(v3), '.packtell/format.json',
        lambda f: f.update(profiles=[COMPLETE, PROFILE])), CONTRADICTORY)
    stripped_kept = dict(v3)
    stripped_kept['.packtell/format.json'] = canonical(CORE_FORMAT)
    add('vd-capability-stripped-extension-kept', stripped_kept, CONTRADICTORY)
    legacy_reject = dict(recognition='RECOGNIZED', structure='INVALID', working_state='NOT_CHECKED',
                         committed_integrity='NOT_CHECKED', history_completeness='INVALID',
                         signature='NOT_CHECKED', identity='UNKNOWN', evidence='ABSENT', online='NOT_REQUESTED',
                         reason_codes=['MISSING_PARENT'], representation='COMPLETE_PACKAGE',
                         version_payload='NOT_CHECKED', representation_signature='NOT_CHECKED')
    stripped_v3 = without(v3, EXT)
    stripped_v3['.packtell/format.json'] = canonical(CORE_FORMAT)
    add('vd-stripped-to-core-v3', stripped_v3, legacy_reject, LEGACY_LEVELS)
    stripped_v1 = without(v1, EXT)
    stripped_v1['.packtell/format.json'] = canonical(CORE_FORMAT)
    stripped_v1['.packtell/objects/sha256/'] = None
    add('vd-stripped-to-core-v1', stripped_v1,
        dict(legacy_reject, structure='VALID', working_state='CLEAN', committed_integrity='UNAVAILABLE',
             history_completeness='NOT_FULL', signature='ABSENT', reason_codes=['MISSING_OBJECT']), LEGACY_LEVELS)
    add('vd-unknown-representation-schema', single_version(V3, 7, version_signed=True,
        rep_edit=lambda r: r.update(schema='orbifabric.package.version-delivery.v2')),
        dict(REJECT, reason_codes=['INVALID_REPRESENTATION', 'INVALID_SCHEMA']))
    return cases


def fixture(fid, tree, expected):
    entries = [{'path': path, 'kind': 'directory'} if raw is None else
               {'path': path, 'kind': 'file', 'bytes_base64': base64.b64encode(raw).decode()}
               for path, raw in sorted(tree.items())]
    order = ['recognition', 'structure', 'working_state', 'committed_integrity', 'history_completeness',
             'signature', 'identity', 'evidence', 'online', 'reason_codes', 'representation',
             'version_payload', 'representation_signature']
    require(set(expected) == set(order), 'expected shape ' + fid)
    return {'schema': 'orbifabric.package.fixture.v1', 'id': fid, 'input': {'kind': 'tree', 'entries': entries},
            'expected': {k: copy.deepcopy(expected[k]) for k in order}}


def main():
    global VECTOR, KEY
    VECTOR = parse((ROOT / 'vectors/crypto.v2.json').read_bytes())
    require(VECTOR['warning'] == 'TEST ONLY — NEVER PRODUCTION', 'test key warning')
    KEY = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(VECTOR['seed_hex']))
    manifest_path = ROOT / 'conformance/manifest.v2.json'
    manifest = parse(manifest_path.read_bytes())
    if LEVEL not in manifest['levels']:
        manifest['levels'].append(LEVEL)
    manifest['fixtures'] = [c for c in manifest['fixtures'] if not c['id'].startswith('vd-')]
    for fid, tree, expected, levels in build():
        path = f'fixtures/{fid}.json'
        (ROOT / path).write_text(json.dumps(fixture(fid, tree, expected), ensure_ascii=False, indent=2) + '\n')
        manifest['fixtures'].append({'id': fid, 'path': '../' + path, 'levels': levels,
                                     'sha256': digest((ROOT / path).read_bytes())})
    # Readers that do not claim the capability: fail closed, never corrupt/complete.
    manifest['capability_fallback'] = [{
        'capability': CAP,
        'applies_to': 'every fixture whose format.json requires the capability, at any level other than ' + LEVEL,
        'expected': {'recognition': 'UNSUPPORTED', 'structure': 'NOT_CHECKED', 'working_state': 'NOT_CHECKED',
                     'committed_integrity': 'NOT_CHECKED', 'history_completeness': 'NOT_CHECKED',
                     'signature': 'NOT_CHECKED', 'identity': 'UNKNOWN', 'evidence': 'ABSENT',
                     'online': 'NOT_REQUESTED', 'reason_codes': ['UNKNOWN_REQUIRED_CAPABILITY']},
    }]
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(f'Wrote {sum(c["id"].startswith("vd-") for c in manifest["fixtures"])} vd-* fixtures; public TEST ONLY seed.')


if __name__ == '__main__':
    main()
