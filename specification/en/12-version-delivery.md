# Single-Version Delivery Representation

Status: Draft / Normative (applies to implementations claiming `orbifabric.package.capability.version-delivery.v1`)  
Language: Official English translation  
Profile: `orbifabric.package.profile.version-delivery.v1`; portable format discriminator remains `orbifabric.package` / `2.0`

This chapter defines a precisely recognizable, independently verifiable representation that delivers exactly one committed PackageVersion without its ancestors. It is a backward-compatible 2.x extension gated by a required capability (PKG-GOV-010/012/013). It does not change the Complete Profile, VersionSubjectV2 or VersionSignatureV2, or any existing fixture or signature byte outside the `vd-*` assets of this chapter; delivery.v1 only gains optional display fields that do not enter `delivery_digest` (PKG-DELIVERY-010), and evidence-envelope.v1 only gains the kind of single-version delivery receipts (section 8.1). Field names, schema IDs, enum values and paths are English only.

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
        ├── attachment.json                 (optional unsigned delivery information)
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
| `created_at` | UTC six-microsecond `+00:00` time |

`PKG-VDELIV-030`: `representation.json` MUST validate against `version-delivery.v1.schema.json`. `representation_id` is a newly allocated UUIDv7 each time a descriptor is built (PKG-VDELIV-080); it MUST NOT be reused for different descriptor content and MUST NOT be used as Package or Version identity. An artifact that only rewrites `attachment.json` and keeps the signed descriptor is still the same representation (PKG-VDELIV-040). `created_at` is a representation creation fact, not trusted third-party time.

`PKG-VDELIV-031`: A Reader MUST cross-check the descriptor against the tree: `package_id` equals `package.json`, `version.json` and `manifest.json`; `package_version_id` equals HEAD, the Version directory, `version.json` and `manifest.json`; `version_subject_digest`, `manifest_digest` and `content_commitment` equal the values recomputed from the included `package.json`, `version.json` and `manifest.json` (PKG-CONTRACT-010/011); `version_signature_ids` equals exactly the sorted set of signature IDs under `verification/versions/<target_version_id>/`. Any mismatch MUST yield structure=INVALID with REPRESENTATION_BINDING_MISMATCH. `attachment.json` is no input of the descriptor: its presence, absence or content takes no part in this cross-check and does not enter the representation digest (PKG-VDELIV-040). Because `version_signature_ids` is bound by the representation digest, a listed VersionSignature that is missing or a present one that is unlisted is tampering with the delivered artifact; it MUST NOT be accepted as an exact delivery. On a binding failure, `signature` is ABSENT when the tree carries no VersionSignature envelope and NOT_CHECKED otherwise, never a claim of validity. A producer that legitimately includes no VersionSignature writes an empty `version_signature_ids`.

`PKG-VDELIV-032`: The representation digest MUST be `representation_digest` = H(ASCII `orbifabric.package.version-delivery.v1` + LF + J(representation)), with J and H as defined in PKG-CONTRACT-009. It is computed from the parsed descriptor, never from file formatting.

## 5. Delivery information (unsigned)

`PKG-VDELIV-040`: The optional `attachment.json` is **unsigned delivery information** of this delivery and uses schema `orbifabric.package.version-delivery-attachment.v1` (closed object: `schema`, `attachment_id` UUIDv7, `created_at`, and optional `delivery_id` UUIDv7, `title`, `message`, `recipient_label` and `purpose` strings and a `sender_profile` object). `delivery_id` is the identity the Host allocated to the delivery record of this delivery; `sender_profile` references the sender's public profile and holds exactly `profile_id` (the stable UUIDv7 identity of that profile), `address` (the absolute `https` address of that profile, without userinfo, query or fragment) and `version_name` (the 1–64 character name the Host gave the referenced profile version); it does not copy profile content. `attachment.json` is no input of the descriptor and lies outside every representation signature and VersionSignature (PKG-VDELIV-064): anyone holding the artifact can add, change or remove it without invalidating a signature. Hosts MUST therefore label it as unsigned delivery information, MUST NOT present it as part of the frozen Version, its sealed context or anything a signature covers, and MUST NOT attribute the artifact to a sender, profile or delivery on the strength of its `delivery_id` or `sender_profile` alone; only after these references agree with the Host's own records MAY the Host show them as verified. It MUST NOT contain credentials, tokens, private keys, signed URLs, absolute local paths, internal database row IDs (PKG-CONTRACT-014), access codes, delivery links or their tokens, or any recipient contact details (for example email addresses or phone numbers); `recipient_label` is a display label only. A Writer MAY produce a new artifact from a signed representation by rewriting only `attachment.json`: the representation digest and signatures stay the same and the artifact digest changes (PKG-CODEC-003).

