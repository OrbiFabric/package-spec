#!/usr/bin/env python3
"""Version Delivery conformance assets (PKG-VDELIV-*). Public TEST ONLY keys; no product input.

Builds one synthetic three-Version Complete source Package in memory and derives
single-version representations, complete/stripped comparisons, single-fault
negatives, unsigned-attachment cases and single-version delivery receipts from
it. IDs and times are fixed, ZIP entries are STORED and RFC 8032 Ed25519 is
deterministic, so re-running produces byte-identical fixtures. It writes only
fixtures/vd-*.json, vectors/version-delivery.v1.json and the vd-* entries/levels/
fallback/trust-pin/receipt policy of conformance/manifest.v2.json;
every other fixture, vector and schema byte is left untouched. Run
conformance/check.py afterwards. This is not a Package export tool.
"""
import base64
import copy
import hashlib
import io
import json
import warnings
import zipfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from check import ROOT, b64url, canonical, digest, parse, require, subject

LEVEL = 'Version Delivery Verifier'
RECEIPT_LEVEL = 'Version Delivery Receipt Verifier'
CAP = 'orbifabric.package.capability.version-delivery.v1'
PROFILE = 'orbifabric.package.profile.version-delivery.v1'
COMPLETE = 'orbifabric.package.profile.complete.v1'
NS = 'orbifabric.package.version-delivery'
EXT = f'.packtell/extensions/{NS}/'
REP_DOMAIN = b'orbifabric.package.version-delivery.v1\n'
SIG_DOMAIN = 'orbifabric.package.version-delivery-signature.v1'
ENVELOPE_DOMAIN = 'orbifabric.package.evidence-envelope.v1'
RECEIPT_SUBJECT = 'orbifabric.package.version-delivery-receipt-subject.v1'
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


# Second public TEST ONLY key, derived from a published label, so representation
# and Version signers can differ (PKG-VDELIV-061 trust separation).
SECOND_SEED_LABEL = b'orbifabric.package.test-only.version-delivery-representation-key.v1'
# Third public TEST ONLY key: the receipt issuer is neither signer (PKG-VDELIV-065).
RECEIPT_SEED_LABEL = b'orbifabric.package.test-only.version-delivery-receipt-key.v1'


def envelope(schema, signature_id, signed_at, key, **facts):
    pub, fpr = KEYS[key][1:]
    return {'schema': schema, 'signature_id': signature_id, **facts, 'signer_type': 'local_device',
            'key_id': f'test-only-key-{key.lower()}' if key != 'A' else 'test-only-key', 'algorithm': 'ed25519',
            'public_key': pub, 'fingerprint': fpr, 'signed_at': signed_at}


def sign(env, domain, key):
    require(env['key_id'].startswith('test-only-') and env['public_key'] == KEYS[key][1], 'not a public test-key fixture')
    msg = domain.encode() + b'\n' + canonical(env)
    env['signature'] = b64url(KEYS[key][0].sign(msg))
    return msg


def receipt_envelope(subj, kind='version_delivery_receipt'):
    """evidence-envelope.v1 signed by the receipt TEST ONLY key (PKG-CONTRACT-015, PKG-VDELIV-065)."""
    env = {'schema': ENVELOPE_DOMAIN, 'kind': kind, 'subject': subj,
           'subject_digest': digest(subj['schema'].encode() + b'\n' + canonical(subj)),
           'key_id': 'test-only-key-c', 'algorithm': 'ed25519', 'public_key': KEYS['C'][1], 'fingerprint': KEYS['C'][2]}
    SIGNING_INPUTS[subj['evidence_id']] = sign(env, ENVELOPE_DOMAIN, 'C')
    return env


def version_tree(vid, format_doc, version_doc=None):
    tree = {'.packtell/HEAD': (vid + '\n').encode(), '.packtell/format.json': canonical(format_doc),
            '.packtell/package.json': canonical(PACKAGE), '.packtell/versions/': None,
            f'.packtell/versions/{vid}/version.json': canonical(version_doc or VERSIONS[vid]),
            f'.packtell/versions/{vid}/manifest.json': canonical(MANIFESTS[vid])}
    tree.update(PAYLOADS[vid])
    return tree


def version_signature(tree, vid, n):
    env = envelope('orbifabric.package.version-signature.v2', uid(n), at(4), 'A',
                   package_id=P, package_version_id=vid, subject_digest=subject(tree, vid)[1])
    sign(env, 'orbifabric.package.version-signature.v2', 'A')
    tree[f'.packtell/verification/versions/{vid}/{env["signature_id"]}.json'] = canonical(env)
    return env['signature_id']


