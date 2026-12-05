# 单版本交付表示

状态：Draft / Normative（适用于声明支持 `orbifabric.package.capability.version-delivery.v1` 的实现）  
语言：中文主规范  
Profile：`orbifabric.package.profile.version-delivery.v1`；portable format discriminator 保持 `orbifabric.package` / `2.0`

本章定义一种可被精确识别、可独立验证、只交付一个已提交 PackageVersion 而不携带其祖先的表示。它是由 required capability 把关的 2.x 兼容扩展（PKG-GOV-010/012/013），不改变 Complete Profile、VersionSubjectV2、VersionSignatureV2，也不改变本章 `vd-*` 资产以外任何既有 fixture 或签名字节；delivery.v1 只增加不进入 `delivery_digest` 的可选展示字段（PKG-DELIVERY-010），evidence-envelope.v1 只增加单版本交付回执的 kind（第 8.1 节）。字段名、Schema ID、枚举值与路径只使用英文。

## 1. 范围与地位

`PKG-VDELIV-001`：单版本表示 MUST 恰好携带一个由 HEAD 指明的已提交目标 Version，并保留该 Version 原有的 Package 身份、VersionID、`parent_version_id`、`ordinal`、`version.json` 与 `manifest.json` 事实。它 MUST NOT 从 Dirty Working Tree 直接生成；未提交改动须先经正常提交路径成为新的已提交 Version。

`PKG-VDELIV-002`：单版本表示是交付副本，不是 Package 历史、备份或 Complete Package。Host MUST NOT 把它展示为完整源 Package 或任何祖先存在的证明，并且 MUST NOT 改写目标的 ID、parent 或 ordinal 使其看似根 Version。接收方把它导入为自己的新 Package 属于本章以外的 Host 行为，且 MUST NOT 伪造祖先。

`PKG-VDELIV-003`：对未声明本章能力的任何树，PKG-CONTRACT-001 至 PKG-CONTRACT-022 及其结果保持不变；唯一增加的是 PKG-VDELIV-052 的独立 `sealed_context` 维度，它 MUST NOT 改变任何其他维度。本章 MUST NOT 依据文件布局推断而套用于此类树。

## 2. 标识与识别

标识：

| 项 | 值 |
|---|---|
| Profile | `orbifabric.package.profile.version-delivery.v1` |
| Capability | `orbifabric.package.capability.version-delivery.v1` |
| Extension namespace | `orbifabric.package.version-delivery` |

`PKG-VDELIV-010`：单版本表示的 `format.json` 中，`profiles` MUST 恰为 `["orbifabric.package.profile.version-delivery.v1"]`；`required_capabilities` MUST 包含 `orbifabric.package.capability.version-delivery.v1`，以及目标 `version.json` 中冻结的全部 required capability（PKG-CONTRACT-006/020）；`extensions` MUST 包含 `{"namespace":"orbifabric.package.version-delivery","required_capability":"orbifabric.package.capability.version-delivery.v1"}`，且该命名空间不得有其他声明。随附 VersionSignature 文件时，version-signature capability MUST 在 required 或 optional 中声明。排序、唯一与不重叠沿用 PKG-CONTRACT-005。缺少冻结的 required capability、随附 VersionSignature 却未声明 version-signature capability、或该命名空间有第二个声明，MUST 得到 structure=INVALID 与 INVALID_REPRESENTATION。

`PKG-VDELIV-011`：Reader MUST 先读 `format.json`（PKG-CONTRACT-005）。若 `required_capabilities` 含本章能力：支持该能力的 Reader 以本章规则取代完整历史规则；不支持的 Reader MUST 报告 recognition=UNSUPPORTED 与 UNKNOWN_REQUIRED_CAPABILITY，并且 MUST NOT 把输入展示为损坏、Complete Package 或某已知 Package 的旧 Version。

`PKG-VDELIV-012`：`format.json` 中 complete.v1 与 version-delivery.v1 两个 profile 互斥。同时声明两者、只声明 version-delivery profile 而缺少能力或扩展声明、只声明能力而缺少该 profile、或把该命名空间绑定到其他能力，MUST 得到 structure=INVALID 与 INVALID_REPRESENTATION，且 representation=NOT_CHECKED、history_completeness=INVALID。目标 `version.json` 中冻结的 `profiles`（例如 complete.v1）是提交时事实，不受此互斥约束。