`PKG-VDELIV-041`: When one representation is handed to several recipients, `attachment.json` SHOULD NOT contain `recipient_label` or `purpose`; differences between recipients belong to Host delivery records. A Host MUST NOT rewrite any byte of a published artifact (including `attachment.json`) or re-sign it to tell recipients apart.

## 6. Sealed context of a Version

`PKG-VDELIV-050`: When freezing a new Version, a Writer MAY record `sealed_metadata.extensions["orbifabric.package.sealed-context"]` in `version.json` using schema `orbifabric.package.sealed-context.v1` (closed object: `schema`, `notes`, `tags`, `references`). Because it lies inside `version.json`, it enters `version_digest`, the VersionSubject and every VersionSignature without a new signing domain or a third Version file. It is independent of this capability and MAY appear in Complete Packages; Readers that do not interpret it preserve it as an allowed open object (PKG-CONTRACT-001/019). A value under this key whose `schema` is not the v1 constant (for example a future v2) MUST be preserved byte-for-byte and reported as sealed_context=NOT_CHECKED; it is never a failure in either representation.

`PKG-VDELIV-051`: Sealed-context content MUST follow these rules. `notes` is the current non-deleted projection of portable notes (notes.v1 semantics) at freeze time; Host-private, device-local or otherwise non-portable notes MUST NOT be written. Each item has `note_id`, `target` {`kind`: package|file|folder|version, `id`, `scope`: internal|external} and `body`, sorted by `note_id` and unique. An internal target MUST resolve within the sealed Version: a package target equals this Package ID, a version target equals this Version ID, and a file or folder target is an entry of the same kind in this Version's manifest. An external target MUST NOT resolve within the sealed Version (for example a deleted file, an earlier Version or another Package); it is recorded as an external fact, and a Reader MUST NOT make any claim about the existence, kind or content of that target. Writers MUST keep portable notes about out-of-scope targets by marking them external instead of dropping or retargeting them. `tags` is the current tag set, non-empty NFC strings without leading or trailing whitespace, unique and sorted by UTF-8 bytes. `references` lists the source/derivation references this Version needs (`kind` copied_from|derived_from|reuses|supersedes, `package_id`, optional `package_version_id`, `scope`), unique and sorted by the UTF-8 bytes of J(item); `scope` is `internal` only when `package_id` equals this Package and `package_version_id` is absent or equals this Version, otherwise `external`. Out-of-scope Versions and other Packages are therefore always external references. No secret listed in PKG-CONTRACT-014 is permitted.

`PKG-VDELIV-052`: A Version without this extension has no sealed context. Writers MUST NOT backfill it from a current database into an existing Version; a current explanation for a delivery belongs in `attachment.json`. A Reader that interprets sealed context MUST validate every v1 value against its schema and PKG-VDELIV-051 and report the independent `sealed_context` dimension: ABSENT when no Version carries it, INVALID when any v1 value fails (with INVALID_METADATA), otherwise NOT_CHECKED when any value has an unknown schema, otherwise VALID; per-Version results remain available. An invalid value MUST NOT be displayed as frozen context. In a full-history Package this dimension and its reason code MUST NOT change any other dimension. In a single-version representation an INVALID sealed context makes the representation fail: structure=INVALID with INVALID_METADATA, evaluated after the namespace schemas and before descriptor binding.

## 7. Representation signature

