'Smart GoldSrc MDL Validator（「检查并修复模型」），带客户端兼容性配置。'

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sparta_studio.app_info import COMPATIBILITY_PROFILES
from sparta_studio.core.formats import detect_file_format
from sparta_studio.core.mdl_v10 import MdlModel, parse_mdl


@dataclass
class ValidationFinding:
    severity: str   # "error" | "warning" | "info"
    code: str
    message: str
    fixable: bool = False


@dataclass
class ValidationReport:
    profile_key: str
    profile_name: str
    passed: bool
    export_blocked: bool
    findings: list[ValidationFinding] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    @property
    def errors(self) -> list[ValidationFinding]:
        return [f for f in self.findings if f.severity == "error"]

    @property
    def warnings(self) -> list[ValidationFinding]:
        return [f for f in self.findings if f.severity == "warning"]

    @property
    def infos(self) -> list[ValidationFinding]:
        return [f for f in self.findings if f.severity == "info"]


def validate_mdl(mdl: MdlModel, profile_key: str = "steam_cs16") -> ValidationReport:
    """
    Validate a GoldSrc MDL v10 against selected client/compiler compatibility profile.
    Note: ReHLDS/ReGameDLL never enlarge Steam CS 1.6 client MDL rendering limits!
    """
    prof = COMPATIBILITY_PROFILES.get(profile_key, COMPATIBILITY_PROFILES["steam_cs16"])
    findings: list[ValidationFinding] = []

    def add(sev: str, code: str, msg: str, fixable: bool = False) -> None:
        findings.append(ValidationFinding(sev, code, msg, fixable))

    # 1. Binary & parser integrity issues
    if mdl.version != 10:
        add("error", "MDL_VERSION", f"不兼容的 MDL 版本： {mdl.version} （需要 v10）。")
    for iss in mdl.parse_issues:
        sev = "error" if ('边界' in iss or '损坏的' in iss or '缺少外部' in iss) else "warning"
        add(sev, "PARSE_INTEGRITY", iss, fixable=("length" in iss))

    # 2. Bones check
    n_bones = len(mdl.bones)
    if n_bones == 0:
        add("error", "NO_BONES", '模型不包含任何骨骼。')
    elif n_bones > prof["max_bones"]:
        add("error", "MAX_BONES", f"骨骼 {n_bones} > 上限 {prof['max_bones']} ({prof['name_ru']}).")
    for b in mdl.bones:
        if b.parent >= b.index or b.parent < -1:
            add("error", "BONE_CYCLE", f"骨骼 # 的父级无效{b.index} '{b.name}' (parent={b.parent}).")

    # 3. Bodyparts, submodels, vertices, triangles
    n_bp = len(mdl.bodyparts)
    if n_bp == 0:
        add("error", "NO_BODYPARTS", '模型不含任何 bodypart。')
    elif n_bp > prof["max_bodyparts"]:
        add("error", "MAX_BODYPARTS", f"Bodyparts {n_bp} > 上限 {prof['max_bodyparts']}.")

    max_v, max_v_name = mdl.max_submodel_vertices()
    tot_tris = mdl.total_triangles()
    for bp in mdl.bodyparts:
        if len(bp.submodels) > prof["max_submodels_per_part"]:
            add("error", "MAX_SUBMODELS", f"在 bodypart '{bp.name}' 个子模型 {len(bp.submodels)} > {prof['max_submodels_per_part']}.")
        for sm in bp.submodels:
            if sm.numverts > prof["max_verts_per_submodel"]:
                add(
                    "error",
                    "MAX_VERTS",
                    f"子模型 '{sm.name}': {sm.numverts} 个顶点（上限 {prof['max_verts_per_submodel']}). 需要 Poly 优化。",
                    fixable=True,
                )
            elif sm.numverts > int(prof["max_verts_per_submodel"] * 0.9):
                add("warning", "NEAR_MAX_VERTS", f"子模型 '{sm.name}' 接近顶点上限： {sm.numverts}/{prof['max_verts_per_submodel']}.")
            if sm.numtris > prof["max_tris_per_submodel"]:
                add(
                    "warning",
                    "HIGH_TRIS",
                    f"子模型 '{sm.name}': {sm.numtris} 个三角形（建议 <= {prof['max_tris_per_submodel']}).",
                    fixable=True,
                )
            for m in sm.meshes:
                if m.skinref < 0 or (mdl.numskinref > 0 and m.skinref >= mdl.numskinref):
                    add("error", "BAD_SKINREF", f"skinref= 不正确{m.skinref} 在 '{sm.name}'.")
                if len(m.vert_bones) > 0 and n_bones > 0 and int(m.vert_bones.max()) >= n_bones:
                    add("error", "BAD_VERTBONE", f"顶点的骨骼索引超出骨架范围，位于 '{sm.name}'.")

    # 4. Textures, dimensions, duplicates, memory
    n_tex = len(mdl.textures)
    if n_tex == 0:
        add("error", "NO_TEXTURES", '模型缺少贴图（且未找到 *T.mdl）。')
    elif n_tex > prof["max_textures"]:
        add("error", "MAX_TEXTURES", f"贴图 {n_tex} > 上限 {prof['max_textures']}.", fixable=True)

    seen_hashes: dict[str, str] = {}
    dup_count = 0
    for t in mdl.textures:
        if t.width % 8 != 0 or t.height % 8 != 0:
            add("warning", "TEX_ALIGN", f"贴图 '{t.name}' ({t.width}x{t.height}) 不是 8 px 的倍数。", fixable=True)
        if max(t.width, t.height) > prof["max_texture_dim"] or (t.width * t.height) > prof["max_texture_pixels"]:
            add(
                "warning",
                "TEX_OVERSIZE",
                f"贴图 '{t.name}' ({t.width}x{t.height}）超过 {prof['max_texture_dim']}x{prof['max_texture_dim']}.",
                fixable=True,
            )
        h = hashlib.sha256(t.indices + t.palette).hexdigest()
        if h in seen_hashes:
            dup_count += 1
        else:
            seen_hashes[h] = t.name
    if dup_count > 0:
        add("info", "DUP_TEXTURES", f"检测到重复贴图： {dup_count} （优化时可清除）。", fixable=True)

    # 5. Skin families consistency
    for fi, row in enumerate(mdl.skinfamilies):
        for tid in row:
            if tid >= n_tex:
                add("error", "BAD_SKINFAM_IDX", f"SkinFamily #{fi} 引用了不存在的贴图 #{tid}.")

    # 6. Sequences & events
    n_seq = len(mdl.sequences)
    if n_seq == 0:
        add("error", "NO_SEQUENCES", '模型中没有任何动画（$sequence）。')
    elif n_seq > prof["max_sequences"]:
        add("error", "MAX_SEQUENCES", f"动画数 {n_seq} > 上限 {prof['max_sequences']}.")
    for seq in mdl.sequences:
        if seq.fps <= 0:
            add("warning", "SEQ_FPS", f"动画 '{seq.label}' 的 FPS 无效={seq.fps}.", fixable=True)
        for ev in seq.events:
            if ev.frame < 0 or ev.frame >= seq.numframes:
                add("warning", "EV_FRAME", f"事件 {ev.event} 在 '{seq.label}' 在帧 {ev.frame}（总计 {seq.numframes}).")

    # 7. Hitboxes & attachments
    if len(mdl.hitboxes) > prof["max_hitboxes"]:
        add("warning", "MAX_HITBOXES", f"命中盒 {len(mdl.hitboxes)} > {prof['max_hitboxes']}.")
    for hb in mdl.hitboxes:
        if hb.bone < 0 or hb.bone >= n_bones:
            add("error", "BAD_HB_BONE", f"命中盒 #{hb.index} 绑定到不存在的骨骼 {hb.bone}.")
    if len(mdl.attachments) > prof["max_attachments"]:
        add("warning", "MAX_ATTACHMENTS", f"Attachments {len(mdl.attachments)} > CS 1.6 客户端限额 ({prof['max_attachments']}).")
    for att in mdl.attachments:
        if att.bone < 0 or att.bone >= n_bones:
            add("error", "BAD_ATT_BONE", f"Attachment '{att.name}' 绑定到不存在的骨骼 {att.bone}.")

    # 8. File size
    if mdl.file_size > prof["max_file_bytes_hard"]:
        add("error", "FILE_TOO_BIG", f"大小 {mdl.file_size / (1024 * 1024):.2f} MB 超过配置文件的硬阈值。", fixable=True)
    elif mdl.file_size > prof["max_file_bytes_warn"]:
        add("warning", "FILE_HEAVY", f"大小 {mdl.file_size / (1024 * 1024):.2f} MB > 2 MB（会增加 FastDL 下载时间，且可能无法用经典 studiomdl 编译）。", fixable=True)

    # Info summary
    add(
        "info",
        "SUMMARY",
        f"类型：{mdl.model_role()} | {tot_tris} tris，最大 {max_v} verts/submodel, {n_bones} 个骨骼，{n_tex} 张贴图（{mdl.texture_memory_bytes() // 1024} KB)，{n_seq} 个动画， {mdl.numskinfamilies} skin families.",
    )

    has_err = any(f.severity == "error" for f in findings)
    return ValidationReport(
        profile_key=profile_key,
        profile_name=prof["name_ru"],
        passed=not has_err,
        export_blocked=has_err,
        findings=findings,
        metrics={
            "file_size": mdl.file_size,
            "triangles": tot_tris,
            "vertices": mdl.total_vertices(),
            "max_submodel_vertices": max_v,
            "max_submodel_name": max_v_name,
            "bones": n_bones,
            "textures": n_tex,
            "texture_memory_bytes": mdl.texture_memory_bytes(),
            "sequences": n_seq,
            "hitboxes": len(mdl.hitboxes),
            "attachments": len(mdl.attachments),
            "bodyparts": n_bp,
            "skinfamilies": mdl.numskinfamilies,
            "duplicate_textures": dup_count,
        },
    )


def validate_file_path(path: str | Path, profile_key: str = "steam_cs16") -> ValidationReport:
    """Validate an arbitrary file path safely without crashing on corrupt or non-MDL files."""
    det = detect_file_format(path)
    prof = COMPATIBILITY_PROFILES.get(profile_key, COMPATIBILITY_PROFILES["steam_cs16"])
    if det.kind != "goldsrc_mdl":
        return ValidationReport(
            profile_key=profile_key,
            profile_name=prof["name_ru"],
            passed=False,
            export_blocked=True,
            findings=[ValidationFinding("error", "NOT_GOLDSRC_MDL", det.warning or det.description)],
        )
    try:
        mdl = parse_mdl(path, decode_animations=False)
        return validate_mdl(mdl, profile_key)
    except Exception as exc:
        return ValidationReport(
            profile_key=profile_key,
            profile_name=prof["name_ru"],
            passed=False,
            export_blocked=True,
            findings=[ValidationFinding("error", "CORRUPT_MDL", f"MDL 已损坏： {exc}")],
        )
