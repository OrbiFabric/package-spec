# Single-Version Delivery Representation

Status: Draft / Normative (applies to implementations claiming `orbifabric.package.capability.version-delivery.v1`)  
Language: Official English translation  
Profile: `orbifabric.package.profile.version-delivery.v1`; portable format discriminator remains `orbifabric.package` / `2.0`

This chapter defines a precisely recognizable, independently verifiable representation that delivers exactly one committed PackageVersion without its ancestors. It is a backward-compatible 2.x extension gated by a required capability (PKG-GOV-010/012/013). It does not change the Complete Profile, VersionSubjectV2, VersionSignatureV2, delivery.v1, any existing schema, or any existing fixture or signature byte. Field names, schema IDs, enum values and paths are English only.

## 1. Scope and status

`PKG-VDELIV-001`: A single-version representation MUST carry exactly one committed target Version, identified by HEAD, with that Version's original Package identity, VersionID, `parent_version_id`, `ordinal`, `version.json` and `manifest.json` facts. It MUST NOT be created from a Dirty Working Tree; uncommitted changes first become a new committed Version through the normal commit path.

`PKG-VDELIV-002`: A single-version representation is a delivery copy, not a Package history, backup, or Complete Package. Hosts MUST NOT present it as the complete source Package or as proof that any ancestor exists, and MUST NOT rewrite the target's IDs, parent or ordinal to make it look like a root Version. Importing it as a new Package of the receiver is Host behavior outside this chapter and MUST NOT fabricate ancestors.

`PKG-VDELIV-003`: For every tree that does not declare the capability of this chapter, PKG-CONTRACT-001 through PKG-CONTRACT-022 and their results remain unchanged; the only addition is the independent `sealed_context` dimension of PKG-VDELIV-052, which MUST NOT change any other dimension. This chapter MUST NOT be applied to such trees by inference from file layout.

## 2. Identification and recognition

Identifiers:

| Item | Value |
|---|---|
| Profile | `orbifabric.package.profile.version-delivery.v1` |
| Capability | `orbifabric.package.capability.version-delivery.v1` |
| Extension namespace | `orbifabric.package.version-delivery` |

`PKG-VDELIV-010`: The `format.json` of a single-version representation MUST have `profiles` exactly equal to `["orbifabric.package.profile.version-delivery.v1"]`; `required_capabilities` MUST contain `orbifabric.package.capability.version-delivery.v1` and every required capability frozen in the target `version.json` (PKG-CONTRACT-006/020); `extensions` MUST contain `{"namespace":"orbifabric.package.version-delivery","required_capability":"orbifabric.package.capability.version-delivery.v1"}` and no other declaration of that namespace. When VersionSignature files are included, the version-signature capability MUST be declared as required or optional. Sorting, uniqueness and disjointness follow PKG-CONTRACT-005. A missing frozen required capability, an undeclared version-signature capability with included VersionSignatures, or a second declaration of the namespace MUST yield structure=INVALID with INVALID_REPRESENTATION.

`PKG-VDELIV-011`: A Reader MUST read `format.json` first (PKG-CONTRACT-005). If `required_capabilities` contains the capability of this chapter, a Reader that supports it applies this chapter instead of the full-history rules; a Reader that does not support it MUST report recognition=UNSUPPORTED with UNKNOWN_REQUIRED_CAPABILITY, and MUST NOT present the input as corrupted, as a Complete Package, or as an older Version of a known Package.

`PKG-VDELIV-012`: The complete.v1 and version-delivery.v1 profiles are mutually exclusive in `format.json`. Declaring both, declaring the version-delivery profile without the capability or extension declaration, declaring the capability without the profile, or binding the namespace to another capability MUST yield structure=INVALID with INVALID_REPRESENTATION, representation=NOT_CHECKED and history_completeness=INVALID. The `profiles` frozen in the target `version.json` (for example complete.v1) are commit-time facts and are not subject to this exclusion.