`PKG-VDELIV-060`: A representation signature is the envelope E stored at `extensions/orbifabric.package.version-delivery/signatures/<signature_id>.json` with schema `orbifabric.package.version-delivery-signature.v1`, whose fields parallel VersionSignatureV2: `schema`, `signature_id`, `representation_id`, `package_id`, `package_version_id`, `representation_digest`, `signer_type`, `key_id`, `algorithm`=`ed25519`, `public_key`, `fingerprint`, `signed_at`, optional `official`, `signature`. The signing input MUST be ASCII `orbifabric.package.version-delivery-signature.v1` + LF + J(E with `signature` removed). A Verifier MUST recompute `representation_digest` from `representation.json`, cross-check `signature_id` with the filename and `representation_id`/`package_id`/`package_version_id` with the descriptor, and apply the key, base64url, fingerprint, signer_type/official and RFC 8032 rules of PKG-CONTRACT-012/022. A failure gives representation_signature=INVALID with BAD_SIGNATURE.

Note: `official.profile_id` identifies an OrbiFabric official signing policy configuration (for example `packtell-cloud-production`) and is unrelated to public profiles and to `sender_profile.profile_id`. The binding between a public profile and a signature exists only in Host records; inside the artifact there is only the unsigned profile reference in `attachment.json` (PKG-VDELIV-040).

`PKG-VDELIV-061`: Representation signatures and VersionSignatures are separate trust objects with separate signer dimensions. Included VersionSignatures keep their original bytes and are verified only in the `signature` dimension per PKG-CONTRACT-012, and `identity` reports only VersionSignature signers. Representation signers are reported in the separate `representation_identity` dimension with the PKG-CONTRACT-021 rules: UNKNOWN when no representation signature exists, TRUSTED only when a valid representation signature matches a Host trust rule bound to the representation-signature purpose and none is invalid, otherwise UNTRUSTED. An implementation MUST NOT claim that a VersionSignature covers the descriptor or the root payload layout, that a representation signature replaces a VersionSignature, or that any signature covers `attachment.json`. A trusted VersionSignature signer, even with the same key, MUST NOT make a representation or its descriptor trusted or attributed to that signer; the descriptor is attributed only to representation signers, and `attachment.json` to no signer (PKG-VDELIV-040). If the target Version is unsigned, signature=ABSENT MUST be reported; a VersionSignature MUST NOT be fabricated.

`PKG-VDELIV-062`: `delivery.v1` is unchanged: its `signature_ids` MUST reference VersionSignatures (PKG-CONTRACT-015) and MUST NOT contain representation signature IDs. A v1 single-version representation does not embed `delivery.json`. Because representation signatures are outside `representation_digest`, Host delivery records MUST record `representation_id`, `representation_digest`, the representation signature IDs and the final artifact digest (PKG-CODEC-003), and a receiving Host MUST show an artifact with representation_signature=ABSENT as an unsigned copy.

Note: one representation (and its artifact) can be referenced by many Host deliveries and by several recipients of each delivery; deliveries, recipients, links and access codes are Host records that do not enter the representation and do not change the representation digest. Receipts a Host issues for these deliveries use the subject of section 8.1, which tells recipients apart by `recipient_ref`, not by representation or artifact.

`PKG-VDELIV-063`: Local representation signing MUST work offline with the dedicated local Ed25519 package-signing key (PKG-SIGN-030/033), and the private key MUST NOT enter the artifact. OrbiFabric official signing is a separate online path whose response the client verifies per PKG-SIGN-034. Once a signer is selected, a failure MUST NOT silently fall back to another signer (PKG-SIGN-032); dual signing is not required. A formal single-version delivery requires at least one VALID representation signature; an artifact with representation_signature=ABSENT or INVALID MUST NOT be presented as a signed or formal delivery.

`PKG-VDELIV-064`: The binding chain is: representation signature → `representation_digest` → {exact Package/Version IDs, `version_subject_digest` covering `version.json` including sealed context, manifest and content commitment, scope and carrier constants} → item-by-item comparison of the root payload. A change to the representation type, target Version, parent/ordinal, manifest, payload or sealed context therefore fails at least one check, and an implementation MUST report that failure rather than accept the artifact. `attachment.json` is not on this binding chain and lies outside every signature: adding, changing or removing it neither changes the representation digest nor invalidates any signature, and its result is reported only in the `attachment` dimension (PKG-VDELIV-073).