`PKG-VDELIV-013`：降级与剥离 MUST NOT 得到“精确交付成功”。若删去能力、profile 或声明中的一部分，而其余部分或 `extensions/orbifabric.package.version-delivery/` 仍保留，声明与路径不再对应（PKG-CONTRACT-005）：支持本章的 Reader MUST 报告 structure=INVALID 与 INVALID_REPRESENTATION。若全部删去，则按 Core/Complete 规则如实评估：父版本缺失为 MISSING_PARENT，对象库缺席或为空为 MISSING_OBJECT/NOT_FULL。若有人为根目标（ordinal 1）重新物化对象与便携记忆，则是重新打包出一个真实的单 Version Package，可能为 FULL；这不是伪造，但按 PKG-CONTRACT-018 它不证明不存在后续 Version，Host MUST NOT 把它展示为源 Package 的当前完整状态。对未声明本能力的树，Reader MUST NOT 报告 representation=SINGLE_VERSION 或 version_payload=EXACT。

## 3. 精确目录

```text
<显示名>/
├── <目标 Version 的全部文件与空目录，与其 manifest 逐项对应>
└── .packtell/
    ├── format.json
    ├── package.json                       （原 Package 身份）
    ├── HEAD                                （目标 VersionID + LF）
    ├── versions/<target_version_id>/{version.json, manifest.json}
    ├── verification/versions/<target_version_id>/<signature_id>.json   （可选：既有 VersionSignature）
    └── extensions/orbifabric.package.version-delivery/
        ├── representation.json
        ├── attachment.json                 （可选：未签名的交付附加信息）
        └── signatures/<signature_id>.json  （表示签名）
```

`PKG-VDELIV-020`：`.packtell/` 下只 MAY 出现上图所列路径。HEAD MUST 按 PKG-CONTRACT-003 为已提交 VersionID：字节格式错误为 INVALID_HEAD，格式正确的 `unborn` 为 structure=INVALID 与 INVALID_REPRESENTATION；`versions/` MUST 恰含一个目录，即 HEAD 所指目录，且其中恰为 `version.json` 与 `manifest.json`；`verification/` MUST 只含目标的 `versions/<target_version_id>/<signature_id>.json` VersionSignature envelope；扩展命名空间 MUST 含 `representation.json`，并 MAY 含 `attachment.json` 与 `signatures/<signature_id>.json` 文件，此外不得有其他内容。

`PKG-VDELIV-021`：`objects/` MUST 缺席，或只含目录而无任何 regular file。`metadata/`、`history/` 与 `evidence/` MUST 缺席：v1 单版本表示不交付当前 Working 状态记忆、便携历史或内嵌交付证据。v1 中 `orbifabric.package.version-delivery` 以外的扩展命名空间 MUST 缺席。违反本条或上一条 MUST 得到 structure=INVALID 与 INVALID_REPRESENTATION。

`PKG-VDELIV-022`：目标的 `parent_version_id` 与 `ordinal` MUST 保持原值；非 null 的 parent 是范围外的外部祖先。在本能力下，PKG-CONTRACT-004 的覆盖要求替换为“恰好一个 Version，且等于 HEAD”：Reader MUST NOT 因祖先缺席而报告 MISSING_PARENT 或 NON_LINEAR_HISTORY，并且 MUST NOT 对祖先的存在、内容、顺序、签名或完整性作任何断言。其余 Version 与 manifest 字段规则（PKG-CONTRACT-004/006/007，包括 parent 为 null 当且仅当 `ordinal`=1）仍适用于目标。

`PKG-VDELIV-023`：根目录正文（根级 `.packtell/` 以外的全部内容）是内容载体，MUST 与目标 manifest 逐项相等：派生路径集合相同、每个路径的种类相同、包括空目录在内的每个目录、每个文件的 ContentID=H(原始字节) 与大小。缺失、被改动或额外的文件或目录 MUST 得到 version_payload=MISMATCH 与 VERSION_PAYLOAD_MISMATCH。根以下子目录中的 `.packtell` 是普通正文，与其他条目一样比较。权限、mtime 与 owner 不参与比较。Reader MUST NOT 以网络、缓存或其他 Package 的字节替代缺失正文。

`PKG-VDELIV-024`：路径安全与容器规则不变：PKG-CONTRACT-016（NFC/case-fold 冲突、禁用名称、仅 regular file 与目录）与 PKG-CONTRACT-017（单一 wrapper 目录或无 wrapper 根、重复、越界、CRC/大小与资源限制）MUST 在任何正文比较之前对整棵树（含 control 与 extension 路径）执行。ZIP 摘要 MUST NOT 存入表示内部；最终产物摘要属于传输回执（PKG-CODEC-003）。

