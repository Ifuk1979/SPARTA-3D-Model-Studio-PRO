"""Russian and English localization dictionary for SPARTA 3D Model Studio PRO."""

from __future__ import annotations

_CURRENT_LANG = "zh"

STRINGS: dict[str, dict[str, str]] = {
    "app_title": {
        "zh": "SPARTA 3D Model Studio PRO — CS 1.6 / GoldSrc (CS-SPARTA.COM)",
        "en": "SPARTA 3D Model Studio PRO — CS 1.6 / GoldSrc (CS-SPARTA.COM)",
    },
    # Top toolbar buttons (Section 23)
    "btn_open": {"zh": '打开', "en": "Open"},
    "btn_new": {"zh": '创建', "en": "New"},
    "btn_save": {"zh": '保存', "en": "Save"},
    "btn_optimize": {"zh": '优化 Poly', "en": "Optimize Poly"},
    "btn_merge": {"zh": '合并 MDL', "en": "Merge MDL"},
    "btn_paint": {"zh": '上色', "en": "Paint"},
    "btn_team": {"zh": '创建 T/CT', "en": "Create T/CT"},
    "btn_text": {"zh": '文字', "en": "Add Text"},
    "btn_logo": {"zh": '标志', "en": "Add Logo"},
    "btn_hands": {"zh": '手臂/手套', "en": "Hands/Gloves"},
    "btn_anims": {"zh": '动画', "en": "Animations"},
    "btn_textures": {"zh": '贴图/UV', "en": "Textures/UV"},
    "btn_hitboxes": {"zh": '命中盒', "en": "Hitboxes"},
    "btn_validate": {"zh": '检查', "en": "Validate"},
    "btn_fix": {"zh": '修复', "en": "Fix"},
    "btn_compile": {"zh": '编译', "en": "Compile"},
    "btn_export": {"zh": '导出', "en": "Export"},
    "btn_undo": {"zh": '撤销', "en": "Undo"},
    "btn_redo": {"zh": '重试', "en": "Redo"},
    "btn_server_opt": {"zh": '服务器优化', "en": "Server Optimizer"},
    "btn_batch": {"zh": '批量处理', "en": "Batch Queue"},
    "btn_library": {"zh": '库', "en": "Library"},
    "btn_render": {"zh": '网站渲染', "en": "Site Render"},
    "btn_compare": {"zh": '比较', "en": "Compare"},
    "btn_vpw": {"zh": 'v_/p_/w_ 向导', "en": "v_/p_/w_ Wizard"},
    # Menus
    "menu_file": {"zh": '文件', "en": "File"},
    "menu_edit": {"zh": '编辑', "en": "Edit"},
    "menu_view": {"zh": '视图', "en": "View"},
    "menu_tools": {"zh": 'CS 1.6 工具', "en": "CS 1.6 Tools"},
    "menu_server": {"zh": '服务器与 AMXX', "en": "Server & AMXX"},
    "menu_settings": {"zh": '设置', "en": "Settings"},
    # Dock titles
    "dock_scene": {"zh": '模型与贴图', "en": "Model & Textures"},
    "dock_inspector": {"zh": '工具', "en": "Tools"},
    "dock_timeline": {"zh": '动画', "en": "Timeline"},
    # Tabs
    "tab_optimize": {"zh": "Poly", "en": "Poly"},
    "tab_merge": {"zh": '合并', "en": "Merge"},
    "tab_team": {"zh": "T / CT", "en": "T / CT"},
    "tab_decal": {"zh": '文字/Logo', "en": "Text/Logo"},
    "tab_paint": {"zh": '画笔/UV', "en": "Paint/UV"},
    "tab_geom": {"zh": '几何', "en": "Geometry"},
    "tab_rig": {"zh": '骨骼/命中盒', "en": "Rig/Hitbox"},
    "tab_cs16": {"zh": "CS 1.6", "en": "CS 1.6"},
    "tab_valid": {"zh": '验证器', "en": "Validator"},
    "tab_qc": {"zh": "QC / AMXX", "en": "QC / AMXX"},
}


def set_language(lang: str) -> None:
    global _CURRENT_LANG
    _CURRENT_LANG = "en" if lang.lower().startswith("en") else "zh"


def get_language() -> str:
    return _CURRENT_LANG


def tr(key: str, default: str | None = None) -> str:
    entry = STRINGS.get(key)
    if entry:
        return entry.get(_CURRENT_LANG) or entry.get("zh") or entry.get("ru") or key
    return default if default is not None else key