`PKG-VDELIV-013`: Downgrade and stripping MUST NOT produce a successful exact delivery. If the capability, profile or declaration is removed while any of the others or `extensions/orbifabric.package.version-delivery/` remains, declarations and paths no longer correspond (PKG-CONTRACT-005): a Reader supporting this chapter MUST report structure=INVALID with INVALID_REPRESENTATION. If everything is removed, the tree is evaluated truthfully under Core/Complete rules: an absent parent gives MISSING_PARENT and an absent or empty object store gives MISSING_OBJECT/NOT_FULL. Someone who re-materializes objects and portable memory for a root target (ordinal 1) repackages a genuine one-Version Package that can be FULL; this is not a forgery, but per PKG-CONTRACT-018 it proves nothing about later Versions, and Hosts MUST NOT present it as the current complete state of the source Package. A Reader MUST NOT report representation=SINGLE_VERSION or version_payload=EXACT for a tree that does not declare the capability.

## 3. Exact tree

```text
<display name>/
├── <every file and empty folder of the target Version, one-to-one with its manifest>
└── .packtell/
    ├── format.json
    ├── package.json                       (original Package identity)
    ├── HEAD                                (target VersionID + LF)
    ├── versions/<target_version_id>/{version.json, manifest.json}
    ├── verification/versions/<target_version_id>/<signature_id>.json   (optional: existing VersionSignatures)
    └── extensions/orbifabric.package.version-delivery/
        ├── representation.json
        ├── attachment.json                 (optional delivery attachment)
        └── signatures/<signature_id>.json  (representation signatures)
```

`PKG-VDELIV-020`: Under `.packtell/` only the paths shown above MAY occur. HEAD MUST be a committed VersionID per PKG-CONTRACT-003: malformed bytes give INVALID_HEAD and a well-formed `unborn` gives structure=INVALID with INVALID_REPRESENTATION; `versions/` MUST contain exactly one directory, the one HEAD names, holding exactly `version.json` and `manifest.json`; `verification/` MUST contain only `versions/<target_version_id>/<signature_id>.json` VersionSignature envelopes of the target; the extension namespace MUST contain `representation.json`, and MAY contain `attachment.json` and `signatures/<signature_id>.json` files, and nothing else.

`PKG-VDELIV-021`: `objects/` MUST be absent or contain only directories with no regular file. `metadata/`, `history/` and `evidence/` MUST be absent: a single-version representation delivers no current Working-state memory, portable history or embedded delivery evidence in v1. Extension namespaces other than `orbifabric.package.version-delivery` MUST be absent in v1. A violation of this or the preceding clause MUST yield structure=INVALID with INVALID_REPRESENTATION.

`PKG-VDELIV-022`: The target's `parent_version_id` and `ordinal` MUST keep their original values; a non-null parent is an out-of-scope external ancestor. Under this capability the coverage requirement of PKG-CONTRACT-004 is replaced by "exactly one Version, equal to HEAD": a Reader MUST NOT report MISSING_PARENT or NON_LINEAR_HISTORY because the ancestor is absent, and MUST NOT make any claim about the existence, content, order, signatures or integrity of ancestors. The remaining Version and manifest field rules (PKG-CONTRACT-004/006/007, including `ordinal`=1 exactly when the parent is null) still apply to the target.

`PKG-VDELIV-023`: The root payload (everything outside the root `.packtell/`) is the content carrier and MUST equal the target manifest exactly: the same set of derived paths, the same kind per path, every folder including empty folders, and for each file ContentID=H(raw bytes) and size. Missing, altered or additional files or directories MUST yield version_payload=MISMATCH with VERSION_PAYLOAD_MISMATCH. A nested `.packtell` below the root is ordinary payload and is compared like any other entry. Permissions, mtime and owners are ignored. A Reader MUST NOT substitute bytes from a network, cache or another Package for missing payload.