def single_version(vid, n, *, version_signed=False, attachment=None, rep_edit=None, format_doc=VD_FORMAT,
                   version_doc=None, rep_key='A'):
    """A signed single-version representation; rep_edit applies before signing."""
    tree = version_tree(vid, format_doc, version_doc)
    signature_ids = [version_signature(tree, vid, 0x300 + n)] if version_signed else []
    subj, subject_digest = subject(tree, vid)
    if attachment is not None:  # unsigned: never an input of the descriptor (PKG-VDELIV-031/040)
        tree[EXT + 'attachment.json'] = canonical(attachment)
    rep = {'schema': 'orbifabric.package.version-delivery.v1', 'representation_id': uid(0x400 + n),
           'scope': 'single_version', 'package_id': P, 'package_version_id': vid,
           'version_subject_digest': subject_digest, 'manifest_digest': subj['manifest_digest'],
           'content_commitment': subj['content_commitment'], 'payload_carrier': 'root_payload',
           'version_signature_ids': sorted(signature_ids), 'created_at': at(5)}
    if rep_edit:
        rep_edit(rep)
    tree[EXT + 'representation.json'] = canonical(rep)
    env = envelope(SIG_DOMAIN, uid(0x500 + n), at(5, 1), rep_key, representation_id=rep['representation_id'],
                   package_id=rep['package_id'], package_version_id=rep['package_version_id'],
                   representation_digest=digest(REP_DOMAIN + canonical(rep)))
    SIGNING_INPUTS[env['signature_id']] = sign(env, SIG_DOMAIN, rep_key)
    tree[EXT + f'signatures/{env["signature_id"]}.json'] = canonical(env)
    return tree


def complete_package(vid, version_doc=None, metadata=None):
    """A Complete one-Version Package (HEAD objects, portable memory) for comparison cases."""
    tree = version_tree(vid, COMPLETE_FORMAT, version_doc)
    meta = {'notes': {'schema': 'orbifabric.package.notes.v1', 'package_id': P, 'revisions': []},
            'tags': {'schema': 'orbifabric.package.tags.v1', 'package_id': P, 'revisions': []}}
    meta.update(metadata or {})
    tree.update({
        '.packtell/objects/sha256/': None,
        '.packtell/metadata/package.json': canonical({'schema': 'orbifabric.package.metadata.v1',
                                                       'package_id': P, 'title': 'Filing'}),
        '.packtell/metadata/notes.json': canonical(meta['notes']),
        '.packtell/metadata/tags.json': canonical(meta['tags']),
        '.packtell/metadata/provenance.json': canonical({'schema': 'orbifabric.package.provenance.v1',
                                                          'package_id': P, 'records': []}),
        '.packtell/history/events.ndjson': b'',
    })
    for raw in {r for r in PAYLOADS[vid].values() if r is not None}:
        h = digest(raw).removeprefix('sha256:')
        tree[f'.packtell/objects/sha256/{h[:2]}/{h}'] = raw
    return tree


def with_context(vid, context):
    doc = copy.deepcopy(VERSIONS[vid])
    doc['sealed_metadata'].setdefault('extensions', {})['orbifabric.package.sealed-context'] = context
    return doc


V1_CONTEXT = {
    'schema': 'orbifabric.package.sealed-context.v1',
    'notes': [
        {'note_id': uid(0x206), 'target': {'kind': 'package', 'id': P, 'scope': 'internal'}, 'body': 'First filing'},
        {'note_id': uid(0x207), 'target': {'kind': 'file', 'id': FB, 'scope': 'internal'}, 'body': 'Draft copy'},
    ],
    'tags': ['draft'],
    'references': [],
}
V1_CONTEXT_INVALID = copy.deepcopy(V1_CONTEXT)
V1_CONTEXT_INVALID['notes'][1]['target']['id'] = FC  # internal target that V1 does not contain
FUTURE_CONTEXT = {'schema': 'orbifabric.package.sealed-context.v2', 'future_field': {'kept': True}}
V1_NOTES = {'schema': 'orbifabric.package.notes.v1', 'package_id': P, 'revisions': [
    {'note_id': uid(0x206), 'revision': 1, 'target': {'kind': 'package', 'id': P}, 'updated_at': at(1),
     'deleted': False, 'body': 'First filing'},
    {'note_id': uid(0x207), 'revision': 1, 'target': {'kind': 'file', 'id': FB}, 'updated_at': at(1),
     'deleted': False, 'body': 'Draft copy'}]}
