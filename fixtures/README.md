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

Single-version delivery (PKG-VDELIV-*; levels Version Delivery Verifier and, for `vd-receipt-*`, Version Delivery Receipt Verifier; generated reproducibly by [generate_version_delivery_assets.py](../conformance/generate_version_delivery_assets.py) with public TEST ONLY seeds):

- [vd-single-version-v3.json](vd-single-version-v3.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-single-version-v1.json](vd-single-version-v1.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-single-version-attachment.json](vd-single-version-attachment.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment PRESENT_UNSIGNED, history NOT_APPLICABLE, OK
- [vd-sealed-context.json](vd-sealed-context.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed VALID, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-sealed-context-external-target.json](vd-sealed-context-external-target.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed VALID, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-sealed-context-internal-unresolved.json](vd-sealed-context-internal-unresolved.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed INVALID, attachment NOT_CHECKED, history NOT_APPLICABLE, INVALID_METADATA
- [vd-sealed-context-unknown-version.json](vd-sealed-context-unknown-version.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed NOT_CHECKED, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-complete-one-version.json](vd-complete-one-version.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed ABSENT, attachment NOT_CHECKED, history FULL, OK
- [vd-complete-sealed-context-valid.json](vd-complete-sealed-context-valid.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed VALID, attachment NOT_CHECKED, history FULL, OK
- [vd-complete-sealed-context-invalid.json](vd-complete-sealed-context-invalid.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed INVALID, attachment NOT_CHECKED, history FULL, INVALID_METADATA
- [vd-complete-sealed-context-unknown-version.json](vd-complete-sealed-context-unknown-version.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history FULL, OK
- [vd-payload-tampered.json](vd-payload-tampered.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-payload-missing-file.json](vd-payload-missing-file.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-payload-extra-file.json](vd-payload-extra-file.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-payload-extra-empty-directory.json](vd-payload-extra-empty-directory.json) — SINGLE_VERSION, payload MISMATCH, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, VERSION_PAYLOAD_MISMATCH
- [vd-objects-present.json](vd-objects-present.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION
- [vd-metadata-present.json](vd-metadata-present.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION
- [vd-extra-version.json](vd-extra-version.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION
- [vd-wrong-version-id.json](vd-wrong-version-id.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed ABSENT, attachment NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-wrong-subject-digest.json](vd-wrong-subject-digest.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed ABSENT, attachment NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-attachment-modified.json](vd-attachment-modified.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment PRESENT_UNSIGNED, history NOT_APPLICABLE, OK
- [vd-attachment-added.json](vd-attachment-added.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment PRESENT_UNSIGNED, history NOT_APPLICABLE, OK
- [vd-attachment-removed.json](vd-attachment-removed.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-sealed-context-modified.json](vd-sealed-context-modified.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed VALID, attachment NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-attachment-unknown-schema.json](vd-attachment-unknown-schema.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment INVALID, history NOT_APPLICABLE, INVALID_ATTACHMENT
- [vd-attachment-forbidden-field.json](vd-attachment-forbidden-field.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment INVALID, history NOT_APPLICABLE, INVALID_ATTACHMENT
- [vd-representation-signature-invalid.json](vd-representation-signature-invalid.json) — SINGLE_VERSION, payload EXACT, repr-sig INVALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, BAD_SIGNATURE
- [vd-representation-signature-absent.json](vd-representation-signature-absent.json) — SINGLE_VERSION, payload EXACT, repr-sig ABSENT, identity UNKNOWN/UNKNOWN, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-version-signature-removed.json](vd-version-signature-removed.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed ABSENT, attachment NOT_CHECKED, history NOT_APPLICABLE, REPRESENTATION_BINDING_MISMATCH
- [vd-version-unsigned-empty-ids.json](vd-version-unsigned-empty-ids.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNKNOWN/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-two-signers.json](vd-two-signers.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-two-signers-version-pinned.json](vd-two-signers-version-pinned.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity TRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK (trust pin: version_signature)
- [vd-two-signers-representation-pinned.json](vd-two-signers-representation-pinned.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNTRUSTED/TRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK (trust pin: representation_signature)
- [vd-same-key-version-pinned.json](vd-same-key-version-pinned.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity TRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK (trust pin: version_signature)
- [vd-both-profiles.json](vd-both-profiles.json) — NOT_CHECKED, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history INVALID, INVALID_REPRESENTATION
- [vd-capability-stripped-extension-kept.json](vd-capability-stripped-extension-kept.json) — NOT_CHECKED, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history INVALID, INVALID_REPRESENTATION
- [vd-capability-removed-only.json](vd-capability-removed-only.json) — NOT_CHECKED, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history INVALID, INVALID_REPRESENTATION
- [vd-stripped-to-core-v3.json](vd-stripped-to-core-v3.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history INVALID, MISSING_PARENT
- [vd-stripped-to-core-v1.json](vd-stripped-to-core-v1.json) — COMPLETE_PACKAGE, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed ABSENT, attachment NOT_CHECKED, history NOT_FULL, MISSING_OBJECT
- [vd-unknown-representation-schema.json](vd-unknown-representation-schema.json) — SINGLE_VERSION, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history NOT_APPLICABLE, INVALID_REPRESENTATION/INVALID_SCHEMA
- [vd-zip-wrapped.json](vd-zip-wrapped.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-zip-duplicate.json](vd-zip-duplicate.json) — NOT_CHECKED, payload NOT_CHECKED, repr-sig NOT_CHECKED, identity UNKNOWN/UNKNOWN, sealed NOT_CHECKED, attachment NOT_CHECKED, history INVALID, UNSAFE_ARCHIVE
- [vd-shared-representation.json](vd-shared-representation.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK (runs: 2)
- [vd-zip-reordered-entries.json](vd-zip-reordered-entries.json) — SINGLE_VERSION, payload EXACT, repr-sig VALID, identity UNTRUSTED/UNTRUSTED, sealed ABSENT, attachment ABSENT, history NOT_APPLICABLE, OK
- [vd-receipt-valid.json](vd-receipt-valid.json) — receipt VALID, representation MATCH, artifact MATCH, OK
- [vd-receipt-second-recipient.json](vd-receipt-second-recipient.json) — receipt VALID, representation MATCH, artifact MATCH, OK
- [vd-receipt-no-artifact.json](vd-receipt-no-artifact.json) — receipt VALID, representation NOT_CHECKED, artifact NOT_CHECKED, OK
- [vd-receipt-representation-mismatch.json](vd-receipt-representation-mismatch.json) — receipt VALID, representation MISMATCH, artifact MISMATCH, RECEIPT_ARTIFACT_MISMATCH/RECEIPT_REPRESENTATION_MISMATCH
- [vd-receipt-artifact-mismatch.json](vd-receipt-artifact-mismatch.json) — receipt VALID, representation MATCH, artifact MISMATCH, RECEIPT_ARTIFACT_MISMATCH
- [vd-receipt-wrong-subject-schema.json](vd-receipt-wrong-subject-schema.json) — receipt INVALID, representation NOT_CHECKED, artifact NOT_CHECKED, INVALID_EVIDENCE
- [vd-receipt-bad-signature.json](vd-receipt-bad-signature.json) — receipt INVALID, representation NOT_CHECKED, artifact NOT_CHECKED, BAD_SIGNATURE