`PKG-VDELIV-024`: Path safety and container rules are unchanged: PKG-CONTRACT-016 (NFC/case-fold collisions, forbidden names, regular files and directories only) and PKG-CONTRACT-017 (single wrapper directory or unwrapped root, duplicates, traversal, CRC/size and resource limits) MUST be enforced on the whole tree, including control and extension paths, before any payload comparison. A ZIP digest MUST NOT be stored inside the representation; the final artifact digest belongs to transport receipts (PKG-CODEC-003).

## 4. Representation descriptor

`extensions/orbifabric.package.version-delivery/representation.json` uses schema `orbifabric.package.version-delivery.v1` (closed object):

| Field | Meaning |
|---|---|
| `schema` | constant `orbifabric.package.version-delivery.v1` |
| `representation_id` | UUIDv7 identity of this delivered artifact |
| `scope` | constant `single_version` |
| `package_id`, `package_version_id` | target Package and Version |
| `version_subject_digest` | target VersionSubjectV2 digest |
| `manifest_digest`, `content_commitment` | target values recomputed per PKG-CONTRACT-010/011 |
| `payload_carrier` | constant `root_payload` |
| `version_signature_ids` | IDs of the included VersionSignatures, sorted, possibly empty |
| `attachment_digest` | H(J(attachment.json)) or null |
| `created_at` | UTC six-microsecond `+00:00` time |

`PKG-VDELIV-030`: `representation.json` MUST validate against `version-delivery.v1.schema.json`. `representation_id` is a newly allocated UUIDv7 for every produced artifact; it MUST NOT be reused for different descriptor content and MUST NOT be used as Package or Version identity. `created_at` is a representation creation fact, not trusted third-party time.

`PKG-VDELIV-031`: A Reader MUST cross-check the descriptor against the tree: `package_id` equals `package.json`, `version.json` and `manifest.json`; `package_version_id` equals HEAD, the Version directory, `version.json` and `manifest.json`; `version_subject_digest`, `manifest_digest` and `content_commitment` equal the values recomputed from the included `package.json`, `version.json` and `manifest.json` (PKG-CONTRACT-010/011); `version_signature_ids` equals exactly the sorted set of signature IDs under `verification/versions/<target_version_id>/`; `attachment_digest` equals H(J(attachment.json)) when that file exists and is null when it does not. Any mismatch MUST yield structure=INVALID with REPRESENTATION_BINDING_MISMATCH. Because `version_signature_ids` is bound by the representation digest, a listed VersionSignature that is missing or a present one that is unlisted is tampering with the delivered artifact; it MUST NOT be accepted as an exact delivery. On a binding failure, `signature` is ABSENT when the tree carries no VersionSignature envelope and NOT_CHECKED otherwise, never a claim of validity. A producer that legitimately includes no VersionSignature writes an empty `version_signature_ids`.

`PKG-VDELIV-032`: The representation digest MUST be `representation_digest` = H(ASCII `orbifabric.package.version-delivery.v1` + LF + J(representation)), with J and H as defined in PKG-CONTRACT-009. It is computed from the parsed descriptor, never from file formatting.

## 5. Delivery attachment

`PKG-VDELIV-040`: The optional `attachment.json` uses schema `orbifabric.package.version-delivery-attachment.v1` (closed object: `schema`, `attachment_id` UUIDv7, `created_at`, and optional `title`, `message`, `recipient_label`, `purpose` strings). It is supplementary material of this delivery, bound only through `attachment_digest`. Hosts MUST label it as a delivery attachment and MUST NOT present it as part of the frozen Version or its sealed context. It MUST NOT contain credentials, tokens, private keys, signed URLs, absolute local paths or database IDs (PKG-CONTRACT-014).

## 6. Sealed context of a Version