V1_TAGS = {'schema': 'orbifabric.package.tags.v1', 'package_id': P, 'revisions': [
    {'revision': 1, 'tag': 'draft', 'action': 'add', 'occurred_at': at(1)}]}

# Unsigned delivery information of an offline delivery (D21/D23): one DeliveryID and a
# sender profile reference; no recipient contact, link or access code.
SENDER_PROFILE = {'profile_id': uid(0x611), 'address': 'https://cloud.example.test/p/filing_desk',
                  'version_name': 'v3'}
ATTACHMENT = {'schema': 'orbifabric.package.version-delivery-attachment.v1', 'attachment_id': uid(0x601),
              'created_at': at(5), 'delivery_id': uid(0x602), 'title': 'Filing for review',
              'message': 'Please countersign by Friday.', 'sender_profile': SENDER_PROFILE}

OK = dict(recognition='RECOGNIZED', structure='VALID', working_state='NOT_CHECKED', committed_integrity='VALID',
          history_completeness='NOT_APPLICABLE', signature='ABSENT', identity='UNKNOWN', evidence='ABSENT',
          online='NOT_REQUESTED', reason_codes=['OK'], representation='SINGLE_VERSION', version_payload='EXACT',
          representation_signature='VALID', representation_identity='UNTRUSTED', sealed_context='ABSENT',
          attachment='ABSENT')
SIGNED = dict(OK, signature='VALID', identity='UNTRUSTED')
# Declared single version whose tree/schema/binding fails before content and signatures.
REJECT = dict(OK, structure='INVALID', committed_integrity='NOT_CHECKED', signature='NOT_CHECKED',
              identity='UNKNOWN', version_payload='NOT_CHECKED', representation_signature='NOT_CHECKED',
              representation_identity='UNKNOWN', sealed_context='NOT_CHECKED', attachment='NOT_CHECKED')
# Contradictory declaration: no representation can be established.
CONTRADICTORY = dict(REJECT, representation='NOT_CHECKED', history_completeness='INVALID',
                     reason_codes=['INVALID_REPRESENTATION'])
COMPLETE_OK = dict(OK, working_state='CLEAN', history_completeness='FULL', representation='COMPLETE_PACKAGE',
                   version_payload='NOT_CHECKED', representation_signature='NOT_CHECKED',
                   representation_identity='UNKNOWN', attachment='NOT_CHECKED')
UNSIGNED = dict(OK, attachment='PRESENT_UNSIGNED')
BAD_ATTACHMENT = dict(OK, attachment='INVALID', reason_codes=['INVALID_ATTACHMENT'])
LEGACY_LEVELS = ['Complete Reader', 'Verifier', LEVEL]


def without(tree, *prefixes):
    return {p: r for p, r in tree.items() if not p.startswith(prefixes)}


def edit_json(tree, path, change):
    doc = parse(tree[path])
    change(doc)
    tree[path] = canonical(doc)
    return tree


def zip_bytes(tree, wrapper, duplicate=None, reverse=False, mtime=(1980, 1, 1, 0, 0, 0)):
    """Deterministic STORE archive with one display directory and explicit directory entries.
    reverse/mtime only change container bytes, never the representation (PKG-VDELIV-081)."""
    names = set()
    for path in tree:
        parts = path.rstrip('/').split('/')
        names.update('/'.join(parts[:i]) + '/' for i in range(1, len(parts)))
    entries = {**{n: None for n in names}, **tree}
    items = [(wrapper + '/', b'')] + [(f'{wrapper}/{path}', b'' if raw is None else raw)
                                      for path, raw in sorted(entries.items())]
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_STORED) as archive:
        for name, raw in (reversed(items) if reverse else items):
            archive.writestr(zipfile.ZipInfo(name, mtime), raw)
        if duplicate:
            with warnings.catch_warnings():
                warnings.filterwarnings('ignore', message='Duplicate name:')
                archive.writestr(zipfile.ZipInfo(f'{wrapper}/{duplicate[0]}', (1980, 1, 1, 0, 0, 0)), duplicate[1])
    return out.getvalue()