## 4. 表示描述

`extensions/orbifabric.package.version-delivery/representation.json` 使用 Schema `orbifabric.package.version-delivery.v1`（封闭对象）：

| 字段 | 含义 |
|---|---|
| `schema` | 常量 `orbifabric.package.version-delivery.v1` |
| `representation_id` | 本次交付产物的 UUIDv7 身份 |
| `scope` | 常量 `single_version` |
| `package_id`、`package_version_id` | 目标 Package 与 Version |
| `version_subject_digest` | 目标 VersionSubjectV2 摘要 |
| `manifest_digest`、`content_commitment` | 按 PKG-CONTRACT-010/011 重算的目标值 |
| `payload_carrier` | 常量 `root_payload` |
| `version_signature_ids` | 随附 VersionSignature 的 ID，排序，可为空 |
| `created_at` | UTC 六位微秒 `+00:00` 时间 |

`PKG-VDELIV-030`：`representation.json` MUST 通过 `version-delivery.v1.schema.json` 校验。`representation_id` 是每次构建描述（PKG-VDELIV-080）时新分配的 UUIDv7；MUST NOT 复用于不同的描述内容，且 MUST NOT 用作 Package 或 Version 身份。只改写 `attachment.json` 而沿用已签名描述的产物仍是同一表示（PKG-VDELIV-040）。`created_at` 是表示创建事实，不是可信第三方时间。

`PKG-VDELIV-031`：Reader MUST 将描述与树交叉核对：`package_id` 等于 `package.json`、`version.json` 与 `manifest.json`；`package_version_id` 等于 HEAD、Version 目录、`version.json` 与 `manifest.json`；`version_subject_digest`、`manifest_digest` 与 `content_commitment` 等于由随附 `package.json`、`version.json`、`manifest.json` 重算的值（PKG-CONTRACT-010/011）；`version_signature_ids` 恰等于 `verification/versions/<target_version_id>/` 下签名 ID 的排序集合。任何不一致 MUST 得到 structure=INVALID 与 REPRESENTATION_BINDING_MISMATCH。`attachment.json` 不是描述的输入：它的存在、缺席或内容都不参与本条核对，也不进入表示摘要（PKG-VDELIV-040）。由于 `version_signature_ids` 受表示摘要绑定，已列出却缺失、或存在却未列出的 VersionSignature 是对交付产物的篡改，MUST NOT 被接受为精确交付。绑定失败时，树中没有 VersionSignature envelope 则 `signature` 为 ABSENT，否则为 NOT_CHECKED，绝不声称有效。合法地不随附 VersionSignature 的生产者写入空的 `version_signature_ids`。

`PKG-VDELIV-032`：表示摘要 MUST 为 `representation_digest` = H(ASCII `orbifabric.package.version-delivery.v1` + LF + J(representation))，J 与 H 按 PKG-CONTRACT-009 定义。它对解析后的描述计算，绝不对文件排版计算。

## 5. 交付附加信息（不签名）

`PKG-VDELIV-040`：可选的 `attachment.json` 是本次交付的**未签名附加信息**，使用 Schema `orbifabric.package.version-delivery-attachment.v1`（封闭对象：`schema`、UUIDv7 `attachment_id`、`created_at`，以及可选的 UUIDv7 `delivery_id`、字符串 `title`、`message`、`recipient_label`、`purpose` 与对象 `sender_profile`）。`delivery_id` 是 Host 为这次交付分配的交付记录身份；`sender_profile` 是发件人公开主页的引用，恰含 `profile_id`（该主页稳定的 UUIDv7 身份）、`address`（该主页的绝对 `https` 地址，不含 userinfo、query 与 fragment）与 `version_name`（Host 给所引用主页版本的 1–64 字符名称），不复制主页内容。`attachment.json` 不是描述的输入，也不在任何表示签名或 VersionSignature 的范围内（PKG-VDELIV-064）：任何持有产物的人都能增加、修改或删除它而不使签名失效。因此 Host MUST 将其标为未签名的交付附加信息，MUST NOT 把它展示为冻结 Version、其冻结上下文或任何签名所覆盖的内容，并且 MUST NOT 仅凭其中的 `delivery_id` 或 `sender_profile` 把产物归属于某个发件人、主页或交付；只有与 Host 自己的记录核对一致后，Host 才 MAY 把这些引用显示为已核实；在此之前，Host MUST NOT 把 `sender_profile` 呈现为发件人身份，也 MUST NOT 把附加信息与签名或身份结论并列显示而使其看似受签名覆盖。其中 MUST NOT 含凭据、token、私钥、签名 URL、绝对本地路径、数据库内部行 ID（PKG-CONTRACT-014）、提取码、交付链接或其令牌，或任何接收方联系方式（例如邮箱或电话）；`recipient_label` 只是显示标签。Writer MAY 对已签名的表示只改写 `attachment.json` 而得到新的产物：表示摘要与签名不变，产物摘要改变（PKG-CODEC-003）。