`PKG-VDELIV-050`: When freezing a new Version, a Writer MAY record `sealed_metadata.extensions["orbifabric.package.sealed-context"]` in `version.json` using schema `orbifabric.package.sealed-context.v1` (closed object: `schema`, `notes`, `tags`, `references`). Because it lies inside `version.json`, it enters `version_digest`, the VersionSubject and every VersionSignature without a new signing domain or a third Version file. It is independent of this capability and MAY appear in Complete Packages; Readers that do not interpret it preserve it as an allowed open object (PKG-CONTRACT-001/019). A value under this key whose `schema` is not the v1 constant (for example a future v2) MUST be preserved byte-for-byte and reported as sealed_context=NOT_CHECKED; it is never a failure in either representation.

`PKG-VDELIV-051`: Sealed-context content MUST follow these rules. `notes` is the current non-deleted projection of portable notes (notes.v1 semantics) at freeze time; Host-private, device-local or otherwise non-portable notes MUST NOT be written. Each item has `note_id`, `target` {`kind`: package|file|folder|version, `id`, `scope`: internal|external} and `body`, sorted by `note_id` and unique. An internal target MUST resolve within the sealed Version: a package target equals this Package ID, a version target equals this Version ID, and a file or folder target is an entry of the same kind in this Version's manifest. An external target MUST NOT resolve within the sealed Version (for example a deleted file, an earlier Version or another Package); it is recorded as an external fact, and a Reader MUST NOT make any claim about the existence, kind or content of that target. Writers MUST keep portable notes about out-of-scope targets by marking them external instead of dropping or retargeting them. `tags` is the current tag set, non-empty NFC strings without leading or trailing whitespace, unique and sorted by UTF-8 bytes. `references` lists the source/derivation references this Version needs (`kind` copied_from|derived_from|reuses|supersedes, `package_id`, optional `package_version_id`, `scope`), unique and sorted by the UTF-8 bytes of J(item); `scope` is `internal` only when `package_id` equals this Package and `package_version_id` is absent or equals this Version, otherwise `external`. Out-of-scope Versions and other Packages are therefore always external references. No secret listed in PKG-CONTRACT-014 is permitted.

`PKG-VDELIV-052`: A Version without this extension has no sealed context. Writers MUST NOT backfill it from a current database into an existing Version; a current explanation for a delivery belongs in `attachment.json`. A Reader that interprets sealed context MUST validate every v1 value against its schema and PKG-VDELIV-051 and report the independent `sealed_context` dimension: ABSENT when no Version carries it, INVALID when any v1 value fails (with INVALID_METADATA), otherwise NOT_CHECKED when any value has an unknown schema, otherwise VALID; per-Version results remain available. An invalid value MUST NOT be displayed as frozen context. In a full-history Package this dimension and its reason code MUST NOT change any other dimension. In a single-version representation an INVALID sealed context makes the representation fail: structure=INVALID with INVALID_METADATA, evaluated after the namespace schemas and before descriptor binding.

## 7. Representation signature

`PKG-VDELIV-060`: A representation signature is the envelope E stored at `extensions/orbifabric.package.version-delivery/signatures/<signature_id>.json` with schema `orbifabric.package.version-delivery-signature.v1`, whose fields parallel VersionSignatureV2: `schema`, `signature_id`, `representation_id`, `package_id`, `package_version_id`, `representation_digest`, `signer_type`, `key_id`, `algorithm`=`ed25519`, `public_key`, `fingerprint`, `signed_at`, optional `official`, `signature`. The signing input MUST be ASCII `orbifabric.package.version-delivery-signature.v1` + LF + J(E with `signature` removed). A Verifier MUST recompute `representation_digest` from `representation.json`, cross-check `signature_id` with the filename and `representation_id`/`package_id`/`package_version_id` with the descriptor, and apply the key, base64url, fingerprint, signer_type/official and RFC 8032 rules of PKG-CONTRACT-012/022. A failure gives representation_signature=INVALID with BAD_SIGNATURE.