def build():
    cases = []

    def add(fid, tree, expected, levels=(LEVEL,), pins=(), zip_input=None, runs=None):
        cases.append(dict(fid=fid, tree=tree, expected=expected, levels=list(levels), pins=list(pins),
                          zip_input=zip_input, runs=runs, receipt=None))

    def add_receipt(fid, envelope, artifact, expected):
        cases.append(dict(fid=fid, tree=None, expected=expected, levels=[RECEIPT_LEVEL], pins=[],
                          zip_input=artifact, runs=None, receipt=envelope))

    v3 = single_version(V3, 1, version_signed=True)
    v1 = single_version(V1, 2)
    v1a = single_version(V1, 3, attachment=ATTACHMENT)
    v2 = single_version(V2, 4)
    add('vd-single-version-v3', v3, SIGNED)
    add('vd-single-version-v1', v1, OK)
    add('vd-single-version-attachment', v1a, UNSIGNED)
    add('vd-sealed-context', v2, dict(OK, sealed_context='VALID'))
    add('vd-sealed-context-external-target', single_version(V4, 8), dict(OK, sealed_context='VALID'))
    unresolved = copy.deepcopy(VERSIONS[V4])
    unresolved['sealed_metadata']['extensions']['orbifabric.package.sealed-context']['notes'][1]['target']['scope'] = 'internal'
    add('vd-sealed-context-internal-unresolved', single_version(V4, 9, version_doc=unresolved),
        dict(REJECT, reason_codes=['INVALID_METADATA'], sealed_context='INVALID'))
    add('vd-sealed-context-unknown-version', single_version(V1, 10, version_doc=with_context(V1, FUTURE_CONTEXT)),
        dict(OK, sealed_context='NOT_CHECKED'))

    # Same V1 committed facts as vd-single-version-v1, but a Complete one-Version Package.
    add('vd-complete-one-version', complete_package(V1), COMPLETE_OK, LEGACY_LEVELS)
    # Sealed context never changes full-history results; it is its own dimension.
    meta = {'notes': V1_NOTES, 'tags': V1_TAGS}
    add('vd-complete-sealed-context-valid', complete_package(V1, with_context(V1, V1_CONTEXT), meta),
        dict(COMPLETE_OK, sealed_context='VALID'), LEGACY_LEVELS)
    add('vd-complete-sealed-context-invalid', complete_package(V1, with_context(V1, V1_CONTEXT_INVALID), meta),
        dict(COMPLETE_OK, sealed_context='INVALID', reason_codes=['INVALID_METADATA']))
    add('vd-complete-sealed-context-unknown-version', complete_package(V1, with_context(V1, FUTURE_CONTEXT)),
        dict(COMPLETE_OK, sealed_context='NOT_CHECKED'), LEGACY_LEVELS)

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
    binding = dict(REJECT, reason_codes=['REPRESENTATION_BINDING_MISMATCH'], sealed_context='ABSENT')
    add('vd-wrong-version-id', single_version(V3, 5, version_signed=True,
        rep_edit=lambda r: r.update(package_version_id=V2)), binding)
    other_subject = subject(version_tree(V2, VD_FORMAT), V2)[1]
    add('vd-wrong-subject-digest', single_version(V3, 6, version_signed=True,
        rep_edit=lambda r: r.update(version_subject_digest=other_subject)), binding)
    # attachment.json is unsigned information outside the descriptor and every signature
    # (PKG-VDELIV-040/064): adding, changing or removing it keeps every signature valid.
    add('vd-attachment-modified', edit_json(dict(v1a), EXT + 'attachment.json',
        lambda a: a.update(message='Please countersign by Monday.')), UNSIGNED)
    add('vd-attachment-added', {**v1, EXT + 'attachment.json': canonical(ATTACHMENT)}, UNSIGNED)
    add('vd-attachment-removed', without(v1a, EXT + 'attachment.json'), OK)

    def note_body(v):
        v['sealed_metadata']['extensions']['orbifabric.package.sealed-context']['notes'][1]['body'] = 'Unsigned copy'
    add('vd-sealed-context-modified', edit_json(dict(v2), f'.packtell/versions/{V2}/version.json', note_body),
        dict(binding, sealed_context='VALID', signature='ABSENT'))
    # An INVALID attachment is reported only in its own dimension (PKG-VDELIV-073).
    add('vd-attachment-unknown-schema', edit_json(dict(v1a), EXT + 'attachment.json',
        lambda a: a.update(schema='orbifabric.package.version-delivery-attachment.v2')), BAD_ATTACHMENT)
    add('vd-attachment-forbidden-field', edit_json(dict(v1a), EXT + 'attachment.json',
        lambda a: a.update(recipient_email='reviewer@example.test')), BAD_ATTACHMENT)

    # Signatures and signer trust are separate per kind.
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
        dict(OK, representation_signature='ABSENT', representation_identity='UNKNOWN'))
    # Listed in the signed descriptor but stripped from the tree: tampering, never an exact delivery.
    add('vd-version-signature-removed', without(v3, '.packtell/verification/'), dict(binding, signature='ABSENT'))
    # The producer legitimately included no VersionSignature (unsigned original, empty version_signature_ids).
    add('vd-version-unsigned-empty-ids', single_version(V3, 13), OK)
    two = single_version(V3, 12, version_signed=True, rep_key='B')
    add('vd-two-signers', two, SIGNED)
    add('vd-two-signers-version-pinned', two, dict(SIGNED, identity='TRUSTED'),
        pins=[{'purpose': 'version_signature', 'fingerprint': KEYS['A'][2]}])
    add('vd-two-signers-representation-pinned', two, dict(SIGNED, representation_identity='TRUSTED'),
        pins=[{'purpose': 'representation_signature', 'fingerprint': KEYS['B'][2]}])
    # One key signs both kinds; a pin bound to the Version purpose does not extend to the representation.
    add('vd-same-key-version-pinned', v3, dict(SIGNED, identity='TRUSTED'),
        pins=[{'purpose': 'version_signature', 'fingerprint': KEYS['A'][2]}])

    # Declarations, downgrade and unknown schema.
    add('vd-both-profiles', edit_json(dict(v3), '.packtell/format.json',
        lambda f: f.update(profiles=[COMPLETE, PROFILE])), CONTRADICTORY)
    stripped_kept = dict(v3)
    stripped_kept['.packtell/format.json'] = canonical(CORE_FORMAT)
    add('vd-capability-stripped-extension-kept', stripped_kept, CONTRADICTORY)
    add('vd-capability-removed-only', edit_json(dict(v3), '.packtell/format.json',
        lambda f: f.update(required_capabilities=[CS, LH, PM])), CONTRADICTORY)
    legacy_reject = dict(recognition='RECOGNIZED', structure='INVALID', working_state='NOT_CHECKED',
                         committed_integrity='NOT_CHECKED', history_completeness='INVALID',
                         signature='NOT_CHECKED', identity='UNKNOWN', evidence='ABSENT', online='NOT_REQUESTED',
                         reason_codes=['MISSING_PARENT'], representation='COMPLETE_PACKAGE',
                         version_payload='NOT_CHECKED', representation_signature='NOT_CHECKED',
                         representation_identity='UNKNOWN', sealed_context='NOT_CHECKED', attachment='NOT_CHECKED')
    stripped_v3 = without(v3, EXT)
    stripped_v3['.packtell/format.json'] = canonical(CORE_FORMAT)
    add('vd-stripped-to-core-v3', stripped_v3, legacy_reject, LEGACY_LEVELS)
    stripped_v1 = without(v1, EXT)
    stripped_v1['.packtell/format.json'] = canonical(CORE_FORMAT)
    stripped_v1['.packtell/objects/sha256/'] = None
    add('vd-stripped-to-core-v1', stripped_v1,
        dict(legacy_reject, structure='VALID', working_state='CLEAN', committed_integrity='UNAVAILABLE',
             history_completeness='NOT_FULL', signature='ABSENT', reason_codes=['MISSING_OBJECT'],
             sealed_context='ABSENT'), LEGACY_LEVELS)
    add('vd-unknown-representation-schema', single_version(V3, 7, version_signed=True,
        rep_edit=lambda r: r.update(schema='orbifabric.package.version-delivery.v2')),
        dict(REJECT, reason_codes=['INVALID_REPRESENTATION', 'INVALID_SCHEMA']))

    # ZIP v1 codec: one display directory, explicit empty folders (PKG-VDELIV-024/081).
    add('vd-zip-wrapped', None, SIGNED, zip_input=zip_bytes(v3, 'Filing'))
    add('vd-zip-duplicate', None,
        dict(CONTRADICTORY, reason_codes=['UNSAFE_ARCHIVE']),
        zip_input=zip_bytes(v3, 'Filing', duplicate=('c.txt', b'other\n')))

    # One representation shared by every delivery and recipient (online delivery: no attachment).
    # The same ZIP verified twice gives identical results; another ZIP writing of the same tree
    # keeps the representation digest and changes only the artifact digest (PKG-VDELIV-081).
    shared = single_version(V3, 14, version_signed=True)
    shared_zip = zip_bytes(shared, 'Filing')
    reordered_zip = zip_bytes(shared, 'Filing', reverse=True, mtime=(2026, 12, 1, 9, 30, 0))
    add('vd-shared-representation', None, SIGNED, zip_input=shared_zip, runs=2)
    add('vd-zip-reordered-entries', None, SIGNED, zip_input=reordered_zip)
    RELATIONS.update(shared=shared, shared_zip=shared_zip, reordered_zip=reordered_zip)

    # Single-version delivery receipts (PKG-VDELIV-065/066), issued by the receipt TEST ONLY key.
    rep = parse(shared[EXT + 'representation.json'])

    def receipt_subject(n, recipient):
        return {'schema': RECEIPT_SUBJECT, 'evidence_id': uid(0x700 + n), 'package_id': P, 'package_version_id': V3,
                'representation_id': rep['representation_id'], 'representation_digest': digest(REP_DOMAIN + canonical(rep)),
                'artifact_digest': digest(shared_zip), 'issuer': 'TEST ONLY', 'delivery_ref': uid(0x801),
                'recipient_ref': uid(recipient), 'created_at': at(6), 'observed_at': at(6, 5), 'outcome': 'received'}
    receipt = receipt_envelope(receipt_subject(1, 0x811))
    ok = dict(receipt='VALID', receipt_representation='MATCH', receipt_artifact='MATCH', reason_codes=['OK'])
    rejected = dict(receipt='INVALID', receipt_representation='NOT_CHECKED', receipt_artifact='NOT_CHECKED')
    add_receipt('vd-receipt-valid', receipt, shared_zip, ok)
    # Another recipient of the same delivery: same representation and artifact, different recipient_ref.
    add_receipt('vd-receipt-second-recipient', receipt_envelope(receipt_subject(2, 0x812)), shared_zip, ok)
    add_receipt('vd-receipt-no-artifact', receipt, None,
                dict(ok, receipt_representation='NOT_CHECKED', receipt_artifact='NOT_CHECKED'))
    # A re-packaged representation of the same Version has a new representation_id (PKG-VDELIV-030).
    add_receipt('vd-receipt-representation-mismatch', receipt, zip_bytes(v3, 'Filing'),
                dict(ok, receipt_representation='MISMATCH', receipt_artifact='MISMATCH',
                     reason_codes=['RECEIPT_ARTIFACT_MISMATCH', 'RECEIPT_REPRESENTATION_MISMATCH']))
    add_receipt('vd-receipt-artifact-mismatch', receipt, reordered_zip,
                dict(ok, receipt_artifact='MISMATCH', reason_codes=['RECEIPT_ARTIFACT_MISMATCH']))
    # A validly signed full-history receipt subject cannot serve a single-version representation:
    # there is no delivery.json, so its delivery_digest (here over the descriptor) proves nothing.
    legacy = receipt_envelope({
        'schema': 'orbifabric.package.delivery-receipt-subject.v1', 'evidence_id': uid(0x703), 'package_id': P,
        'package_version_id': V3, 'version_subject_digest': rep['version_subject_digest'], 'issuer': 'TEST ONLY',
        'created_at': at(6), 'observed_at': at(6, 5), 'delivery_id': uid(0x801),
        'delivery_digest': digest(canonical(rep)), 'outcome': 'received'}, kind='delivery_receipt')
    add_receipt('vd-receipt-wrong-subject-schema', legacy, shared_zip, dict(rejected, reason_codes=['INVALID_EVIDENCE']))
    # The new kind wrapping the full-history subject is the same confusion from the other side.
    mixed = receipt_envelope(dict(parse(canonical(legacy['subject'])), evidence_id=uid(0x705)))
    add_receipt('vd-receipt-kind-subject-mismatch', mixed, shared_zip, dict(rejected, reason_codes=['INVALID_EVIDENCE']))
    # A validly signed envelope whose subject was edited after subject_digest was computed.
    stale = receipt_envelope(receipt_subject(6, 0x811))
    stale['subject']['outcome'] = 'verified'
    del stale['signature']
    sign(stale, ENVELOPE_DOMAIN, 'C')
    add_receipt('vd-receipt-subject-digest-mismatch', stale, shared_zip, dict(rejected, reason_codes=['INVALID_EVIDENCE']))
    # An artifact that is not a single-version representation at all (a Complete Package).
    add_receipt('vd-receipt-artifact-not-representation', receipt, zip_bytes(complete_package(V3), 'Filing'),
                dict(ok, receipt_representation='MISMATCH', receipt_artifact='MISMATCH',
                     reason_codes=['RECEIPT_ARTIFACT_MISMATCH', 'RECEIPT_REPRESENTATION_MISMATCH']))
    forged = copy.deepcopy(receipt)
    raw_sig = bytearray(base64.urlsafe_b64decode(forged['signature'] + '=='))
    raw_sig[0] ^= 1  # A real corrupt Ed25519 signature over an otherwise valid receipt.
    forged['signature'] = b64url(raw_sig)
    add_receipt('vd-receipt-bad-signature', forged, shared_zip, dict(rejected, reason_codes=['BAD_SIGNATURE']))
    return cases