`PKG-VDELIV-041`：同一表示要交给多位接收方时，`attachment.json` SHOULD NOT 含 `recipient_label` 与 `purpose`；接收方之间的差异由 Host 交付记录承担。Host MUST NOT 为了区分接收方而改写已发布产物的任何字节（包括 `attachment.json`）或重新签名。

## 6. Version 的冻结上下文

`PKG-VDELIV-050`：冻结新 Version 时，Writer MAY 在 `version.json` 的 `sealed_metadata.extensions["orbifabric.package.sealed-context"]` 中使用 Schema `orbifabric.package.sealed-context.v1`（封闭对象：`schema`、`notes`、`tags`、`references`）记录冻结上下文。由于位于 `version.json` 内，它进入 `version_digest`、VersionSubject 与每个 VersionSignature，无需新签名域或第三个 Version 文件。它独立于本能力，也 MAY 出现在 Complete Package 中；不解释它的 Reader 将其作为允许的开放对象保留（PKG-CONTRACT-001/019）。该键下 `schema` 不是 v1 常量的值（例如未来的 v2）MUST 按原字节保留并报告 sealed_context=NOT_CHECKED；在两种表示中都绝不构成失败。

`PKG-VDELIV-051`：冻结上下文内容 MUST 遵守以下规则。`notes` 是冻结时便携备注（notes.v1 语义）未删除部分的当前投影；Host 私有、仅本机或其他非便携备注 MUST NOT 写入。每项含 `note_id`、`target`{`kind`: package|file|folder|version, `id`, `scope`: internal|external} 与 `body`，按 `note_id` 排序且唯一。internal 目标 MUST 在被冻结的 Version 内解析：package 目标等于本 Package ID，version 目标等于本 Version ID，file 或 folder 目标是本 Version manifest 中同种类的条目。external 目标 MUST NOT 在被冻结的 Version 内解析（例如已删除文件、更早的 Version 或其他 Package）；它作为外部事实记录，Reader MUST NOT 对该目标的存在、种类或内容作任何断言。Writer MUST 通过标为 external 来保留关于范围外目标的便携备注，而不是丢弃或改指目标。`tags` 是当前标签集合：非空 NFC 字符串、无首尾空白、唯一并按 UTF-8 字节排序。`references` 列出本 Version 需要的来源/派生引用（`kind` 为 copied_from|derived_from|reuses|supersedes、`package_id`、可选 `package_version_id`、`scope`），唯一并按 J(item) 的 UTF-8 字节排序；仅当 `package_id` 等于本 Package 且 `package_version_id` 缺席或等于本 Version 时 `scope` 为 `internal`，否则为 `external`。因此范围外 Version 与其他 Package 一律为外部引用。不得包含 PKG-CONTRACT-014 所列任何秘密。

`PKG-VDELIV-052`：没有该扩展的 Version 视为无冻结上下文。Writer MUST NOT 从当前数据库向既有 Version 倒填；需要附加的当前说明放入 `attachment.json`。解释冻结上下文的 Reader MUST 按 Schema 与 PKG-VDELIV-051 校验每个 v1 值，并报告独立的 `sealed_context` 维度：没有 Version 携带时为 ABSENT；任一 v1 值失败时为 INVALID（并报告 INVALID_METADATA）；否则任一值 schema 未知时为 NOT_CHECKED；否则为 VALID；逐 Version 结果保留。非法值 MUST NOT 被展示为冻结上下文。在完整历史 Package 中，该维度及其 reason code MUST NOT 改变任何其他维度。在单版本表示中，INVALID 的冻结上下文使表示失败：structure=INVALID 与 INVALID_METADATA，在命名空间文档 Schema 之后、描述绑定之前评估。

## 7. 表示签名