## 8. Verification results

New dimensions, in addition to those of PKG-CONTRACT-018:

| Dimension | Values | Meaning |
|---|---|---|
| `representation` | `COMPLETE_PACKAGE` / `SINGLE_VERSION` / `NOT_CHECKED` | interpreted scope of the input |
| `version_payload` | `EXACT` / `MISMATCH` / `NOT_CHECKED` | root payload versus target manifest |
| `representation_signature` | `VALID` / `INVALID` / `ABSENT` / `NOT_CHECKED` | aggregate of representation signatures |
| `representation_identity` | `TRUSTED` / `UNTRUSTED` / `UNKNOWN` | trust in representation signers only; `identity` stays VersionSignature-only |
| `sealed_context` | `VALID` / `INVALID` / `ABSENT` / `NOT_CHECKED` | sealed context of the included Versions (PKG-VDELIV-052) |
| `attachment` | `PRESENT_UNSIGNED` / `ABSENT` / `INVALID` / `NOT_CHECKED` | unsigned delivery information (PKG-VDELIV-073) |

`PKG-VDELIV-070`: For an input recognized as a single-version representation, a Verifier MUST report representation=SINGLE_VERSION and history_completeness=NOT_APPLICABLE, and MUST NOT report history_completeness=FULL. committed_integrity covers only the target: VALID when every manifest file is present at its derived path with matching ContentID and size, INVALID when any such file has wrong bytes, UNAVAILABLE when a file is missing and no bytes are wrong; additional entries do not change committed_integrity but give version_payload=MISMATCH. working_state MUST be NOT_CHECKED (UNREADABLE when the tree cannot be read safely) and MUST NOT be CLEAN or DIRTY, because the payload comparison is reported as version_payload. `signature`/`identity` keep reporting VersionSignatures; representation_signature aggregates per PKG-CONTRACT-021 (none ABSENT, all valid VALID, any invalid INVALID) and representation_identity follows PKG-VDELIV-061; sealed_context follows PKG-VDELIV-052; attachment follows PKG-VDELIV-073. evidence is ABSENT in v1.

`PKG-VDELIV-071`: For any other recognized input a Verifier claiming this chapter MUST report representation=COMPLETE_PACKAGE, version_payload=NOT_CHECKED, representation_signature=NOT_CHECKED, attachment=NOT_CHECKED and representation_identity=UNKNOWN, report sealed_context per PKG-VDELIV-052 (NOT_CHECKED when structure is INVALID), and keep all other dimensions exactly as before this chapter. Contradictory declarations follow PKG-VDELIV-012.

`PKG-VDELIV-072`: Evaluation order extends PKG-CONTRACT-021: unsafe paths and archives (an unsafe archive stops before the representation is established); unsupported required capabilities; declarations and HEAD (PKG-VDELIV-010/012/013/020); exact tree; the schemas of the two signed namespace document kinds, descriptor and representation signature (INVALID_SCHEMA, INVALID_REPRESENTATION); sealed context (INVALID_METADATA); descriptor binding (REPRESENTATION_BINDING_MISMATCH); the attachment (separate dimension, INVALID_ATTACHMENT, PKG-VDELIV-073); payload and content (VERSION_PAYLOAD_MISMATCH); then VersionSignatures and representation signatures. When structure is INVALID, payload, content, signature and attachment dimensions are NOT_CHECKED (signer identities UNKNOWN) and MUST NOT be reported as success. An exact single-version delivery is accepted only when recognition=RECOGNIZED, structure=VALID, representation=SINGLE_VERSION, committed_integrity=VALID and version_payload=EXACT, with no dimension other than `attachment` INVALID; a formal delivery additionally requires representation_signature=VALID.