`PKG-VDELIV-061`: Representation signatures and VersionSignatures are separate trust objects with separate signer dimensions. Included VersionSignatures keep their original bytes and are verified only in the `signature` dimension per PKG-CONTRACT-012, and `identity` reports only VersionSignature signers. Representation signers are reported in the separate `representation_identity` dimension with the PKG-CONTRACT-021 rules: UNKNOWN when no representation signature exists, TRUSTED only when a valid representation signature matches a Host trust rule bound to the representation-signature purpose and none is invalid, otherwise UNTRUSTED. An implementation MUST NOT claim that a VersionSignature covers the descriptor, the attachment or the root payload layout, or that a representation signature replaces a VersionSignature. A trusted VersionSignature signer, even with the same key, MUST NOT make a representation, its descriptor or its attachment trusted or attributed to that signer; descriptor and attachment are attributed only to representation signers. If the target Version is unsigned, signature=ABSENT MUST be reported; a VersionSignature MUST NOT be fabricated.

`PKG-VDELIV-062`: `delivery.v1` is unchanged: its `signature_ids` MUST reference VersionSignatures (PKG-CONTRACT-015) and MUST NOT contain representation signature IDs. A v1 single-version representation does not embed `delivery.json`. Because representation signatures are outside `representation_digest`, Host delivery records MUST record `representation_id`, `representation_digest`, the representation signature IDs and the final artifact digest (PKG-CODEC-003), and a receiving Host MUST show an artifact with representation_signature=ABSENT as an unsigned copy.

`PKG-VDELIV-063`: Local representation signing MUST work offline with the dedicated local Ed25519 package-signing key (PKG-SIGN-030/033), and the private key MUST NOT enter the artifact. OrbiFabric official signing is a separate online path whose response the client verifies per PKG-SIGN-034. Once a signer is selected, a failure MUST NOT silently fall back to another signer (PKG-SIGN-032); dual signing is not required. A formal single-version delivery requires at least one VALID representation signature; an artifact with representation_signature=ABSENT or INVALID MUST NOT be presented as a signed or formal delivery.

`PKG-VDELIV-064`: The binding chain is: representation signature → `representation_digest` → {exact Package/Version IDs, `version_subject_digest` covering `version.json` including sealed context, manifest and content commitment, `attachment_digest`, scope and carrier constants} → item-by-item comparison of the root payload. A change to the representation type, target Version, parent/ordinal, manifest, payload, sealed context or attachment therefore fails at least one check, and an implementation MUST report that failure rather than accept the artifact.

## 8. Verification results

New dimensions, in addition to those of PKG-CONTRACT-018:

| Dimension | Values | Meaning |
|---|---|---|
| `representation` | `COMPLETE_PACKAGE` / `SINGLE_VERSION` / `NOT_CHECKED` | interpreted scope of the input |
| `version_payload` | `EXACT` / `MISMATCH` / `NOT_CHECKED` | root payload versus target manifest |
| `representation_signature` | `VALID` / `INVALID` / `ABSENT` / `NOT_CHECKED` | aggregate of representation signatures |
| `representation_identity` | `TRUSTED` / `UNTRUSTED` / `UNKNOWN` | trust in representation signers only; `identity` stays VersionSignature-only |
| `sealed_context` | `VALID` / `INVALID` / `ABSENT` / `NOT_CHECKED` | sealed context of the included Versions (PKG-VDELIV-052) |

`PKG-VDELIV-070`: For an input recognized as a single-version representation, a Verifier MUST report representation=SINGLE_VERSION and history_completeness=NOT_APPLICABLE, and MUST NOT report history_completeness=FULL. committed_integrity covers only the target: VALID when every manifest file is present at its derived path with matching ContentID and size, INVALID when any such file has wrong bytes, UNAVAILABLE when a file is missing and no bytes are wrong; additional entries do not change committed_integrity but give version_payload=MISMATCH. working_state MUST be NOT_CHECKED (UNREADABLE when the tree cannot be read safely) and MUST NOT be CLEAN or DIRTY, because the payload comparison is reported as version_payload. `signature`/`identity` keep reporting VersionSignatures; representation_signature aggregates per PKG-CONTRACT-021 (none ABSENT, all valid VALID, any invalid INVALID) and representation_identity follows PKG-VDELIV-061; sealed_context follows PKG-VDELIV-052. evidence is ABSENT in v1.