`PKG-VDELIV-060`：表示签名是存放于 `extensions/orbifabric.package.version-delivery/signatures/<signature_id>.json`、Schema 为 `orbifabric.package.version-delivery-signature.v1` 的 envelope E，字段与 VersionSignatureV2 平行：`schema`、`signature_id`、`representation_id`、`package_id`、`package_version_id`、`representation_digest`、`signer_type`、`key_id`、`algorithm`=`ed25519`、`public_key`、`fingerprint`、`signed_at`、可选 `official`、`signature`。签名输入 MUST 为 ASCII `orbifabric.package.version-delivery-signature.v1` + LF + J(E 删除 `signature` 字段)。Verifier MUST 由 `representation.json` 重算 `representation_digest`，将 `signature_id` 与文件名、`representation_id`/`package_id`/`package_version_id` 与描述交叉核对，并适用 PKG-CONTRACT-012/022 的密钥、base64url、fingerprint、signer_type/official 与 RFC 8032 规则。失败时为 representation_signature=INVALID 与 BAD_SIGNATURE。

注：`official.profile_id` 是 OrbiFabric 官方签名策略配置的标识（例如 `packtell-cloud-production`），与公开主页及 `sender_profile.profile_id` 无关。公开主页与签名的绑定只存在于 Host 记录；产物内只有 `attachment.json` 中不签名的主页引用（PKG-VDELIV-040）。

`PKG-VDELIV-061`：表示签名与 VersionSignature 是分离的信任对象，各有独立的签名者维度。随附的 VersionSignature 保持原字节，只按 PKG-CONTRACT-012 在 `signature` 维度验证，`identity` 只报告 VersionSignature 签名者。表示签名者在独立的 `representation_identity` 维度按 PKG-CONTRACT-021 规则报告：没有表示签名为 UNKNOWN；仅当有效表示签名匹配绑定于表示签名用途的 Host 信任规则且无无效签名时为 TRUSTED；否则为 UNTRUSTED。实现 MUST NOT 声称 VersionSignature 覆盖描述或根目录正文布局，也不得声称表示签名可替代 VersionSignature，或任何签名覆盖 `attachment.json`。受信任的 VersionSignature 签名者（即使使用相同密钥）MUST NOT 使表示或其描述变为可信或归属于该签名者；描述只归属于表示签名者，`attachment.json` 不归属于任何签名者（PKG-VDELIV-040）。目标 Version 未签名时 MUST 报告 signature=ABSENT；MUST NOT 伪造 VersionSignature。

`PKG-VDELIV-062`：`delivery.v1` 的签名引用规则不变：其 `signature_ids` MUST 引用 VersionSignature（PKG-CONTRACT-015），且 MUST NOT 含表示签名 ID。v1 单版本表示不内嵌 `delivery.json`。由于表示签名不在 `representation_digest` 之内，Host 交付记录 MUST 记录 `representation_id`、`representation_digest`、表示签名 ID 与最终产物摘要（PKG-CODEC-003）；接收方 Host MUST 把 representation_signature=ABSENT 的产物显示为未签名副本。

注：一个表示（及其产物）可以被 Host 的多次交付以及每次交付的多位接收方引用；交付、接收方、链接与提取码都是 Host 记录，不进入表示，也不改变表示摘要。Host 为这些交付签发的回执使用第 8.1 节的主体，按接收方区分的是 `recipient_ref`，而不是表示或产物。

`PKG-VDELIV-063`：本地表示签名 MUST 能使用专用本地 Ed25519 package-signing key 离线完成（PKG-SIGN-030/033），私钥 MUST NOT 进入产物。OrbiFabric 官方签名是独立联网路径，客户端按 PKG-SIGN-034 验证其响应。选定签名者后失败 MUST NOT 静默回退到其他签名者（PKG-SIGN-032）；不要求双签。正式单版本交付要求至少一个 VALID 表示签名；representation_signature=ABSENT 或 INVALID 的产物 MUST NOT 被展示为已签名或正式交付。

`PKG-VDELIV-064`：绑定链为：表示签名 → `representation_digest` →｛精确 Package/Version ID、覆盖含冻结上下文的 `version.json`、manifest 与内容承诺的 `version_subject_digest`、范围与载体常量｝→ 根目录正文逐项比对。因此修改表示类型、目标 Version、parent/ordinal、manifest、正文或冻结上下文，必然使至少一项核对失败，实现 MUST 报告该失败而不是接受产物。`attachment.json` 不在这条绑定链上，也不在任何签名的范围内：增加、修改或删除它既不改变表示摘要，也不使任何签名失效，其结果只在 `attachment` 维度报告（PKG-VDELIV-073）。

## 8. 验证结果

在 PKG-CONTRACT-018 的维度之外新增：