`PKG-VDELIV-073`: The extension namespace is required by its capability, so its documents are not opaque optional extensions. A `representation.json` or representation signature whose `schema` value is not the v1 constant, or which otherwise fails its schema, MUST yield structure=INVALID with INVALID_SCHEMA and INVALID_REPRESENTATION and MUST NOT be ignored. `attachment.json` is unsigned, and a Verifier MUST report it on its own in the separate `attachment` dimension: ABSENT when the file is absent; PRESENT_UNSIGNED when it parses per PKG-CONTRACT-009, its `schema` is the v1 constant and it passes its schema; otherwise INVALID with INVALID_ATTACHMENT. INVALID affects this dimension only: it MUST NOT change structure, content, signature or any other dimension, nor the exact or formal delivery conclusion of PKG-VDELIV-072, and a Host MUST NOT display the content of an INVALID attachment. PRESENT_UNSIGNED means well-formed only, not that the content is true or comes from a signer (PKG-VDELIV-040). When structure is INVALID or the input is not a single-version representation, attachment is NOT_CHECKED. A future incompatible representation uses a new capability and profile rather than a new schema value under v1.

### 8.1 Single-version delivery receipts

When a Host issues a receipt for a delivery of a single-version representation (PKG-DELIVERY-020), it uses evidence-envelope.v1 kind `version_delivery_receipt` with schema `orbifabric.package.version-delivery-receipt-subject.v1` (closed object, every field required):

| Field | Meaning |
|---|---|
| `schema` | constant `orbifabric.package.version-delivery-receipt-subject.v1` |
| `evidence_id` | UUIDv7 of this receipt |
| `package_id`, `package_version_id` | equal to the representation descriptor |
| `representation_id`, `representation_digest` | the representation receipted (PKG-VDELIV-030, 032) |
| `artifact_digest` | H(raw bytes) of the artifact the recipient actually obtained (PKG-CODEC-003) |
| `issuer` | non-empty issuer name; `OrbiFabric` for OrbiFabric Cloud |
| `delivery_ref` | opaque reference to the Host delivery record |
| `recipient_ref` | opaque reference to the Host recipient record |
| `created_at`, `observed_at` | receipt creation time and the time the Host observed the outcome, UTC six-microsecond `+00:00` |
| `outcome` | `received` / `verified` / `rejected` |

Canonical bytes: the subject digest `subject_digest` = H(ASCII `orbifabric.package.version-delivery-receipt-subject.v1` + LF + J(subject)); the signing input is ASCII `orbifabric.package.evidence-envelope.v1` + LF + J(envelope with `signature` removed); J, H and Ed25519 follow PKG-CONTRACT-009/012/015/022. `receipt_golden` in [vectors/version-delivery.v1.json](../../vectors/version-delivery.v1.json) gives the canonical subject bytes and the signing input.

Result dimensions (receipt verification only; not added to the Package results of PKG-CONTRACT-018):

| Dimension | Values | Meaning |
|---|---|---|
| `receipt` | `VALID` / `INVALID` | envelope, kind, subject schema, subject digest and Ed25519 signature |
| `receipt_representation` | `MATCH` / `MISMATCH` / `NOT_CHECKED` | the receipted representation versus the representation in the artifact held |
| `receipt_artifact` | `MATCH` / `MISMATCH` / `NOT_CHECKED` | `artifact_digest` versus the bytes of the artifact held |

`PKG-VDELIV-065`: A delivery receipt for a single-version representation MUST use kind `version_delivery_receipt` with version-delivery-receipt-subject.v1 and MUST NOT use `delivery_receipt` with delivery-receipt-subject.v1: the `delivery_digest` that the latter binds is computed from delivery.json (PKG-CONTRACT-015), which a single-version representation does not embed. `delivery_ref` and `recipient_ref` are opaque Host references (1–128 ASCII letters, digits, `.`, `_`, `:` or `-`, starting with a letter or digit) and MUST NOT contain email addresses, names, link tokens, access codes or any other secret listed in PKG-CONTRACT-014. The receipt issuing key MUST be bound to the delivery-receipt purpose (PKG-CONTRACT-015); representation signers and VersionSignature signers do not thereby become receipt issuers. A receipt is a separate evidence object outside the artifact (PKG-DELIVERY-012); a v1 single-version representation embeds no receipt (PKG-VDELIV-021).

