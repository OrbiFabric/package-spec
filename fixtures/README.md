# fixtures / 机器资产索引

Scenarios encode paths and raw bytes as data, including intentionally unsafe paths. Never materialize negative paths before preflight.

Authority: [中文](../specification/zh-CN/10-implementation-contracts.md) / [English](../specification/en/10-implementation-contracts.md).

- [bad-signature.json](bad-signature.json)
- [case-conflict.json](case-conflict.json)
- [cloud-origin-provenance.json](cloud-origin-provenance.json)
- [complete-history.json](complete-history.json)
- [cycle.json](cycle.json)
- [detached-version.json](detached-version.json)
- [dirty-working-tree.json](dirty-working-tree.json)
- [invalid-head-crlf.json](invalid-head-crlf.json)
- [later-evidence-append.json](later-evidence-append.json)
- [minimal-valid.json](minimal-valid.json)
- [missing-object.json](missing-object.json)
- [missing-parent.json](missing-parent.json)
- [modified-file.json](modified-file.json)
- [moved-file.json](moved-file.json)
- [multi-delivery.json](multi-delivery.json)
- [multiple-parents.json](multiple-parents.json)
- [multiple-roots.json](multiple-roots.json)
- [object-hash-mismatch.json](object-hash-mismatch.json)
- [path-traversal.json](path-traversal.json)
- [renamed-file.json](renamed-file.json)
- [unborn.json](unborn.json)
- [unicode-normalization-conflict.json](unicode-normalization-conflict.json)
- [unknown-optional-extension.json](unknown-optional-extension.json)
- [unknown-required-capability.json](unknown-required-capability.json)
- [valid-signature.json](valid-signature.json)
- [zip-duplicate.json](zip-duplicate.json)
- [zip-traversal.json](zip-traversal.json)
- [zip-unwrapped.json](zip-unwrapped.json)
- [zip-wrapped.json](zip-wrapped.json)
- [core-minimal.json](core-minimal.json)

Single-version delivery (PKG-VDELIV-*; level Version Delivery Verifier, generated reproducibly by [generate_version_delivery_assets.py](../conformance/generate_version_delivery_assets.py) with the public TEST ONLY seed):

- [vd-single-version-v3.json](vd-single-version-v3.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, history NOT_APPLICABLE, OK
- [vd-single-version-v1.json](vd-single-version-v1.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, history NOT_APPLICABLE, OK
- [vd-single-version-attachment.json](vd-single-version-attachment.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, history NOT_APPLICABLE, OK
- [vd-sealed-context.json](vd-sealed-context.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, history NOT_APPLICABLE, OK
- [vd-sealed-context-external-target.json](vd-sealed-context-external-target.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, history NOT_APPLICABLE, OK
- [vd-sealed-context-internal-unresolved.json](vd-sealed-context-internal-unresolved.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, INVALID_METADATA
- [vd-complete-one-version.json](vd-complete-one-version.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, history FULL, OK
- [vd-payload-tampered.json](vd-payload-tampered.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-payload-missing-file.json](vd-payload-missing-file.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-payload-extra-file.json](vd-payload-extra-file.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-payload-extra-empty-directory.json](vd-payload-extra-empty-directory.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-objects-present.json](vd-objects-present.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION
- [vd-metadata-present.json](vd-metadata-present.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION
- [vd-extra-version.json](vd-extra-version.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION
- [vd-wrong-version-id.json](vd-wrong-version-id.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-wrong-subject-digest.json](vd-wrong-subject-digest.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-attachment-modified.json](vd-attachment-modified.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-sealed-context-modified.json](vd-sealed-context-modified.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-representation-signature-invalid.json](vd-representation-signature-invalid.json) — SINGLE_VERSION, payload EXACT, repr-sig INVALID, history NOT_APPLICABLE, BAD_SIGNATURE
- [vd-representation-signature-absent.json](vd-representation-signature-absent.json) — SINGLE_VERSION, payload EXACT, repr-sig ABSENT, history NOT_APPLICABLE, OK
- [vd-both-profiles.json](vd-both-profiles.json) — NOT_CHECKED, payload NOT_CHECKED, repr-sig NOT_CHECKED, history INVALID, INVALID_REPRESENTATION
- [vd-capability-stripped-extension-kept.json](vd-capability-stripped-extension-kept.json) — NOT_CHECKED, payload NOT_CHECKED, repr-sig NOT_CHECKED, history INVALID, INVALID_REPRESENTATION
- [vd-stripped-to-core-v3.json](vd-stripped-to-core-v3.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, history INVALID, MISSING_PARENT
- [vd-stripped-to-core-v1.json](vd-stripped-to-core-v1.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_FULL, MISSING_OBJECT
- [vd-unknown-representation-schema.json](vd-unknown-representation-schema.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION/INVALID_SCHEMA