| 维度 | 取值 | 含义 |
|---|---|---|
| `representation` | `COMPLETE_PACKAGE` / `SINGLE_VERSION` / `NOT_CHECKED` | 输入被解释的范围 |
| `version_payload` | `EXACT` / `MISMATCH` / `NOT_CHECKED` | 根目录正文与目标 manifest 的比对 |
| `representation_signature` | `VALID` / `INVALID` / `ABSENT` / `NOT_CHECKED` | 表示签名汇总 |
| `representation_identity` | `TRUSTED` / `UNTRUSTED` / `UNKNOWN` | 仅表示签名者的信任；`identity` 仍只针对 VersionSignature |
| `sealed_context` | `VALID` / `INVALID` / `ABSENT` / `NOT_CHECKED` | 所含 Version 的冻结上下文（PKG-VDELIV-052） |
| `attachment` | `PRESENT_UNSIGNED` / `ABSENT` / `INVALID` / `NOT_CHECKED` | 未签名的交付附加信息（PKG-VDELIV-073） |

`PKG-VDELIV-070`：对识别为单版本表示的输入，Verifier MUST 报告 representation=SINGLE_VERSION 与 history_completeness=NOT_APPLICABLE，且 MUST NOT 报告 history_completeness=FULL。committed_integrity 只针对目标：每个 manifest 文件都在其派生路径存在且 ContentID 与大小相符为 VALID；任一此类文件字节错误为 INVALID；有文件缺失而无字节错误为 UNAVAILABLE；额外条目不改变 committed_integrity，但使 version_payload=MISMATCH。working_state MUST 为 NOT_CHECKED（树无法安全读取时为 UNREADABLE），且 MUST NOT 为 CLEAN 或 DIRTY，因为正文比对以 version_payload 报告。`signature`/`identity` 继续报告 VersionSignature；representation_signature 按 PKG-CONTRACT-021 汇总（无为 ABSENT，全部有效为 VALID，任一无效为 INVALID），representation_identity 按 PKG-VDELIV-061；sealed_context 按 PKG-VDELIV-052；attachment 按 PKG-VDELIV-073。v1 中 evidence 为 ABSENT。

`PKG-VDELIV-071`：对其他已识别输入，声明支持本章的 Verifier MUST 报告 representation=COMPLETE_PACKAGE、version_payload=NOT_CHECKED、representation_signature=NOT_CHECKED、attachment=NOT_CHECKED 与 representation_identity=UNKNOWN，按 PKG-VDELIV-052 报告 sealed_context（structure 为 INVALID 时为 NOT_CHECKED），其余维度与本章之前完全相同。矛盾声明按 PKG-VDELIV-012 处理。

`PKG-VDELIV-072`：评估顺序扩展 PKG-CONTRACT-021：不安全路径与归档（不安全归档在确立表示之前即停止）；不支持的 required capability；声明与 HEAD（PKG-VDELIV-010/012/013/020）；精确目录；描述与表示签名两类命名空间文档的 Schema（INVALID_SCHEMA、INVALID_REPRESENTATION）；冻结上下文（INVALID_METADATA）；描述绑定（REPRESENTATION_BINDING_MISMATCH）；附加信息（独立维度，INVALID_ATTACHMENT，PKG-VDELIV-073）；正文与内容（VERSION_PAYLOAD_MISMATCH）；随后 VersionSignature 与表示签名。structure 为 INVALID 时，正文、内容、签名与附加信息维度为 NOT_CHECKED（签名者身份为 UNKNOWN），且 MUST NOT 被报告为成功。只有 recognition=RECOGNIZED、structure=VALID、representation=SINGLE_VERSION、committed_integrity=VALID、version_payload=EXACT 且除 `attachment` 外无任何维度为 INVALID 时，才接受为精确单版本交付；正式交付另需 representation_signature=VALID。