`PKG-VDELIV-066`: A Verifier first checks the envelope schema, the kind and subject schema, the subject digest and the Ed25519 signature: a kind or subject schema that does not fit (including delivery-receipt-subject.v1 for a single-version representation) gives receipt=INVALID with INVALID_EVIDENCE; a signature, key or fingerprint failure gives receipt=INVALID with BAD_SIGNATURE; when receipt=INVALID the other two dimensions are NOT_CHECKED. When it holds the artifact, the Verifier MUST recompute `representation_digest` from the `representation.json` in it (PKG-VDELIV-032) and compare it, together with `representation_id`, `package_id` and `package_version_id`, with the subject: receipt_representation=MATCH when all agree, otherwise MISMATCH with RECEIPT_REPRESENTATION_MISMATCH; it MAY compute H of the artifact bytes and compare it with `artifact_digest`: receipt_artifact=MATCH when equal, otherwise MISMATCH with RECEIPT_ARTIFACT_MISMATCH; an unperformed comparison is NOT_CHECKED. Without the artifact it can only report that the receipt signature is valid and MUST NOT claim that the receipt proves any particular file. MATCH only says that the receipt refers to this representation or these bytes; whether the artifact itself is an exact or formal delivery is verified separately per PKG-VDELIV-072. An equal representation with a different artifact digest is a permitted result (another ZIP writing of the same representation or a rewritten `attachment.json`, PKG-VDELIV-081): the receipt then proves the representation, not the bytes of the artifact held. Receipts of several recipients with equal `representation_digest` and `artifact_digest` and different `recipient_ref` are expected, not a conflict. Whether the receipt issuer is trusted is a separate Host decision under the purpose-bound trust rules of PKG-CONTRACT-015/021.

## 9. Writers

`PKG-VDELIV-080`: A Writer MUST build the representation only from a committed, verified target Version: it copies `package.json`, `version.json`, `manifest.json` and any selected VersionSignatures with parsed values unchanged (it SHOULD copy original bytes), materializes the root payload from verified committed bytes and rehashes them before publication (PKG-CONTENT-032), allocates a new `representation_id`, computes the descriptor, then signs it. It MUST preflight the whole tree (PKG-CONTRACT-016), stage outside the destination and publish without overwrite (PKG-CONTRACT-017), and MUST NOT publish a partial artifact as complete.

`PKG-VDELIV-081`: ZIP output follows PKG-CONTRACT-017 unchanged, with one top-level display directory; explicit empty folders of the payload MUST be preserved. Entry order, compression level, mtime, permissions and `attachment.json` do not change the descriptor, the representation digest or the VersionSubject; at most they change the artifact digest.

## 10. Compatibility (informative)

| Reader \ artifact | Existing complete Package | New complete Package with sealed context | Single-version representation |
|---|---|---|---|
| Reader without this capability | unchanged | readable; the sealed-context namespace is preserved as an open object | UNKNOWN_REQUIRED_CAPABILITY / UNSUPPORTED; neither corrupted nor complete |
| Reader with this capability | unchanged, representation=COMPLETE_PACKAGE | reads and shows sealed context | verified by this chapter, representation=SINGLE_VERSION |

Conformance cases: `vd-*` fixtures at level Version Delivery Verifier and `vd-receipt-*` cases at level Version Delivery Receipt Verifier in the [conformance manifest](../../conformance/manifest.v2.json); schemas: [version-delivery.v1](../../schemas/version-delivery.v1.schema.json), [version-delivery-signature.v1](../../schemas/version-delivery-signature.v1.schema.json), [version-delivery-attachment.v1](../../schemas/version-delivery-attachment.v1.schema.json), [version-delivery-receipt-subject.v1](../../schemas/version-delivery-receipt-subject.v1.schema.json), [sealed-context.v1](../../schemas/sealed-context.v1.schema.json); profile: [version-delivery.v1](../../profiles/version-delivery.v1.json); exact base contracts: [chapter 10](10-implementation-contracts.md).
