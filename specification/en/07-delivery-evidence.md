# Delivery, Witness, and Evidence

Status: Draft / Normative

## 1. Delivery is an independent lifecycle aggregate

`PKG-DELIVERY-001`: A Delivery MUST reference a specific `package_id` and `package_version_id`; Delivery MUST NOT define Package or Version identity.

`PKG-DELIVERY-002`: One PackageVersion MAY have multiple Deliveries, each of which MUST have an independent `delivery_id`.

`PKG-DELIVERY-003`: A formal Delivery MUST reference a verifiable signed Version Subject; a Dirty Working Tree MUST first become a new committed Version.

## 2. Portable Delivery history

A Complete Profile MAY store:

```text
.packtell/evidence/
├── deliveries/<delivery_id>/delivery.json
└── objects/<evidence_id>.json
```

[Exact contract](10-implementation-contracts.md): `PKG-CONTRACT-015`; verifier caches are not portable facts.

`PKG-DELIVERY-010`: `delivery.json` SHOULD preserve portable business facts such as recipient, purpose, channel, and time and MUST avoid unnecessary secrets and credentials. It MAY contain the optional `title`, `message` and `sender_profile` (defined as in PKG-VDELIV-040): these are unsigned delivery information for display only and do not enter `delivery_digest` (PKG-CONTRACT-015), so changing them changes no receipt-bound Delivery fact and invalidates no signature or receipt. Hosts MUST label them as unsigned delivery information and MUST NOT identify the sender or the sender's public profile from them alone; they MUST NOT contain anything PKG-VDELIV-040 forbids either.

Note: a full-history Package MAY omit `.packtell/evidence/deliveries/`; this clause only governs what is written when a delivery is embedded. A delivery record that exists only at the Host (for example an online delivery) need not be embedded, and `recipient` can be left out when one Package is handed to several recipients.

`PKG-DELIVERY-011`: A signature used by a Delivery to prove the Package MUST ultimately reference/verify the Version Seal of the PackageVersion being delivered; it MUST NOT replace the Version Subject by signing ZIP bytes.

`PKG-DELIVERY-012`: When Cloud produces a Delivery Record, verification capability, signed receipt, or Lifecycle Witness, those MUST be stored as separate evidence objects and MUST NOT rewrite a committed Version.

## 3. Cloud Evidence

`PKG-DELIVERY-020`: Cloud Anchor, Package Witness, Lifecycle Witness, and Delivery Verification Receipt MUST each use their own versioned schema, canonical subject, and signing-key purpose. Delivery receipts for single-version representations use kind `version_delivery_receipt` with version-delivery-receipt-subject.v1 ([chapter 12](12-version-delivery.md) section 8.1, PKG-VDELIV-065/066), not delivery-receipt-subject.v1; both delivery receipt kinds share the delivery-receipt signing-key purpose and are separated by their schemas.

`PKG-DELIVERY-021`: Offline cryptographic validity and online current status MUST be reported separately; online states such as `revoked`, `invalidated`, or `compromised` MUST NOT be represented by rewriting historical signature bytes.

`PKG-DELIVERY-022`: A Complete Profile MAY carry Cloud evidence snapshots already obtained at creation/export time, but MUST NOT claim that a snapshot automatically represents future online status.

## 4. Evidence append

`PKG-DELIVERY-030`: Appending later Evidence MUST NOT change a previous PackageVersion's Version Subject, ContentID, VersionID, or signature.

`PKG-DELIVERY-031`: Evidence objects SHOULD identify issuer, subject reference, created/observed time, schema, signature/key metadata, and an optional status reference.

`PKG-DELIVERY-032`: Missing or deleted Evidence MUST NOT automatically turn already-passing local content integrity into failure; a Verifier must report dimensions separately.

[Exact implementation contracts](10-implementation-contracts.md) freeze this chapter’s concepts into field, byte and relational constraints.