`PKG-VDELIV-073`：该扩展命名空间由其能力强制要求，因此其中文档不是可忽略的未知 optional 扩展。`representation.json` 或表示签名的 `schema` 值不是 v1 常量，或以其他方式未通过其 Schema 时，MUST 得到 structure=INVALID 与 INVALID_SCHEMA、INVALID_REPRESENTATION，且 MUST NOT 被忽略。`attachment.json` 不签名，Verifier MUST 在独立的 `attachment` 维度单独报告它：文件缺席为 ABSENT；能按 PKG-CONTRACT-009 解析、`schema` 为 v1 常量并通过其 Schema 为 PRESENT_UNSIGNED；否则为 INVALID 并报告 INVALID_ATTACHMENT。INVALID 只影响本维度：它 MUST NOT 改变 structure、内容、签名或任何其他维度，也不改变 PKG-VDELIV-072 的精确或正式交付结论；reason_codes 中的 INVALID_ATTACHMENT（以及因此不再出现的 OK）只描述本维度，实现 MUST NOT 据此拒绝或降级产物；Host MUST NOT 展示 INVALID 附加信息的内容。PRESENT_UNSIGNED 只表示格式合法，不表示内容真实或来自签名者（PKG-VDELIV-040）。structure 为 INVALID 或输入不是单版本表示时，attachment 为 NOT_CHECKED。未来不兼容的表示使用新的能力与 profile，而不是在 v1 下使用新的 schema 值。

### 8.1 单版本交付回执

Host 为单版本表示的交付签发回执（PKG-DELIVERY-020）时，使用 evidence-envelope.v1 的 kind `version_delivery_receipt` 与 Schema `orbifabric.package.version-delivery-receipt-subject.v1`（封闭对象，字段全部必填）：

| 字段 | 含义 |
|---|---|
| `schema` | 常量 `orbifabric.package.version-delivery-receipt-subject.v1` |
| `evidence_id` | 本回执的 UUIDv7 |
| `package_id`、`package_version_id` | 与表示描述一致 |
| `representation_id`、`representation_digest` | 被回执的表示（PKG-VDELIV-030、032） |
| `artifact_digest` | 接收方实际取得的产物字节的 H(原始字节)（PKG-CODEC-003） |
| `issuer` | 签发方的非空名称；OrbiFabric Cloud 为 `OrbiFabric` |
| `delivery_ref` | Host 交付记录的不透明引用 |
| `recipient_ref` | Host 接收方记录的不透明引用 |
| `created_at`、`observed_at` | 回执创建时间与 Host 观察到 outcome 的时间，UTC 六位微秒 `+00:00` |
| `outcome` | `received` / `verified` / `rejected` |

规范字节：主体摘要 `subject_digest` = H(ASCII `orbifabric.package.version-delivery-receipt-subject.v1` + LF + J(subject))；签名输入 = ASCII `orbifabric.package.evidence-envelope.v1` + LF + J(envelope 删除 `signature`)；J、H 与 Ed25519 规则同 PKG-CONTRACT-009/012/015/022。[vectors/version-delivery.v1.json](../../vectors/version-delivery.v1.json) 的 `receipt_golden` 给出主体的 canonical 字节与签名输入。

结果维度（只用于回执验证，不加入 PKG-CONTRACT-018 的 Package 验证结果）：

| 维度 | 取值 | 含义 |
|---|---|---|
| `receipt` | `VALID` / `INVALID` | envelope、kind、主体 Schema、主体摘要与 Ed25519 签名 |
| `receipt_representation` | `MATCH` / `MISMATCH` / `NOT_CHECKED` | 回执的表示与所持产物中的表示是否一致 |
| `receipt_artifact` | `MATCH` / `MISMATCH` / `NOT_CHECKED` | `artifact_digest` 与所持产物字节是否一致 |

`PKG-VDELIV-065`：单版本表示的交付回执 MUST 使用 kind `version_delivery_receipt` 与 version-delivery-receipt-subject.v1，MUST NOT 使用 `delivery_receipt` 与 delivery-receipt-subject.v1：后者绑定的 `delivery_digest` 由 delivery.json 计算（PKG-CONTRACT-015），而单版本表示不内嵌 delivery.json。`delivery_ref` 与 `recipient_ref` 是 Host 的不透明引用（1–128 个 ASCII 字母、数字、`.`、`_`、`:` 或 `-`，以字母或数字开头），MUST NOT 含邮箱、姓名、链接令牌、提取码或其他 PKG-CONTRACT-014 所列秘密。回执签发密钥 MUST 绑定交付回执用途（PKG-CONTRACT-015）；该用途同时覆盖 `delivery_receipt`，两者由签名输入中的 kind 与主体 Schema 区分，不能互相冒充；表示签名者或 VersionSignature 签名者不因此成为回执签发方。回执是产物以外的独立证据对象（PKG-DELIVERY-012），`version_delivery_receipt` MUST NOT 内嵌于任何 Package：Complete Package 的 `evidence/objects/` 中出现该 kind 时，Reader MUST 报告 evidence=INVALID 与 INVALID_EVIDENCE；v1 单版本表示本就没有 `evidence/`（PKG-VDELIV-021）。