`PKG-VDELIV-071`: For any other recognized input a Verifier claiming this chapter MUST report representation=COMPLETE_PACKAGE, version_payload=NOT_CHECKED, representation_signature=NOT_CHECKED and representation_identity=UNKNOWN, report sealed_context per PKG-VDELIV-052 (NOT_CHECKED when structure is INVALID), and keep all other dimensions exactly as before this chapter. Contradictory declarations follow PKG-VDELIV-012.

`PKG-VDELIV-072`: Evaluation order extends PKG-CONTRACT-021: unsafe paths and archives (an unsafe archive stops before the representation is established); unsupported required capabilities; declarations and HEAD (PKG-VDELIV-010/012/013/020); exact tree; the schemas of all three namespace document kinds (INVALID_SCHEMA, INVALID_REPRESENTATION); sealed context (INVALID_METADATA); descriptor binding (REPRESENTATION_BINDING_MISMATCH); payload and content (VERSION_PAYLOAD_MISMATCH); then VersionSignatures and representation signatures. When structure is INVALID, payload, content and signature dimensions are NOT_CHECKED (signer identities UNKNOWN) and MUST NOT be reported as success. An exact single-version delivery is accepted only when recognition=RECOGNIZED, structure=VALID, representation=SINGLE_VERSION, committed_integrity=VALID and version_payload=EXACT, with no dimension INVALID; a formal delivery additionally requires representation_signature=VALID.

`PKG-VDELIV-073`: The extension namespace is required by its capability, so its documents are not opaque optional extensions. A `representation.json`, `attachment.json` or representation signature whose `schema` value is not the v1 constant, or which otherwise fails its schema, MUST yield structure=INVALID with INVALID_SCHEMA and INVALID_REPRESENTATION and MUST NOT be ignored. A future incompatible representation uses a new capability and profile rather than a new schema value under v1.

## 9. Writers

`PKG-VDELIV-080`: A Writer MUST build the representation only from a committed, verified target Version: it copies `package.json`, `version.json`, `manifest.json` and any selected VersionSignatures with parsed values unchanged (it SHOULD copy original bytes), materializes the root payload from verified committed bytes and rehashes them before publication (PKG-CONTENT-032), allocates a new `representation_id`, computes the descriptor, then signs it. It MUST preflight the whole tree (PKG-CONTRACT-016), stage outside the destination and publish without overwrite (PKG-CONTRACT-017), and MUST NOT publish a partial artifact as complete.

`PKG-VDELIV-081`: ZIP output follows PKG-CONTRACT-017 unchanged, with one top-level display directory; explicit empty folders of the payload MUST be preserved. Entry order, compression level, mtime and permissions do not change the descriptor, the representation digest or the VersionSubject.

## 10. Compatibility (informative)

| Reader \ artifact | Existing complete Package | New complete Package with sealed context | Single-version representation |
|---|---|---|---|
| Reader without this capability | unchanged | readable; the sealed-context namespace is preserved as an open object | UNKNOWN_REQUIRED_CAPABILITY / UNSUPPORTED; neither corrupted nor complete |
| Reader with this capability | unchanged, representation=COMPLETE_PACKAGE | reads and shows sealed context | verified by this chapter, representation=SINGLE_VERSION |

Conformance cases: `vd-*` fixtures at level Version Delivery Verifier in the [conformance manifest](../../conformance/manifest.v2.json); schemas: [version-delivery.v1](../../schemas/version-delivery.v1.schema.json), [version-delivery-signature.v1](../../schemas/version-delivery-signature.v1.schema.json), [version-delivery-attachment.v1](../../schemas/version-delivery-attachment.v1.schema.json), [sealed-context.v1](../../schemas/sealed-context.v1.schema.json); profile: [version-delivery.v1](../../profiles/version-delivery.v1.json); exact base contracts: [chapter 10](10-implementation-contracts.md).