ORDER = ['recognition', 'structure', 'working_state', 'committed_integrity', 'history_completeness',
         'signature', 'identity', 'evidence', 'online', 'reason_codes', 'representation',
         'version_payload', 'representation_signature', 'representation_identity', 'sealed_context', 'attachment']
RECEIPT_ORDER = ['receipt', 'receipt_representation', 'receipt_artifact', 'reason_codes']


def fixture(case):
    fid, tree, expected, zip_input = case['fid'], case['tree'], case['expected'], case['zip_input']
    if case['receipt'] is not None:
        require(set(expected) == set(RECEIPT_ORDER), 'expected shape ' + fid)
        inp = {'kind': 'version_delivery_receipt',
               'envelope_base64': base64.b64encode(canonical(case['receipt'])).decode()}
        if zip_input is not None:
            inp['artifact'] = {'kind': 'zip', 'bytes_base64': base64.b64encode(zip_input).decode()}
        order = RECEIPT_ORDER
    else:
        require(set(expected) == set(ORDER) or set(expected) == set(ORDER[:10]), 'expected shape ' + fid)
        if zip_input is not None:
            inp = {'kind': 'zip', 'bytes_base64': base64.b64encode(zip_input).decode()}
        else:
            inp = {'kind': 'tree', 'entries': [
                {'path': path, 'kind': 'directory'} if raw is None else
                {'path': path, 'kind': 'file', 'bytes_base64': base64.b64encode(raw).decode()}
                for path, raw in sorted(tree.items())]}
        order = ORDER
    return {'schema': 'orbifabric.package.fixture.v1', 'id': fid, 'input': inp,
            'expected': {k: copy.deepcopy(expected[k]) for k in order if k in expected}}