`PKG-VDELIV-066`：Verifier 先校验 envelope Schema、kind 与主体 Schema、主体摘要和 Ed25519 签名：kind 或主体 Schema 不符（包括单版本表示配 delivery-receipt-subject.v1）为 receipt=INVALID 与 INVALID_EVIDENCE；签名、密钥或 fingerprint 失败为 receipt=INVALID 与 BAD_SIGNATURE；receipt=INVALID 时另两项为 NOT_CHECKED。持有产物时，Verifier MUST 由其中的 `representation.json` 重算 `representation_digest`（PKG-VDELIV-032），并将它与 `representation_id`、`package_id`、`package_version_id` 同主体比对：全部一致为 receipt_representation=MATCH，否则为 MISMATCH 与 RECEIPT_REPRESENTATION_MISMATCH；产物不能按 PKG-CONTRACT-016/017 安全读取，或其中没有通过 Schema 的 `representation.json` 时，同样为 MISMATCH 与 RECEIPT_REPRESENTATION_MISMATCH。持有产物的原始字节时，Verifier MUST 计算其 H 并与 `artifact_digest` 比对：一致为 receipt_artifact=MATCH，否则为 MISMATCH 与 RECEIPT_ARTIFACT_MISMATCH；只持有解开后的树而没有原始字节时，receipt_artifact 为 NOT_CHECKED。不持有产物时只能报告回执签名有效，MUST NOT 声称回执证明了某份文件。MATCH 只说明回执指向这个表示或这些字节；产物本身是否为精确或正式交付仍按 PKG-VDELIV-072 单独验证。表示一致而产物摘要不同是允许的结果（同一表示的另一种 ZIP 写法或改写了 `attachment.json`，PKG-VDELIV-081），此时回执证明表示，而不证明手中这份产物的字节。多位接收方的回执 `representation_digest` 与 `artifact_digest` 相同、`recipient_ref` 不同，这是预期结果，不是冲突。回执签发方是否受信由 Host 按 PKG-CONTRACT-015/021 的用途信任规则单独判断。

## 9. Writer

`PKG-VDELIV-080`：Writer MUST 只从已提交且已验证的目标 Version 构建表示：以解析值不变的方式复制 `package.json`、`version.json`、`manifest.json` 与所选 VersionSignature（SHOULD 复制原字节），从已验证的已提交字节物化根目录正文并在发布前重新计算哈希（PKG-CONTENT-032），分配新的 `representation_id`，计算描述，然后签名。它 MUST 对整棵树做 preflight（PKG-CONTRACT-016），在目标外 staging 并以不覆盖方式发布（PKG-CONTRACT-017），且 MUST NOT 把未完成的产物作为完成品发布。

`PKG-VDELIV-081`：ZIP 输出不变地遵循 PKG-CONTRACT-017，使用单一顶层显示目录；正文中的显式空目录 MUST 保留。条目顺序、压缩级别、mtime、权限与 `attachment.json` 不改变描述、表示摘要或 VersionSubject，最多改变产物摘要。

## 10. 兼容矩阵（资料性）

| 读者 \ 产物 | 既有完整包 | 含冻结上下文的新完整包 | 单版本表示 |
|---|---|---|---|
| 不支持本能力的读者 | 不变 | 可读；sealed-context 命名空间作为开放对象保留 | UNKNOWN_REQUIRED_CAPABILITY / UNSUPPORTED；既不是损坏也不是完整包 |
| 支持本能力的读者 | 不变，representation=COMPLETE_PACKAGE | 读取并展示冻结上下文 | 按本章验证，representation=SINGLE_VERSION |

一致性用例：[conformance manifest](../../conformance/manifest.v2.json) 中 Version Delivery Verifier 级别的 `vd-*` fixtures 与 Version Delivery Receipt Verifier 级别的 `vd-receipt-*` 用例；Schema：[version-delivery.v1](../../schemas/version-delivery.v1.schema.json)、[version-delivery-signature.v1](../../schemas/version-delivery-signature.v1.schema.json)、[version-delivery-attachment.v1](../../schemas/version-delivery-attachment.v1.schema.json)、[version-delivery-receipt-subject.v1](../../schemas/version-delivery-receipt-subject.v1.schema.json)、[sealed-context.v1](../../schemas/sealed-context.v1.schema.json)；Profile：[version-delivery.v1](../../profiles/version-delivery.v1.json)；精确基础合同：[第 10 章](10-implementation-contracts.md)。