def test_key(label):
    seed = hashlib.sha256(label).digest()
    key = Ed25519PrivateKey.from_private_bytes(seed)
    raw_pub = key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
    return seed, (key, b64url(raw_pub), digest(raw_pub))


def key_vector(label, seed, key):
    return {'seed_label': label.decode(), 'seed_hex': seed.hex(), 'public_key_base64url': key[1], 'fingerprint': key[2]}


def main():
    global KEYS
    vector = parse((ROOT / 'vectors/crypto.v2.json').read_bytes())
    require(vector['warning'] == 'TEST ONLY — NEVER PRODUCTION', 'test key warning')
    KEYS = {'A': (Ed25519PrivateKey.from_private_bytes(bytes.fromhex(vector['seed_hex'])),
                  vector['public_key_base64url'], vector['fingerprint'])}
    second_seed, KEYS['B'] = test_key(SECOND_SEED_LABEL)
    receipt_seed, KEYS['C'] = test_key(RECEIPT_SEED_LABEL)
    manifest_path = ROOT / 'conformance/manifest.v2.json'
    manifest = parse(manifest_path.read_bytes())
    for level in (LEVEL, RECEIPT_LEVEL):
        if level not in manifest['levels']:
            manifest['levels'].append(level)
    manifest['fixtures'] = [c for c in manifest['fixtures'] if not c['id'].startswith('vd-')]
    built = build()
    for case in built:
        fid = case['fid']
        path = f'fixtures/{fid}.json'
        (ROOT / path).write_text(json.dumps(fixture(case), ensure_ascii=False, indent=2) + '\n')
        row = {'id': fid, 'path': '../' + path, 'levels': case['levels']}
        if case['pins']:
            row['trust_pins'] = case['pins']
        if case['runs']:
            row['runs'] = case['runs']
        row['sha256'] = digest((ROOT / path).read_bytes())
        manifest['fixtures'].append(row)
    # Readers that do not claim the capability: fail closed, never corrupt/complete.
    manifest['capability_fallback'] = [{
        'capability': CAP,
        'applies_to': 'every fixture whose format.json requires the capability, at any level other than ' + LEVEL,
        'expected': {'recognition': 'UNSUPPORTED', 'structure': 'NOT_CHECKED', 'working_state': 'NOT_CHECKED',
                     'committed_integrity': 'NOT_CHECKED', 'history_completeness': 'NOT_CHECKED',
                     'signature': 'NOT_CHECKED', 'identity': 'UNKNOWN', 'evidence': 'ABSENT',
                     'online': 'NOT_REQUESTED', 'reason_codes': ['UNKNOWN_REQUIRED_CAPABILITY']},
    }]
    manifest['trust_pin_policy'] = ('A case may list trust_pins {purpose, fingerprint}; a pin authorizes only '
                                    'signatures of its purpose (version_signature or representation_signature). '
                                    'All other keys remain UNTRUSTED. No network.')
    manifest['runs_policy'] = ('A case with runs=N is verified N times from the same input bytes; every run MUST '
                               'produce the expected result and the same artifact digest.')
    manifest['receipt_policy'] = ('Version Delivery Receipt Verifier cases (input kind version_delivery_receipt) '
                                  'carry one evidence-envelope.v1 as raw JSON bytes and optionally the ZIP artifact '
                                  'the receipt is checked against. Report receipt, receipt_representation and '
                                  'receipt_artifact per PKG-VDELIV-066; when an artifact is supplied, compare both '
                                  'the representation (from its representation.json) and the raw artifact bytes '
                                  '(MUST); an artifact without a schema-valid representation.json gives '
                                  'receipt_representation=MISMATCH; without an artifact both are NOT_CHECKED. '
                                  'Receipt issuer trust is a Host decision and is not part of these results. '
                                  'No network.')
    if '../vectors/version-delivery.v1.json' not in manifest['vectors']:
        manifest['vectors'].append('../vectors/version-delivery.v1.json')
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')

    by_id = {c['fid']: c for c in built}
    golden_tree = by_id['vd-single-version-v3']['tree']
    rep = parse(golden_tree[EXT + 'representation.json'])
    sig_id = uid(0x501)
    receipt = by_id['vd-receipt-valid']['receipt']
    shared_rep = parse(RELATIONS['shared'][EXT + 'representation.json'])
    shared_digest = digest(REP_DOMAIN + canonical(shared_rep))
    # delivery.v1 display-only fields never enter delivery_digest (PKG-CONTRACT-015, PKG-DELIVERY-010).
    delivery = {'schema': 'orbifabric.package.delivery.v1', 'delivery_id': uid(0x602), 'package_id': P,
                'package_version_id': V3, 'subject_digest': rep['version_subject_digest'], 'created_at': at(6),
                'channel': 'email', 'title': 'Filing for review', 'message': 'Please countersign by Friday.',
                'sender_profile': SENDER_PROFILE, 'signature_ids': [uid(0x301)],
                'evidence_refs': [{'evidence_id': uid(0x704), 'kind': 'cloud_anchor', 'embedded': False}]}
    excluded = sorted(['evidence_refs', 'message', 'sender_profile', 'title'])
    delivery_input = canonical({k: v for k, v in delivery.items() if k not in excluded})
    (ROOT / 'vectors/version-delivery.v1.json').write_text(json.dumps({
        'schema': 'orbifabric.package.test-vector.version-delivery.v1',
        'warning': 'TEST ONLY — NEVER PRODUCTION',
        'representation_key': key_vector(SECOND_SEED_LABEL, second_seed, KEYS['B']),
        'receipt_key': key_vector(RECEIPT_SEED_LABEL, receipt_seed, KEYS['C']),
        'golden': {'fixture': 'vd-single-version-v3', 'representation_canonical_hex': canonical(rep).hex(),
                   'representation_digest': digest(REP_DOMAIN + canonical(rep)), 'signature_id': sig_id,
                   'signing_input_hex': SIGNING_INPUTS[sig_id].hex()},
        'receipt_golden': {'fixture': 'vd-receipt-valid', 'kind': receipt['kind'],
                           'subject_canonical_hex': canonical(receipt['subject']).hex(),
                           'subject_digest': receipt['subject_digest'],
                           'signing_input_hex': SIGNING_INPUTS[receipt['subject']['evidence_id']].hex()},
        'shared_representation': {'fixtures': ['vd-shared-representation', 'vd-zip-reordered-entries'],
                                  'runs': 2, 'representation_id': shared_rep['representation_id'],
                                  'representation_digest': shared_digest,
                                  'artifact_digests': [digest(RELATIONS['shared_zip']),
                                                       digest(RELATIONS['reordered_zip'])]},
        'delivery_digest': {'delivery': delivery, 'excluded_fields': excluded,
                            'digest_input_canonical_hex': delivery_input.hex(),
                            'delivery_digest': digest(delivery_input)},
    }, ensure_ascii=False, indent=2) + '\n')
    print(f'Wrote {len(built)} vd-* fixtures and vectors/version-delivery.v1.json; public TEST ONLY seeds.')


SIGNING_INPUTS = {}
RELATIONS = {}

if __name__ == '__main__':
    main()
