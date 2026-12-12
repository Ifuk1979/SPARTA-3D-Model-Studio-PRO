"""Main Qt 6 Window for SPARTA 3D Model Studio PRO (Sections 4–26)."""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import textwrap
import time
import traceback
import uuid
from pathlib import Path
from typing import Any

import numpy as np
import psutil
from PIL import Image

from sparta_studio.qt_compat import QAction, QtCore, QtGui, QtWidgets

QByteArray = QtCore.QByteArray
QSettings = QtCore.QSettings
QSize = QtCore.QSize
Qt = QtCore.Qt
QTimer = QtCore.QTimer
QColor = QtGui.QColor
QDragEnterEvent = QtGui.QDragEnterEvent
QDropEvent = QtGui.QDropEvent
QIcon = QtGui.QIcon
QImage = QtGui.QImage
QKeySequence = QtGui.QKeySequence
QPixmap = QtGui.QPixmap
QApplication = QtWidgets.QApplication
QCheckBox = QtWidgets.QCheckBox
QColorDialog = QtWidgets.QColorDialog
QComboBox = QtWidgets.QComboBox
QDockWidget = QtWidgets.QDockWidget
QDoubleSpinBox = QtWidgets.QDoubleSpinBox
QFileDialog = QtWidgets.QFileDialog
QFormLayout = QtWidgets.QFormLayout
QFrame = QtWidgets.QFrame
QGridLayout = QtWidgets.QGridLayout
QGroupBox = QtWidgets.QGroupBox
QHBoxLayout = QtWidgets.QHBoxLayout
QInputDialog = QtWidgets.QInputDialog
QLabel = QtWidgets.QLabel
QLineEdit = QtWidgets.QLineEdit
QListWidget = QtWidgets.QListWidget
QListWidgetItem = QtWidgets.QListWidgetItem
QMainWindow = QtWidgets.QMainWindow
QMenu = QtWidgets.QMenu
QMessageBox = QtWidgets.QMessageBox
QPlainTextEdit = QtWidgets.QPlainTextEdit
QProgressDialog = QtWidgets.QProgressDialog
QPushButton = QtWidgets.QPushButton
QScrollArea = QtWidgets.QScrollArea
QSlider = QtWidgets.QSlider
QSpinBox = QtWidgets.QSpinBox
QStackedWidget = QtWidgets.QStackedWidget
QStatusBar = QtWidgets.QStatusBar
QTabWidget = QtWidgets.QTabWidget
QToolBar = QtWidgets.QToolBar
QToolButton = QtWidgets.QToolButton
QTreeWidget = QtWidgets.QTreeWidget
QTreeWidgetItem = QtWidgets.QTreeWidgetItem
QVBoxLayout = QtWidgets.QVBoxLayout
QWidget = QtWidgets.QWidget

from sparta_studio.app_info import (
    APP_NAME,
    APP_VERSION,
    COMPATIBILITY_PROFILES,
    STUDIO_NF_ADDITIVE,
    STUDIO_NF_CHROME,
    STUDIO_NF_FLATSHADE,
    STUDIO_NF_FULLBRIGHT,
    STUDIO_NF_MASKED,
    discover_tools,
    error_log_path,
    open_folder_in_file_manager,
    safe_copy_atomic,
    sessions_dir,
)
from sparta_studio.core.cs16_wizards import replace_weapon_hands
from sparta_studio.core.formats import detect_file_format
from sparta_studio.core.geometry_ops import apply_geometry_edit_to_mdl, create_primitive_mdl, measure_smd
from sparta_studio.core.library_render import ModelLibraryIndex
from sparta_studio.core.mdl_v10 import MdlModel, decode_texture_flags, parse_mdl, patch_mdl_binary
from sparta_studio.core.merger import (
    analyze_merge_candidates,
    export_amxx_package,
    extract_submodel_to_standalone_mdl,
    merge_models,
)
from sparta_studio.core.model_io import export_mdl_to_format, export_texture_image, import_any_format_to_mdl, quantize_pil_to_goldsrc_bmp
from sparta_studio.core.paint_decal import (
    AD_TEXT_PRESETS,
    AVAILABLE_FONTS,
    TexturePaintCanvas,
    build_2d_uv_stamp_overlay,
    generate_3d_extruded_text_tris,
    generate_3d_hd_sticker_tris,
    prepare_logo_stamp_rgba,
    project_decal_onto_surface_3d,
    render_text_stamp_rgba,
)
from sparta_studio.core.poly_optimizer import OPTIMIZER_MODES, generate_lod_models, optimize_mdl_file
from sparta_studio.core.project_format import (
    SpartaProject,
    clear_crash_recovery,
    find_crash_recovery,
    load_project,
    save_project,
    write_autosave,
)
from sparta_studio.core.rig_anim_hitbox import (
    compare_hitboxes_with_cs16_reference,
    compute_cs16_attachment_preset,
    edit_mdl_sequence,
    edit_mdl_skeleton,
    update_hitboxes_or_attachments_qc,
    world_pos_to_bone_local,
    write_attachments_binary,
)
from sparta_studio.core.server_batch import export_server_directory_structure
from sparta_studio.core.smd_qc import (
    add_skin_family_to_qc_folder,
    add_submodel_to_qc_folder,
    compile_qc,
    decompile_mdl,
    extract_texrendermode_flags,
    list_qc_bodygroups_and_skins,
    parse_qc_reference_smds,
    parse_smd,
    sanitize_qc_for_goldsrc,
    write_smd,
)
from sparta_studio.core.team_recolor import (
    TEAM_PRESETS,
    auto_select_recolor_indices,
    classify_texture_region,
    export_team_dual,
    export_team_single_skinfamilies,
    recolor_texture,
)
from sparta_studio.core.texture_uv import (
    cleanup_and_dedup_mdl_textures,
    preview_texture_resize_and_quantize,
    render_uv_wireframe_png,
    transform_smd_uvs,
)
from sparta_studio.core.validator import validate_mdl
from sparta_studio.core.v13_tools import (
    MANNEQUIN_BONE_PRESETS,
    bake_accessory_on_player_bone,
    bake_viewmodel_origin_and_mirror,
    find_cs16_sound_file,
    find_reference_player_models,
    play_wav_async,
)
from sparta_studio.core.v16_tools import auto_lay_w_model_flat
from sparta_studio.core.v17_pack_editor import extract_submodel_binary
from sparta_studio.core.v18_auto_decal import (
    attach_hd_stickers_binary_mdl,
    detect_decal_model_role,
    estimate_auto_width_at_hit,
    find_auto_decal_zone,
)
from sparta_studio.core.v31_overlay_mesh import (
    OVERLAY_BRUSH_SWATCHES,
    OVERLAY_MATERIAL_PRESETS,
    OverlayLayerSpec,
    bake_overlay_layers_binary_mdl,
    build_live_gl_preview_for_layers,
    export_all_mdl_textures_png,
    export_overlay_png_kit,
    inspect_mdl_mesh_layers,
    isolate_color_to_overlay_rgba,
    load_png_into_overlay_rgba,
    paint_overlay_stroke,
    remove_mdl_mesh_layer_binary,
)
from sparta_studio.i18n import get_language, set_language, tr
from sparta_studio.theme import get_stylesheet
from sparta_studio.ui.dialogs import (
    QUICK_START_CATEGORIES,
    AmxxPluginGenDialog,
    BatchProcessorDialog,
    HitboxFairplayDialog,
    InspectAnimDialog,
    LibraryDialog,
    MaterialMasterDialog,
    MdlDiffInspectorDialog,
    MdlDoctorDialog,
    ModernPortWizardDialog,
    PaletteConverterDialog,
    QuickStartWizardDialog,
    RenderStudioDialog,
    SequenceEventsDialog,
    ServerOptimizerDialog,
    SkinPackManagerDialog,
    SprManagerDialog,
    UvEditorDialog,
    VpwWizardDialog,
    WadManagerDialog,
    WeaponSkinGeneratorDialog,
)
from sparta_studio.ui.gl_viewport import MAP_LIGHTING_PRESETS, GoldSrcGLViewport, RayHit
from sparta_studio.ui.icons import QUICK_ACTION_ICONS, get_icon, make_brand_badge_pixmap, make_color_dot_icon
from sparta_studio.ui.v30_dialogs import (
    AddExternalMeshLayerDialog,
    BspStudioDialog,
    CrosshairStudioDialog,
    OverlayPngFitDialog,
    ServerAuditorDialog,
    SkinKitbashDialog,
    SkyboxStudioDialog,
    SoundStudioDialog,
    SprayCreatorDialog,
)
from sparta_studio.ui.worker import StudioWorker


def _make_qpixmap_from_rgba(rgba: np.ndarray, size: int = 36) -> QPixmap:
    h, w = rgba.shape[:2]
    arr = np.ascontiguousarray(rgba, dtype=np.uint8)
    qimg = QImage(arr.data, w, h, w * 4, QImage.Format.Format_RGBA8888).copy()
    return QPixmap.fromImage(qimg).scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)


class SpartaMainWindow(QMainWindow):
    def __init__(self, initial_file: str | None = None) -> None:
        super().__init__()
        self.setAcceptDrops(True)
        self.resize(1280, 760)

        self.settings = QSettings("SPARTA", "SPARTA_3D_Model_Studio_PRO")
        self.theme_name = str(self.settings.value("theme", "dark"))
        self.ui_mode = str(self.settings.value("ui_mode", "simple"))
        if self.ui_mode not in ("simple", "pro"):
            self.ui_mode = "simple"
        set_language(str(self.settings.value("lang", "zh")))

        self.session_dir = sessions_dir() / time.strftime("ses_%Y%m%d_%H%M%S")
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self._step_id = 0

        self.mdl: MdlModel | None = None
        self.project = SpartaProject()
        self.undo_stack: list[Path] = []
        self.redo_stack: list[Path] = []
        self.paint_canvases: dict[int, TexturePaintCanvas] = {}
        self.selected_tex_idx: int = -1
        self.last_hit: RayHit | None = None
        self.merge_queue_paths: list[str] = []
        self.qc_file_path: Path | None = None
        self.hitbox_locked: bool = True
        self.library = ModelLibraryIndex()
        self._active_worker: StudioWorker | None = None
        self._busy_dlg: QProgressDialog | None = None
        self._paint_color = QColor(218, 36, 36, 235)
        self._decal_color = QColor(245, 197, 66, 255)
        self._decal_stroke_color = QColor(17, 17, 17, 255)
        self._decal_bg_color = QColor(14, 19, 29, 255)
        self._decal_border_color = QColor(245, 197, 66, 255)
        self._decal_logo_path = ""
        self._decal_source_mode = "text"  # "text" | "logo"
        self._decal_active_hit: RayHit | None = None
        self._decal_active_basis: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
        self._decal_preview_texs: set[int] = set()
        self._placed_decals: list[dict[str, Any]] = []
        self._decal_timer = QTimer(self)
        self._decal_timer.setSingleShot(True)
        self._decal_timer.timeout.connect(self._update_decal_live_preview)
        self._rc_color = QColor(217, 38, 38)
        self._rc_timer = QTimer(self)
        self._rc_timer.setSingleShot(True)
        self._rc_timer.timeout.connect(self._preview_recolor_live)
        # v3.1.0: Multi-Layer Overlay Meshes (Грим / Свечение / Плазма / Неон поверх модели)
        self._overlay_layers: list[OverlayLayerSpec] = []
        self._ovl_brush_color = QColor(0, 240, 255, 255)
        self._ovl_paint_tool = "brush"  # "brush" | "eraser"
        self._ovl_dark_test = False
        self._ovl_prev_light_key = "studio"
        self._ovl_preview_timer = QTimer(self)
        self._ovl_preview_timer.setSingleShot(True)
        self._ovl_preview_timer.timeout.connect(self._ovl_refresh_gl_preview)
        # v3.3.0: Live PNG Auto-Sync watcher (Ctrl+S in Photoshop / Paint.NET / GIMP -> instant 3D update!)
        self._ovl_watch_path: Path | None = None
        self._ovl_watch_tex_idx: int = -1
        self._ovl_watch_layer_id: str = ""
        self._ovl_watch_sig: tuple[int, int] = (0, 0)
        self._ovl_watch_timer = QTimer(self)
        self._ovl_watch_timer.timeout.connect(self._ovl_poll_watched_png)

        self._build_ui()
        self._apply_theme(self.theme_name)
        self._restore_workspace()
        self._apply_ui_mode(self.ui_mode, save=False)

        # Autosave timer every 2 minutes (Section 23/24)
        self._autosave_timer = QTimer(self)
        self._autosave_timer.timeout.connect(self._do_autosave)
        self._autosave_timer.start(120_000)

        self._log(f"{APP_NAME} v{APP_VERSION} 已启动。工具：{self._tools_summary()}")

        if initial_file and Path(initial_file).is_file():
            QTimer.singleShot(150, lambda: self.open_any_file(initial_file))
        else:
            QTimer.singleShot(250, self._check_crash_recovery)

    def _next_work(self, tag: str) -> Path:
        self._step_id += 1
        d = self.session_dir / f"{self._step_id:03d}_{tag}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _tools_summary(self) -> str:
        t = discover_tools()
        return f"studiomdl={'OK' if t['studiomdl'] else '否'} | mdldec={'OK' if t['mdldec'] else '否'} | Steam CS 1.6={'OK' if t['cs16_models'] else '否'}"

    def _log(self, text: str) -> None:
        stamp = time.strftime("%H:%M:%S")
        self.consoleLog.appendPlainText(f"[{stamp}] {text}")

    def _record_error(self, context: str, exc: Exception) -> Path | None:
        tb = traceback.format_exc()
        self._log(f"错误 ({context}): {exc}")
        try:
            log_p = error_log_path()
            log_p.parent.mkdir(parents=True, exist_ok=True)
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
            with log_p.open("a", encoding="utf-8", errors="replace") as f:
                f.write(f"\n=== [{stamp}] {context} ===\n{tb}\n")
            return log_p
        except Exception:
            return None

    # ------------------------------------------------------------------
    # Build UI Layout (Section 23)
    # ------------------------------------------------------------------

    def _build_welcome_hero(self) -> QWidget:
        """Sleek Obsidian Welcome Hero shown before any 3D model is loaded (auto-hides on open)."""
        hero = QFrame()
        hero.setProperty("panel", "hero")
        outer = QVBoxLayout(hero)
        outer.setContentsMargins(24, 18, 24, 18)
        outer.addStretch(1)

        container = QWidget()
        container.setObjectName("HeroInner")
        container.setMaximumWidth(660)
        container.setStyleSheet("#HeroInner { background: transparent; }")
        cl = QVBoxLayout(container)
        cl.setSpacing(14)
        cl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # Brand emblem + title
        emblem = QLabel()
        emblem.setPixmap(make_brand_badge_pixmap(54))
        emblem.setAlignment(Qt.AlignmentFlag.AlignCenter)
        emblem.setStyleSheet("background: transparent;")
        cl.addWidget(emblem)

        lbl_brand = QLabel(f"SPARTA 3D Model Studio  <span style='color:#F0BA49;'>PRO</span>")
        lbl_brand.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_brand.setStyleSheet("font-size: 21px; font-weight: 700; color: #F5F8FD; background: transparent;")
        cl.addWidget(lbl_brand)

        lbl_sub = QLabel('简单专业的 CS 1.6 3D 全能工具 — 模型、发光图层、精灵图、地图和声音')
        lbl_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_sub.setWordWrap(True)
        lbl_sub.setStyleSheet("color: #8EA1BC; font-size: 12px; background: transparent;")
        cl.addWidget(lbl_sub)

        # Dashed Drop-Zone Card
        dz = QFrame()
        dz.setProperty("panel", "dropzone")
        dzl = QVBoxLayout(dz)
        dzl.setContentsMargins(20, 18, 20, 18)
        dzl.setSpacing(10)

        lbl_drop = QLabel('将文件直接拖入窗口')
        lbl_drop.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_drop.setStyleSheet("font-size: 14px; font-weight: 700; color: #E8F0FA; background: transparent;")
        dzl.addWidget(lbl_drop)

        lbl_fmts = QLabel(".mdl   ·   .spr   ·   .bsp   ·   .mp3 / .wav   ·   .wad   ·   .glb / .obj / .fbx")
        lbl_fmts.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl_fmts.setStyleSheet("color: #7D91AE; font-size: 11px; letter-spacing: 0.4px; background: transparent;")
        dzl.addWidget(lbl_fmts)

        cta_row = QHBoxLayout()
        cta_row.setSpacing(8)
        cta_row.addStretch(1)
        bOpen = QPushButton('  打开文件...')
        bOpen.setIcon(get_icon("open", "#FFFFFF", 16, "#FFF2C2"))
        bOpen.setProperty("accent", "sparta")
        bOpen.setMinimumHeight(36)
        bOpen.setMinimumWidth(165)
        bOpen.setCursor(Qt.CursorShape.PointingHandCursor)
        bOpen.clicked.connect(self._dlg_open_file)

        bDemoPl = QPushButton(' 示例：玩家')
        bDemoPl.setIcon(get_icon("kitbash", "#D4E1F4", 15, "#F0BA49"))
        bDemoPl.setMinimumHeight(36)
        bDemoPl.setToolTip('快速打开 CS 1.6 标准玩家模型 (sas.mdl) 试用')
        bDemoPl.setCursor(Qt.CursorShape.PointingHandCursor)
        bDemoPl.clicked.connect(lambda: self._open_sample_model("player"))

        bDemoWpn = QPushButton(' 示例：武器')
        bDemoWpn.setIcon(get_icon("weapon", "#D4E1F4", 15, "#39D2F7"))
        bDemoWpn.setMinimumHeight(36)
        bDemoWpn.setToolTip('快速打开 CS 1.6 武器模型（v_ak47.mdl）试用')
        bDemoWpn.setCursor(Qt.CursorShape.PointingHandCursor)
        bDemoWpn.clicked.connect(lambda: self._open_sample_model("weapon"))

        cta_row.addWidget(bOpen)
        cta_row.addWidget(bDemoPl)
        cta_row.addWidget(bDemoWpn)
        cta_row.addStretch(1)
        dzl.addLayout(cta_row)
        cl.addWidget(dz)

        # 4 Primary Studio Quick-Launch Cards
        qgrid = QGridLayout()
        qgrid.setSpacing(10)
        quick_tiles = [
            ("overlay_meshes", "layers", "#39D2F7", '图层、彩绘与发光', '.mdl 上的 Fullbright 等离子与妆容'),
            ("sprite_studio", "sprites", "#3BD484", '精灵图工作室 (.spr)', '地图、360°、分划、视频、准星'),
            ("bsp_studio", "maps", "#5DA6FF", '3D 地图 (.bsp)', '墙面广告与广告牌替换'),
            ("server_auditor", "auditor", "#F2B63D", '声音与 cstrike/ 检查器', 'MP3→WAV 与服务器自动修复'),
        ]
        for ti, (akey, ic_nm, ic_col, head, sub_t) in enumerate(quick_tiles):
            bt = QPushButton(f" {head}\n {sub_t}")
            bt.setIcon(get_icon(ic_nm, "#E4EEF9", 21, ic_col))
            bt.setIconSize(QSize(22, 22))
            bt.setMinimumHeight(64)
            bt.setMinimumWidth(295)
            bt.setCursor(Qt.CursorShape.PointingHandCursor)
            bt.setStyleSheet(
                f"QPushButton {{ text-align: left; padding: 8px 11px; font-size: 11px; "
                f"background: #131A26; border: 1px solid #222F44; border-left: 3px solid {ic_col}; "
                f"border-radius: 9px; color: #E6EFFA; }} "
                f"QPushButton:hover {{ background: #1B2537; border-color: {ic_col}; color: #FFFFFF; }}"
            )
            bt.clicked.connect(lambda _=False, k=akey: self._handle_quick_action(k))
            qgrid.addWidget(bt, ti // 2, ti % 2)
        cl.addLayout(qgrid)

        row_c = QHBoxLayout()
        row_c.addStretch(1)
        row_c.addWidget(container)
        row_c.addStretch(1)
        outer.addLayout(row_c)
        outer.addStretch(1)
        return hero

    def _open_sample_model(self, kind: str = "player") -> None:
        tools = discover_tools()
        cs_models = Path(tools["cs16_models"]) if tools.get("cs16_models") else None
        candidates: list[Path] = []
        if cs_models and cs_models.is_dir():
            if kind == "weapon":
                candidates = [cs_models / "v_ak47.mdl", cs_models / "v_m4a1.mdl", cs_models / "v_knife.mdl"]
            else:
                candidates = [
                    cs_models / "player" / "sas" / "sas.mdl",
                    cs_models / "player" / "gign" / "gign.mdl",
                    cs_models / "player" / "arctic" / "arctic.mdl",
                ]
        for cand in candidates:
            if cand.is_file():
                self.open_any_file(str(cand))
                return
        self._dlg_open_file()

    def _build_ui(self) -> None:
        self.setWindowTitle(tr("app_title"))
        self.setWindowIcon(get_icon("brand_shield", "#FFF4D6", 32, "#F0BA49"))

        # Central Workspace Stack: Page 0 = Welcome Hero (empty state), Page 1 = Active 3D Studio Viewport
        self.centerStack = QStackedWidget()
        self._welcomeWidget = self._build_welcome_hero()
        self.centerStack.addWidget(self._welcomeWidget)

        center = QWidget()
        c_lay = QVBoxLayout(center)
        c_lay.setContentsMargins(0, 0, 0, 0)
        c_lay.setSpacing(0)

        # Top sleek viewport control strip
        vp_strip = QFrame()
        vp_strip.setProperty("panel", "strip")
        vp_bar1 = QHBoxLayout(vp_strip)
        vp_bar1.setContentsMargins(8, 4, 8, 4)
        vp_bar1.setSpacing(7)
        self.cbViewMode = QComboBox()
        for k, lbl in [("textured", '贴图'), ("shaded_wire", '贴图+网格'), ("wire", "Wireframe"), ("normals", '法线'), ("clay", '黏土')]:
            self.cbViewMode.addItem(lbl, k)
        self.cbViewMode.currentIndexChanged.connect(self._on_view_mode_changed)

        self.cbInteract = QComboBox()
        for k, lbl in [
            ("orbit", '相机 (Orbit)'),
            ("pick", '鼠标选择'),
            ("overlay_paint", '分层绘制（妆容/光照）'),
            ("overlay_pick_color", '将颜色选入图层'),
            ("paint", '3D 画笔（基础）'),
            ("place_decal", '点击：文字/标志'),
            ("place_att", '点击：附着'),
        ]:
            self.cbInteract.addItem(lbl, k)
        self.cbInteract.currentIndexChanged.connect(lambda: setattr(self.viewport, "interaction_mode", self.cbInteract.currentData()))

        self.chkGrid = QCheckBox('地面'); self.chkGrid.setChecked(True); self.chkGrid.toggled.connect(lambda v: self._set_vp("show_grid", v))
        self.chkBones = QCheckBox('骨骼'); self.chkBones.toggled.connect(lambda v: self._set_vp("show_bones", v))
        self.chkHitboxes = QCheckBox('命中盒'); self.chkHitboxes.toggled.connect(lambda v: self._set_vp("show_hitboxes", v))
        self.chkAttach = QCheckBox('附着点'); self.chkAttach.toggled.connect(lambda v: self._set_vp("show_attachments", v))
        for w in (self.cbViewMode, self.cbInteract, self.chkGrid, self.chkBones, self.chkHitboxes, self.chkAttach):
            vp_bar1.addWidget(w)
        vp_bar1.addStretch(1)

        self.btnVpDarkTest = QPushButton('暗色测试')
        self.btnVpDarkTest.setIcon(get_icon("moon", "#DCE7F7", 14, "#39D2F7"))
        self.btnVpDarkTest.setCheckable(True)
        self.btnVpDarkTest.setProperty("accent", "ghost")
        self.btnVpDarkTest.setToolTip('快速熄灭 3D 窗口灯光，检查 Fullbright / Additive 图层的发光')
        self.btnVpDarkTest.clicked.connect(lambda checked: self._set_dark_test_state(checked))
        vp_bar1.addWidget(self.btnVpDarkTest)

        bFs = QPushButton("")
        bFs.setIcon(get_icon("expand", "#C6D4E8", 14, "#F0BA49"))
        bFs.setProperty("accent", "ghost")
        bFs.setFixedWidth(30)
        bFs.setToolTip('将 3D 窗口展开至整个区域 (F11)')
        bFs.clicked.connect(self._toggle_fullscreen_vp)
        vp_bar1.addWidget(bFs)
        c_lay.addWidget(vp_strip)

        self._vp_bar2_widget = QFrame()
        self._vp_bar2_widget.setProperty("panel", "strip")
        vp_bar2 = QHBoxLayout(self._vp_bar2_widget)
        vp_bar2.setContentsMargins(8, 2, 8, 4)
        vp_bar2.setSpacing(8)
        self.chkVerts = QCheckBox('顶点'); self.chkVerts.toggled.connect(lambda v: self._set_vp("show_vertices", v))
        self.chkNormLines = QCheckBox('法线向量'); self.chkNormLines.toggled.connect(lambda v: self._set_vp("show_normal_lines", v))
        self.chkGoldSrc = QCheckBox("GoldSrc"); self.chkGoldSrc.setToolTip('模拟 GoldSrc 光照与像素过滤'); self.chkGoldSrc.toggled.connect(self._toggle_goldsrc_sim)
        self.chkOrtho = QCheckBox('正交'); self.chkOrtho.toggled.connect(lambda v: self._set_vp("ortho_mode", v))
        self.chkFreeCam = QCheckBox("WASD"); self.chkFreeCam.toggled.connect(lambda v: self._set_vp("free_cam_mode", v))
        self.chkRot = QCheckBox('旋转'); self.chkRot.toggled.connect(lambda v: self._set_vp("auto_rotate", v))
        for w in (self.chkVerts, self.chkNormLines, self.chkGoldSrc, self.chkOrtho, self.chkFreeCam, self.chkRot):
            vp_bar2.addWidget(w)
        vp_bar2.addStretch(1)
        c_lay.addWidget(self._vp_bar2_widget)

        # Slim refined contextual beginner tip ribbon
        self.lblBeginnerGuide = QLabel(
            '将 .mdl / .spr / .bsp / .mp3 拖到此处，或在右侧选择任务 — 一切 1–2 次点击即可完成。'
        )
        self.lblBeginnerGuide.setWordWrap(True)
        self.lblBeginnerGuide.setStyleSheet(
            "background: #111826; border-bottom: 1px solid #1C2638; "
            "border-left: 3px solid #E8AE38; padding: 5px 10px; color: #C2D2E8; font-size: 11px;"
        )
        c_lay.addWidget(self.lblBeginnerGuide)

        # OpenGL Viewport
        self.viewport = GoldSrcGLViewport(self)
        self.viewport.setMinimumSize(320, 220)
        self.viewport.statsUpdated.connect(self._on_vp_stats)
        self.viewport.surfacePicked.connect(self._on_surface_picked)
        self.viewport.paintStrokeAt.connect(self._on_paint_stroke)
        self.viewport.overlayStrokeAt.connect(self._on_overlay_stroke)
        self.viewport.overlayColorPicked.connect(self._on_overlay_color_picked)
        self.viewport.decalDragAt.connect(self._on_decal_drag)
        self.viewport.cloneSourcePicked.connect(self._on_clone_source_picked)
        self.viewport.animFrameTriggered.connect(self._on_anim_frame_sound)
        self.viewport.hitboxPicked.connect(self._on_hitbox_picked_3d)
        c_lay.addWidget(self.viewport, 1)

        # Bottom quiet studio camera & lighting strip
        cam_strip = QFrame()
        cam_strip.setProperty("panel", "camstrip")
        cam_bar = QHBoxLayout(cam_strip)
        cam_bar.setContentsMargins(8, 3, 8, 3)
        cam_bar.setSpacing(3)
        for code, lbl in [("reset", '重置'), ("fpv", '第一人称'), ("front", '正面'), ("back", '后方'), ("right", '侧面'), ("top", '顶部')]:
            b = QPushButton(lbl)
            b.setProperty("accent", "ghost")
            b.setToolTip(f"相机： {lbl}" + (" (R)" if code == "reset" else ""))
            b.clicked.connect(lambda _=False, c=code: self.viewport.set_camera_preset(c))
            cam_bar.addWidget(b)
        cam_bar.addStretch(1)
        bBg = QPushButton('背景')
        bBg.setProperty("accent", "ghost")
        bBg.clicked.connect(self._pick_bg_color)
        cam_bar.addWidget(bBg)
        bLight = QPushButton('光照+')
        bLight.setProperty("accent", "ghost")
        bLight.clicked.connect(self._cycle_lighting)
        cam_bar.addWidget(bLight)
        self.cbLightPreset = QComboBox()
        self.cbLightPreset.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbLightPreset.setMinimumContentsLength(10)
        self.cbLightPreset.setMaximumWidth(165)
        self.cbLightPreset.setToolTip('CS 1.6 地图真实光照模拟器（de_dust2 / de_inferno / 黑暗隧道 / NVG）')
        for lk, lcfg in MAP_LIGHTING_PRESETS.items():
            self.cbLightPreset.addItem(lcfg["name_ru"], lk)
        self.cbLightPreset.currentIndexChanged.connect(lambda: self.viewport.set_map_lighting_preset(str(self.cbLightPreset.currentData() or "studio")))
        cam_bar.addWidget(self.cbLightPreset)
        c_lay.addWidget(cam_strip)

        self._viewportContainer = center
        self.centerStack.addWidget(self._viewportContainer)
        self.centerStack.setCurrentIndex(0)
        self.setCentralWidget(self.centerStack)

        self._build_menus_and_toolbar()
        self._build_left_dock()
        self._build_right_dock()
        self._build_bottom_dock()

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.lblVpHud = QLabel("FPS: --  ·  0 tris  ·  OpenGL")
        self.lblVpHud.setStyleSheet("color: #DFB04F; font-weight: 600; padding-right: 8px;")
        self.status.addPermanentWidget(self.lblVpHud)
        self.status.showMessage('就绪。将 .mdl / .spr / .bsp / .mp3 / .wav / .wad / .glb 拖入窗口，或选择任务。')

        # Set balanced initial dock sizes for 1280-1920px screens
        self.resizeDocks([self.leftDock, self.rightDock], [268, 386], Qt.Orientation.Horizontal)
        self.resizeDocks([self.bottomDock], [68], Qt.Orientation.Vertical)

    def _set_vp(self, attr: str, val: Any) -> None:
        setattr(self.viewport, attr, val)
        self.viewport.update()

    def _on_view_mode_changed(self) -> None:
        self.viewport.view_mode = self.cbViewMode.currentData()
        self.viewport.update()

    def _toggle_goldsrc_sim(self, on: bool) -> None:
        self.viewport.goldsrc_shading = on
        self.viewport.set_texture_filtering(on)
        self.viewport.update()

    def _pick_bg_color(self) -> None:
        c = QColorDialog.getColor(QColor(19, 22, 27), self, '3D 窗口背景色')
        if c.isValid():
            self.viewport.bg_color = (c.redF(), c.greenF(), c.blueF(), 1.0)
            self.viewport.update()

    def _cycle_lighting(self) -> None:
        self.viewport.light_azimuth = (self.viewport.light_azimuth + 60.0) % 360.0
        self.viewport.update()

    def _toggle_fullscreen_vp(self) -> None:
        hide = self.leftDock.isVisible()
        self.leftDock.setVisible(not hide)
        self.rightDock.setVisible(not hide)
        self.bottomDock.setVisible(not hide)

    # ------------------------------------------------------------------
    # Menus & Toolbar
    # ------------------------------------------------------------------

    def _build_menus_and_toolbar(self) -> None:
        mb = self.menuBar()
        mFile = mb.addMenu(tr("menu_file"))
        mEdit = mb.addMenu(tr("menu_edit"))
        mTools = mb.addMenu(tr("menu_tools"))
        mSrv = mb.addMenu(tr("menu_server"))
        mSet = mb.addMenu(tr("menu_settings"))

        def act(menu, text, slot, shortcut=None):
            a = QAction(text, self)
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            menu.addAction(a)
            return a

        act(mFile, '打开模型 (MDL/OBJ/FBX/GLB/STL/DAE/PLY/SMD/QC)...', self._dlg_open_file, "Ctrl+O")
        act(mFile, '从零创建 3D 图元...', self._dlg_create_primitive, "Ctrl+N")
        act(mFile, 'CS:GO / Sketchfab 移植向导 (PBR → CS 1.6 .mdl)...', self._open_modern_port_dlg)
        mFile.addSeparator()
        act(mFile, '打开项目 (.s3dproj)...', self._dlg_open_project)
        act(mFile, '保存项目 (.s3dproj)...', self._dlg_save_project, "Ctrl+Shift+S")
        mFile.addSeparator()
        act(mFile, '保存 MDL...', self._dlg_save_mdl, "Ctrl+S")
        act(mFile, '导出为其他格式 (OBJ/GLB/FBX/STL/DAE/PLY/SMD)...', self._dlg_export_format, "Ctrl+E")
        mFile.addSeparator()
        act(mFile, '退出', self.close, "Ctrl+Q")

        self.actUndo = act(mEdit, '撤销 (Undo)', self.undo, "Ctrl+Z")
        self.actRedo = act(mEdit, '重做 (Redo)', self.redo, "Ctrl+Y")
        mEdit.addSeparator()
        act(mEdit, '重置相机', self.viewport.fit_to_model, "R")
        act(mEdit, '3D 窗口全屏', self._toggle_fullscreen_vp, "F11")

        act(mTools, '🏠 任务向导（您想做什么？）', self._open_quick_start_dlg)
        act(mTools, '🎭 模型上的网格图层 / 彩绘 / 发光（Fullbright / 等离子体 / 霓虹）', self._activate_overlay_mesh_tab)
        act(mTools, '📦 皮肤包管理器（一键添加 / 替换 / 删除皮肤）...', self._open_skin_pack_manager)
        act(mTools, '👕 皮肤构造器：将帽子 / 翅膀 / 背包内嵌进 .mdl（无需 Blender）...', self._open_skin_kitbash_dlg)
        mTools.addSeparator()
        act(mTools, '优化 Poly', lambda: self.rightTabs.setCurrentIndex(0))
        act(mTools, '合并模型（10+ 皮肤合为 1 个 MDL）', lambda: self.rightTabs.setCurrentIndex(1))
        act(mTools, '队伍皮肤 T / CT / VIP / SPARTA', lambda: self.rightTabs.setCurrentIndex(2))
        act(mTools, '在 3D 模型上添加文字/广告/标志', self._activate_decal_mode)
        act(mTools, '3D 涂装 (Texture Paint) 与 UV', lambda: self.rightTabs.setCurrentIndex(4))
        act(mTools, '2D UV 编辑器和 PNG 展开模板...', self._open_uv_editor_dlg)
        act(mTools, '几何体编辑器', lambda: self.rightTabs.setCurrentIndex(5))
        act(mTools, '骨骼、命中盒与附件编辑器', lambda: self.rightTabs.setCurrentIndex(6))
        act(mTools, '动画事件与声音（5004 / WAV）...', self._open_seq_events_dlg)
        act(mTools, 'GoldSrc 调色板（256 色）和 *T.mdl 转换器...', self._open_palette_dlg)
        act(mTools, 'WAD3 管理器（查看 / 解包 / 构建 / 绑定）...', self._open_wad_dlg)
        act(mTools, '🎞 SPARTA Sprite Studio PRO（地图照片、360°、网格、视频、段位、.spr）...', self._open_spr_dlg)
        act(mTools, '🎯 准星与 AWP 瞄准镜向导 (.spr + weapon_*.txt)...', self._open_crosshair_studio_dlg)
        act(mTools, '🎨 CS 1.6 喷漆构造器 (tempdecal.wad ≤ 12288 px)...', self._open_spray_creator_dlg)
        mTools.addSeparator()
        act(mTools, '🗺️ .bsp 地图：3D 摆放广告 (.ini) + 替换横幅...', self._open_bsp_studio_dlg)
        act(mTools, '🌌 Skybox Studio：CS 1.6 天空生成器与 3D 查看器 (.tga)...', self._open_skybox_studio_dlg)
        act(mTools, '🔊 CS 1.6 音频工作室（MP3 / WAV → GoldSrc Mono 22kHz WAV）...', self._open_sound_studio_dlg)
        mTools.addSeparator()
        act(mTools, '在 CS 1.6 玩家身上试戴帽子 / 翅膀 / p_', lambda: self.rightTabs.setCurrentIndex(7))
        act(mTools, 'v_ / p_ / w_ 制作工具', self._open_vpw_wizard)
        mTools.addSeparator()
        act(mTools, 'MDL 医生（修复 $bbox / anti-decompile / >2048）...', self._open_mdl_doctor_dlg)
        act(mTools, '命中盒公平性检查（CS 1.6 Fair-Play & Auto-Fit）...', self._open_hitbox_fairplay_dlg)
        act(mTools, 'CS:GO / Sketchfab 移植向导 (PBR → CS 1.6 .mdl)...', self._open_modern_port_dlg)
        mTools.addSeparator()
        act(mTools, '武器检视（Inspect）向导与动画移植...', self._open_inspect_anim_dlg)
        act(mTools, 'CS:GO 武器皮肤生成器（+ 多皮肤 pev_skin）...', self._open_weapon_skin_dlg)
        act(mTools, 'GoldSrc 材质向导 ({masked} / Chrome / Fullbright)...', self._open_material_master_dlg)
        act(mTools, 'AMXX 1.10 + ReAPI 插件生成器（.sma + 编译）...', self._open_amxx_gen_dlg)
        act(mTools, '两个 .mdl 深度 Diff 检查器（原版 vs 模改版）...', self._open_mdl_diff_dlg)
        mTools.addSeparator()
        act(mTools, '与另一个模型比较（修改前 / 修改后）', self._dlg_compare_model)

        act(mSrv, '🚀 完整的 cstrike/ 构建审查器（+ 一键自动修复 WAV / *T.mdl / .spr）...', self._open_server_auditor_dlg)
        act(mSrv, 'CS 1.6 服务器优化（models/ 文件夹）', self._open_server_opt)
        act(mSrv, '批量处理（100+ 个模型）', self._open_batch_dlg)
        act(mSrv, '收藏管理器（素材库）', self._open_library_dlg)
        act(mSrv, "Render Studio (CS-SPARTA.COM / GameCMS / GIF)", self._open_render_dlg)
        act(mSrv, '导出 FastDL + AMXX 结构', self._dlg_export_amxx_all)

        self.actSimpleUi = act(mSet, '简洁界面（面向新手——只有主要按钮）', lambda checked: self._apply_ui_mode("simple" if checked else "pro", save=True))
        self.actSimpleUi.setCheckable(True)
        self.actSimpleUi.setChecked(self.ui_mode == "simple")
        act(mSet, '切换主题（深色 SPARTA / 浅色）', self._toggle_theme)
        act(mSet, '语言：Русский / English', self._toggle_lang)
        self.actSoftGl = act(mSet, '3D 兼容模式（面向旧电脑 / Win7 的 Software OpenGL）', self._toggle_software_gl_pref)
        self.actSoftGl.setCheckable(True)
        self.actSoftGl.setChecked(str(self.settings.value("force_software_gl", False)).strip().lower() in ("1", "true", "yes"))
        act(mSet, '重置面板布局', self._reset_docks)

        # Sleek Studio Top Toolbar (Simple Mode — crisp vector icons, clean groups, zero clutter!)
        stb = QToolBar('简洁面板')
        stb.setObjectName("SimpleToolBar")
        stb.setMovable(False)
        stb.setIconSize(QSize(15, 15))
        stb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.addToolBar(stb)
        self.simpleToolBar = stb

        def _add_tb_btn(lbl: str, ic: str, acc: str, tip: str, slot, pill: str = "", icon_only: bool = False):
            a = QAction(get_icon(ic, "#FFFFFF" if pill == "primary" else "#DCE6F5", 15, acc), "" if icon_only else lbl, self)
            a.setToolTip(tip)
            a.triggered.connect(slot)
            stb.addAction(a)
            w_btn = stb.widgetForAction(a)
            if w_btn is not None:
                if pill:
                    w_btn.setProperty("pill", pill)
                if icon_only and isinstance(w_btn, QToolButton):
                    w_btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
                w_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            return a

        _add_tb_btn('打开', "open", "#FFF3C4", '打开 .mdl、.spr、.bsp、.mp3/.wav、.wad 或 3D 模型 (Ctrl+O)', self._dlg_open_file, pill="primary")
        _add_tb_btn('已保存', "save", "#F0BA49", '保存成品模型 .mdl (Ctrl+S)', self._dlg_save_mdl)
        _add_tb_btn("Undo", "undo", "#F0BA49", '撤销上一步操作 (Ctrl+Z)', self.undo, icon_only=True)
        _add_tb_btn("Redo", "redo", "#F0BA49", '重做操作 (Ctrl+Y)', self.redo, icon_only=True)
        stb.addSeparator()
        _add_tb_btn('图层', "layers", "#39D2F7", '图层、彩绘与发光：在模型上添加带自有贴图的新网格（Fullbright 等离子体 / 霓虹 / 彩绘——不改动原模型！）', self._activate_overlay_mesh_tab, pill="cyan")
        _add_tb_btn('包', "pack", "#F2B63D", '皮肤包管理器：2 次点击即可添加第 21 个皮肤、替换或删除！', self._open_skin_pack_manager)
        _add_tb_btn('缝入', "kitbash", "#E56B4E", '皮肤构造器（无需 Blender）：将帽子、翅膀或背包直接缝入玩家 .mdl！', self._open_skin_kitbash_dlg)
        stb.addSeparator()
        _add_tb_btn('精灵图', "sprites", "#3BD484", 'SPARTA Sprite Studio PRO：地图照片、360°、Sprite Sheet、视频→.spr、军衔和 AMXX！', self._open_spr_dlg)
        _add_tb_btn('地图', "maps", "#5DA6FF", '.bsp 地图：在墙上 3D 布置广告 (.ini) + 替换 .bsp 内的广告牌！', self._open_bsp_studio_dlg)
        _add_tb_btn('声音', "sound", "#3BD484", 'CS 1.6 声音工作室：MP3/M4A/WAV → 22050 Hz Mono WAV + 在波形上裁剪！', self._open_sound_studio_dlg)
        _add_tb_btn('检查器', "auditor", "#3BD484", '服务器 cstrike/ 文件夹全面检查器：将找出并修复损坏的 WAV、*T.mdl 和过重的 .spr！', self._open_server_auditor_dlg)
        stb.addSeparator()
        _add_tb_btn('任务', "hub", "#F0BA49", '打开任务中心：用通俗语言从 17 个工具中选择所需工具', self._open_quick_start_dlg)
        _add_tb_btn('专业版', "pro", "#F0BA49", '显示所有专业面板和工程选项卡', lambda: self._apply_ui_mode("pro", save=True), pill="ghost")

        # Primary Top Toolbar (Pro Mode — all Section 23 buttons)
        tb = QToolBar('主面板')
        tb.setObjectName("MainToolBar")
        tb.setMovable(False)
        self.addToolBar(tb)
        self.mainToolBar = tb

        for lbl, tip, slot in [
            ('简单', '切换到简单易懂的界面（8 个主按钮）', lambda: self._apply_ui_mode("simple", save=True)),
            ('包+', '皮肤包管理器：添加第 21 个皮肤、替换、删除或提取皮肤', self._open_skin_pack_manager),
            ('打开', '打开模型或项目（Ctrl+O）', self._dlg_open_file),
            ('创建', '从零创建 3D 基本体 (Ctrl+N)', self._dlg_create_primitive),
            ('保存', '保存 CS 1.6 MDL（Ctrl+S）', self._dlg_save_mdl),
            ("↶", '撤销上一步操作 (Ctrl+Z)', self.undo),
            ("↷", '重做操作 (Ctrl+Y)', self.redo),
            ("Poly", '智能 Poly 优化 (QEM)', lambda: self.rightTabs.setCurrentIndex(0)),
            ('合并', '将 10–20 个皮肤合并为 1 个 MDL', lambda: self.rightTabs.setCurrentIndex(1)),
            ("T/CT", '队伍皮肤 T / CT / VIP / SPARTA', lambda: self.rightTabs.setCurrentIndex(2)),
            ('文字', '方便地将文字、广告和标志以 3D 方式放置到模型任意位置', self._activate_decal_mode),
            ('画笔', '按图层进行模型 3D 涂装（+ 修补/克隆 Alt+点击）', self._activate_paint_mode),
            ("UV", '2D UV 编辑器、Photoshop/GIMP 用 PNG 模板与 UV 变换', self._open_uv_editor_dlg),
            ('调色板', 'GoldSrc 调色板转换器（256 色）与 *T.mdl 修复', self._open_palette_dlg),
            ("WAD", 'WAD3 管理器（查看、解包、打包、绑定到 MDL）', self._open_wad_dlg),
            ("SPR", 'SPARTA Sprite Studio PRO：地图照片、去背景、文字/动画、.spr 编辑器和 HUD', self._open_spr_dlg),
            ('手臂', '更换手臂、在玩家身上试穿以及 CS 1.6 v_ 武器向导', lambda: self.rightTabs.setCurrentIndex(7)),
            ("v/p/w", 'v_ / p_ / w_ 套件生成器', self._open_vpw_wizard),
            ('附着点', '骨骼、命中盒与挂点编辑器（Attachments）', lambda: self.rightTabs.setCurrentIndex(6)),
            ('检查', '检查与 CS 1.6 的兼容性（验证器）', self._run_validator_tab),
            ("QC", 'QC 与 AMXX 反编译器 / 编译器', lambda: self.rightTabs.setCurrentIndex(9)),
            ('导出', '导出为 OBJ/GLB/FBX/STL/DAE/PLY/SMD', self._dlg_export_format),
            ('比较', '与另一个模型比较（修改前 / 修改后）', self._dlg_compare_model),
            ('服务器', '分析并优化服务器 models/ 文件夹', self._open_server_opt),
            ('套件', '批量处理 100+ 个模型', self._open_batch_dlg),
            ('库', '收藏管理器（模型库）', self._open_library_dlg),
            ('渲染', "Render Studio (PNG / GameCMS / 360° GIF)", self._open_render_dlg),
        ]:
            a = QAction(lbl, self)
            a.setToolTip(tip)
            a.triggered.connect(slot)
            tb.addAction(a)

    # ------------------------------------------------------------------
    # Left Dock: Model Info, Bodygroups, Skin Families, Textures, Scene Tree
    # ------------------------------------------------------------------

    def _build_left_dock(self) -> None:
        self.leftDock = QDockWidget(tr("dock_scene"), self)
        self.leftDock.setObjectName("LeftSceneDock")
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        # Modern Model Summary Card (clean pill badge + 2x2 metric chips)
        card = QFrame()
        card.setProperty("panel", "card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(10, 9, 10, 9)
        cl.setSpacing(6)

        self.lblModelInfo = QLabel('模型未打开')
        self.lblModelInfo.setWordWrap(True)
        self.lblModelInfo.setStyleSheet("font-size: 13px; font-weight: 700; color: #F5F8FD; background: transparent;")
        cl.addWidget(self.lblModelInfo)

        self.lblModelRoleBadge = QLabel('将 .mdl 拖入窗口')
        self.lblModelRoleBadge.setStyleSheet(
            "background: #1B2436; color: #F0BA49; border: 1px solid #2D3B56; "
            "border-radius: 5px; padding: 2px 7px; font-size: 10.5px; font-weight: 600;"
        )
        self.lblModelRoleBadge.setSizePolicy(QtWidgets.QSizePolicy.Policy.Maximum, QtWidgets.QSizePolicy.Policy.Fixed)
        cl.addWidget(self.lblModelRoleBadge)

        def _metric_chip(cap: str) -> tuple[QFrame, QLabel]:
            f = QFrame()
            f.setProperty("panel", "metric")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(7, 5, 7, 5)
            fl.setSpacing(1)
            lc = QLabel(cap)
            lc.setStyleSheet("color: #6F829E; font-size: 9px; font-weight: 700; letter-spacing: 0.4px; background: transparent;")
            lv = QLabel("—")
            lv.setStyleSheet("color: #EAF1FC; font-size: 12px; font-weight: 700; background: transparent;")
            fl.addWidget(lc)
            fl.addWidget(lv)
            return f, lv

        mgrid = QGridLayout()
        mgrid.setSpacing(5)
        f_tri, self._metricTris = _metric_chip('多边形')
        f_vtx, self._metricVerts = _metric_chip('顶点')
        f_anm, self._metricAnims = _metric_chip('动画')
        f_sz, self._metricSize = _metric_chip('大小')
        mgrid.addWidget(f_tri, 0, 0); mgrid.addWidget(f_vtx, 0, 1)
        mgrid.addWidget(f_anm, 1, 0); mgrid.addWidget(f_sz, 1, 1)
        cl.addLayout(mgrid)

        self.lblLimits = QLabel('骨骼：—  ·  贴图：—  ·  命中盒：—')
        self.lblLimits.setWordWrap(True)
        self.lblLimits.setStyleSheet("color: #8295B2; font-size: 10.5px; background: transparent;")
        cl.addWidget(self.lblLimits)
        lay.addWidget(card)

        # Unified Skins & Bodygroups Card
        gb_bg = QGroupBox('皮肤与子模型')
        bgl = QVBoxLayout(gb_bg)
        bgl.setContentsMargins(7, 7, 7, 7)
        bgl.setSpacing(5)
        self.cbBodyPart = QComboBox()
        self.cbBodyPart.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbBodyPart.setMinimumContentsLength(10)
        self.cbBodyPart.currentIndexChanged.connect(self._sync_submodel_combo)
        self.cbSubmodel = QComboBox()
        self.cbSubmodel.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbSubmodel.setMinimumContentsLength(10)
        self.cbSubmodel.currentIndexChanged.connect(self._on_submodel_changed)

        sf_row = QHBoxLayout()
        sf_row.setSpacing(6)
        lbl_sf = QLabel('颜色 (Skin)：')
        lbl_sf.setStyleSheet("color: #8FA2BF; font-size: 11px; background: transparent;")
        self.cbSkinFam = QComboBox()
        self.cbSkinFam.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbSkinFam.setMinimumContentsLength(8)
        self.cbSkinFam.currentIndexChanged.connect(lambda idx: self.viewport.set_skin_family(max(0, idx)))
        sf_row.addWidget(lbl_sf)
        sf_row.addWidget(self.cbSkinFam, 1)

        btnPackMgr = QPushButton(' 皮肤包（+ / 编辑）')
        btnPackMgr.setIcon(get_icon("pack", "#FFFFFF", 15, "#FFF2C2"))
        btnPackMgr.setMinimumHeight(31)
        btnPackMgr.setProperty("accent", "sparta")
        btnPackMgr.setCursor(Qt.CursorShape.PointingHandCursor)
        btnPackMgr.setToolTip('简单窗口：2 次点击即可在此 .mdl 中添加第 21 个皮肤、替换或删除任意皮肤！')
        btnPackMgr.clicked.connect(self._open_skin_pack_manager)

        btnExtract = QPushButton(' 将皮肤提取为 .mdl')
        btnExtract.setIcon(get_icon("extract", "#C6D5EA", 14, "#F0BA49"))
        btnExtract.setMinimumHeight(28)
        btnExtract.setCursor(Qt.CursorShape.PointingHandCursor)
        btnExtract.setToolTip('将所选皮肤（子模型）提取为单独的 .mdl 文件')
        btnExtract.clicked.connect(self._extract_active_submodel)

        bgl.addWidget(self.cbBodyPart)
        bgl.addWidget(self.cbSubmodel)
        bgl.addLayout(sf_row)
        bgl.addWidget(btnPackMgr)
        bgl.addWidget(btnExtract)
        lay.addWidget(gb_bg)

        # Textures list (zero horizontal scrollbar, crisp 32px icons, clean elide + 1-click PNG export right on top!)
        gb_tx = QGroupBox('贴图与材质')
        txl = QVBoxLayout(gb_tx)
        txl.setContentsMargins(6, 7, 6, 6)
        txl.setSpacing(5)

        tx_btn_row = QHBoxLayout()
        tx_btn_row.setSpacing(4)
        bTexExpPng = QPushButton(' 导出 PNG')
        bTexExpPng.setIcon(get_icon("export_png", "#DCE6F5", 13, "#F0BA49"))
        bTexExpPng.setStyleSheet("padding: 4px 6px; font-size: 11px;")
        bTexExpPng.setCursor(Qt.CursorShape.PointingHandCursor)
        bTexExpPng.setToolTip('一键将所选模型贴图保存为 PNG（右键点击贴图——更多选项）')
        bTexExpPng.clicked.connect(self._export_selected_texture_png_quick)

        bTexExpAll = QPushButton(' 全部 PNG')
        bTexExpAll.setIcon(get_icon("open", "#DCE6F5", 13, "#39D2F7"))
        bTexExpAll.setStyleSheet("padding: 4px 6px; font-size: 11px;")
        bTexExpAll.setCursor(Qt.CursorShape.PointingHandCursor)
        bTexExpAll.setToolTip('将已打开模型的全部贴图以 PNG 格式导出到所选文件夹')
        bTexExpAll.clicked.connect(self._export_all_textures_png_quick)

        tx_btn_row.addWidget(bTexExpPng, 1)
        tx_btn_row.addWidget(bTexExpAll, 1)
        txl.addLayout(tx_btn_row)

        self.listTextures = QListWidget()
        self.listTextures.setMinimumHeight(96)
        self.listTextures.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.listTextures.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.listTextures.setIconSize(QSize(28, 28))
        self.listTextures.setSpacing(2)
        self.listTextures.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.listTextures.customContextMenuRequested.connect(self._on_textures_context_menu)
        self.listTextures.currentRowChanged.connect(self._on_texture_selected)
        txl.addWidget(self.listTextures)
        lay.addWidget(gb_tx, 1)

        # Bones / Hitboxes / Attachments tree (Pro mode)
        self._gb_scene_tree = QGroupBox('骨骼、命中盒、Attachments')
        trl = QVBoxLayout(self._gb_scene_tree)
        trl.setContentsMargins(6, 7, 6, 6)
        self.sceneTree = QTreeWidget()
        self.sceneTree.setMinimumHeight(90)
        self.sceneTree.setHeaderLabels(['元素', '信息'])
        trl.addWidget(self.sceneTree)
        lay.addWidget(self._gb_scene_tree, 1)

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setWidget(w)
        left_scroll.setMinimumWidth(262)
        self.leftDock.setWidget(left_scroll)
        self.leftDock.setMinimumWidth(266)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.leftDock)

    # ------------------------------------------------------------------
    # Right Dock: Clean Flat Studio Tabs (indices 0..11 preserved 100%)
    # ------------------------------------------------------------------

    def _build_right_dock(self) -> None:
        self.rightDock = QDockWidget(tr("dock_inspector"), self)
        self.rightDock.setObjectName("RightToolsDock")
        self.rightTabs = QTabWidget()
        self.rightTabs.setTabPosition(QTabWidget.TabPosition.North)
        self.rightTabs.setElideMode(Qt.TextElideMode.ElideNone)
        self.rightTabs.setUsesScrollButtons(True)
        self.rightTabs.setDocumentMode(True)

        def wrap_scroll(widget: QWidget) -> QScrollArea:
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            sc.setWidget(widget)
            return sc

        self.rightTabs.addTab(wrap_scroll(self._build_tab_poly()), "Poly")
        self.rightTabs.addTab(wrap_scroll(self._build_tab_merge()), '合并')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_team()), '颜色')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_decal()), '文字')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_paint_uv()), '画笔')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_geom()), '几何')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_rig_hb()), '骨骼')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_cs16()), "CS 1.6")
        self.rightTabs.addTab(wrap_scroll(self._build_tab_validator()), '检查')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_qc_amxx()), "QC/AMXX")
        self.rightTabs.addTab(wrap_scroll(self._build_tab_quickstart()), '开始')
        self.rightTabs.addTab(wrap_scroll(self._build_tab_overlay_meshes()), '图层')
        self.rightTabs.currentChanged.connect(self._update_beginner_guide)

        self.rightTabs.setMinimumWidth(384)
        self.rightDock.setWidget(self.rightTabs)
        self.rightDock.setMinimumWidth(388)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.rightDock)

    # --- Tab 1: Poly Optimizer (Section 5) ---
    def _build_tab_poly(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb = QGroupBox('智能 Poly 优化 (QEM)')
        f = QFormLayout(gb)
        self.cbPolyMode = QComboBox()
        self.cbPolyMode.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbPolyMode.setMinimumContentsLength(14)
        for k, v in OPTIMIZER_MODES.items():
            self.cbPolyMode.addItem(v["name_ru"], k)
        self.cbPolyMode.setCurrentIndex(2)
        f.addRow('模式：', self.cbPolyMode)

        self.spPolyPct = QSpinBox(); self.spPolyPct.setRange(5, 85); self.spPolyPct.setValue(40); self.spPolyPct.setSuffix("%")
        f.addRow('降低 %:', self.spPolyPct)

        self.spPolyTris = QSpinBox(); self.spPolyTris.setRange(0, 60000); self.spPolyTris.setValue(0)
        f.addRow('目标三角形数：', self.spPolyTris)

        self.spPolyErr = QDoubleSpinBox(); self.spPolyErr.setRange(0.01, 5.0); self.spPolyErr.setValue(0.25); self.spPolyErr.setSingleStep(0.05)
        f.addRow('误差阈值：', self.spPolyErr)

        self.cbPolySub = QComboBox()
        self.cbPolySub.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbPolySub.setMinimumContentsLength(14)
        self.cbPolySub.addItem('整个模型', "")
        f.addRow('子模型：', self.cbPolySub)

        self.chkPolyHands = QCheckBox('保护手臂 / 手套 (v_)'); self.chkPolyHands.setChecked(True)
        self.chkPolyUv = QCheckBox('UV 接缝硬保护'); self.chkPolyUv.setChecked(True)
        self.chkPolyBones = QCheckBox('骨骼接头保护'); self.chkPolyBones.setChecked(True)
        self.chkPolyGuard = QCheckBox('超过误差时停止'); self.chkPolyGuard.setChecked(True)
        f.addRow(self.chkPolyHands); f.addRow(self.chkPolyUv); f.addRow(self.chkPolyBones); f.addRow(self.chkPolyGuard)

        btnRun = QPushButton('优化 Poly (Live 3D)')
        btnRun.setProperty("accent", "sparta")
        btnRun.clicked.connect(self._run_poly_opt)
        f.addRow(btnRun)

        btnLod = QPushButton('生成 LOD1 / LOD2 / LOD3')
        btnLod.clicked.connect(self._run_generate_lods)
        f.addRow(btnLod)
        lay.addWidget(gb)

        self.txtPolyResult = QPlainTextEdit(); self.txtPolyResult.setReadOnly(True); self.txtPolyResult.setMaximumHeight(150)
        lay.addWidget(self.txtPolyResult)
        lay.addStretch(1)
        return w

    # --- Tab 2: Multi-Model Merger (Section 6) ---
    def _build_tab_merge(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb = QGroupBox('合并皮肤（10–20 个合为 1 个 MDL）')
        vl = QVBoxLayout(gb)

        self.cbMergeMode = QComboBox()
        self.cbMergeMode.addItem('Bodygroups — 不同 3D 几何体 (pev_body)', "bodygroups")
        self.cbMergeMode.addItem('Skin Families — 同一网格，不同贴图 (pev_skin)', "skinfamilies")
        self.cbMergeMode.addItem('Hybrid — 组合（Body + Skin）', "hybrid")
        vl.addWidget(self.cbMergeMode)

        hb = QHBoxLayout()
        self.edMergeBase = QLineEdit(); self.edMergeBase.setPlaceholderText('基础模型（骨骼和动画）...')
        bCur = QPushButton('当前'); bCur.clicked.connect(lambda: self.mdl and self.edMergeBase.setText(str(self.mdl.path)))
        bPick = QPushButton("..."); bPick.clicked.connect(self._pick_merge_base)
        hb.addWidget(self.edMergeBase, 1); hb.addWidget(bCur); hb.addWidget(bPick)
        vl.addLayout(hb)

        hb2 = QHBoxLayout()
        bAdd = QPushButton('+ 添加皮肤（.mdl）'); bAdd.setProperty("accent", "sparta"); bAdd.clicked.connect(self._add_merge_skins)
        bAn = QPushButton('自动分析'); bAn.clicked.connect(self._analyze_merge)
        bClr = QPushButton('清除'); bClr.clicked.connect(self._clear_merge)
        hb2.addWidget(bAdd); hb2.addWidget(bAn); hb2.addWidget(bClr)
        vl.addLayout(hb2)

        self.listMerge = QListWidget(); self.listMerge.setMaximumHeight(140)
        vl.addWidget(self.listMerge)

        hb_ord = QHBoxLayout()
        bUp = QPushButton('↑ 上移'); bUp.clicked.connect(lambda: self._move_merge_item(-1))
        bDn = QPushButton('↓ 向下'); bDn.clicked.connect(lambda: self._move_merge_item(1))
        bRm = QPushButton('删除'); bRm.clicked.connect(self._remove_merge_item)
        hb_ord.addWidget(bUp); hb_ord.addWidget(bDn); hb_ord.addWidget(bRm)
        vl.addLayout(hb_ord)

        f = QFormLayout()
        self.edMergeBgName = QLineEdit("skin")
        self.cbMergeTexMode = QComboBox()
        self.cbMergeTexMode.addItem('自动适配（塞进 2 MB）', "auto_fit")
        self.cbMergeTexMode.addItem('智能贴图图集', "atlas_smart")
        self.cbMergeTexMode.addItem('无损 (Dedup BMP)', "dedup")
        self.cbMergeAtlas = QComboBox()
        for sz in (512, 384, 256): self.cbMergeAtlas.addItem(f"{sz}×{sz}", sz)
        self.cbMergeAtlas.setCurrentIndex(1)
        self.chkMergeHands = QCheckBox('通用 v_ 手臂（不重复）'); self.chkMergeHands.setChecked(True)
        self.chkMergeAlign = QCheckBox('供体自动对齐'); self.chkMergeAlign.setChecked(True)
        f.addRow('$bodygroup 名称：', self.edMergeBgName)
        f.addRow('贴图：', self.cbMergeTexMode)
        f.addRow('图集：', self.cbMergeAtlas)
        f.addRow(self.chkMergeHands); f.addRow(self.chkMergeAlign)
        vl.addLayout(f)

        btnMerge = QPushButton('合并为 1 个 MDL')
        btnMerge.setProperty("accent", "sparta")
        btnMerge.clicked.connect(self._run_merge)
        vl.addWidget(btnMerge)

        self.txtMergeLog = QPlainTextEdit(); self.txtMergeLog.setReadOnly(True); self.txtMergeLog.setMaximumHeight(140)
        vl.addWidget(self.txtMergeLog)
        lay.addWidget(gb)
        lay.addStretch(1)
        return w

    # --- Tab 3: Team Skins (Section 7 — All 10 Presets) ---
    def _build_tab_team(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb1 = QGroupBox('10 个 CS 1.6 队伍预设 (Live 3D)')
        grid = QGridLayout(gb1)
        presets_order = [
            ("t_red", 'T 红色', "team_t"), ("ct_blue", 'CT 蓝色', "team_ct"),
            ("vip_gold", 'VIP 金色', ""), ("admin_black", 'ADMIN 黑色', ""),
            ("premium_purple", 'PREMIUM 紫', ""), ("sparta_red_gold", 'SPARTA 红-金', "sparta"),
            ("camo", '迷彩', ""), ("military", '军用', ""),
            ("metallic", '金属质感', ""), ("custom", '自定义颜色...', ""),
        ]
        for idx, (pk, title, acc) in enumerate(presets_order):
            b = QPushButton(title)
            if acc: b.setProperty("accent", acc)
            b.clicked.connect(lambda _=False, k=pk: self._apply_team_preset(k))
            grid.addWidget(b, idx // 2, idx % 2)
        lay.addWidget(gb1)

        gb2 = QGroupBox('精细调整（保留阴影、划痕、皮肤）')
        f = QFormLayout(gb2)
        self.cbRcMode = QComboBox()
        for k, lbl in [
            ("smart_team", '智能上色（阴影 + 褶皱）'),
            ("duotone_sparta", 'SPARTA 红金双色调'),
            ("metallic_tint", '金属光泽'),
            ("camo_pattern", '战术迷彩'),
            ("hue_shift", '色相偏移 (Hue Shift)'),
            ("selective_hue", '替换所选颜色'),
        ]:
            self.cbRcMode.addItem(lbl, k)
        self.cbRcMode.currentIndexChanged.connect(lambda: self._rc_timer.start(80))
        f.addRow('算法：', self.cbRcMode)

        self.btnRcColor = QPushButton("#D92626"); self.btnRcColor.clicked.connect(self._pick_rc_color)
        f.addRow('颜色：', self.btnRcColor)

        self.slRcStrength = QSlider(Qt.Orientation.Horizontal); self.slRcStrength.setRange(0, 100); self.slRcStrength.setValue(88)
        self.slRcSat = QSlider(Qt.Orientation.Horizontal); self.slRcSat.setRange(0, 100); self.slRcSat.setValue(86)
        self.slRcBright = QSlider(Qt.Orientation.Horizontal); self.slRcBright.setRange(40, 160); self.slRcBright.setValue(103)
        self.slRcSkin = QSlider(Qt.Orientation.Horizontal); self.slRcSkin.setRange(0, 100); self.slRcSkin.setValue(85)
        self.slRcDark = QSlider(Qt.Orientation.Horizontal); self.slRcDark.setRange(0, 100); self.slRcDark.setValue(25)
        for sl in (self.slRcStrength, self.slRcSat, self.slRcBright, self.slRcSkin, self.slRcDark):
            sl.valueChanged.connect(lambda: self._rc_timer.start(90))
        f.addRow('强度：', self.slRcStrength)
        f.addRow('饱和度：', self.slRcSat)
        f.addRow('亮度：', self.slRcBright)
        f.addRow('皮肤/面部保护：', self.slRcSkin)
        f.addRow('金属/阴影保护：', self.slRcDark)

        self.chkRcDither = QCheckBox('8-bit 抖动'); self.chkRcFullbright = QCheckBox('Fullbright 照明')
        f.addRow(self.chkRcDither, self.chkRcFullbright)

        self.listRcTex = QListWidget(); self.listRcTex.setMaximumHeight(115)
        self.listRcTex.itemChanged.connect(lambda: self._rc_timer.start(80))
        f.addRow('材质：', self.listRcTex)

        hb = QHBoxLayout()
        bRst = QPushButton('重置预览'); bRst.clicked.connect(self._reset_recolor_preview)
        bApp = QPushButton('应用颜色'); bApp.setProperty("accent", "sparta"); bApp.clicked.connect(self._apply_recolor_commit)
        hb.addWidget(bRst); hb.addWidget(bApp)
        f.addRow(hb)
        lay.addWidget(gb2)

        gb3 = QGroupBox('1 次点击打包 T（红）+ CT（蓝）套装')
        vl3 = QVBoxLayout(gb3)
        self.chkTeamOrig = QCheckBox('将原版保存为 Skin 0（Skin 1=T，Skin 2=CT）'); self.chkTeamOrig.setChecked(True)
        b1 = QPushButton('创建 1 个 MDL（T + CT 通过 SkinFamilies · 111-seq safe）')
        b1.setProperty("accent", "ok"); b1.clicked.connect(self._export_team_single)
        b2 = QPushButton('创建 2 个文件：model_t.mdl + model_ct.mdl')
        b2.clicked.connect(self._export_team_dual)
        bWpnSkin = QPushButton('CS:GO 武器皮肤生成器（+ 多皮肤 pev_skin）...')
        bWpnSkin.setProperty("accent", "sparta")
        bWpnSkin.clicked.connect(self._open_weapon_skin_dlg)
        vl3.addWidget(self.chkTeamOrig); vl3.addWidget(b1); vl3.addWidget(b2); vl3.addWidget(bWpnSkin)
        lay.addWidget(gb3)
        lay.addStretch(1)
        return w

    # --- Tab 4: 3D Text, Ads & Logo Projector (Section 8 — Live Interactive 3D Placement) ---
    def _build_tab_decal(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        lay.setSpacing(6)

        gbPlace = QGroupBox('1. 自动贴合（一键完成）')
        vp = QVBoxLayout(gbPlace)

        auto_grid = QGridLayout()
        auto_grid.setSpacing(4)
        for z_idx, (z_lbl, z_tip, z_fn) in enumerate([
            ('👕 背部', '自动以自动大小正好放在背部中央', lambda: self._auto_place_decal_zone("player_back")),
            ('🛡️ 胸部', '自动平整地放到胸部正中央，并自动调整大小', lambda: self._auto_place_decal_zone("player_chest")),
            ('👕+🛡️ 两者', '1 次点击将广告平整地放到背部和胸部（或武器两侧）', self._auto_place_both_zones),
            ('🔫 武器', '自动沿武器主体平整放置（不触碰手臂）', lambda: self._auto_place_decal_zone("weapon_side_left")),
            ('💪 肩部', '紧凑徽章 / 标志，精确贴在玩家模型肩部', lambda: self._auto_place_decal_zone("player_shoulder_r")),
            ('📐 大小', '根据模型上的当前位置自动选取理想大小', self._auto_fit_current_decal_size),
        ]):
            bz = QPushButton(z_lbl)
            bz.setToolTip(z_tip)
            if z_idx == 0:
                bz.setProperty("accent", "sparta")
            bz.clicked.connect(z_fn)
            auto_grid.addWidget(bz, z_idx // 2, z_idx % 2)
        vp.addLayout(auto_grid)

        self.chkDecalAutoWrap = QCheckBox('对齐并按形状包裹')
        self.chkDecalAutoWrap.setChecked(True)
        self.chkDecalAutoWrap.setToolTip('平滑不规则三角形，让文字保持水平，并均匀环绕弯曲的胸部/背部/枪管')
        self.chkDecalAutoWrap.toggled.connect(self._schedule_decal_preview)
        vp.addWidget(self.chkDecalAutoWrap)

        self.chkDecalAutoSize = QCheckBox('点击模型时自动调整大小')
        self.chkDecalAutoSize.setChecked(True)
        self.chkDecalAutoSize.setToolTip('点击模型时自动按表面宽度适配文字大小')
        vp.addWidget(self.chkDecalAutoSize)

        self.btnPlaceDecalMode = QPushButton('🎯 点击 / 直接在 3D 上拖动')
        self.btnPlaceDecalMode.clicked.connect(self._arm_decal_click)
        vp.addWidget(self.btnPlaceDecalMode)

        self.lblDecalQuality = QLabel('点击上方自动叠加按钮或点击 3D 模型。')
        self.lblDecalQuality.setWordWrap(True)
        self.lblDecalQuality.setStyleSheet("color: #9AA7B8; font-size: 11px;")
        vp.addWidget(self.lblDecalQuality)

        # 1-click ad templates
        pr_row = QGridLayout()
        pr_row.setSpacing(4)
        for idx, (pkey, pdata) in enumerate(AD_TEXT_PRESETS.items()):
            bp = QPushButton(pdata["label"])
            bp.setToolTip(f"快速广告模板：{pdata['text']}")
            bp.clicked.connect(lambda _=False, k=pkey: self._apply_decal_preset(k))
            pr_row.addWidget(bp, idx // 2, idx % 2)
        vp.addLayout(pr_row)

        src_row = QHBoxLayout()
        self.btnDecalModeText = QPushButton('文字 / 广告')
        self.btnDecalModeText.clicked.connect(self._set_decal_source_text)
        self.btnDecalPickLogo = QPushButton('PNG 标志...')
        self.btnDecalPickLogo.clicked.connect(self._pick_decal_logo)
        src_row.addWidget(self.btnDecalModeText)
        src_row.addWidget(self.btnDecalPickLogo)
        vp.addLayout(src_row)

        self.lblDecalSource = QLabel('来源：文字（实时预览）')
        self.lblDecalSource.setWordWrap(True)
        self.lblDecalSource.setStyleSheet("color: #E8C067; font-size: 11px; font-weight: 600;")
        vp.addWidget(self.lblDecalSource)
        lay.addWidget(gbPlace)

        gb = QGroupBox('2. 文字、样式和底衬')
        f = QFormLayout(gb)
        f.setSpacing(5)

        self.edDecalText = QPlainTextEdit("CS-SPARTA.COM")
        self.edDecalText.setPlaceholderText('文字或广告（用 Enter 分成 2–3 行）...')
        self.edDecalText.setMaximumHeight(54)
        self.edDecalText.textChanged.connect(self._schedule_decal_preview)
        f.addRow('文字：', self.edDecalText)

        self.cbDecalProj = QComboBox()
        self.cbDecalProj.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbDecalProj.setMinimumContentsLength(14)
        self.cbDecalProj.addItem('3D 投影（各处平整）', "3d")
        self.cbDecalProj.addItem('2D UV 贴合（按贴图）', "2d")
        self.cbDecalProj.currentIndexChanged.connect(self._schedule_decal_preview)
        f.addRow('模式：', self.cbDecalProj)

        self.chkDecalCrossTex = QCheckBox('捕获相邻贴图（跨接缝）')
        self.chkDecalCrossTex.setChecked(False)
        self.chkDecalCrossTex.toggled.connect(self._schedule_decal_preview)
        f.addRow(self.chkDecalCrossTex)

        # Live 3D Size slider + spinbox
        sz_row = QHBoxLayout()
        self.slDecalSize = QSlider(Qt.Orientation.Horizontal)
        self.slDecalSize.setRange(15, 450)  # 1.5 .. 45.0 GoldSrc units
        self.slDecalSize.setValue(110)
        self.spDecalWidth3d = QDoubleSpinBox()
        self.spDecalWidth3d.setRange(1.5, 45.0)
        self.spDecalWidth3d.setSingleStep(0.5)
        self.spDecalWidth3d.setValue(11.0)
        self.spDecalWidth3d.setDecimals(1)
        self.slDecalSize.valueChanged.connect(lambda v: (self.spDecalWidth3d.blockSignals(True), self.spDecalWidth3d.setValue(v / 10.0), self.spDecalWidth3d.blockSignals(False), self._schedule_decal_preview()))
        self.spDecalWidth3d.valueChanged.connect(lambda v: (self.slDecalSize.blockSignals(True), self.slDecalSize.setValue(int(round(v * 10))), self.slDecalSize.blockSignals(False), self._schedule_decal_preview()))
        sz_row.addWidget(self.slDecalSize, 1)
        sz_row.addWidget(self.spDecalWidth3d)
        f.addRow('3D 上的大小：', sz_row)

        # Live Rotation slider + spinbox
        rot_row = QHBoxLayout()
        self.slDecalRot = QSlider(Qt.Orientation.Horizontal)
        self.slDecalRot.setRange(-180, 180)
        self.slDecalRot.setValue(0)
        self.spDecalRot = QSpinBox()
        self.spDecalRot.setRange(-180, 180)
        self.spDecalRot.setValue(0)
        self.spDecalRot.setSuffix("°")
        self.slDecalRot.valueChanged.connect(lambda v: (self.spDecalRot.blockSignals(True), self.spDecalRot.setValue(v), self.spDecalRot.blockSignals(False), self._schedule_decal_preview()))
        self.spDecalRot.valueChanged.connect(lambda v: (self.slDecalRot.blockSignals(True), self.slDecalRot.setValue(v), self.slDecalRot.blockSignals(False), self._schedule_decal_preview()))
        rot_row.addWidget(self.slDecalRot, 1)
        rot_row.addWidget(self.spDecalRot)
        f.addRow('旋转：', rot_row)

        self.cbDecalFont = QComboBox()
        for k in AVAILABLE_FONTS:
            self.cbDecalFont.addItem(k)
        self.cbDecalFont.currentIndexChanged.connect(self._schedule_decal_preview)
        f.addRow('字体：', self.cbDecalFont)

        self.cbDecalStyle = QComboBox()
        for k, lbl in [("normal", '普通 + 描边'), ("metallic", '金属文字'), ("engrave", '雕刻'), ("relief", '浮雕'), ("glow", '发光（霓虹）')]:
            self.cbDecalStyle.addItem(lbl, k)
        self.cbDecalStyle.currentIndexChanged.connect(self._schedule_decal_preview)
        f.addRow('特效：', self.cbDecalStyle)

        col_row = QHBoxLayout()
        self.btnDecalColor = QPushButton("#F5C542"); self.btnDecalColor.clicked.connect(self._pick_decal_color)
        self.btnDecalStrokeColor = QPushButton("#111111"); self.btnDecalStrokeColor.clicked.connect(self._pick_decal_stroke_color)
        self.spDecalStroke = QSpinBox(); self.spDecalStroke.setRange(0, 8); self.spDecalStroke.setValue(2); self.spDecalStroke.setSuffix("px")
        self.spDecalStroke.valueChanged.connect(self._schedule_decal_preview)
        col_row.addWidget(self.btnDecalColor); col_row.addWidget(self.btnDecalStrokeColor); col_row.addWidget(self.spDecalStroke)
        f.addRow('文字/描边：', col_row)

        self.spDecalSize = QSpinBox(); self.spDecalSize.setRange(10, 128); self.spDecalSize.setValue(40); self.spDecalSize.setSuffix("px")
        self.spDecalSize.setToolTip('印章字体分辨率（在 2D UV 模式下决定像素尺寸）')
        self.spDecalSize.valueChanged.connect(self._schedule_decal_preview)
        self.spDecalOpacity = QSpinBox(); self.spDecalOpacity.setRange(10, 100); self.spDecalOpacity.setValue(100); self.spDecalOpacity.setSuffix("%")
        self.spDecalOpacity.valueChanged.connect(self._schedule_decal_preview)
        op_row = QHBoxLayout()
        op_row.addWidget(self.spDecalSize); op_row.addWidget(self.spDecalOpacity)
        f.addRow('字体/透明度：', op_row)

        self.spDecalCurve = QDoubleSpinBox(); self.spDecalCurve.setRange(-1.0, 1.0); self.spDecalCurve.setSingleStep(0.1); self.spDecalCurve.setValue(0.0)
        self.spDecalCurve.valueChanged.connect(self._schedule_decal_preview)
        f.addRow('曲率：', self.spDecalCurve)

        fl_row = QHBoxLayout()
        self.chkDecalShadow = QCheckBox('阴影'); self.chkDecalShadow.setChecked(True); self.chkDecalShadow.toggled.connect(self._schedule_decal_preview)
        self.chkDecalFlipH = QCheckBox('水平镜像'); self.chkDecalFlipH.toggled.connect(self._schedule_decal_preview)
        self.chkDecalFlipV = QCheckBox('镜像 V'); self.chkDecalFlipV.toggled.connect(self._schedule_decal_preview)
        fl_row.addWidget(self.chkDecalShadow); fl_row.addWidget(self.chkDecalFlipH); fl_row.addWidget(self.chkDecalFlipV)
        f.addRow(fl_row)

        # Readable Ad Banner Plate
        self.chkDecalBg = QCheckBox('底板（广告横幅底）')
        self.chkDecalBg.toggled.connect(self._schedule_decal_preview)
        f.addRow(self.chkDecalBg)

        bg_row = QHBoxLayout()
        self.btnDecalBgCol = QPushButton("#0E131D"); self.btnDecalBgCol.clicked.connect(self._pick_decal_bg_color)
        self.btnDecalBorderCol = QPushButton("#F5C542"); self.btnDecalBorderCol.clicked.connect(self._pick_decal_border_color)
        self.spDecalBgOp = QSpinBox(); self.spDecalBgOp.setRange(15, 100); self.spDecalBgOp.setValue(82); self.spDecalBgOp.setSuffix("%")
        self.spDecalBgOp.valueChanged.connect(self._schedule_decal_preview)
        bg_row.addWidget(self.btnDecalBgCol); bg_row.addWidget(self.btnDecalBorderCol); bg_row.addWidget(self.spDecalBgOp)
        f.addRow('背景/边框：', bg_row)
        lay.addWidget(gb)

        gbMgr = QGroupBox('3. 保存到模型（.mdl）')
        vm = QVBoxLayout(gbMgr)
        act_row = QHBoxLayout()
        bPin = QPushButton('✔ 固定')
        bPin.setProperty("accent", "ok")
        bPin.setToolTip('将当前文字固定在模型上，以便在另一部位放置下一个')
        bPin.clicked.connect(self._commit_current_decal)
        bClrPrev = QPushButton('✕ 移除预览')
        bClrPrev.clicked.connect(self._clear_decal_preview)
        act_row.addWidget(bPin, 2); act_row.addWidget(bClrPrev, 1)
        vm.addLayout(act_row)

        self.listPlacedDecals = QListWidget()
        self.listPlacedDecals.setMaximumHeight(80)
        vm.addWidget(self.listPlacedDecals)

        del_row = QHBoxLayout()
        bDelD = QPushButton('- 删除'); bDelD.clicked.connect(self._delete_selected_placed_decal)
        bClrAll = QPushButton('清除全部'); bClrAll.clicked.connect(self._clear_all_placed_decals)
        del_row.addWidget(bDelD); del_row.addWidget(bClrAll)
        vm.addLayout(del_row)

        bSaveMdl = QPushButton('💾 到 .mdl 贴图（0 额外 tris）')
        bSaveMdl.setProperty("accent", "sparta")
        bSaveMdl.setToolTip('立即将所有文字烘焙到模型贴图中，无需重新编译')
        bSaveMdl.clicked.connect(self._save_decals_to_mdl)
        vm.addWidget(bSaveMdl)

        bHdSticker = QPushButton('🏷 HD 贴纸（始终平整！）')
        bHdSticker.setProperty("accent", "ok")
        bHdSticker.setToolTip('瞬间（<0.5 秒，无需 studiomdl.exe）贴上贴合弯曲的 3D 贴纸，自带清晰的 256px 贴图——即使在镜像 UV 和 15+ MB 包上也能工作！')
        bHdSticker.clicked.connect(self._bake_hd_3d_sticker)
        vm.addWidget(bHdSticker)

        b3dText = QPushButton('立体 3D 文字（几何体）')
        b3dText.clicked.connect(self._bake_3d_extruded_text)
        vm.addWidget(b3dText)
        lay.addWidget(gbMgr)

        lay.addStretch(1)
        return w

    # --- Tab 5: 3D Texture Paint & UV Editor (Sections 9 & 10) ---
    def _build_tab_paint_uv(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb1 = QGroupBox('3D 表面绘制（带图层的 Texture Paint）')
        f1 = QFormLayout(gb1)

        self.cbPaintTool = QComboBox()
        for k, lbl in [
            ("brush", '画笔'),
            ("clone", '补丁/克隆 (Alt+点击)'),
            ("eraser", '橡皮擦'),
            ("fill", '图层填充'),
            ("eyedropper", '取色器'),
            ("gradient", '渐变'),
            ("blur", '模糊'),
            ("restore", '恢复原版'),
        ]:
            self.cbPaintTool.addItem(lbl, k)
        self.cbPaintTool.setToolTip('提示：在「修补 / 克隆」模式下，在干净区域按住 Alt+左键，然后用左键在他人广告/标志上涂抹。')
        f1.addRow('工具：', self.cbPaintTool)

        self.btnPaintCol = QPushButton("#DA2424"); self.btnPaintCol.clicked.connect(self._pick_paint_color)
        f1.addRow('画笔颜色：', self.btnPaintCol)

        self.spBrushRad = QSpinBox(); self.spBrushRad.setRange(1, 80); self.spBrushRad.setValue(10)
        self.spBrushHard = QSpinBox(); self.spBrushHard.setRange(5, 100); self.spBrushHard.setValue(65); self.spBrushHard.setSuffix("%")
        self.spBrushOp = QSpinBox(); self.spBrushOp.setRange(5, 100); self.spBrushOp.setValue(90); self.spBrushOp.setSuffix("%")
        f1.addRow('半径 px：', self.spBrushRad); f1.addRow('硬度：', self.spBrushHard); f1.addRow('透明度：', self.spBrushOp)

        self.chkPaintSym = QCheckBox('对称（X 镜像）')
        f1.addRow(self.chkPaintSym)

        bStartPaint = QPushButton('启用直接在 3D 模型上绘制')
        bStartPaint.setProperty("accent", "sparta")
        bStartPaint.clicked.connect(self._activate_paint_mode)
        f1.addRow(bStartPaint)

        self.listLayers = QListWidget(); self.listLayers.setMaximumHeight(90)
        self.listLayers.currentRowChanged.connect(self._on_layer_changed)
        f1.addRow('图层：', self.listLayers)

        hl = QHBoxLayout()
        bAddL = QPushButton('+ 图层'); bAddL.clicked.connect(self._add_paint_layer)
        bDelL = QPushButton('- 图层'); bDelL.clicked.connect(self._del_paint_layer)
        bRstL = QPushButton('重置'); bRstL.clicked.connect(self._restore_paint_texture)
        hl.addWidget(bAddL); hl.addWidget(bDelL); hl.addWidget(bRstL)
        f1.addRow(hl)

        bCommitPaint = QPushButton('将图层烘焙到模型 (.mdl)')
        bCommitPaint.setProperty("accent", "ok")
        bCommitPaint.clicked.connect(self._commit_paint_to_mdl)
        f1.addRow(bCommitPaint)
        lay.addWidget(gb1)

        gb2 = QGroupBox('贴图、标志与 UV 编辑器')
        f2 = QFormLayout(gb2)
        self.chkTfFlat = QCheckBox("Flatshade"); self.chkTfChrome = QCheckBox("Chrome")
        self.chkTfFull = QCheckBox("Fullbright"); self.chkTfAdd = QCheckBox("Additive"); self.chkTfMask = QCheckBox("Masked ({)")
        f2.addRow(self.chkTfChrome, self.chkTfMask)
        f2.addRow(self.chkTfAdd, self.chkTfFull)
        f2.addRow(self.chkTfFlat)

        bUvEdit = QPushButton('2D UV 编辑器和 PNG 模板 (Photoshop/GIMP)...')
        bUvEdit.setProperty("accent", "sparta")
        bUvEdit.clicked.connect(self._open_uv_editor_dlg)
        bPalConv = QPushButton('GoldSrc 调色板转换器（256 色）+ *T.mdl...')
        bPalConv.setProperty("accent", "sparta")
        bPalConv.clicked.connect(self._open_palette_dlg)
        bWadMgr = QPushButton('WAD3 管理器（解包 / 构建 / 绑定）...')
        bWadMgr.setProperty("accent", "ok")
        bWadMgr.clicked.connect(self._open_wad_dlg)
        bSaveFl = QPushButton('保存贴图标志'); bSaveFl.clicked.connect(self._save_tex_flags)
        bRepTex = QPushButton('从 PNG/BMP/TGA/JPG 替换贴图...'); bRepTex.clicked.connect(self._replace_selected_texture)
        bExpTex = QPushButton('导出贴图 (PNG/BMP/TGA/JPG)...'); bExpTex.clicked.connect(self._export_selected_texture)
        bResize = QPushButton('调整大小 + PSNR 质量评估'); bResize.clicked.connect(self._resize_selected_texture)
        bDedup = QPushButton('清理重复和未使用的贴图'); bDedup.clicked.connect(self._dedup_textures)
        bUvBox = QPushButton('自动 UV 展开（所选材质的 Box Unwrap）'); bUvBox.clicked.connect(self._auto_uv_unwrap)
        for b in (bUvEdit, bPalConv, bWadMgr, bSaveFl, bRepTex, bExpTex, bResize, bDedup, bUvBox):
            f2.addRow(b)
        lay.addWidget(gb2)
        lay.addStretch(1)
        return w

    # --- Tab 6: Geometry Editor (Section 11) ---
    def _build_tab_geom(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb1 = QGroupBox('3D 变换（实时预览）')
        f = QFormLayout(gb1)

        def vec3_row(vals, step=0.5):
            hb = QHBoxLayout()
            sps = []
            for v in vals:
                sp = QDoubleSpinBox(); sp.setRange(-500, 500); sp.setSingleStep(step); sp.setValue(v)
                sp.valueChanged.connect(self._update_live_tr)
                hb.addWidget(sp); sps.append(sp)
            return hb, sps

        h_t, self.spTrT = vec3_row([0, 0, 0], 1.0)
        h_r, self.spTrR = vec3_row([0, 0, 0], 5.0)
        h_s, self.spTrS = vec3_row([1, 1, 1], 0.05)
        f.addRow('偏移 X/Y/Z：', h_t); f.addRow('旋转 °：', h_r); f.addRow('缩放：', h_s)

        self.cbMirror = QComboBox()
        for k, lbl in [("", '否'), ("x", 'X 镜像（左撇子/右撇子）'), ("y", '镜像 Y'), ("z", 'Z 镜像')]:
            self.cbMirror.addItem(lbl, k)
        f.addRow('反射：', self.cbMirror)

        self.spSnap = QDoubleSpinBox(); self.spSnap.setRange(0.0, 16.0); self.spSnap.setValue(0.0); self.spSnap.setSingleStep(0.5)
        f.addRow('吸附到网格：', self.spSnap)

        self.chkGCenter = QCheckBox('XY 居中'); self.chkGGround = QCheckBox('放到地面 Z=0')
        self.chkGFlip = QCheckBox('翻转法线'); self.chkGRecalc = QCheckBox('重新计算法线')
        f.addRow(self.chkGCenter, self.chkGGround); f.addRow(self.chkGFlip, self.chkGRecalc)

        bApplyTr = QPushButton('应用 3D 变换'); bApplyTr.setProperty("accent", "sparta"); bApplyTr.clicked.connect(self._apply_geom_transform)
        f.addRow(bApplyTr)
        lay.addWidget(gb1)

        gb2 = QGroupBox('拓扑建模（保留 UV + 骨骼）')
        g2 = QGridLayout(gb2)
        self.spTopoAmt = QDoubleSpinBox(); self.spTopoAmt.setRange(0.01, 20.0); self.spTopoAmt.setValue(0.35); self.spTopoAmt.setSingleStep(0.1)
        g2.addWidget(QLabel('参数：'), 0, 0); g2.addWidget(self.spTopoAmt, 0, 1)
        ops = [
            ("extrude", "Extrude"), ("bevel", "Bevel"), ("subdivide", "Subdivide"), ("smooth", "Smooth"),
            ("merge_verts", "Merge Verts"), ("symmetry_x", "Symmetry X"), ("fill_holes", "Fill Holes"), ("fix_damaged", "Fix Damaged"),
            ("duplicate", "Duplicate"), ("delete", "Delete Mat"),
        ]
        for i, (code, title) in enumerate(ops):
            b = QPushButton(title)
            b.clicked.connect(lambda _=False, op=code: self._apply_topo_op(op))
            g2.addWidget(b, 1 + i // 2, i % 2)
        bMeas = QPushButton('测量模型精确尺寸'); bMeas.clicked.connect(self._measure_model)
        g2.addWidget(bMeas, 7, 0, 1, 2)
        lay.addWidget(gb2)
        lay.addStretch(1)
        return w

    # --- Tab 7: Skeleton & Hitboxes / Attachments (Sections 12 & 15) ---
    def _build_tab_rig_hb(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb1 = QGroupBox('骨架与骨骼编辑器')
        f1 = QFormLayout(gb1)
        self.cbBones = QComboBox()
        f1.addRow('骨骼：', self.cbBones)
        self.edBoneName = QLineEdit(); self.edBoneName.setPlaceholderText('新骨骼名称...')
        f1.addRow('名称：', self.edBoneName)
        hb1 = QHBoxLayout()
        bRen = QPushButton('重命名'); bRen.clicked.connect(lambda: self._edit_skeleton("rename"))
        bAdd = QPushButton('+ 添加'); bAdd.clicked.connect(lambda: self._edit_skeleton("add"))
        bDel = QPushButton('删除'); bDel.clicked.connect(lambda: self._edit_skeleton("delete"))
        hb1.addWidget(bRen); hb1.addWidget(bAdd); hb1.addWidget(bDel)
        f1.addRow(hb1)

        gb2 = QGroupBox('命中盒编辑器 (CS 1.6)')
        f2 = QFormLayout(gb2)
        self.chkHbLock = QCheckBox('防止命中盒被意外修改'); self.chkHbLock.setChecked(True)
        self.chkHbLock.toggled.connect(lambda v: setattr(self, "hitbox_locked", v))
        f2.addRow(self.chkHbLock)

        self.cbHitbox = QComboBox(); self.cbHitbox.currentIndexChanged.connect(self._sync_hitbox_fields)
        f2.addRow('命中盒：', self.cbHitbox)
        self.spHbGroup = QSpinBox(); self.spHbGroup.setRange(0, 8)
        f2.addRow("Hitgroup (1=Head..):", self.spHbGroup)
        self.edHbMin = QLineEdit(); self.edHbMax = QLineEdit()
        f2.addRow("bbmin (X Y Z):", self.edHbMin); f2.addRow("bbmax (X Y Z):", self.edHbMax)

        # v1.6.0 Feature 6: Live interactive 3D hitbox Center & Size sliders + Ctrl+click picking in 3D!
        hb_c_row = QHBoxLayout()
        self.spHbCenter: list[QDoubleSpinBox] = []
        for _ in range(3):
            sp = QDoubleSpinBox(); sp.setRange(-250.0, 250.0); sp.setSingleStep(0.5); sp.setDecimals(2)
            sp.valueChanged.connect(self._on_hitbox_sliders_changed)
            hb_c_row.addWidget(sp); self.spHbCenter.append(sp)
        f2.addRow('中心 X/Y/Z：', hb_c_row)

        hb_s_row = QHBoxLayout()
        self.spHbSize: list[QDoubleSpinBox] = []
        for _ in range(3):
            sp = QDoubleSpinBox(); sp.setRange(0.5, 250.0); sp.setSingleStep(0.5); sp.setDecimals(2); sp.setValue(6.0)
            sp.valueChanged.connect(self._on_hitbox_sliders_changed)
            hb_s_row.addWidget(sp); self.spHbSize.append(sp)
        f2.addRow('尺寸 X/Y/Z：', hb_s_row)

        lblHbTip = QLabel('提示：开启上方的「命中盒」，并在 3D 中 Ctrl+点击命中盒以快速选择。')
        lblHbTip.setWordWrap(True); lblHbTip.setStyleSheet("color: #9AA7B8; font-size: 11px;")
        f2.addRow(lblHbTip)

        bSaveHb = QPushButton('保存命中盒（二进制补丁）'); bSaveHb.clicked.connect(self._save_hitbox_patch)
        bCmpHb = QPushButton('与 Steam CS 1.6 标准对比 (sas.mdl)'); bCmpHb.setProperty("accent", "ok"); bCmpHb.clicked.connect(self._compare_hitboxes_cs16)
        bFairHb = QPushButton('命中盒公平性 & Auto-Fit（CS 1.6 标准）...'); bFairHb.setProperty("accent", "sparta"); bFairHb.clicked.connect(self._open_hitbox_fairplay_dlg)
        f2.addRow(bSaveHb); f2.addRow(bCmpHb); f2.addRow(bFairHb)

        # Full CS 1.6 Attachments Editor (CRUD + Live 3D XYZ Crosshair + 3D Click + 5 CS 1.6 Presets)
        gb3 = QGroupBox('附件编辑器 / Attachments（CS 1.6 最多 4 个）')
        f3 = QFormLayout(gb3)
        self.cbAttach = QComboBox()
        self.cbAttach.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbAttach.setMinimumContentsLength(12)
        self.cbAttach.currentIndexChanged.connect(self._sync_attach_fields)
        f3.addRow('附件：', self.cbAttach)

        self.edAttName = QLineEdit(); self.edAttName.setPlaceholderText("muzzle / shell / head_hat...")
        f3.addRow('名称：', self.edAttName)

        self.cbAttBone = QComboBox()
        self.cbAttBone.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbAttBone.setMinimumContentsLength(12)
        self.cbAttBone.currentIndexChanged.connect(self._preview_attach_live)
        f3.addRow('骨骼：', self.cbAttBone)

        self.spAttType = QSpinBox(); self.spAttType.setRange(0, 16)
        f3.addRow('类型：', self.spAttType)

        att_xyz = QHBoxLayout()
        self.spAttOrg: list[QDoubleSpinBox] = []
        for _ in range(3):
            sp = QDoubleSpinBox(); sp.setRange(-500.0, 500.0); sp.setDecimals(2); sp.setSingleStep(0.5)
            sp.valueChanged.connect(self._preview_attach_live)
            att_xyz.addWidget(sp); self.spAttOrg.append(sp)
        f3.addRow("X / Y / Z:", att_xyz)

        row_att_act = QHBoxLayout()
        bSaveAtt = QPushButton('保存'); bSaveAtt.setProperty("accent", "sparta"); bSaveAtt.clicked.connect(self._save_attach_patch)
        bAddAtt = QPushButton('+ 添加'); bAddAtt.setProperty("accent", "ok"); bAddAtt.clicked.connect(self._add_attachment)
        bDelAtt = QPushButton('删除'); bDelAtt.clicked.connect(self._delete_attachment)
        row_att_act.addWidget(bSaveAtt); row_att_act.addWidget(bAddAtt); row_att_act.addWidget(bDelAtt)
        f3.addRow(row_att_act)

        bPickAtt = QPushButton('点击 3D 模型放置（自动骨骼 + XYZ）')
        bPickAtt.clicked.connect(self._start_att_click_mode)
        f3.addRow(bPickAtt)

        pr_grid = QGridLayout()
        for pi, (pkey, plbl) in enumerate([
            ("muzzle", '枪口 (#0)'),
            ("shell", '弹壳 (#1)'),
            ("head_hat", '头部'),
            ("back_weapon", '背部'),
            ("right_hand", '右手'),
        ]):
            bp = QPushButton(plbl)
            bp.clicked.connect(lambda _=False, k=pkey: self._apply_att_preset(k))
            pr_grid.addWidget(bp, pi // 3, pi % 3)
        f3.addRow('预设：', pr_grid)
        lay.addWidget(gb3)
        lay.addWidget(gb2)
        lay.addWidget(gb1)
        lay.addStretch(1)
        return w

    # --- Tab 8: Specialized CS 1.6 Wizards (Sections 14, 16 & v1.3.0 Features 1 & 3) ---
    def _build_tab_cs16(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)

        # Feature 1: Live Player Mannequin & MOVETYPE_FOLLOW Accessory Fitting
        gbMan = QGroupBox('在 CS 1.6 玩家身上试戴帽子 / 翅膀 / p_')
        fm = QFormLayout(gbMan)
        self.chkMannequinShow = QCheckBox('在 3D 窗口中显示玩家假人')
        self.chkMannequinShow.toggled.connect(self._toggle_mannequin)
        fm.addRow(self.chkMannequinShow)

        man_row = QHBoxLayout()
        self.cbMannequinPlayer = QComboBox()
        self.cbMannequinPlayer.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbMannequinPlayer.setMinimumContentsLength(10)
        for p_ref in find_reference_player_models():
            self.cbMannequinPlayer.addItem(p_ref.name, str(p_ref))
        self.cbMannequinPlayer.currentIndexChanged.connect(lambda: self._toggle_mannequin(True) if self.chkMannequinShow.isChecked() else None)
        bPickMan = QPushButton("...")
        bPickMan.setToolTip('选择自己的 CS 1.6 玩家 .mdl 进行试穿')
        bPickMan.clicked.connect(self._pick_custom_mannequin)
        man_row.addWidget(self.cbMannequinPlayer, 1); man_row.addWidget(bPickMan)
        fm.addRow('玩家：', man_row)

        self.cbMannequinBone = QComboBox()
        for b_key, b_lbl in MANNEQUIN_BONE_PRESETS:
            self.cbMannequinBone.addItem(b_lbl, b_key)
        self.cbMannequinBone.currentIndexChanged.connect(self._update_mannequin_live)
        fm.addRow('骨骼：', self.cbMannequinBone)

        self.cbMannequinPose = QComboBox()
        for pk, pl in [("idle", '站立 (idle)'), ("run", '奔跑 (run)'), ("crouch_idle", '蹲坐 (crouch)')]:
            self.cbMannequinPose.addItem(pl, pk)
        self.cbMannequinPose.currentIndexChanged.connect(self._update_mannequin_pose)
        fm.addRow('姿势：', self.cbMannequinPose)

        self.slMannequinAlpha = QSlider(Qt.Orientation.Horizontal)
        self.slMannequinAlpha.setRange(20, 100); self.slMannequinAlpha.setValue(82)
        self.slMannequinAlpha.valueChanged.connect(lambda v: self.viewport.set_mannequin_alpha(v / 100.0))
        fm.addRow('玩家透明度：', self.slMannequinAlpha)

        def _man_vec(vals, lo, hi, step):
            hb = QHBoxLayout()
            out_s = []
            for v in vals:
                sp = QDoubleSpinBox(); sp.setRange(lo, hi); sp.setSingleStep(step); sp.setValue(v)
                sp.valueChanged.connect(self._update_mannequin_live)
                hb.addWidget(sp); out_s.append(sp)
            return hb, out_s

        hm_t, self.spManT = _man_vec([0.0, 0.0, 0.0], -100.0, 100.0, 0.5)
        hm_r, self.spManR = _man_vec([0.0, 0.0, 0.0], -180.0, 180.0, 5.0)
        fm.addRow('偏移 X/Y/Z：', hm_t); fm.addRow('旋转 °：', hm_r)
        self.spManScale = QDoubleSpinBox(); self.spManScale.setRange(0.05, 5.0); self.spManScale.setValue(1.0); self.spManScale.setSingleStep(0.05)
        self.spManScale.valueChanged.connect(self._update_mannequin_live)
        fm.addRow('缩放：', self.spManScale)

        bBakeMan = QPushButton('烘焙到玩家骨骼 (.mdl MOVETYPE_FOLLOW)')
        bBakeMan.setProperty("accent", "sparta")
        bBakeMan.clicked.connect(self._bake_mannequin_accessory)
        fm.addRow(bBakeMan)
        lay.addWidget(gbMan)

        # Feature 3: First-Person Viewmodel Master (Crosshair, 4:3/16:9, $origin, LH <-> RH)
        gbVm = QGroupBox('v_ 武器向导（第一人称、准星、$origin、LH ↔ RH）')
        fv = QFormLayout(gbVm)
        row_hud = QHBoxLayout()
        self.chkFpvCrosshair = QCheckBox('CS 1.6 准星')
        self.chkFpvCrosshair.toggled.connect(lambda v: self._set_vp("show_cs16_crosshair", v))
        self.cbFpvGuide = QComboBox()
        for gk, gl in [("off", '边框：关'), ("4:3", '4:3 边框'), ("16:9", '画框 16:9')]:
            self.cbFpvGuide.addItem(gl, gk)
        self.cbFpvGuide.currentIndexChanged.connect(lambda: self._set_vp("fpv_aspect_guide", self.cbFpvGuide.currentData()))
        row_hud.addWidget(self.chkFpvCrosshair); row_hud.addWidget(self.cbFpvGuide)
        fv.addRow(row_hud)

        bFpvEnter = QPushButton('「第一人称」视图 (FPV) + 准星')
        bFpvEnter.clicked.connect(self._enter_viewmodel_fpv)
        fv.addRow(bFpvEnter)

        row_fov = QHBoxLayout()
        self.cbFpvFov = QComboBox()
        for fv_v, fv_lbl in [(74.0, "FOV 74° (GoldSrc)"), (90.0, "FOV 90° (CS 1.6)"), (105.0, "FOV 105° (Wide)")]:
            self.cbFpvFov.addItem(fv_lbl, fv_v)
        self.cbFpvFov.currentIndexChanged.connect(lambda: self.viewport.set_fpv_fov(float(self.cbFpvFov.currentData() or 74.0)))
        self.chkFpvLeftHand = QCheckBox("cl_righthand 0")
        self.chkFpvLeftHand.setToolTip('无需重新编译即可即时预览第一人称左手')
        self.chkFpvLeftHand.toggled.connect(self.viewport.set_fpv_left_hand)
        row_fov.addWidget(self.cbFpvFov, 1); row_fov.addWidget(self.chkFpvLeftHand)
        fv.addRow('概览 / 手臂：', row_fov)

        hv_o = QHBoxLayout()
        self.spVmOff: list[QDoubleSpinBox] = []
        for _ in range(3):
            sp = QDoubleSpinBox(); sp.setRange(-40.0, 40.0); sp.setSingleStep(0.25); sp.setValue(0.0)
            sp.valueChanged.connect(self._update_viewmodel_live)
            hv_o.addWidget(sp); self.spVmOff.append(sp)
        fv.addRow('偏移 X/Y/Z：', hv_o)

        self.spVmYaw = QDoubleSpinBox(); self.spVmYaw.setRange(-180.0, 180.0); self.spVmYaw.setSingleStep(1.0); self.spVmYaw.setValue(0.0)
        self.spVmYaw.valueChanged.connect(self._update_viewmodel_live)
        fv.addRow('Yaw 旋转 °：', self.spVmYaw)

        row_vm_act = QHBoxLayout()
        bBakeVm = QPushButton('将 $origin 烘焙到 .mdl')
        bBakeVm.setProperty("accent", "ok")
        bBakeVm.clicked.connect(lambda: self._bake_viewmodel_origin(False))
        bMirrorVm = QPushButton('手部镜像 (LH ↔ RH)')
        bMirrorVm.setProperty("accent", "sparta")
        bMirrorVm.clicked.connect(lambda: self._bake_viewmodel_origin(True))
        row_vm_act.addWidget(bBakeVm); row_vm_act.addWidget(bMirrorVm)
        fv.addRow(row_vm_act)
        lay.addWidget(gbVm)

        gb1 = QGroupBox('替换手臂与手套（v_ 武器）')
        f1 = QFormLayout(gb1)
        h1 = QHBoxLayout()
        self.edDonorHands = QLineEdit(); self.edDonorHands.setPlaceholderText('供体手臂/手套模型（.mdl）...')
        bH = QPushButton("..."); bH.clicked.connect(self._pick_donor_hands)
        h1.addWidget(self.edDonorHands, 1); h1.addWidget(bH)
        f1.addRow('手臂供体：', h1)
        self.spHandScale = QDoubleSpinBox(); self.spHandScale.setRange(0.2, 3.0); self.spHandScale.setValue(1.0); self.spHandScale.setSingleStep(0.05)
        f1.addRow('武器缩放：', self.spHandScale)
        bSwap = QPushButton('替换当前模型的手臂 / 手套'); bSwap.setProperty("accent", "sparta"); bSwap.clicked.connect(self._run_hands_swap)
        f1.addRow(bSwap)
        lay.addWidget(gb1)

        gb2 = QGroupBox('CS 1.6 专用工具')
        vl = QVBoxLayout(gb2)
        bMatFx = QPushButton('材质向导 ({masked} / Chrome / Fullbright)...'); bMatFx.setProperty("accent", "sparta"); bMatFx.clicked.connect(self._open_material_master_dlg)
        bInspect = QPushButton('检视向导 (Inspect) & 动画移植...'); bInspect.setProperty("accent", "sparta"); bInspect.clicked.connect(self._open_inspect_anim_dlg)
        bPort3d = QPushButton('CS:GO / Sketchfab 移植向导 (PBR → CS 1.6 .mdl)...'); bPort3d.setProperty("accent", "sparta"); bPort3d.clicked.connect(self._open_modern_port_dlg)
        bLayFlat = QPushButton('将 w_ 模型平放在地面上 (Z = 0)'); bLayFlat.setProperty("accent", "ok"); bLayFlat.clicked.connect(self._auto_lay_w_flat)
        bVpw = QPushButton('v_ / p_ / w_ 套件生成向导...'); bVpw.setProperty("accent", "ok"); bVpw.clicked.connect(self._open_vpw_wizard)
        bSpr = QPushButton('SPR 管理器 (.spr 和 HUD weapon_*.txt)...'); bSpr.setProperty("accent", "sparta"); bSpr.clicked.connect(self._open_spr_dlg)
        bCmpSide = QPushButton('并排比较模型（Side-by-Side）...'); bCmpSide.clicked.connect(lambda: self._dlg_compare_model("side_by_side"))
        bCmpGhost = QPushButton('叠加原图 (Ghost Overlay)...'); bCmpGhost.clicked.connect(lambda: self._dlg_compare_model("ghost_overlay"))
        bCmpClr = QPushButton('移除对比模型'); bCmpClr.clicked.connect(lambda: self.viewport.set_compare_models([]))
        bHlmv = QPushButton('在 HLMV 中打开当前模型'); bHlmv.clicked.connect(lambda: self._launch_ext("hlmv"))
        bHlam = QPushButton('在 HLAM 中打开当前模型'); bHlam.clicked.connect(lambda: self._launch_ext("hlam"))
        for b in (bMatFx, bInspect, bPort3d, bLayFlat, bVpw, bSpr, bCmpSide, bCmpGhost, bCmpClr, bHlmv, bHlam):
            vl.addWidget(b)
        lay.addWidget(gb2)
        lay.addStretch(1)
        return w

    # --- Tab 9: Smart GoldSrc Validator (Section 18) ---
    def _build_tab_validator(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        gb = QGroupBox('智能 GoldSrc 验证器（检查并修复）')
        vl = QVBoxLayout(gb)
        self.cbValProfile = QComboBox()
        for k, v in COMPATIBILITY_PROFILES.items():
            self.cbValProfile.addItem(v["name_ru"], k)
        self.cbValProfile.currentIndexChanged.connect(self._refresh_validator)
        vl.addWidget(self.cbValProfile)

        hb = QHBoxLayout()
        bCheck = QPushButton('检查模型'); bCheck.setProperty("accent", "sparta"); bCheck.clicked.connect(self._refresh_validator)
        bFix = QPushButton('自动修复问题'); bFix.setProperty("accent", "ok"); bFix.clicked.connect(self._auto_fix_model)
        hb.addWidget(bCheck); hb.addWidget(bFix)
        vl.addLayout(hb)

        bDoctor = QPushButton('MDL 医生 ($bbox / anti-decompile / >2048 / *T.mdl)...')
        bDoctor.setProperty("accent", "sparta")
        bDoctor.clicked.connect(self._open_mdl_doctor_dlg)
        vl.addWidget(bDoctor)

        bDiff = QPushButton('两个 .mdl 深度 Diff 检查器（原版 vs 模改版）...')
        bDiff.setProperty("accent", "ok")
        bDiff.clicked.connect(self._open_mdl_diff_dlg)
        vl.addWidget(bDiff)

        self.listValid = QListWidget()
        vl.addWidget(self.listValid, 1)
        lay.addWidget(gb, 1)
        return w

    # --- Tab 10: Decompiler, pev_body/pev_skin Builder, QC Compiler & AMXX/ReAPI (Sections 17 & 22) ---
    def _build_tab_qc_amxx(self) -> QWidget:
        w = QWidget(); lay = QVBoxLayout(w)
        lay.setSpacing(6)

        gb1 = QGroupBox('1. MDL 反编译与 QC 项目')
        vl1 = QVBoxLayout(gb1)
        row_d1 = QHBoxLayout()
        bDecDir = QPushButton('📂 反编译到文件夹...')
        bDecDir.setProperty("accent", "sparta")
        bDecDir.setToolTip('将打开的 .mdl 模型解包到所选文件夹（QC + SMD + anims + BMP）')
        bDecDir.clicked.connect(self._decompile_to_folder)
        bOpenQc = QPushButton('📄 打开 .qc...')
        bOpenQc.setToolTip('打开磁盘上任意现有 .qc 文件进行编辑并编译为 .mdl')
        bOpenQc.clicked.connect(self._open_external_qc)
        row_d1.addWidget(bDecDir); row_d1.addWidget(bOpenQc)
        vl1.addLayout(row_d1)

        row_d2 = QHBoxLayout()
        bDecQuick = QPushButton('快速反编译')
        bDecQuick.clicked.connect(self._decompile_to_qc)
        bOpenFolder = QPushButton('📁 QC 文件夹')
        bOpenFolder.clicked.connect(self._open_qc_folder)
        bReloadQc = QPushButton('↻ 重新读取')
        bReloadQc.clicked.connect(self._reload_qc_from_disk)
        row_d2.addWidget(bDecQuick); row_d2.addWidget(bOpenFolder); row_d2.addWidget(bReloadQc)
        vl1.addLayout(row_d2)

        self.lblQcInfo = QLabel('QC 未打开——请反编译模型或打开 .qc')
        self.lblQcInfo.setWordWrap(True)
        self.lblQcInfo.setStyleSheet("color: #E8C067; font-size: 11px;")
        vl1.addWidget(self.lblQcInfo)
        lay.addWidget(gb1)

        gbAdd = QGroupBox('2. 添加子模型 (pev_body) 和皮肤 (pev_skin)')
        vl_add = QVBoxLayout(gbAdd)
        row_b = QHBoxLayout()
        bAddSub = QPushButton('+ 子模型 (pev_body)')
        bAddSub.setProperty("accent", "ok")
        bAddSub.setToolTip('将 .smd 或 .mdl 作为新子模型 ($bodygroup / pev_body) 直接添加到 QC')
        bAddSub.clicked.connect(self._qc_add_submodel)
        bAddBlank = QPushButton("+ blank")
        bAddBlank.setToolTip("在 $bodygroup 中添加空子模型 'blank'（以便通过 pev_body 隐藏部件）")
        bAddBlank.clicked.connect(self._qc_add_blank_submodel)
        row_b.addWidget(bAddSub, 3); row_b.addWidget(bAddBlank, 1)
        vl_add.addLayout(row_b)

        bAddSkin = QPushButton('+ 皮肤贴图（pev_skin / $texturegroup）')
        bAddSkin.setProperty("accent", "ok")
        bAddSkin.setToolTip('从 PNG/BMP/TGA/JPG 添加新皮肤 — 自动转换为 8-bit GoldSrc BMP 并写入 $texturegroup')
        bAddSkin.clicked.connect(self._qc_add_skin_family)
        vl_add.addWidget(bAddSkin)
        lay.addWidget(gbAdd)

        gbComp = QGroupBox('3. QC 编辑器与反向编译回 .mdl')
        vl_c = QVBoxLayout(gbComp)
        self.edQc = QPlainTextEdit(); self.edQc.setMinimumHeight(180)
        vl_c.addWidget(self.edQc)

        row_c = QHBoxLayout()
        bComp = QPushButton('⚙ 编译 → 3D')
        bComp.setProperty("accent", "sparta")
        bComp.setToolTip('保存 .qc，编译为 .mdl 并立即在 3D 窗口打开结果')
        bComp.clicked.connect(self._compile_from_qc)
        bCompSave = QPushButton('💾 组装为 .mdl...')
        bCompSave.setToolTip('编译 .qc 并把生成的 .mdl 保存到所选文件夹')
        bCompSave.clicked.connect(self._compile_qc_save_as)
        row_c.addWidget(bComp); row_c.addWidget(bCompSave)
        vl_c.addLayout(row_c)
        lay.addWidget(gbComp)

        gb2 = QGroupBox('4. 与 AMXX 1.10 和 ReAPI 集成')
        vl2 = QVBoxLayout(gb2)
        bGenSma = QPushButton('AMXX 1.10 + ReAPI 插件生成器（.sma + 编译）...')
        bGenSma.setProperty("accent", "sparta")
        bGenSma.clicked.connect(self._open_amxx_gen_dlg)
        bExpAmxx = QPushButton('导出 TXT / JSON / CSV / Pawn .inc')
        bExpAmxx.setProperty("accent", "ok")
        bExpAmxx.clicked.connect(self._dlg_export_amxx_all)
        bExpTree = QPushButton('构建 cstrike/models 文件夹 + FastDL')
        bExpTree.clicked.connect(self._export_single_server_tree)
        vl2.addWidget(bGenSma); vl2.addWidget(bExpAmxx); vl2.addWidget(bExpTree)
        lay.addWidget(gb2)
        lay.addStretch(1)
        return w

    # ------------------------------------------------------------------
    # Bottom Dock: Animation Timeline + Console Log (Section 13 & 23)
    # ------------------------------------------------------------------

    def _build_bottom_dock(self) -> None:
        self.bottomDock = QDockWidget(tr("dock_timeline"), self)
        self.bottomDock.setObjectName("BottomTimelineDock")
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(8, 5, 8, 5)
        lay.setSpacing(5)

        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.cbSeq = QComboBox()
        self.cbSeq.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbSeq.setMinimumContentsLength(14)
        self.cbSeq.setMinimumWidth(165)
        self.cbSeq.currentIndexChanged.connect(self._on_seq_changed)

        self.btnPlay = QPushButton(' 暂停')
        self.btnPlay.setIcon(get_icon("pause", "#F6C85A", 14, "#F6C85A"))
        self.btnPlay.setMinimumWidth(78)
        self.btnPlay.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btnPlay.clicked.connect(self._toggle_play)

        bPrev = QPushButton("-1")
        bPrev.setProperty("accent", "ghost")
        bPrev.setFixedWidth(32)
        bPrev.setToolTip('上一帧')
        bPrev.clicked.connect(lambda: self._step_frame(-1))

        bNext = QPushButton("+1")
        bNext.setProperty("accent", "ghost")
        bNext.setFixedWidth(32)
        bNext.setToolTip('下一帧')
        bNext.clicked.connect(lambda: self._step_frame(1))

        self.slFrame = QSlider(Qt.Orientation.Horizontal); self.slFrame.setRange(0, 1)
        self.slFrame.sliderMoved.connect(self._on_scrub)
        self.lblFrame = QLabel("0 / 0")
        self.lblFrame.setStyleSheet("color: #9EB0CA; font-weight: 600; min-width: 44px;")
        self.cbSpeed = QComboBox()
        for sp in (0.25, 0.5, 1.0, 1.5, 2.0):
            self.cbSpeed.addItem(f"{sp}x", sp)
        self.cbSpeed.setCurrentIndex(2)
        self.cbSpeed.currentIndexChanged.connect(lambda: setattr(self.viewport, "anim_speed", float(self.cbSpeed.currentData())))

        self.btnToggleTimelineDetails = QPushButton(' 日志')
        self.btnToggleTimelineDetails.setIcon(get_icon("log", "#A6B7D0", 14, "#F0BA49"))
        self.btnToggleTimelineDetails.setCheckable(True)
        self.btnToggleTimelineDetails.setProperty("accent", "ghost")
        self.btnToggleTimelineDetails.setToolTip('显示 / 隐藏 FPS、动画裁剪、WAV 事件和日志')
        self.btnToggleTimelineDetails.clicked.connect(self._toggle_timeline_details)

        row1.addWidget(self.cbSeq)
        row1.addWidget(self.btnPlay)
        row1.addWidget(bPrev)
        row1.addWidget(bNext)
        row1.addWidget(self.slFrame, 1)
        row1.addWidget(self.lblFrame)
        row1.addWidget(self.cbSpeed)
        row1.addWidget(self.btnToggleTimelineDetails)
        lay.addLayout(row1)

        self._timeline_row2_widget = QWidget()
        row2 = QHBoxLayout(self._timeline_row2_widget)
        row2.setContentsMargins(0, 2, 0, 0)
        row2.setSpacing(6)
        self.spSeqFps = QDoubleSpinBox(); self.spSeqFps.setRange(1.0, 200.0); self.spSeqFps.setValue(30.0)
        self.chkSeqLoop = QCheckBox("Loop")
        self.spTrimA = QSpinBox(); self.spTrimA.setRange(0, 5000); self.spTrimA.setPrefix('从： ')
        self.spTrimB = QSpinBox(); self.spTrimB.setRange(0, 5000); self.spTrimB.setPrefix('至：')
        bSaveAnim = QPushButton('应用 FPS / Loop / 裁剪')
        bSaveAnim.clicked.connect(self._apply_anim_edit)
        self.chkAnimSound = QCheckBox('WAV 声音')
        self.chkAnimSound.setToolTip('与动画同步播放 CS 1.6 WAV 声音（event 5004）')
        self.btnSeqEvents = QPushButton('事件 / 声音 (0)')
        self.btnSeqEvents.setProperty("accent", "sparta")
        self.btnSeqEvents.setToolTip('动画事件编辑器（event 5004 / 5001 / 5011），可试听 WAV 并自动替换为 CS 1.6 标准声音')
        self.btnSeqEvents.clicked.connect(self._open_seq_events_dlg)
        row2.addWidget(QLabel("FPS:")); row2.addWidget(self.spSeqFps); row2.addWidget(self.chkSeqLoop)
        row2.addWidget(self.spTrimA); row2.addWidget(self.spTrimB); row2.addWidget(bSaveAnim)
        row2.addWidget(self.chkAnimSound); row2.addWidget(self.btnSeqEvents); row2.addStretch(1)
        lay.addWidget(self._timeline_row2_widget)

        self.consoleLog = QPlainTextEdit()
        self.consoleLog.setReadOnly(True)
        self.consoleLog.setMinimumHeight(42)
        self.consoleLog.setMaximumHeight(68)
        lay.addWidget(self.consoleLog)

        self.bottomDock.setWidget(w)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.bottomDock)

    def _toggle_timeline_details(self, checked: bool = False) -> None:
        show = bool(checked)
        self._timeline_row2_widget.setVisible(show)
        self.consoleLog.setVisible(show)
        self.resizeDocks([self.bottomDock], [156 if show else 68], Qt.Orientation.Vertical)

    # ------------------------------------------------------------------
    # Background Runner Helper
    # ------------------------------------------------------------------

    def _run_async(self, title: str, fn, on_ok, *args, **kwargs) -> None:
        self._busy_dlg = QProgressDialog(title, None, 0, 0, self)
        self._busy_dlg.setWindowTitle(APP_NAME)
        self._busy_dlg.setWindowModality(Qt.WindowModality.WindowModal)
        self._busy_dlg.setMinimumDuration(0)
        self._busy_dlg.show()

        self._active_worker = StudioWorker(fn, *args, **kwargs)
        self._active_worker.finishedOk.connect(lambda r: self._finish_async(r, on_ok))
        self._active_worker.failed.connect(self._fail_async)
        self._active_worker.start()

    def _finish_async(self, result: Any, on_ok) -> None:
        if self._busy_dlg:
            self._busy_dlg.close()
            self._busy_dlg = None
        try:
            on_ok(result)
        except Exception as exc:
            QMessageBox.critical(self, '错误', str(exc))

    def _fail_async(self, err: str) -> None:
        if self._busy_dlg:
            self._busy_dlg.close()
            self._busy_dlg = None
        self._log('错误： ' + err.splitlines()[0])
        QMessageBox.critical(self, '操作错误', err[:1500])

    # ------------------------------------------------------------------
    # Model Loading, Undo/Redo, Drag & Drop, Project Save/Restore
    # ------------------------------------------------------------------

    def dragEnterEvent(self, e: QDragEnterEvent) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e: QDropEvent) -> None:
        urls = e.mimeData().urls()
        if urls:
            p = urls[0].toLocalFile()
            if p:
                self.open_any_file(p)

    def _dlg_open_file(self) -> None:
        f, _ = QFileDialog.getOpenFileName(
            self,
            '打开模型、精灵图、.bsp 地图、声音、WAD 或项目',
            str(self.mdl.path.parent) if self.mdl else "",
            '所有支持格式 (*.mdl *.MDL *.spr *.SPR *.bsp *.BSP *.wav *.WAV *.mp3 *.MP3 *.m4a *.wma *.ogg *.flac *.wad *.WAD *.s3dproj *.smd *.SMD *.qc *.QC *.obj *.fbx *.gltf *.glb *.stl *.dae *.ply);;CS 1.6 MDL (*.mdl *.MDL);;GoldSrc 精灵图 (*.spr *.SPR);;CS 1.6 地图 (*.bsp *.BSP);;CS 1.6 音频 (*.wav *.mp3 *.m4a *.wma *.ogg *.flac);;GoldSrc WAD3 (*.wad *.WAD);;SPARTA 项目 (*.s3dproj);;所有文件 (*.*)',
        )
        if f:
            self.open_any_file(f)

    def _find_main_mdl_for_aux(self, aux_path: Path, is_seqgroup: bool) -> Path | None:
        """Locate the sibling primary .mdl when a user opens *T.mdl or *01.mdl (IDSQ) directly."""
        stem = aux_path.stem
        candidates: list[str] = []
        if is_seqgroup:
            if len(stem) > 2 and stem[-2:].isdigit():
                candidates.append(stem[:-2])
            elif len(stem) > 1 and stem[-1:].isdigit():
                candidates.append(stem[:-1])
        else:
            if len(stem) > 2 and stem.lower().endswith("_t"):
                candidates.append(stem[:-2])
            if len(stem) > 1 and stem.lower().endswith("t"):
                candidates.append(stem[:-1])
        for base_stem in candidates:
            for ext in (aux_path.suffix, ".mdl", ".MDL"):
                cand = aux_path.with_name(base_stem + ext)
                if cand.is_file() and cand.resolve() != aux_path.resolve():
                    if detect_file_format(cand).kind == "goldsrc_mdl":
                        return cand
        return None

    def open_any_file(self, path: str) -> None:
        try:
            p = Path(path)
            suf = p.suffix.lower()
            if suf == ".spr" and p.is_file():
                self._open_spr_dlg(str(p))
                return
            if suf == ".bsp" and p.is_file():
                self._open_bsp_studio_dlg(str(p))
                return
            if suf in (".wav", ".mp3", ".m4a", ".wma", ".ogg", ".flac", ".aac") and p.is_file():
                self._open_sound_studio_dlg(str(p))
                return
            if suf == ".wad" and p.is_file():
                self._open_wad_dlg(str(p))
                return
            det = detect_file_format(p)
            if det.kind == "s3dproj":
                self._open_project_file(str(p))
                return
            if det.kind == "goldsrc_seqgroup":
                main_cand = self._find_main_mdl_for_aux(p, is_seqgroup=True)
                if main_cand is not None:
                    self._log(f"动画文件 {p.name} (IDSQ) — 已自动打开主模型 {main_cand.name}.")
                    self._load_mdl(main_cand, is_new_source=True)
                    return
                QMessageBox.warning(self, '动画辅助文件', f"{det.description}\n{det.warning}")
                return
            if det.kind == "goldsrc_mdl":
                self._load_mdl(p, is_new_source=True)
                return
            if not det.supported:
                QMessageBox.warning(self, '不支持的格式', f"{det.description}\n{det.warning}")
                return
            # Universal import (OBJ/FBX/GLB/GLTF/STL/DAE/PLY/SMD/QC -> CS 1.6 MDL)
            work = self._next_work("import")
            self._run_async(
                f"导入 {det.description} -> GoldSrc MDL...",
                import_any_format_to_mdl,
                lambda res: self._load_mdl(Path(res["mdl_path"]), is_new_source=True),
                str(p), work,
            )
        except Exception as exc:
            log_p = self._record_error(f"open_any_file({path})", exc)
            extra = f"\n\n错误日志：{log_p}" if log_p else ""
            QMessageBox.critical(self, '打开文件错误', f"无法打开文件：\n{path}\n\n原因： {exc}{extra}")

    def _load_mdl(self, path: Path, is_new_source: bool = False, preserve_camera: bool = False) -> None:
        t0 = time.perf_counter()
        try:
            mdl = parse_mdl(path, decode_animations=True)
        except Exception as exc:
            log_p = self._record_error(f"parse_mdl({path})", exc)
            extra = f"\n\n错误日志：{log_p}" if log_p else ""
            QMessageBox.critical(self, 'MDL 打开错误', f"{exc}{extra}")
            return

        # Auto-redirect external texture-only *T.mdl files to their sibling main .mdl
        if mdl.total_triangles() == 0 and len(mdl.textures) > 0:
            main_cand = self._find_main_mdl_for_aux(mdl.path, is_seqgroup=False)
            if main_cand is not None:
                try:
                    main_mdl = parse_mdl(main_cand, decode_animations=True)
                    if main_mdl.total_triangles() > 0:
                        self._log(
                            f"已打开外部贴图文件 {mdl.path.name} ——已自动加载主模型 {main_cand.name} （含来自以下位置的贴图 {mdl.path.name})."
                        )
                        mdl = main_mdl
                        path = main_cand
                except Exception:
                    pass

        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        try:
            self.mdl = mdl
            if is_new_source:
                self.viewport.set_ref_hitbox_overlay([])
                self.viewport.selected_hitbox_idx = -1
                self.viewport.preview_hitbox_override = None
                self.undo_stack = [path]
                self.redo_stack = []
                self.project = SpartaProject(source_mdl_path=str(path), current_mdl_path=str(path))
            else:
                if not self.undo_stack or self.undo_stack[-1] != path:
                    self.undo_stack.append(path)
                self.redo_stack.clear()
                self.project.current_mdl_path = str(path)

            # Rebuild per-texture paint canvases & reset transient decal preview state
            self.paint_canvases = {t.index: TexturePaintCanvas(t) for t in mdl.textures}
            self.selected_tex_idx = 0 if mdl.textures else -1
            self._decal_active_hit = None
            self._decal_active_basis = None
            self._decal_preview_texs.clear()
            self._placed_decals.clear()
            self.viewport.preview_decal_hit = None
            self._overlay_layers.clear()
            self._ovl_stop_live_watch()
            self.viewport.clear_overlay_preview_meshes()
            if hasattr(self, "listOvlLayers"):
                self._ovl_refresh_layers_list()
            if hasattr(self, "listPlacedDecals"):
                self._refresh_placed_decals_ui()
            if is_new_source and hasattr(self, "spVmOff"):
                for sp in self.spVmOff:
                    sp.blockSignals(True); sp.setValue(0.0); sp.blockSignals(False)
                self.spVmYaw.blockSignals(True); self.spVmYaw.setValue(0.0); self.spVmYaw.blockSignals(False)

            if hasattr(self, "centerStack"):
                self.centerStack.setCurrentIndex(1)
            self.viewport.set_primary_model(mdl, preserve_camera=preserve_camera)
            self._sync_all_ui_from_mdl()
            self._log(f"已打开模型 {mdl.path.name} ({mdl.total_triangles()} tris, {len(mdl.sequences)} anims) 用时 {elapsed_ms:.1f} 毫秒")
            if mdl.parse_issues:
                self._log('解析器备注： ' + " | ".join(mdl.parse_issues[:3]))
            if mdl.total_triangles() == 0:
                if len(mdl.textures) > 0:
                    self._log('注意：文件仅包含贴图（*T.mdl），没有 3D 几何体——请打开旁边的 .mdl 主文件。')
                    QMessageBox.information(
                        self,
                        '外部贴图文件 (*T.mdl)',
                        f"文件 {mdl.path.name} 仅包含贴图 ({len(mdl.textures)} 个）和 0 个多边形。\n要查看 3D 模型，请打开模型主文件（末尾不带字母 T）——*T.mdl 中的贴图会自动加载。"
                        "",
                    )
                else:
                    self._log('注意：模型中有 0 个三角形（几何为空）。')
            self.status.showMessage(f"{mdl.path.name} | {mdl.model_role()} | {mdl.file_size / 1024:.1f} KB")
        except Exception as exc:
            log_p = self._record_error(f"_load_mdl({path})", exc)
            extra = f"\n\n错误日志：{log_p}" if log_p else ""
            QMessageBox.critical(self, 'MDL 显示错误', f"模型已读取，但加载到编辑器时发生错误：\n{exc}{extra}")

    def _sync_all_ui_from_mdl(self) -> None:
        m = self.mdl
        if m is None:
            return
        max_v, _ = m.max_submodel_vertices()
        self.lblModelInfo.setText(m.path.name)
        if hasattr(self, "lblModelRoleBadge"):
            self.lblModelRoleBadge.setText(m.model_role())
        if hasattr(self, "_metricTris"):
            self._metricTris.setText(f"{m.total_triangles():,}".replace(",", " "))
            v_col = "#FF6B6B" if max_v > 2048 else "#EAF1FC"
            self._metricVerts.setStyleSheet(f"color: {v_col}; font-size: 12px; font-weight: 700; background: transparent;")
            self._metricVerts.setText(f"{max_v} / 2048")
            self._metricAnims.setText(str(len(m.sequences)))
            kb = m.file_size / 1024.0
            self._metricSize.setText(f"{kb / 1024.0:.2f} MB" if kb >= 1024.0 else f"{kb:.0f} KB")
        self.lblLimits.setText(
            f"骨骼： {len(m.bones)}/128  ·  贴图：{len(m.textures)}  ·  命中盒： {len(m.hitboxes)}"
        )

        # Bodyparts
        self.cbBodyPart.blockSignals(True)
        self.cbBodyPart.clear()
        self.cbPolySub.clear(); self.cbPolySub.addItem('整个模型', "")
        for bp in m.bodyparts:
            self.cbBodyPart.addItem(f"{bp.name} ({len(bp.submodels)})", bp.index)
            for sm in bp.submodels:
                if sm.name != "blank":
                    self.cbPolySub.addItem(f"{bp.name} / {sm.name} ({sm.numtris} tris)", sm.name)
        self.cbBodyPart.blockSignals(False)
        self._sync_submodel_combo()

        # Skin families
        self.cbSkinFam.blockSignals(True)
        self.cbSkinFam.clear()
        for i in range(max(1, m.numskinfamilies)):
            self.cbSkinFam.addItem(f"Skin {i}", i)
        self.cbSkinFam.blockSignals(False)

        # Textures list + recolor checklist
        self.listTextures.blockSignals(True)
        self.listTextures.clear()
        self.listRcTex.blockSignals(True)
        self.listRcTex.clear()
        auto_sel = set(auto_select_recolor_indices(m, True))
        for t in m.textures:
            icon = QIcon(_make_qpixmap_from_rgba(t.to_rgba_array(), 32))
            cat = classify_texture_region(t.name)
            fl_list = decode_texture_flags(t.flags)
            fl = ", ".join(fl_list)
            short_nm = Path(t.name).stem
            badge_tags = []
            if t.flags & STUDIO_NF_FULLBRIGHT:
                badge_tags.append("FB")
            if t.flags & STUDIO_NF_ADDITIVE:
                badge_tags.append("ADD")
            if t.flags & STUDIO_NF_MASKED:
                badge_tags.append("{M}")
            if t.flags & STUDIO_NF_CHROME:
                badge_tags.append("CHR")
            tag_s = f"  [{' '.join(badge_tags)}]" if badge_tags else ""
            item = QListWidgetItem(icon, f"{short_nm}  ·  {t.width}×{t.height}{tag_s}")
            item.setToolTip(f"[{t.index}] {t.name}\n尺寸：{t.width}×{t.height} px | 区域： {cat}" + (f"\n标志：{fl}" if fl else ""))
            self.listTextures.addItem(item)

            rc_it = QListWidgetItem(f"[{t.index}] {t.name} ({cat})")
            rc_it.setFlags(rc_it.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            rc_it.setCheckState(Qt.CheckState.Checked if t.index in auto_sel else Qt.CheckState.Unchecked)
            rc_it.setData(Qt.ItemDataRole.UserRole, t.index)
            self.listRcTex.addItem(rc_it)
        self.listTextures.blockSignals(False)
        self.listRcTex.blockSignals(False)
        if m.textures:
            self.listTextures.setCurrentRow(0)
            self._on_texture_selected(0)

        # Scene tree (Bones, Hitboxes, Attachments)
        self.sceneTree.clear()
        n_b = QTreeWidgetItem(self.sceneTree, [f"骨骼 ({len(m.bones)})", ""])
        self.cbBones.clear()
        self.cbAttBone.blockSignals(True); self.cbAttBone.clear()
        for b in m.bones:
            QTreeWidgetItem(n_b, [f"[{b.index}] {b.name}", f"parent={b.parent}"])
            self.cbBones.addItem(f"[{b.index}] {b.name}", b.index)
            self.cbAttBone.addItem(f"[{b.index}] {b.name}", b.index)
        self.cbAttBone.blockSignals(False)

        n_hb = QTreeWidgetItem(self.sceneTree, [f"命中盒 ({len(m.hitboxes)})", ""])
        self.cbHitbox.blockSignals(True); self.cbHitbox.clear()
        for hb in m.hitboxes:
            bname = m.bones[hb.bone].name if 0 <= hb.bone < len(m.bones) else str(hb.bone)
            QTreeWidgetItem(n_hb, [f"#{hb.index} grp={hb.group}", bname])
            self.cbHitbox.addItem(f"#{hb.index} grp={hb.group} ({bname})", hb.index)
        self.cbHitbox.blockSignals(False)
        self._sync_hitbox_fields()

        n_at = QTreeWidgetItem(self.sceneTree, [f"Attachments ({len(m.attachments)})", ""])
        self.cbAttach.blockSignals(True); self.cbAttach.clear()
        for att in m.attachments:
            bname = m.bones[att.bone].name if 0 <= att.bone < len(m.bones) else str(att.bone)
            QTreeWidgetItem(n_at, [f"#{att.index} {att.name}", bname])
            self.cbAttach.addItem(f"#{att.index} {att.name} ({bname})", att.index)
        self.cbAttach.blockSignals(False)
        self._sync_attach_fields()

        # Sequences timeline (respect smart standing pose auto-picked by viewport)
        self.cbSeq.blockSignals(True)
        self.cbSeq.clear()
        for seq in m.sequences:
            self.cbSeq.addItem(f"[{seq.index}] {seq.label} ({seq.numframes} 帧，{seq.fps} FPS)", seq.index)
        init_seq = self.viewport.primary.selected_seq if self.viewport.primary else 0
        if 0 <= init_seq < self.cbSeq.count():
            self.cbSeq.setCurrentIndex(init_seq)
        self.cbSeq.blockSignals(False)
        self._on_seq_changed(init_seq)

        self._refresh_validator()
        self._refresh_baked_mesh_layers_ui()
        self._update_beginner_guide()

    def _sync_submodel_combo(self) -> None:
        if not self.mdl:
            return
        bp_idx = self.cbBodyPart.currentIndex()
        if not (0 <= bp_idx < len(self.mdl.bodyparts)):
            return
        bp = self.mdl.bodyparts[bp_idx]
        self.cbSubmodel.blockSignals(True)
        self.cbSubmodel.clear()
        for sm in bp.submodels:
            self.cbSubmodel.addItem(f"[{sm.index}] {sm.name} ({sm.numtris} tris, {sm.numverts} v)", sm.index)
        cur = self.viewport.primary.selected_body[bp_idx] if self.viewport.primary else 0
        self.cbSubmodel.setCurrentIndex(min(cur, max(0, len(bp.submodels) - 1)))
        self.cbSubmodel.blockSignals(False)

    def _on_submodel_changed(self, sm_idx: int) -> None:
        bp_idx = self.cbBodyPart.currentIndex()
        if sm_idx >= 0 and bp_idx >= 0:
            self.viewport.set_body_submodel(bp_idx, sm_idx)
            self._refresh_baked_mesh_layers_ui()

    def _on_texture_selected(self, row: int) -> None:
        if not self.mdl or not (0 <= row < len(self.mdl.textures)):
            return
        self.selected_tex_idx = row
        t = self.mdl.textures[row]
        self.chkTfFlat.setChecked(bool(t.flags & STUDIO_NF_FLATSHADE))
        self.chkTfChrome.setChecked(bool(t.flags & STUDIO_NF_CHROME))
        self.chkTfFull.setChecked(bool(t.flags & STUDIO_NF_FULLBRIGHT))
        self.chkTfAdd.setChecked(bool(t.flags & STUDIO_NF_ADDITIVE))
        self.chkTfMask.setChecked(bool(t.flags & STUDIO_NF_MASKED))
        self._refresh_paint_layers_ui()

    def undo(self) -> None:
        if len(self.undo_stack) <= 1:
            return
        cur = self.undo_stack.pop()
        self.redo_stack.append(cur)
        self._load_mdl(self.undo_stack[-1], is_new_source=False, preserve_camera=True)
        # Keep undo stack exact without re-appending
        if len(self.undo_stack) >= 2 and self.undo_stack[-1] == self.undo_stack[-2]:
            self.undo_stack.pop()
        self._log('已撤销上一处更改 (Undo)。')

    def redo(self) -> None:
        if not self.redo_stack:
            return
        nxt = self.redo_stack.pop()
        self.undo_stack.append(nxt)
        self._load_mdl(nxt, is_new_source=False, preserve_camera=True)
        self._log('已重做更改 (Redo)。')

    # ------------------------------------------------------------------
    # Save / Export / Project (.s3dproj) / Crash Recovery
    # ------------------------------------------------------------------

    def _dlg_save_mdl(self) -> None:
        if not self.mdl:
            return
        rep = validate_mdl(self.mdl, self.cbValProfile.currentData())
        if rep.export_blocked:
            QMessageBox.critical(
                self, '导出被验证器阻止',
                '模型中发现严重错误：\n' + "\n".join(f.message for f in rep.errors[:5]),
            )
            return
        p, _ = QFileDialog.getSaveFileName(self, '保存 CS 1.6 MDL', self.mdl.path.name, "CS 1.6 MDL (*.mdl)")
        if not p:
            return
        safe_copy_atomic(self.mdl.path, p, create_backup=True)
        if self.mdl.t_mdl_path and self.mdl.t_mdl_path.is_file():
            safe_copy_atomic(self.mdl.t_mdl_path, Path(p).with_name(Path(p).stem + "T.mdl"), create_backup=True)
        self._log(f"已保存： {p}")
        QMessageBox.information(self, '已保存', f"模型保存成功：\n{p}")

    def _dlg_export_format(self) -> None:
        if not self.mdl:
            return
        p, _ = QFileDialog.getSaveFileName(
            self, '导出模型',
            f"{self.mdl.path.stem}.glb",
            "GLB (*.glb);;OBJ (*.obj);;DAE Collada (*.dae);;STL (*.stl);;PLY (*.ply);;FBX (*.fbx);;SMD (*.smd);;QC (*.qc);;MDL (*.mdl)",
        )
        if not p:
            return
        body = self.viewport.primary.selected_body if self.viewport.primary else None
        skin = self.viewport.primary.selected_skin if self.viewport.primary else 0
        seq = self.viewport.primary.selected_seq if self.viewport.primary else 0
        frm = int(self.viewport.primary.anim_frame) if self.viewport.primary else 0
        self._run_async(
            f"导出到 {Path(p).suffix}...",
            export_mdl_to_format,
            lambda dst: QMessageBox.information(self, '导出完成', f"文件已保存：\n{dst}"),
            self.mdl, p, body, skin, seq, frm,
        )

    def _dlg_save_project(self) -> None:
        if not self.mdl:
            return
        p, _ = QFileDialog.getSaveFileName(self, '保存 SPARTA 项目', f"{self.mdl.path.stem}.s3dproj", "SPARTA Project (*.s3dproj)")
        if not p:
            return
        self.project.paint_layers = [lyr for cv in self.paint_canvases.values() for lyr in cv.layers]
        thumb = self.viewport.capture_rgba_pil(transparent_bg=False, hide_grid=True)
        saved = save_project(self.project, p, thumbnail=thumb)
        self._log(f"项目已保存： {saved}")
        QMessageBox.information(self, '项目已保存', f"可编辑的分层项目已保存：\n{saved}")

    def _dlg_open_project(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, '打开 SPARTA 项目', "", "SPARTA Project (*.s3dproj)")
        if p:
            self._open_project_file(p)

    def _open_project_file(self, p: str) -> None:
        try:
            proj = load_project(p, self._next_work("proj_open"))
            self.project = proj
            if proj.current_mdl_path and Path(proj.current_mdl_path).is_file():
                self._load_mdl(Path(proj.current_mdl_path), is_new_source=True)
                # Restore saved paint layers into canvases
                for lyr in proj.paint_layers:
                    if lyr.tex_idx in self.paint_canvases:
                        self.paint_canvases[lyr.tex_idx].layers.append(lyr)
                        self.viewport.update_primary_texture_rgba(lyr.tex_idx, self.paint_canvases[lyr.tex_idx].composite_rgba())
                self._refresh_paint_layers_ui()
            self._log(f"已打开项目 {Path(p).name} （图层数： {len(proj.paint_layers)})")
        except Exception as exc:
            QMessageBox.critical(self, '打开项目错误', str(exc))

    def _do_autosave(self) -> None:
        if self.mdl:
            try:
                self.project.paint_layers = [lyr for cv in self.paint_canvases.values() for lyr in cv.layers]
                write_autosave(self.project)
            except Exception:
                pass

    def _check_crash_recovery(self) -> None:
        rec = find_crash_recovery()
        if rec:
            ans = QMessageBox.question(self, '恢复会话', '检测到上次会话的自动保存。恢复吗？')
            if ans == QMessageBox.StandardButton.Yes:
                self._open_project_file(str(rec))
            clear_crash_recovery()

    def closeEvent(self, event) -> None:
        self.settings.setValue("geometry_v2", self.saveGeometry())
        self.settings.setValue("windowState_v2", self.saveState())
        self.settings.setValue("maximized_v2", self.isMaximized())
        clear_crash_recovery()
        super().closeEvent(event)

    def _restore_workspace(self) -> None:
        g = self.settings.value("geometry_v2")
        s = self.settings.value("windowState_v2")
        if isinstance(g, QByteArray):
            self.restoreGeometry(g)
        if isinstance(s, QByteArray):
            self.restoreState(s)
        self._ensure_fits_screen()

    def _ensure_fits_screen(self) -> None:
        scr = self.screen() or QApplication.primaryScreen()
        if scr is None:
            return
        avail = scr.availableGeometry()
        # Clamp normal geometry strictly inside the monitor so titlebar buttons (_ □ X) are NEVER off-screen
        fg = self.frameGeometry()
        if fg.width() > avail.width() or fg.height() > avail.height() or fg.right() > avail.right() or fg.left() < avail.left() or fg.top() < avail.top():
            w = min(max(960, self.minimumSizeHint().width()), avail.width() - 24)
            h = min(max(640, self.minimumSizeHint().height()), avail.height() - 40)
            self.resize(w, h)
            x = avail.left() + max(0, (avail.width() - w) // 2)
            y = avail.top() + max(0, (avail.height() - h) // 2)
            self.move(x, y)

    def show_fitted(self) -> None:
        """Show window safely fitted inside the screen; maximize by default so all controls and _ □ X buttons are visible."""
        saved_max = self.settings.value("maximized_v2")
        self._ensure_fits_screen()
        if saved_max is None or str(saved_max).lower() in ("true", "1"):
            self.showMaximized()
        else:
            self.show()
            self._ensure_fits_screen()
        QTimer.singleShot(60, lambda: self.resizeDocks([self.leftDock, self.rightDock], [268, 386], Qt.Orientation.Horizontal))

    def _reset_docks(self) -> None:
        self.leftDock.show(); self.rightDock.show(); self.bottomDock.show()
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.leftDock)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.rightDock)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.bottomDock)

    def _apply_theme(self, theme: str) -> None:
        self.theme_name = theme
        self.settings.setValue("theme", theme)
        QApplication.instance().setStyleSheet(get_stylesheet(theme))

    def _toggle_theme(self) -> None:
        self._apply_theme("light" if self.theme_name == "dark" else "dark")

    def _toggle_lang(self) -> None:
        nxt = "en" if get_language() == "zh" else "zh"
        set_language(nxt)
        self.settings.setValue("lang", nxt)
        self.setWindowTitle(tr("app_title"))
        self._log(f"界面语言： {nxt.upper()}")

    def _toggle_software_gl_pref(self) -> None:
        on = bool(self.actSoftGl.isChecked())
        self.settings.setValue("force_software_gl", on)
        QMessageBox.information(
            self,
            '3D 兼容模式（OpenGL）',
            f"软件 OpenGL（Mesa LLVMpipe）：{'已开启' if on else '已关闭（自动）'}。\n\n请重启程序，使新的 OpenGL 模式生效。"
            "",
        )

    # ------------------------------------------------------------------
    # Viewport Signals (Stats, Raycast Pick, 3D Painting)
    # ------------------------------------------------------------------

    def _on_vp_stats(self, st: dict[str, Any]) -> None:
        ram_mb = psutil.Process(os.getpid()).memory_info().rss / (1024 * 1024)
        gpu_short = st["gpu"].replace("AMD Radeon(TM) ", "Radeon ").replace("NVIDIA GeForce ", "RTX ")
        self.lblVpHud.setText(f"FPS: {st['fps']} | {st['active_tris']} tris | {ram_mb:.0f} MB | {gpu_short[:26]}")
        if not self.slFrame.isSliderDown():
            self.slFrame.setMaximum(max(0, st["total_frames"] - 1))
            self.slFrame.setValue(st["frame"])
        self.lblFrame.setText(f"{st['frame'] + 1} / {st['total_frames']}")

    def _on_surface_picked(self, hit: RayHit) -> None:
        self.last_hit = hit
        if self.mdl and 0 <= hit.tex_idx < len(self.mdl.textures):
            self.listTextures.setCurrentRow(hit.tex_idx)
            tname = self.mdl.textures[hit.tex_idx].name
            self.status.showMessage(f"已选择表面：tex={tname} UV=({hit.uv[0]:.3f}, {hit.uv[1]:.3f}) tri=#{hit.tri_idx}")
            if self.viewport.interaction_mode == "place_decal":
                first_click = self._decal_active_hit is None
                self._on_decal_drag(hit, auto_size=(first_click and self.chkDecalAutoSize.isChecked()))
            elif self.viewport.interaction_mode == "place_att":
                self._place_att_at_hit(hit)
                self.cbInteract.setCurrentIndex(0)

    def _on_decal_drag(self, hit: RayHit, auto_size: bool = False) -> None:
        if not self.mdl:
            return
        self.last_hit = hit
        self._decal_active_hit = hit
        self._decal_active_basis = self.viewport.get_camera_basis()
        self.viewport.preview_decal_hit = (hit.world_pos.copy(), hit.world_norm.copy())
        if auto_size:
            self._auto_fit_current_decal_size(update_preview=False)
        self._update_decal_live_preview()

    def _on_paint_stroke(self, hit: RayHit, is_new: bool) -> None:
        if not self.mdl or hit.tex_idx not in self.paint_canvases:
            return
        cv = self.paint_canvases[hit.tex_idx]
        tool = self.cbPaintTool.currentData()
        if tool == "eyedropper":
            r, g, b = cv.pick_color_at_uv(hit.uv[0], hit.uv[1])
            self._paint_color = QColor(r, g, b, int(self.spBrushOp.value() * 2.55))
            self.btnPaintCol.setText(self._paint_color.name().upper())
            return
        col = (self._paint_color.red(), self._paint_color.green(), self._paint_color.blue(), int(self.spBrushOp.value() * 2.55))
        comp = cv.paint_at_uv(
            hit.uv[0], hit.uv[1], tool=tool, color_rgba=col,
            radius=self.spBrushRad.value(), hardness=self.spBrushHard.value() / 100.0,
            symmetry_x=self.chkPaintSym.isChecked(), is_new_stroke=is_new,
        )
        self.viewport.update_primary_texture_rgba(hit.tex_idx, comp)

    def _on_clone_source_picked(self, hit: RayHit) -> None:
        """v1.3.0 Feature 5: Alt+LMB in 3D paint sets the clone stamp source patch."""
        if not self.mdl or hit.tex_idx not in self.paint_canvases:
            return
        cv = self.paint_canvases[hit.tex_idx]
        cv.set_clone_source_uv(hit.uv[0], hit.uv[1])
        idx_clone = self.cbPaintTool.findData("clone")
        if idx_clone >= 0:
            self.cbPaintTool.setCurrentIndex(idx_clone)
        tname = self.mdl.textures[hit.tex_idx].name if 0 <= hit.tex_idx < len(self.mdl.textures) else f"#{hit.tex_idx}"
        self.status.showMessage(
            f"补丁/克隆源已设置在 {tname} UV=({hit.uv[0]:.3f}, {hit.uv[1]:.3f}) — 用左键在广告/标志上绘制！"
        )
        self._log(f"修补/克隆：源位于 {tname} UV=({hit.uv[0]:.3f}, {hit.uv[1]:.3f})")

    def _on_anim_frame_sound(self, seq_idx: int, frame_idx: int) -> None:
        """v1.3.0 Feature 2: Play CS 1.6 WAV events synchronized with timeline frames."""
        if not self.mdl or not getattr(self, "chkAnimSound", None) or not self.chkAnimSound.isChecked():
            return
        if not (0 <= seq_idx < len(self.mdl.sequences)):
            return
        seq = self.mdl.sequences[seq_idx]
        for ev in seq.events:
            if ev.frame == frame_idx and ev.event in (5004, 1004) and ev.options:
                wav = find_cs16_sound_file(ev.options, self.mdl.path)
                if wav is not None:
                    play_wav_async(wav)

    # ------------------------------------------------------------------
    # Tool Actions Implementation
    # ------------------------------------------------------------------

    def _run_poly_opt(self) -> None:
        if not self.mdl:
            return
        work = self._next_work("poly")
        out = work / self.mdl.path.name
        self._run_async(
            '智能 QEM Poly 优化...',
            optimize_mdl_file,
            self._on_poly_done,
            self.mdl.path, work, out,
            mode=self.cbPolyMode.currentData(),
            target_reduction=self.spPolyPct.value() / 100.0,
            target_triangles=self.spPolyTris.value() or None,
            max_error_threshold=self.spPolyErr.value(),
            protect_hands=self.chkPolyHands.isChecked(),
            preserve_uv_seams=self.chkPolyUv.isChecked(),
            preserve_bone_seams=self.chkPolyBones.isChecked(),
            stop_on_error_exceeded=self.chkPolyGuard.isChecked(),
            only_submodel=self.cbPolySub.currentData() or None,
        )

    def _on_poly_done(self, r: dict[str, Any]) -> None:
        self._load_mdl(Path(r["mdl_path"]), preserve_camera=True)
        txt = (
            f"多边形：{r['before_tris']} → {r['after_tris']} (-{r['reduction_pct']}%)\n顶点："
            f"{r['before_verts']} → {r['after_verts']}\n尺寸："
            f"{r['before_size']/1024:.1f} → {r['after_size']/1024:.1f} KB ({r['size_saved_pct']:+.1f}%)\n贴图内存："
            f"{r['texture_memory_bytes']//1024} KB\n几何偏差：最大 "
            f"{r['max_deviation']} | RMS {r['rms_deviation']}"
            + ('\n[因视觉误差阈值停止！]' if r["stopped_by_error_guard"] else "")
        )
        self.txtPolyResult.setPlainText(txt)
        self._log(f"Poly 优化： {r['before_tris']} -> {r['after_tris']} (-{r['reduction_pct']}%)")

    def _run_generate_lods(self) -> None:
        if not self.mdl:
            return
        out_d = QFileDialog.getExistingDirectory(self, '保存 LOD1 / LOD2 / LOD3 模型的文件夹')
        if not out_d:
            return
        self._run_async(
            '生成 LOD1 / LOD2 / LOD3...',
            generate_lod_models,
            lambda res: QMessageBox.information(
                self, 'LOD 模型已创建',
                "\n".join(f"{x['lod_tag'].upper()}: {x['before_tris']}→{x['after_tris']} (-{x['reduction_pct']}%) — {x['mdl_path']}" for x in res),
            ),
            self.mdl.path, self._next_work("lods"), out_d,
        )

    # --- Merge ---
    def _pick_merge_base(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, '基础模型', "", "CS 1.6 MDL (*.mdl)")
        if f: self.edMergeBase.setText(f)

    def _add_merge_skins(self) -> None:
        fs, _ = QFileDialog.getOpenFileNames(self, '选择最多 30 个 .mdl 皮肤', "", "CS 1.6 MDL (*.mdl)")
        for f in fs:
            if not self.edMergeBase.text().strip():
                self.edMergeBase.setText(f)
                continue
            if f not in self.merge_queue_paths:
                self.merge_queue_paths.append(f)
                self.listMerge.addItem(Path(f).name)

    def _clear_merge(self) -> None:
        self.merge_queue_paths.clear(); self.listMerge.clear()

    def _move_merge_item(self, delta: int) -> None:
        r = self.listMerge.currentRow()
        nr = r + delta
        if 0 <= r < len(self.merge_queue_paths) and 0 <= nr < len(self.merge_queue_paths):
            self.merge_queue_paths[r], self.merge_queue_paths[nr] = self.merge_queue_paths[nr], self.merge_queue_paths[r]
            self.listMerge.clear()
            for p in self.merge_queue_paths: self.listMerge.addItem(Path(p).name)
            self.listMerge.setCurrentRow(nr)

    def _remove_merge_item(self) -> None:
        r = self.listMerge.currentRow()
        if 0 <= r < len(self.merge_queue_paths):
            self.merge_queue_paths.pop(r)
            self.listMerge.takeItem(r)

    def _analyze_merge(self) -> None:
        all_p = ([self.edMergeBase.text().strip()] if self.edMergeBase.text().strip() else []) + self.merge_queue_paths
        if len(all_p) < 2:
            QMessageBox.information(self, '分析', '添加基础模型和至少 1 个皮肤。')
            return
        an = analyze_merge_candidates(all_p, self.cbValProfile.currentData())
        idx = self.cbMergeMode.findData(an["recommended_mode"])
        if idx >= 0: self.cbMergeMode.setCurrentIndex(idx)
        msg = f"推荐模式： {an['recommended_mode']}\n{an['reason']}\n贴图重复项： {an['duplicate_textures_found']}\n无压缩估算：{an['estimated_uncompressed_mb']} MB"
        if an["warnings"]:
            msg += '\n\n警告：\n' + "\n".join("• " + w for w in an["warnings"])
        self.txtMergeLog.setPlainText(msg)

    def _run_merge(self) -> None:
        base = self.edMergeBase.text().strip()
        if not base or not self.merge_queue_paths:
            QMessageBox.warning(self, '合并', '指定基础模型并添加皮肤。')
            return
        out, _ = QFileDialog.getSaveFileName(self, '保存合并后的 MDL', f"{Path(base).stem}_merged_{len(self.merge_queue_paths)+1}.mdl", "CS 1.6 MDL (*.mdl)")
        if not out:
            return
        specs = [{"path": p, "label": Path(p).stem} for p in self.merge_queue_paths]
        self._run_async(
            f"合并 {len(specs)+1} 个模型合并为 1 个 MDL...",
            merge_models,
            self._on_merge_done,
            base, specs, self._next_work("merge"), out,
            mode=self.cbMergeMode.currentData(),
            bodygroup_name=self.edMergeBgName.text().strip() or "skin",
            shared_hands=self.chkMergeHands.isChecked(),
            auto_align=self.chkMergeAlign.isChecked(),
            texture_mode=self.cbMergeTexMode.currentData(),
            atlas_size=int(self.cbMergeAtlas.currentData()),
        )

    def _on_merge_done(self, r: dict[str, Any]) -> None:
        self._load_mdl(Path(r["mdl_path"]), is_new_source=False)
        self.txtMergeLog.setPlainText(
            f"完成！皮肤数： {r['variant_count']} | 大小：{r['mdl_size']/1024:.1f} KB | 模式： {r['used_tex_mode']} ({r['used_atlas_size']}px)\n\n"
            + r["amxx_inc"]
        )
        self._log(f"合并完成：{r['mdl_path']} ({r['variant_count']} 个皮肤）")

    def _extract_active_submodel(self) -> None:
        if not self.mdl:
            return
        bp_i = self.cbBodyPart.currentIndex()
        sm_i = self.cbSubmodel.currentIndex()
        if not (0 <= bp_i < len(self.mdl.bodyparts)):
            return
        bp = self.mdl.bodyparts[bp_i]
        if not (0 <= sm_i < len(bp.submodels)):
            return
        if bp.submodels[sm_i].numtris == 0:
            QMessageBox.information(self, '提取皮肤', '已选择空槽位 (blank) — 请选择真实皮肤。')
            return
        out, _ = QFileDialog.getSaveFileName(self, '将皮肤提取为单独的 MDL', f"{bp.submodels[sm_i].name}.mdl", "CS 1.6 MDL (*.mdl)")
        if not out:
            return
        self._run_async(
            '正在将皮肤提取为独立 MDL...',
            extract_submodel_binary,
            lambda r: QMessageBox.information(self, '已提取', f"皮肤已保存：\n{r['mdl_path']} ({r['mdl_size']//1024} KB， {r['texture_count']} 贴图，{r['sequences_count']} 个动画）"),
            self.mdl.path, bp_i, sm_i, out,
        )

    # --- Team Skins ---
    def _checked_rc_indices(self) -> list[int]:
        out = []
        for i in range(self.listRcTex.count()):
            it = self.listRcTex.item(i)
            if it.checkState() == Qt.CheckState.Checked:
                out.append(int(it.data(Qt.ItemDataRole.UserRole)))
        return out

    def _current_rc_params(self) -> dict[str, Any]:
        return {
            "hex": self._rc_color.name(),
            "mode": self.cbRcMode.currentData(),
            "strength": self.slRcStrength.value() / 100.0,
            "saturation": self.slRcSat.value() / 100.0,
            "brightness": self.slRcBright.value() / 100.0,
            "contrast": 1.10,
            "protect_skin": self.slRcSkin.value() / 100.0,
            "protect_dark": self.slRcDark.value() / 100.0,
            "dither": self.chkRcDither.isChecked(),
            "set_fullbright": self.chkRcFullbright.isChecked(),
        }

    def _apply_team_preset(self, key: str) -> None:
        if key == "custom":
            self._pick_rc_color()
            return
        p = TEAM_PRESETS[key]
        self._rc_color = QColor(p["hex"])
        self.btnRcColor.setText(p["hex"])
        idx = self.cbRcMode.findData(p.get("mode", "smart_team"))
        if idx >= 0: self.cbRcMode.setCurrentIndex(idx)
        self.slRcStrength.setValue(int(p["strength"] * 100))
        self.slRcSat.setValue(int(p["saturation"] * 100))
        self.slRcBright.setValue(int(p["brightness"] * 100))
        self.slRcSkin.setValue(int(p["protect_skin"] * 100))
        self.slRcDark.setValue(int(p["protect_dark"] * 100))
        self._preview_recolor_live()

    def _pick_rc_color(self) -> None:
        c = QColorDialog.getColor(self._rc_color, self, '选择模型颜色')
        if c.isValid():
            self._rc_color = c
            self.btnRcColor.setText(c.name().upper())
            self._preview_recolor_live()

    def _preview_recolor_live(self) -> None:
        if not self.mdl:
            return
        sel = set(self._checked_rc_indices())
        params = self._current_rc_params()
        for t in self.mdl.textures:
            if t.index in sel:
                r = recolor_texture(t, params)
                self.viewport.update_primary_texture_rgba(t.index, r["rgba"], r["flags"])
            else:
                self.viewport.update_primary_texture_rgba(t.index, t.to_rgba_array(), t.flags)

    def _reset_recolor_preview(self) -> None:
        if not self.mdl:
            return
        for t in self.mdl.textures:
            self.viewport.update_primary_texture_rgba(t.index, t.to_rgba_array(), t.flags)

    def _apply_recolor_commit(self) -> None:
        if not self.mdl:
            return
        sel = self._checked_rc_indices()
        if not sel:
            return
        params = self._current_rc_params()
        upd = {i: recolor_texture(self.mdl.textures[i], params) for i in sel}
        out = self._next_work("recolor") / self.mdl.path.name
        patch_mdl_binary(self.mdl, out, upd, create_backup=False)
        self._load_mdl(out, preserve_camera=True)
        self._log(f"已应用重新着色 {params['hex']} ({params['mode']}) 到 {len(sel)} 张贴图。")

    def _export_team_single(self) -> None:
        if not self.mdl:
            return
        sel = self._checked_rc_indices()
        out, _ = QFileDialog.getSaveFileName(self, '保存 1 个 MDL（T + CT SkinFamilies）', f"{self.mdl.path.stem}_t_ct.mdl", "CS 1.6 MDL (*.mdl)")
        if not out:
            return
        self._run_async(
            '将 T（红色）+ CT（蓝色）合并到 1 个 MDL...',
            export_team_single_skinfamilies,
            lambda r: (self._load_mdl(Path(r["mdl_path"]), preserve_camera=True), QMessageBox.information(self, '完成', f"1 个带 T+CT 的 MDL 已组装 ({r['mdl_size']//1024} KB）。\n在左侧面板切换 Skin 0 / 1 / 2！")),
            self.mdl, self._next_work("team_sf"), out, sel,
            TEAM_PRESETS["t_red"], TEAM_PRESETS["ct_blue"], self.chkTeamOrig.isChecked(),
        )

    def _export_team_dual(self) -> None:
        if not self.mdl:
            return
        sel = self._checked_rc_indices()
        d = QFileDialog.getExistingDirectory(self, '保存 _t.mdl 和 _ct.mdl 的文件夹')
        if not d:
            return
        res = export_team_dual(self.mdl, d, sel, TEAM_PRESETS["t_red"], TEAM_PRESETS["ct_blue"])
        QMessageBox.information(self, '完成', f"已创建文件：\nT: {res['t_mdl']}\nCT: {res['ct_mdl']}")

    # --- Text / Ads / Logo / Live 3D Decal Placement ---
    def _activate_decal_mode(self) -> None:
        self.rightTabs.setCurrentIndex(3)
        self._arm_decal_click()

    def _arm_decal_click(self) -> None:
        self.cbInteract.setCurrentIndex(3)
        self.status.showMessage('广告/文字放置模式：用鼠标左键点击或拖动 3D 模型的任意部位（左键点击背景 — 旋转）！')

    def _set_decal_source_text(self) -> None:
        self._decal_source_mode = "text"
        self.lblDecalSource.setText('来源：文字 / 广告（实时预览）')
        self._schedule_decal_preview()

    def _pick_decal_logo(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, '选择 PNG/徽标或贴纸图片', "", "Images (*.png *.bmp *.tga *.jpg *.jpeg *.webp)")
        if not f:
            return
        self._decal_logo_path = f
        self._decal_source_mode = "logo"
        self.lblDecalSource.setText(f"来源：标志 {Path(f).name} （点击 3D 模型）")
        self._arm_decal_click()
        self._update_decal_live_preview()

    def _apply_decal_preset(self, preset_key: str) -> None:
        p = AD_TEXT_PRESETS.get(preset_key)
        if not p:
            return
        self._decal_source_mode = "text"
        self.lblDecalSource.setText(f"来源：模板 «{p['label']}»")
        for w in (self.edDecalText, self.cbDecalFont, self.cbDecalStyle, self.spDecalStroke, self.chkDecalBg, self.spDecalWidth3d, self.slDecalSize):
            w.blockSignals(True)
        self.edDecalText.setPlainText(p["text"])
        fi = self.cbDecalFont.findText(p["font_key"])
        if fi >= 0:
            self.cbDecalFont.setCurrentIndex(fi)
        si = self.cbDecalStyle.findData(p["style"])
        if si >= 0:
            self.cbDecalStyle.setCurrentIndex(si)
        self._decal_color = QColor(p["color_hex"])
        self.btnDecalColor.setText(self._decal_color.name().upper())
        self._decal_stroke_color = QColor(p["stroke_hex"])
        self.btnDecalStrokeColor.setText(self._decal_stroke_color.name().upper())
        self.spDecalStroke.setValue(int(p["stroke_width"]))
        self.chkDecalBg.setChecked(bool(p["bg_enabled"]))
        self._decal_bg_color = QColor(p["bg_hex"])
        self.btnDecalBgCol.setText(self._decal_bg_color.name().upper())
        self._decal_border_color = QColor(p["bg_border_hex"])
        self.btnDecalBorderCol.setText(self._decal_border_color.name().upper())
        self.spDecalWidth3d.setValue(float(p["width_3d"]))
        self.slDecalSize.setValue(int(round(float(p["width_3d"]) * 10)))
        for w in (self.edDecalText, self.cbDecalFont, self.cbDecalStyle, self.spDecalStroke, self.chkDecalBg, self.spDecalWidth3d, self.slDecalSize):
            w.blockSignals(False)
        self._arm_decal_click()
        self._update_decal_live_preview()

    def _pick_decal_color(self) -> None:
        c = QColorDialog.getColor(self._decal_color, self, '文字颜色')
        if c.isValid():
            self._decal_color = c
            self.btnDecalColor.setText(c.name().upper())
            self._schedule_decal_preview()

    def _pick_decal_stroke_color(self) -> None:
        c = QColorDialog.getColor(self._decal_stroke_color, self, '描边颜色')
        if c.isValid():
            self._decal_stroke_color = c
            self.btnDecalStrokeColor.setText(c.name().upper())
            self._schedule_decal_preview()

    def _pick_decal_bg_color(self) -> None:
        c = QColorDialog.getColor(self._decal_bg_color, self, '广告底衬颜色')
        if c.isValid():
            self._decal_bg_color = c
            self.btnDecalBgCol.setText(c.name().upper())
            self._schedule_decal_preview()

    def _pick_decal_border_color(self) -> None:
        c = QColorDialog.getColor(self._decal_border_color, self, '底衬边框颜色')
        if c.isValid():
            self._decal_border_color = c
            self.btnDecalBorderCol.setText(c.name().upper())
            self._schedule_decal_preview()

    def _schedule_decal_preview(self, *_args) -> None:
        if self._decal_active_hit is not None and self.mdl is not None:
            self._decal_timer.start(25)

    def _build_current_decal_stamp(self, for_3d_proj: bool) -> Image.Image:
        op = self.spDecalOpacity.value() / 100.0
        rot_2d = 0.0 if for_3d_proj else float(self.spDecalRot.value())
        if self._decal_source_mode == "logo" and self._decal_logo_path and Path(self._decal_logo_path).is_file():
            scale = 1.0 if for_3d_proj else max(0.08, self.spDecalWidth3d.value() / 22.0)
            img = prepare_logo_stamp_rgba(
                self._decal_logo_path,
                scale=scale,
                opacity=op,
                rotation_deg=rot_2d,
                flip_h=self.chkDecalFlipH.isChecked(),
                flip_v=self.chkDecalFlipV.isChecked(),
            )
            # Keep logo stamp crisp & fast for live 3D sampling (<= 384px max side)
            if for_3d_proj and max(img.width, img.height) > 384:
                img.thumbnail((384, 384), Image.Resampling.LANCZOS)
            return img

        txt = self.edDecalText.toPlainText()
        # High-res stamp in 3D projection mode so bilinear projection onto model stays razor sharp
        f_sz = max(36, self.spDecalSize.value()) if for_3d_proj else self.spDecalSize.value()
        return render_text_stamp_rgba(
            txt,
            font_key=self.cbDecalFont.currentText(),
            font_size=f_sz,
            color_hex=self._decal_color.name(),
            stroke_width=self.spDecalStroke.value(),
            stroke_hex=self._decal_stroke_color.name(),
            shadow=self.chkDecalShadow.isChecked(),
            opacity=op,
            rotation_deg=rot_2d,
            curvature=self.spDecalCurve.value(),
            flip_h=self.chkDecalFlipH.isChecked(),
            flip_v=self.chkDecalFlipV.isChecked(),
            style=self.cbDecalStyle.currentData(),
            bg_enabled=self.chkDecalBg.isChecked(),
            bg_hex=self._decal_bg_color.name(),
            bg_opacity=self.spDecalBgOp.value() / 100.0,
            bg_border_hex=self._decal_border_color.name(),
            bg_border_width=2,
        )

    def _clear_previous_decal_overlays(self) -> None:
        for tidx in list(self._decal_preview_texs):
            cv = self.paint_canvases.get(tidx)
            if cv is not None:
                comp = cv.set_preview_overlay(None)
                self.viewport.update_primary_texture_rgba(tidx, comp)
        self._decal_preview_texs.clear()

    def _update_decal_live_preview(self) -> None:
        if not self.mdl or self._decal_active_hit is None:
            return
        hit = self._decal_active_hit
        mode = self.cbDecalProj.currentData() or "3d"
        overlays: dict[int, Image.Image] = {}

        if mode == "3d":
            stamp = self._build_current_decal_stamp(for_3d_proj=True)
            basis = self._decal_active_basis or self.viewport.get_camera_basis()
            eye, cam_right, cam_up = basis
            pmeshes = self.viewport.get_visible_projection_meshes()
            auto_wrap = bool(self.chkDecalAutoWrap.isChecked())
            diag: dict[str, Any] = {}
            overlays = project_decal_onto_surface_3d(
                pmeshes,
                stamp,
                hit.world_pos,
                hit.world_norm,
                cam_right,
                cam_up,
                cam_eye=eye,
                width_3d=float(self.spDecalWidth3d.value()),
                rotation_deg=float(self.spDecalRot.value()),
                only_tex_idx=None if self.chkDecalCrossTex.isChecked() else hit.tex_idx,
                smooth_normal=auto_wrap,
                auto_level=auto_wrap,
                wrap_curved=auto_wrap,
                exclude_hand_textures=(detect_decal_model_role(self.mdl) == "weapon"),
                diag_out=diag,
            )
            self._last_decal_diag = diag
            # Graceful fallback to 2D UV if clicked triangle is degenerate in 3D
            if not overlays and hit.tex_idx in self.paint_canvases:
                cv = self.paint_canvases[hit.tex_idx]
                s2 = self._build_current_decal_stamp(for_3d_proj=False)
                overlays = {hit.tex_idx: build_2d_uv_stamp_overlay(cv.width, cv.height, s2, hit.uv[0], hit.uv[1])}
            self._update_decal_quality_badge(diag, len(overlays))
        else:
            if hit.tex_idx in self.paint_canvases:
                cv = self.paint_canvases[hit.tex_idx]
                s2 = self._build_current_decal_stamp(for_3d_proj=False)
                overlays = {hit.tex_idx: build_2d_uv_stamp_overlay(cv.width, cv.height, s2, hit.uv[0], hit.uv[1])}
            self.lblDecalQuality.setStyleSheet("color: #9AA7B8; font-size: 11px;")
            self.lblDecalQuality.setText('2D UV 模式：直接叠加到贴图坐标中。')

        # Clear textures that are no longer touched by the moved decal
        stale = self._decal_preview_texs - set(overlays.keys())
        for tidx in stale:
            cv = self.paint_canvases.get(tidx)
            if cv is not None:
                self.viewport.update_primary_texture_rgba(tidx, cv.set_preview_overlay(None))
        self._decal_preview_texs.clear()

        for tidx, ov_img in overlays.items():
            cv = self.paint_canvases.get(tidx)
            if cv is not None:
                comp = cv.set_preview_overlay(ov_img)
                self.viewport.update_primary_texture_rgba(tidx, comp)
                self._decal_preview_texs.add(tidx)

        tname = self.mdl.textures[hit.tex_idx].name if 0 <= hit.tex_idx < len(self.mdl.textures) else f"#{hit.tex_idx}"
        self.status.showMessage(
            f"文字实时预览（{len(overlays)} 个贴图，中心： {tname}) — 调整大小/旋转，然后点击「固定」或「保存到 .mdl」。"
        )

    def _clear_decal_preview(self) -> None:
        self._clear_previous_decal_overlays()
        self._decal_active_hit = None
        self._decal_active_basis = None
        self.viewport.preview_decal_hit = None
        self.viewport.update()
        self.status.showMessage('文字预览已移除。')

    def _commit_current_decal(self) -> bool:
        if not self.mdl or not self._decal_preview_texs:
            return False
        gid = f"decal_{uuid.uuid4().hex[:8]}"
        if self._decal_source_mode == "logo" and self._decal_logo_path:
            lbl = f"标志： {Path(self._decal_logo_path).name}"
        else:
            one_line = " ".join(self.edDecalText.toPlainText().strip().splitlines())
            lbl = f"文字： {one_line[:24] or '文字'}"
        t_list = sorted(self._decal_preview_texs)
        for tidx in t_list:
            cv = self.paint_canvases.get(tidx)
            if cv is not None:
                cv.commit_preview_overlay(lbl, layer_id=gid)
                self.viewport.update_primary_texture_rgba(tidx, cv.composite_rgba())
        self._decal_preview_texs.clear()
        self._decal_active_hit = None
        self._decal_active_basis = None
        self.viewport.preview_decal_hit = None
        self.viewport.update()
        self._placed_decals.append({"id": gid, "label": lbl, "tex_indices": t_list})
        self.project.decals.append({"id": gid, "label": lbl, "tex_indices": t_list})
        self._refresh_placed_decals_ui()
        self._refresh_paint_layers_ui()
        self._log(f"已固定文字「{lbl}」（贴图：{t_list})。可以放置下一个或保存到 .mdl。")
        return True

    def _refresh_placed_decals_ui(self) -> None:
        self.listPlacedDecals.clear()
        for idx, d in enumerate(self._placed_decals, start=1):
            self.listPlacedDecals.addItem(f"{idx}. {d['label']} ({len(d['tex_indices'])} 贴图）")

    def _delete_selected_placed_decal(self) -> None:
        r = self.listPlacedDecals.currentRow()
        if not (0 <= r < len(self._placed_decals)):
            return
        d = self._placed_decals.pop(r)
        for tidx in d["tex_indices"]:
            cv = self.paint_canvases.get(tidx)
            if cv is not None:
                cv.remove_layer_by_id(d["id"])
                self.viewport.update_primary_texture_rgba(tidx, cv.composite_rgba())
        self._refresh_placed_decals_ui()
        self._refresh_paint_layers_ui()
        self._log(f"已删除文字「{d['label']}».")

    def _clear_all_placed_decals(self) -> None:
        self._clear_decal_preview()
        for d in self._placed_decals:
            for tidx in d["tex_indices"]:
                cv = self.paint_canvases.get(tidx)
                if cv is not None:
                    cv.remove_layer_by_id(d["id"])
                    self.viewport.update_primary_texture_rgba(tidx, cv.composite_rgba())
        self._placed_decals.clear()
        self._refresh_placed_decals_ui()
        self._refresh_paint_layers_ui()
        self._log('所有未烘焙的文字已清除。')

    def _save_decals_to_mdl(self) -> None:
        if not self.mdl:
            return
        if self._decal_preview_texs:
            self._commit_current_decal()
        self._commit_paint_to_mdl()
        self.status.showMessage('文字和广告已成功保存到 .mdl（可通过 Ctrl+Z 撤销）！')

    def _update_decal_quality_badge(self, diag: dict[str, Any], n_overlays: int) -> None:
        if n_overlays <= 0:
            self.lblDecalQuality.setStyleSheet("color: #F6C453; font-size: 11px;")
            self.lblDecalQuality.setText('表面未落在印章下——请点击更大的区域，或按自动贴合按钮。')
            return
        if diag.get("uv_mirrored"):
            self.lblDecalQuality.setStyleSheet("color: #FFB84D; font-size: 11px; font-weight: 600;")
            self.lblDecalQuality.setText(
                '⚠️ 此处是镜像 UV 展开（贴图中的文字可能反转）。点击下方绿色按钮「🏷 粘贴 HD 贴纸」—— 将完美贴合！'
            )
        elif diag.get("low_res_uv"):
            px_s = int(diag.get("effective_px_span", 0))
            self.lblDecalQuality.setStyleSheet("color: #FFB84D; font-size: 11px; font-weight: 600;")
            self.lblDecalQuality.setText(
                f"⚠️ 此区域的贴图较小（~{px_s} px）。为获得最大清晰度，请点击「🏷 粘贴 HD 贴纸」（自有 256px 贴图）。"
                ""
            )
        else:
            curve_txt = f" （沿弧线自动包裹 R={diag['curved_radius_x']:.1f})" if diag.get("curved_radius_x") else ' （严格水平）'
            self.lblDecalQuality.setStyleSheet("color: #5CE69A; font-size: 11px; font-weight: 600;")
            self.lblDecalQuality.setText(f"✅ 文字贴合平整{curve_txt}! 点击「💾 写入 .mdl 贴图」或「🏷 HD 贴纸」。")

    def _set_decal_width_ui(self, width_3d: float) -> None:
        w = max(1.5, min(45.0, float(width_3d)))
        self.spDecalWidth3d.blockSignals(True)
        self.spDecalWidth3d.setValue(w)
        self.spDecalWidth3d.blockSignals(False)
        self.slDecalSize.blockSignals(True)
        self.slDecalSize.setValue(int(round(w * 10)))
        self.slDecalSize.blockSignals(False)

    def _set_decal_rot_ui(self, rot_deg: int) -> None:
        r = max(-180, min(180, int(rot_deg)))
        self.spDecalRot.blockSignals(True)
        self.spDecalRot.setValue(r)
        self.spDecalRot.blockSignals(False)
        self.slDecalRot.blockSignals(True)
        self.slDecalRot.setValue(r)
        self.slDecalRot.blockSignals(False)

    def _auto_fit_current_decal_size(self, update_preview: bool = True) -> None:
        if not self.mdl or self._decal_active_hit is None:
            if update_preview:
                QMessageBox.information(self, '自动尺寸', '请先在模型上选择位置（或点击自动贴合按钮）。')
            return
        stamp = self._build_current_decal_stamp(for_3d_proj=True)
        aspect = float(stamp.height) / float(max(1, stamp.width))
        hit = self._decal_active_hit
        basis = self._decal_active_basis or self.viewport.get_camera_basis()
        _eye, cam_right, cam_up = basis
        pmeshes = self.viewport.get_visible_projection_meshes()
        est = estimate_auto_width_at_hit(
            pmeshes,
            hit.world_pos,
            hit.world_norm,
            cam_right,
            cam_up,
            stamp_aspect=aspect,
            only_tex_idx=None if self.chkDecalCrossTex.isChecked() else hit.tex_idx,
        )
        self._set_decal_width_ui(est["width_3d"])
        if update_preview:
            self._update_decal_live_preview()

    def _apply_auto_zone_dict(self, zone: dict[str, Any], aim_camera: bool = True) -> None:
        hit = RayHit(
            bodypart_idx=int(zone["bodypart_idx"]),
            submodel_idx=int(zone["submodel_idx"]),
            mesh_idx=0,
            tri_idx=0,
            tex_idx=int(zone["tex_idx"]),
            uv=tuple(zone["uv"]),
            world_pos=np.asarray(zone["hit_pos"], dtype=np.float32),
            world_norm=np.asarray(zone["hit_norm"], dtype=np.float32),
            bone_idx=int(zone["bone_idx"]),
            distance=10.0,
        )
        self.last_hit = hit
        self._decal_active_hit = hit
        self._decal_active_basis = (
            np.asarray(zone["cam_eye"], dtype=np.float32),
            np.asarray(zone["cam_right"], dtype=np.float32),
            np.asarray(zone["cam_up"], dtype=np.float32),
        )
        self._set_decal_width_ui(float(zone["width_3d"]))
        self._set_decal_rot_ui(0)
        self.cbDecalProj.setCurrentIndex(0)  # 3D conformal projection
        self.chkDecalCrossTex.setChecked(True)  # seamless wrap across chest/back texture seams
        self.viewport.preview_decal_hit = (hit.world_pos.copy(), hit.world_norm.copy())
        if aim_camera:
            self.viewport.aim_camera_at_normal(zone["hit_norm"], zone["hit_pos"])
        self._update_decal_live_preview()

    def _auto_place_decal_zone(self, zone_key: str) -> None:
        if not self._ensure_mdl_open('选择用于自动贴合广告 / 文字的 .mdl 模型'):
            return
        assert self.mdl is not None
        if not self.viewport.primary or self.viewport.primary.bone_mats is None:
            return
        pmeshes = self.viewport.get_visible_projection_meshes()
        stamp = self._build_current_decal_stamp(for_3d_proj=True)
        aspect = float(stamp.height) / float(max(1, stamp.width))
        try:
            zone = find_auto_decal_zone(
                self.mdl,
                pmeshes,
                self.viewport.primary.bone_mats,
                zone_key=zone_key,
                stamp_aspect=aspect,
            )
            self._apply_auto_zone_dict(zone, aim_camera=True)
            self.status.showMessage(
                f"自动叠加 «{zone['zone_label']}» 完成（宽度 {zone['width_3d']} u，正好居中且贴合形状）！"
            )
        except Exception as exc:
            QMessageBox.warning(self, '自动叠加', str(exc))

    def _auto_place_both_zones(self) -> None:
        if not self._ensure_mdl_open('选择 .mdl 模型进行双面自动叠加'):
            return
        assert self.mdl is not None
        if not self.viewport.primary or self.viewport.primary.bone_mats is None:
            return
        role = detect_decal_model_role(self.mdl)
        pair = ("player_back", "player_chest") if role == "player" else ("weapon_side_left", "weapon_side_right")
        pmeshes = self.viewport.get_visible_projection_meshes()
        bmats = self.viewport.primary.bone_mats
        stamp = self._build_current_decal_stamp(for_3d_proj=True)
        aspect = float(stamp.height) / float(max(1, stamp.width))

        zones = []
        for zk in pair:
            try:
                zones.append(find_auto_decal_zone(self.mdl, pmeshes, bmats, zone_key=zk, stamp_aspect=aspect))
            except Exception:
                continue
        if not zones:
            QMessageBox.warning(self, '双面', '无法自动识别模型表面。')
            return

        # Place & pin both sides cleanly; check whether mirrored/low-res UV suggests HD stickers!
        any_uv_issue = False
        for idx, z in enumerate(zones):
            self._apply_auto_zone_dict(z, aim_camera=(idx == 0))
            diag = getattr(self, "_last_decal_diag", {}) or {}
            if diag.get("uv_mirrored") or diag.get("low_res_uv"):
                any_uv_issue = True
            self._commit_current_decal()

        self.viewport.aim_camera_at_normal(zones[0]["hit_norm"], zones[0]["hit_pos"])
        if any_uv_issue:
            ans = QMessageBox.question(
                self,
                '检测到镜像 / 小型 UV',
                '该模型是镜像或较小的 UV 展开 — 普通投影到贴图可能会翻转或模糊。\n\n将两侧同时贴成平整的 HD 贴纸（独立的清晰 256px 贴图，在 CS 1.6 中完美可读）？',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if ans == QMessageBox.StandardButton.Yes:
                self._clear_all_placed_decals()
                masked = not self.chkDecalBg.isChecked()
                stickers = [
                    {
                        "stamp_rgba": stamp.copy(),
                        "hit_pos": z["hit_pos"],
                        "hit_norm": z["hit_norm"],
                        "cam_right": z["cam_right"],
                        "cam_up": z["cam_up"],
                        "cam_eye": z["cam_eye"],
                        "width_3d": float(z["width_3d"]),
                        "rotation_deg": 0.0,
                        "masked": masked,
                        "bone_idx": int(z["bone_idx"]),
                        "bodypart_idx": int(z["bodypart_idx"]),
                        "submodel_idx": int(z["submodel_idx"]),
                        "projection_meshes": pmeshes,
                        "bone_mats": bmats.copy(),
                        "auto_level": True,
                    }
                    for z in zones
                ]
                work = self._next_work("hd_both")
                out = work / self.mdl.path.name
                self._run_async(
                    f"正在粘贴 {len(stickers)} 个整齐的 HD 贴纸到 .mdl...",
                    attach_hd_stickers_binary_mdl,
                    lambda r: (
                        self._load_mdl(Path(r["mdl_path"]), preserve_camera=True),
                        self.viewport.aim_camera_at_normal(zones[0]["hit_norm"], zones[0]["hit_pos"]),
                        self._log(f"已粘贴 {r['stickers_added']} 个 HD 贴纸 (+{r['added_tris']} tris，贴图： {r['texture_count']})."),
                    ),
                    self.mdl.path,
                    stickers,
                    out,
                    seq_idx=self.viewport.primary.selected_seq,
                    frame_idx=int(self.viewport.primary.anim_frame),
                    create_backup=False,
                )
                return

        self.status.showMessage(
            f"文字已自动放置在 {len(zones)} 侧！点击「💾 写入 .mdl 贴图」保存。"
        )

    def _bake_hd_3d_sticker(self) -> None:
        if not self._ensure_mdl_open('选择要粘贴平整 HD 贴纸的 .mdl 模型'):
            return
        assert self.mdl is not None
        if not self.viewport.primary or self.viewport.primary.bone_mats is None:
            return
        stamp = self._build_current_decal_stamp(for_3d_proj=True)
        pmeshes = self.viewport.get_visible_projection_meshes()
        bmats = self.viewport.primary.bone_mats.copy()

        hit = self._decal_active_hit or self.last_hit
        if hit is None:
            # Zero-friction beginner behavior: auto-pick best zone instead of failing!
            aspect = float(stamp.height) / float(max(1, stamp.width))
            zone = find_auto_decal_zone(self.mdl, pmeshes, bmats, zone_key="auto_best", stamp_aspect=aspect)
            self._apply_auto_zone_dict(zone, aim_camera=True)
            hit = self._decal_active_hit
        assert hit is not None

        basis = self._decal_active_basis or self.viewport.get_camera_basis()
        eye, cam_right, cam_up = basis
        width_3d = float(self.spDecalWidth3d.value())
        rot_deg = float(self.spDecalRot.value())
        masked = not self.chkDecalBg.isChecked()
        auto_lvl = bool(self.chkDecalAutoWrap.isChecked())
        seq_i = int(self.viewport.primary.selected_seq)
        frm_i = int(self.viewport.primary.anim_frame)

        sticker_spec = [{
            "stamp_rgba": stamp,
            "hit_pos": hit.world_pos.copy(),
            "hit_norm": hit.world_norm.copy(),
            "cam_right": np.asarray(cam_right, dtype=np.float32),
            "cam_up": np.asarray(cam_up, dtype=np.float32),
            "cam_eye": np.asarray(eye, dtype=np.float32),
            "width_3d": width_3d,
            "rotation_deg": rot_deg,
            "masked": masked,
            "bone_idx": int(hit.bone_idx),
            "bodypart_idx": int(hit.bodypart_idx),
            "submodel_idx": int(hit.submodel_idx),
            "projection_meshes": pmeshes,
            "bone_mats": bmats,
            "auto_level": auto_lvl,
        }]

        # Remove live texture preview overlay so only the crisp HD sticker is visible after reload
        self._clear_decal_preview()
        work = self._next_work("hd_sticker")
        out = work / self.mdl.path.name

        self._run_async(
            '正在将平整的 HD 贴纸直接粘贴到 .mdl 中...',
            attach_hd_stickers_binary_mdl,
            lambda r: (
                self._load_mdl(Path(r["mdl_path"]), preserve_camera=True),
                self._log(f"已粘贴 HD 3D 贴纸 (+{r['added_tris']} tris, +{r['added_verts']} 顶点，贴图：{r['texture_count']})."),
                self.status.showMessage('HD 贴纸已按模型形状精确粘贴（Ctrl+Z 可撤销）！'),
            ),
            self.mdl.path,
            sticker_spec,
            out,
            seq_idx=seq_i,
            frame_idx=frm_i,
            create_backup=False,
        )

    def _bake_3d_extruded_text(self) -> None:
        if not self.mdl:
            return
        text = self.edDecalText.toPlainText().strip() or "SPARTA"
        hit = self._decal_active_hit or self.last_hit
        basis = self._decal_active_basis or self.viewport.get_camera_basis()
        _eye, cam_right, cam_up = basis
        width_u = float(self.spDecalWidth3d.value())
        work = self._next_work("text3d")
        out = work / self.mdl.path.name

        def _do():
            dec = decompile_mdl(self.mdl.path, work / "dec")
            refs = parse_qc_reference_smds(dec["qc_path"])
            target_smd_p = next((r["smd_path"] for r in refs if r["smd_path"]), None)
            if not target_smd_p:
                raise RuntimeError('未找到 reference SMD。')
            smd = parse_smd(target_smd_p)
            mat = smd.triangles[0].material if smd.triangles else "text.bmp"
            org = hit.world_pos.tolist() if hit else [0.0, 0.0, 12.0]
            nrm = hit.world_norm.tolist() if hit else [0.0, -1.0, 0.0]
            bone_i = int(hit.bone_idx) if (hit and 0 <= hit.bone_idx < len(smd.nodes)) else (smd.triangles[0].verts[0].bone if smd.triangles else 0)
            extra = generate_3d_extruded_text_tris(
                text, bone_i, org, nrm, mat,
                width_units=max(2.0, width_u),
                depth_units=0.35,
                cam_right=cam_right.tolist(),
                cam_up=cam_up.tolist(),
            )
            smd.triangles.extend(extra)
            write_smd(target_smd_p, smd)
            raw_qc = dec["qc_path"].read_text(encoding="latin-1", errors="replace")
            t_fl = extract_texrendermode_flags(raw_qc)
            dec["qc_path"].write_bytes((sanitize_qc_for_goldsrc(raw_qc, out.name)).replace("\r\n", "\n").encode("latin-1", errors="replace"))
            comp = compile_qc(dec["qc_path"], cwd=dec["out_dir"], extra_tex_flags=t_fl, fallback_base_mdl=self.mdl.path)
            if not comp["ok"]:
                raise RuntimeError(f"{comp['hint']}\n{comp['log'][-1000:]}")
            shutil.copy2(comp["mdl_path"], out)
            return out

        self._run_async(f"生成 3D 文字 '{text}'...", _do, lambda p: self._load_mdl(p, preserve_camera=True))

    # --- Paint & UV ---
    def _activate_paint_mode(self) -> None:
        self.rightTabs.setCurrentIndex(4)
        self.cbInteract.setCurrentIndex(2)
        self.status.showMessage('3D 画笔模式已激活：左键直接在模型表面绘制（右键——旋转/平移）。')

    def _pick_paint_color(self) -> None:
        c = QColorDialog.getColor(self._paint_color, self, '画笔颜色')
        if c.isValid():
            self._paint_color = c
            self.btnPaintCol.setText(c.name().upper())

    def _refresh_paint_layers_ui(self) -> None:
        self.listLayers.blockSignals(True)
        self.listLayers.clear()
        cv = self.paint_canvases.get(self.selected_tex_idx)
        if cv:
            for lyr in cv.layers:
                it = QListWidgetItem(f"{'👁 ' if lyr.visible else '🚫 '}{lyr.name} ({int(lyr.opacity*100)}%)")
                self.listLayers.addItem(it)
            self.listLayers.setCurrentRow(cv.active_layer_idx)
        self.listLayers.blockSignals(False)

    def _on_layer_changed(self, r: int) -> None:
        cv = self.paint_canvases.get(self.selected_tex_idx)
        if cv and 0 <= r < len(cv.layers):
            cv.active_layer_idx = r

    def _add_paint_layer(self) -> None:
        cv = self.paint_canvases.get(self.selected_tex_idx)
        if cv:
            cv.add_layer(f"图层 {len(cv.layers)+1}")
            self._refresh_paint_layers_ui()

    def _del_paint_layer(self) -> None:
        cv = self.paint_canvases.get(self.selected_tex_idx)
        if cv:
            cv.remove_active_layer()
            self.viewport.update_primary_texture_rgba(self.selected_tex_idx, cv.composite_rgba())
            self._refresh_paint_layers_ui()

    def _restore_paint_texture(self) -> None:
        cv = self.paint_canvases.get(self.selected_tex_idx)
        if cv:
            cv.restore_original()
            self.viewport.update_primary_texture_rgba(self.selected_tex_idx, cv.composite_rgba())
            self._refresh_paint_layers_ui()

    def _commit_paint_to_mdl(self) -> None:
        if not self.mdl:
            return
        upd = {}
        for tidx, cv in self.paint_canvases.items():
            ib, pb, _ = cv.export_goldsrc_indexed(dither=self.chkRcDither.isChecked())
            upd[tidx] = {"indices": ib, "palette": pb}
        out = self._next_work("painted") / self.mdl.path.name
        patch_mdl_binary(self.mdl, out, upd, create_backup=False)
        self._load_mdl(out, preserve_camera=True)
        self._log('涂装图层已烘焙为 8-bit MDL 贴图。')

    def _save_tex_flags(self) -> None:
        if not self.mdl or self.selected_tex_idx < 0:
            return
        fl = 0
        if self.chkTfFlat.isChecked(): fl |= STUDIO_NF_FLATSHADE
        if self.chkTfChrome.isChecked(): fl |= STUDIO_NF_CHROME
        if self.chkTfFull.isChecked(): fl |= STUDIO_NF_FULLBRIGHT
        if self.chkTfAdd.isChecked(): fl |= STUDIO_NF_ADDITIVE
        if self.chkTfMask.isChecked(): fl |= STUDIO_NF_MASKED
        out = self._next_work("tflags") / self.mdl.path.name
        patch_mdl_binary(self.mdl, out, {self.selected_tex_idx: {"flags": fl}}, create_backup=False)
        self._load_mdl(out, preserve_camera=True)

    def _replace_selected_texture(self) -> None:
        if not self.mdl or self.selected_tex_idx < 0:
            return
        f, _ = QFileDialog.getOpenFileName(self, '替换贴图', "", "Images (*.png *.bmp *.tga *.jpg *.jpeg *.webp)")
        if not f:
            return
        tex = self.mdl.textures[self.selected_tex_idx]
        img = Image.open(f).convert("RGBA").resize((tex.width, tex.height), Image.Resampling.LANCZOS)
        arr = np.array(img, dtype=np.uint8)
        from sparta_studio.core.team_recolor import quantize_to_goldsrc
        ib, pb, _ = quantize_to_goldsrc(arr[..., :3], masked=tex.is_masked, alpha_mask=(arr[..., 3] < 128) if tex.is_masked else None)
        out = self._next_work("texrep") / self.mdl.path.name
        patch_mdl_binary(self.mdl, out, {self.selected_tex_idx: {"indices": ib, "palette": pb}}, create_backup=False)
        self._load_mdl(out, preserve_camera=True)

    def _export_selected_texture(self) -> None:
        if not self.mdl or self.selected_tex_idx < 0:
            return
        t = self.mdl.textures[self.selected_tex_idx]
        p, _ = QFileDialog.getSaveFileName(self, '导出贴图', f"{Path(t.name).stem}.png", "PNG (*.png);;GoldSrc 8-bit BMP (*.bmp);;TGA (*.tga);;JPEG (*.jpg)")
        if p:
            export_texture_image(self.mdl, self.selected_tex_idx, p)
            self._log(f"贴图已导出： {p}")

    def _resize_selected_texture(self) -> None:
        if not self.mdl or self.selected_tex_idx < 0:
            return
        tex = self.mdl.textures[self.selected_tex_idx]
        val, ok = QInputDialog.getInt(self, '贴图尺寸', '新尺寸（8 的倍数，最大 512）：', min(256, tex.width), 32, 512, 8)
        if not ok:
            return
        r = preview_texture_resize_and_quantize(tex, val, val, dither=self.chkRcDither.isChecked())
        QMessageBox.information(
            self, '贴图压缩评估',
            f"{tex.width}×{tex.height} → {r['width']}×{r['height']}\n重量： "
            f"{r['before_bytes']//1024} KB → {r['after_bytes']//1024} KB\nPSNR 质量： "
            f"{r['psnr_db']} dB | MAE: {r['mae']}",
        )
        out = self._next_work("texresize") / self.mdl.path.name
        self._run_async(
            '正在以新贴图尺寸重新编译...',
            cleanup_and_dedup_mdl_textures,
            lambda res: self._load_mdl(Path(res["mdl_path"]), preserve_camera=True),
            self.mdl.path, self._next_work("texres_w"), out, val,
        )

    def _dedup_textures(self) -> None:
        if not self.mdl:
            return
        out = self._next_work("texdedup") / self.mdl.path.name
        self._run_async(
            '正在查找重复项并清理贴图...',
            cleanup_and_dedup_mdl_textures,
            lambda r: (self._load_mdl(Path(r["mdl_path"]), preserve_camera=True), QMessageBox.information(self, '贴图已清理', f"已删除重复项： {r['deduplicated']}\n未使用的：{r['removed_unused']}\n缩放：{r['resized']}\n尺寸：{r['before_size']//1024}→{r['after_size']//1024} KB")),
            self.mdl.path, self._next_work("texdedup_w"), out,
        )

    def _auto_uv_unwrap(self) -> None:
        if not self.mdl:
            return
        mat_name = self.mdl.textures[self.selected_tex_idx].name if 0 <= self.selected_tex_idx < len(self.mdl.textures) else None
        work = self._next_work("uv_unwrap")
        out = work / self.mdl.path.name

        def _do():
            dec = decompile_mdl(self.mdl.path, work / "dec")
            for r in parse_qc_reference_smds(dec["qc_path"]):
                if r["smd_path"]:
                    smd = parse_smd(r["smd_path"])
                    write_smd(r["smd_path"], transform_smd_uvs(smd, material_filter=mat_name, auto_box_unwrap=True))
            raw = dec["qc_path"].read_text(encoding="latin-1", errors="replace")
            tf = extract_texrendermode_flags(raw)
            dec["qc_path"].write_bytes((sanitize_qc_for_goldsrc(raw, out.name)).replace("\r\n", "\n").encode("latin-1", errors="replace"))
            c = compile_qc(dec["qc_path"], cwd=dec["out_dir"], extra_tex_flags=tf, fallback_base_mdl=self.mdl.path)
            if not c["ok"]: raise RuntimeError(c["hint"])
            shutil.copy2(c["mdl_path"], out)
            return out

        self._run_async('自动 Box-UV 展开...', _do, lambda p: self._load_mdl(p, preserve_camera=True))

    # --- Geometry ---
    def _update_live_tr(self) -> None:
        self.viewport.preview_transform = (
            self.spTrT[0].value(), self.spTrT[1].value(), self.spTrT[2].value(),
            self.spTrR[0].value(), self.spTrR[1].value(), self.spTrR[2].value(),
            self.spTrS[0].value(), self.spTrS[1].value(), self.spTrS[2].value(),
        )
        self.viewport.update()

    def _apply_geom_transform(self) -> None:
        if not self.mdl:
            return
        kw = {
            "translate": [s.value() for s in self.spTrT],
            "rotate_deg": [s.value() for s in self.spTrR],
            "scale": [s.value() for s in self.spTrS],
            "mirror_axis": self.cbMirror.currentData() or None,
            "center_xy": self.chkGCenter.isChecked(),
            "ground_z": self.chkGGround.isChecked(),
            "grid_snap": self.spSnap.value(),
            "flip_normals": self.chkGFlip.isChecked(),
            "recompute_normals": self.chkGRecalc.isChecked(),
        }
        out = self._next_work("geom_tr") / self.mdl.path.name
        self._run_async(
            '正在应用 3D 变换...',
            apply_geometry_edit_to_mdl,
            lambda r: self._load_mdl(Path(r["mdl_path"]), preserve_camera=True),
            self.mdl.path, self._next_work("geom_w"), out, "transform", kw,
        )

    def _apply_topo_op(self, op: str) -> None:
        if not self.mdl:
            return
        mat_f = self.mdl.textures[self.selected_tex_idx].name if (op == "delete" and 0 <= self.selected_tex_idx < len(self.mdl.textures)) else None
        out = self._next_work(f"topo_{op}") / self.mdl.path.name
        self._run_async(
            f"几何操作 ({op})...",
            apply_geometry_edit_to_mdl,
            lambda r: self._load_mdl(Path(r["mdl_path"]), preserve_camera=True),
            self.mdl.path, self._next_work("topo_w"), out, op, {"amount": self.spTopoAmt.value(), "material_filter": mat_f},
        )

    def _measure_model(self) -> None:
        if not self.mdl or not self.viewport.primary:
            return
        b = self.viewport.primary.bounds
        w, d, h = b[3] - b[0], b[4] - b[1], b[5] - b[2]
        QMessageBox.information(
            self, '模型测量（GoldSrc 单位）',
            f"宽度 X： {w:.2f}\nY 深度： {d:.2f}\n高度 Z：{h:.2f}\n"
            f"Min: ({b[0]:.2f}, {b[1]:.2f}, {b[2]:.2f})\nMax: ({b[3]:.2f}, {b[4]:.2f}, {b[5]:.2f})",
        )

    def _dlg_create_primitive(self) -> None:
        prim, ok = QInputDialog.getItem(self, '创建 CS 1.6 3D 基本体', '选择对象：', ["cube", "sphere", "cylinder", "cone", "plane"], 0, False)
        if not ok:
            return
        work = self._next_work(f"prim_{prim}")
        out = work / f"sparta_{prim}.mdl"
        self._run_async(f"创建 {prim}...", create_primitive_mdl, lambda r: self._load_mdl(Path(r["mdl_path"]), is_new_source=True), prim, work, out)

    # --- Skeleton & Hitboxes ---
    def _edit_skeleton(self, action: str) -> None:
        if not self.mdl:
            return
        bidx = self.cbBones.currentData() or 0
        out = self._next_work("skel") / self.mdl.path.name
        self._run_async(
            f"编辑骨骼（{action})...",
            edit_mdl_skeleton,
            lambda r: self._load_mdl(Path(r["mdl_path"]), preserve_camera=True),
            self.mdl.path, self._next_work("skel_w"), out, action,
            bone_idx=int(bidx), new_name=self.edBoneName.text().strip() or f"bone_custom", parent_idx=int(bidx),
        )

    def _sync_hitbox_fields(self) -> None:
        if not self.mdl: return
        i = self.cbHitbox.currentIndex()
        self.viewport.selected_hitbox_idx = i if (0 <= i < len(self.mdl.hitboxes)) else -1
        self.viewport.preview_hitbox_override = None
        if 0 <= i < len(self.mdl.hitboxes):
            hb = self.mdl.hitboxes[i]
            self.spHbGroup.setValue(hb.group)
            self.edHbMin.setText(f"{hb.bbmin[0]:.2f} {hb.bbmin[1]:.2f} {hb.bbmin[2]:.2f}")
            self.edHbMax.setText(f"{hb.bbmax[0]:.2f} {hb.bbmax[1]:.2f} {hb.bbmax[2]:.2f}")
            for k in range(3):
                c = 0.5 * (hb.bbmin[k] + hb.bbmax[k])
                sz = max(0.5, abs(hb.bbmax[k] - hb.bbmin[k]))
                self.spHbCenter[k].blockSignals(True); self.spHbCenter[k].setValue(c); self.spHbCenter[k].blockSignals(False)
                self.spHbSize[k].blockSignals(True); self.spHbSize[k].setValue(sz); self.spHbSize[k].blockSignals(False)
        self.viewport.update()

    def _on_hitbox_sliders_changed(self) -> None:
        if not self.mdl:
            return
        i = self.cbHitbox.currentIndex()
        if not (0 <= i < len(self.mdl.hitboxes)):
            return
        hb = self.mdl.hitboxes[i]
        bmin = [self.spHbCenter[k].value() - 0.5 * self.spHbSize[k].value() for k in range(3)]
        bmax = [self.spHbCenter[k].value() + 0.5 * self.spHbSize[k].value() for k in range(3)]
        self.edHbMin.setText(f"{bmin[0]:.2f} {bmin[1]:.2f} {bmin[2]:.2f}")
        self.edHbMax.setText(f"{bmax[0]:.2f} {bmax[1]:.2f} {bmax[2]:.2f}")
        self.viewport.selected_hitbox_idx = i
        self.viewport.preview_hitbox_override = (hb.bone, bmin, bmax)
        if not self.viewport.show_hitboxes:
            self.chkHitboxes.setChecked(True)
        self.viewport.update()

    def _on_hitbox_picked_3d(self, hb_idx: int) -> None:
        if not self.mdl or not (0 <= hb_idx < len(self.mdl.hitboxes)):
            return
        self.rightTabs.setCurrentIndex(6)
        self.cbHitbox.setCurrentIndex(hb_idx)
        hb = self.mdl.hitboxes[hb_idx]
        bname = self.mdl.bones[hb.bone].name if 0 <= hb.bone < len(self.mdl.bones) else f"bone {hb.bone}"
        self.status.showMessage(f"已选择命中盒 #{hb_idx} ({bname}, group={hb.group}) — 在右侧调整中心/尺寸 X/Y/Z。")

    def _save_hitbox_patch(self) -> None:
        if not self.mdl: return
        if self.hitbox_locked:
            QMessageBox.warning(self, '命中盒保护', '取消勾选「命中盒保护」以修改游戏命中盒。')
            return
        i = self.cbHitbox.currentIndex()
        if not (0 <= i < len(self.mdl.hitboxes)): return
        bmin = [float(x) for x in self.edHbMin.text().split()[:3]]
        bmax = [float(x) for x in self.edHbMax.text().split()[:3]]
        out = self._next_work("hb") / self.mdl.path.name
        patch_mdl_binary(self.mdl, out, hitbox_updates={i: {"group": self.spHbGroup.value(), "bbmin": bmin, "bbmax": bmax}}, create_backup=False)
        self._load_mdl(out, preserve_camera=True)

    def _compare_hitboxes_cs16(self) -> None:
        if not self.mdl: return
        r = compare_hitboxes_with_cs16_reference(self.mdl)
        if not r["ok"]:
            QMessageBox.warning(self, 'CS 1.6 基准', r["reason"])
            return
        msg = f"参考： {r['reference_model']} ({r['reference_hitboxes']} 个命中盒）\n当前：{r['model_hitboxes']} 个命中盒\n"
        msg += '与 CS 1.6 标准完全一致！' if r["matches_reference"] else '偏差：\n' + "\n".join("• " + d for d in r["differences"])
        QMessageBox.information(self, '与 CS 1.6 对比命中盒', msg)

    def _sync_attach_fields(self) -> None:
        if not self.mdl:
            return
        i = self.cbAttach.currentIndex()
        self.viewport.selected_att_idx = i if (0 <= i < len(self.mdl.attachments)) else -1
        self.viewport.preview_att_override = None
        if 0 <= i < len(self.mdl.attachments):
            att = self.mdl.attachments[i]
            self.edAttName.setText(att.name)
            self.cbAttBone.blockSignals(True)
            b_idx = min(max(0, att.bone), max(0, self.cbAttBone.count() - 1))
            self.cbAttBone.setCurrentIndex(b_idx)
            self.cbAttBone.blockSignals(False)
            self.spAttType.setValue(att.att_type)
            for k in range(3):
                self.spAttOrg[k].blockSignals(True)
                v = float(att.org[k]) if math.isfinite(float(att.org[k])) else 0.0
                self.spAttOrg[k].setValue(v)
                self.spAttOrg[k].blockSignals(False)
        self.viewport.update()

    def _preview_attach_live(self) -> None:
        if not self.mdl:
            return
        b_idx = int(self.cbAttBone.currentData() or 0)
        org = [s.value() for s in self.spAttOrg]
        self.viewport.preview_att_override = (b_idx, org)
        if not self.chkAttach.isChecked():
            self.chkAttach.setChecked(True)
        self.viewport.update()

    def _collect_current_att_dicts(self) -> list[dict[str, Any]]:
        if not self.mdl:
            return []
        return [
            {"name": a.name, "type": a.att_type, "bone": a.bone, "org": list(a.org)}
            for a in self.mdl.attachments
        ]

    def _save_attach_patch(self) -> None:
        if not self.mdl:
            return
        atts = self._collect_current_att_dicts()
        i = self.cbAttach.currentIndex()
        item = {
            "name": self.edAttName.text().strip() or f"att_{max(0, i)}",
            "type": self.spAttType.value(),
            "bone": int(self.cbAttBone.currentData() or 0),
            "org": [s.value() for s in self.spAttOrg],
        }
        if 0 <= i < len(atts):
            atts[i] = item
        elif len(atts) < 4:
            atts.append(item)
        else:
            QMessageBox.warning(self, 'CS 1.6 上限', 'GoldSrc / CS 1.6 中每个模型最多支持 4 个 Attachment。')
            return
        out = self._next_work("att_save") / self.mdl.path.name
        write_attachments_binary(self.mdl.path, out, atts)
        self.viewport.preview_att_override = None
        self._load_mdl(out, preserve_camera=True)
        self.chkAttach.setChecked(True)
        self._log(f"已保存 Attachment «{item['name']}»（骨骼 #{item['bone']}, org={item['org']})")

    def _add_attachment(self) -> None:
        if not self.mdl:
            return
        atts = self._collect_current_att_dicts()
        if len(atts) >= 4:
            QMessageBox.warning(self, 'CS 1.6 上限', '已达到 CS 1.6 客户端上限（每个模型最多 4 个 Attachment）。')
            return
        item = {
            "name": self.edAttName.text().strip() or f"att_{len(atts)}",
            "type": self.spAttType.value(),
            "bone": int(self.cbAttBone.currentData() or 0),
            "org": [s.value() for s in self.spAttOrg],
        }
        atts.append(item)
        out = self._next_work("att_add") / self.mdl.path.name
        write_attachments_binary(self.mdl.path, out, atts)
        self.viewport.preview_att_override = None
        self._load_mdl(out, preserve_camera=True)
        if self.cbAttach.count() > 0:
            self.cbAttach.setCurrentIndex(self.cbAttach.count() - 1)
        self.chkAttach.setChecked(True)
        self._log(f"已添加 Attachment #{len(atts) - 1} «{item['name']}».")

    def _delete_attachment(self) -> None:
        if not self.mdl:
            return
        i = self.cbAttach.currentIndex()
        atts = self._collect_current_att_dicts()
        if not (0 <= i < len(atts)):
            return
        removed = atts.pop(i)
        out = self._next_work("att_del") / self.mdl.path.name
        write_attachments_binary(self.mdl.path, out, atts)
        self.viewport.preview_att_override = None
        self._load_mdl(out, preserve_camera=True)
        self._log(f"已删除 Attachment «{removed['name']}».")

    def _start_att_click_mode(self) -> None:
        if not self.mdl:
            return
        self.chkAttach.setChecked(True)
        idx = self.cbInteract.findData("place_att")
        if idx >= 0:
            self.cbInteract.setCurrentIndex(idx)
        self.status.showMessage('左键点击 3D 模型的所需位置（枪管、头部、背部...）以设置 Attachment 的骨骼和坐标。')

    def _place_att_at_hit(self, hit: RayHit) -> None:
        if not self.mdl or not self.viewport.primary:
            return
        mats = self.viewport.primary.bone_mats
        b_idx = min(max(0, hit.bone_idx), len(mats) - 1)
        loc = world_pos_to_bone_local(mats[b_idx], hit.world_pos)
        self.cbAttBone.blockSignals(True)
        self.cbAttBone.setCurrentIndex(b_idx)
        self.cbAttBone.blockSignals(False)
        for k in range(3):
            self.spAttOrg[k].blockSignals(True)
            self.spAttOrg[k].setValue(loc[k])
            self.spAttOrg[k].blockSignals(False)
        self.rightTabs.setCurrentIndex(6)
        self._preview_attach_live()
        bname = self.mdl.bones[b_idx].name if 0 <= b_idx < len(self.mdl.bones) else str(b_idx)
        self.status.showMessage(f"挂点已对准骨骼 [{b_idx}] {bname}, 本地 XYZ=({loc[0]:.2f}, {loc[1]:.2f}, {loc[2]:.2f}）。点击「保存」或「+ 添加」。")

    def _apply_att_preset(self, preset_key: str) -> None:
        if not self.mdl:
            return
        mats = self.viewport.primary.bone_mats if self.viewport.primary else None
        pr = compute_cs16_attachment_preset(self.mdl, preset_key, bone_mats=mats)
        self.edAttName.setText(pr["name"])
        self.cbAttBone.blockSignals(True)
        self.cbAttBone.setCurrentIndex(min(max(0, pr["bone"]), max(0, self.cbAttBone.count() - 1)))
        self.cbAttBone.blockSignals(False)
        self.spAttType.setValue(pr["type"])
        for k in range(3):
            self.spAttOrg[k].blockSignals(True)
            self.spAttOrg[k].setValue(float(pr["org"][k]))
            self.spAttOrg[k].blockSignals(False)
        self._preview_attach_live()
        self._log(f"已应用挂点预设「{pr['name']}»（骨骼 #{pr['bone']}, org={pr['org']}）。点击「保存」或「+ 添加」。")

    def _open_palette_dlg(self) -> None:
        dlg = PaletteConverterDialog(self.mdl, self.selected_tex_idx, self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_wad_dlg(self, initial_wad: str | None = None) -> None:
        dlg = WadManagerDialog(self.mdl, self.selected_tex_idx, self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        if initial_wad and Path(initial_wad).is_file():
            dlg._load_wad_path(Path(initial_wad))
        dlg.exec()

    # --- CS 1.6 Wizards & External ---
    def _pick_donor_hands(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, '手臂/手套供体模型', "", "CS 1.6 MDL (*.mdl)")
        if f: self.edDonorHands.setText(f)

    def _run_hands_swap(self) -> None:
        if not self.mdl or not self.edDonorHands.text().strip():
            QMessageBox.warning(self, '更换手臂', '打开 v_ 模型并选择手臂/手套供体。')
            return
        out = self._next_work("hands") / f"{self.mdl.path.stem}_newhands.mdl"
        self._run_async(
            '更换手臂/手套并对齐武器...',
            replace_weapon_hands,
            lambda r: self._load_mdl(Path(r["mdl_path"]), preserve_camera=False),
            self.mdl.path, self.edDonorHands.text().strip(), self._next_work("hands_w"), out,
            weapon_scale=self.spHandScale.value(),
        )

    def _open_vpw_wizard(self) -> None:
        dlg = VpwWizardDialog(str(self.mdl.path) if self.mdl else "", self)
        dlg.exec()

    def _dlg_compare_model(self, mode: str = "side_by_side") -> None:
        f, _ = QFileDialog.getOpenFileName(self, '选择要比较的模型', "", "CS 1.6 MDL (*.mdl *.MDL)")
        if f:
            try:
                m2 = parse_mdl(f, decode_animations=True)
                self.viewport.set_compare_models([m2], mode=mode)
                self._log(f"已启用对比 ({mode}) 与 {m2.path.name}")
            except Exception as exc:
                self._record_error(f"compare_model({f})", exc)
                QMessageBox.critical(self, '比较错误', str(exc))

    def _launch_ext(self, which: str) -> None:
        if not self.mdl: return
        exe = discover_tools().get(which)
        if not exe:
            QMessageBox.warning(self, which.upper(), f"{which.upper()} 在计算机上未找到。")
            return
        subprocess.Popen([exe, str(self.mdl.path)], cwd=str(Path(exe).parent))

    # --- Validator ---
    def _run_validator_tab(self) -> None:
        self.rightTabs.setCurrentIndex(8)
        self._refresh_validator()
        self._refresh_baked_mesh_layers_ui()
        self._update_beginner_guide()

    def _refresh_validator(self) -> None:
        self.listValid.clear()
        if not self.mdl:
            return
        rep = validate_mdl(self.mdl, self.cbValProfile.currentData())
        hdr = QListWidgetItem(f"{'✅ 已通过' if rep.passed else '❌ 存在错误'} — {rep.profile_name}")
        hdr.setForeground(QColor("#22C55E" if rep.passed else "#EF4444"))
        self.listValid.addItem(hdr)
        for f in rep.findings:
            pref = "❌ [ERR] " if f.severity == "error" else ("⚠️ [WARN] " if f.severity == "warning" else "ℹ️ [INFO] ")
            it = QListWidgetItem(pref + f.message)
            if f.severity == "error": it.setForeground(QColor("#F87171"))
            elif f.severity == "warning": it.setForeground(QColor("#FBBF24"))
            self.listValid.addItem(it)

    def _auto_fix_model(self) -> None:
        if not self.mdl:
            return
        out = self._next_work("autofix") / self.mdl.path.name
        self._run_async(
            '自动修复（贴图 + CS 1.6 上限）...',
            optimize_mdl_file,
            lambda r: (self._load_mdl(Path(r["mdl_path"]), preserve_camera=True), self._refresh_validator()),
            self.mdl.path, self._next_work("autofix_w"), out, mode="auto_cs16",
        )

    # --- QC Decompiler, pev_body/pev_skin Builder, Compiler & AMXX ---
    def _refresh_qc_summary(self) -> None:
        if not self.qc_file_path or not self.qc_file_path.is_file():
            self.lblQcInfo.setText('QC 未打开——请反编译模型或打开 .qc')
            return
        info = list_qc_bodygroups_and_skins(self.edQc.toPlainText(), self.qc_file_path.parent)
        bgs = ", ".join(f"{b['name']}({len(b['items'])})" for b in info["bodygroups"]) or '无'
        self.lblQcInfo.setText(
            f"文件： {self.qc_file_path.name} ({self.qc_file_path.parent.name})\n"
            f"pev_body: {bgs} | pev_skin: {info['num_skins']} | BMP: {len(info['textures'])}"
        )

    def _load_qc_into_editor(self, qc_path: Path) -> None:
        self.qc_file_path = qc_path.resolve()
        self.edQc.setPlainText(self.qc_file_path.read_text(encoding="latin-1", errors="replace"))
        self._refresh_qc_summary()

    def _decompile_to_qc(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, '反编译', '请先打开 .mdl 模型。')
            return
        def _do():
            return decompile_mdl(self.mdl.path, self._next_work("qc_edit"))
        def _ok(dec):
            self._load_qc_into_editor(Path(dec["qc_path"]))
            self._log(f"已反编译到临时文件夹： {self.qc_file_path}")
        self._run_async('将 MDL 反编译为 QC/SMD/BMP...', _do, _ok)

    def _decompile_to_folder(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, '反编译', '请先打开 .mdl 模型。')
            return
        d = QFileDialog.getExistingDirectory(self, '选择模型反编译文件夹（QC + SMD + BMP）')
        if not d:
            return
        out_dir = Path(d) / f"{self.mdl.path.stem}_qc"
        def _do():
            return decompile_mdl(self.mdl.path, out_dir)
        def _ok(dec):
            self._load_qc_into_editor(Path(dec["qc_path"]))
            self._log(f"模型已反编译到文件夹：{dec['out_dir']}")
            QMessageBox.information(
                self, '反编译完成',
                f"文件（QC、SMD、动画和 BMP 贴图）已解压到：\n{dec['out_dir']}\n\n现在您可以添加子模型（pev_body）、皮肤（pev_skin），或手动编辑文件并重新编译回 .mdl！"
                "",
            )
        self._run_async(f"反编译 {self.mdl.path.name} 到文件夹...", _do, _ok)

    def _open_external_qc(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, '打开项目 QC 文件', "", "GoldSrc QC (*.qc);;All Files (*.*)")
        if not f:
            return
        self._load_qc_into_editor(Path(f))
        self._log(f"已打开外部 QC： {f}")

    def _open_qc_folder(self) -> None:
        if not self.qc_file_path or not self.qc_file_path.parent.is_dir():
            QMessageBox.information(self, 'QC 文件夹', '先反编译模型或打开 .qc。')
            return
        open_folder_in_file_manager(self.qc_file_path.parent)

    def _reload_qc_from_disk(self) -> None:
        if not self.qc_file_path or not self.qc_file_path.is_file():
            return
        self._load_qc_into_editor(self.qc_file_path)
        self._log(f"QC 已从磁盘重新读取： {self.qc_file_path.name}")

    def _ensure_qc_ready(self) -> bool:
        if self.qc_file_path and self.qc_file_path.is_file():
            # Save any manual edits in editor before modifying QC
            self.qc_file_path.write_bytes((self.edQc.toPlainText()).replace("\r\n", "\n").encode("latin-1", errors="replace"))
            return True
        QMessageBox.information(self, 'QC 项目', '先点击「反编译到文件夹...」（或「快速反编译」/「打开 .qc...」）。')
        return False

    def _qc_add_submodel(self) -> None:
        if not self._ensure_qc_ready():
            return
        src, _ = QFileDialog.getOpenFileName(self, '选择要添加到 pev_body 的子模型 (.smd 或 .mdl)', "", "SMD / MDL (*.smd *.mdl);;All Files (*.*)")
        if not src:
            return
        info = list_qc_bodygroups_and_skins(self.edQc.toPlainText(), self.qc_file_path.parent)
        default_bg = info["bodygroups"][0]["name"] if info["bodygroups"] else "studio"
        bg_name, ok = QInputDialog.getText(self, '$bodygroup 组名 (pev_body)', '输入 $bodygroup 名称（已存在的将添加进去，新的将创建新组）：', text=default_bg)
        if not ok or not bg_name.strip():
            return
        def _do():
            return add_submodel_to_qc_folder(self.qc_file_path, src, bodygroup_name=bg_name.strip(), add_blank=False)
        def _done(res):
            self.edQc.setPlainText(res["qc_text"])
            self._refresh_qc_summary()
            self._log(f"在 $bodygroup '{res['bodygroup']}' 已添加子模型 '{res['submodel_stem']}' (+{len(res['copied_textures'])} BMP).")
        self._run_async('正在向 QC 添加子模型（pev_body）...', _do, _done)

    def _qc_add_blank_submodel(self) -> None:
        if not self._ensure_qc_ready():
            return
        info = list_qc_bodygroups_and_skins(self.edQc.toPlainText(), self.qc_file_path.parent)
        default_bg = info["bodygroups"][0]["name"] if info["bodygroups"] else "studio"
        bg_name, ok = QInputDialog.getText(self, '向 $bodygroup 添加 blank', '$bodygroup 名称 (pev_body)：', text=default_bg)
        if not ok or not bg_name.strip():
            return
        res = add_submodel_to_qc_folder(self.qc_file_path, None, bodygroup_name=bg_name.strip(), add_blank=True)
        self.edQc.setPlainText(res["qc_text"])
        self._refresh_qc_summary()
        self._log(f"在 $bodygroup '{res['bodygroup']}' 已添加空子模型 'blank'。")

    def _qc_add_skin_family(self) -> None:
        if not self._ensure_qc_ready():
            return
        info = list_qc_bodygroups_and_skins(self.edQc.toPlainText(), self.qc_file_path.parent)
        if not info["textures"]:
            QMessageBox.warning(self, '皮肤 (pev_skin)', 'QC 文件夹中未找到任何 .bmp 贴图。')
            return
        base_tex, ok = QInputDialog.getItem(self, '新皮肤的基础贴图（pev_skin）', '在新皮肤中替换哪张贴图：', info["textures"], 0, False)
        if not ok or not base_tex:
            return
        img_f, _ = QFileDialog.getOpenFileName(self, f"选择用于替换的新贴图 {base_tex}", "", "Images (*.png *.bmp *.tga *.jpg *.jpeg *.webp)")
        if not img_f:
            return
        try:
            res = add_skin_family_to_qc_folder(self.qc_file_path, base_tex, img_f)
        except Exception as exc:
            QMessageBox.critical(self, '添加皮肤错误', str(exc))
            return
        self.edQc.setPlainText(res["qc_text"])
        self._refresh_qc_summary()
        self._log(f"已添加皮肤 pev_skin={res['skin_index']} ({base_tex} → {res['new_bmp']}）。点击「编译」！")

    def _compile_from_qc(self) -> None:
        if not self._ensure_qc_ready():
            return
        self._qc_save_target: Path | None = None
        self._run_async(
            '正在编译 QC → MDL...',
            compile_qc,
            self._on_qc_compiled,
            self.qc_file_path, self.qc_file_path.parent, None, True,
            self.mdl.path if self.mdl else None,
        )

    def _compile_qc_save_as(self) -> None:
        if not self._ensure_qc_ready():
            return
        default_name = f"{self.qc_file_path.stem}_compiled.mdl"
        out, _ = QFileDialog.getSaveFileName(self, '保存编译好的 .mdl 模型', str(self.qc_file_path.parent / default_name), "CS 1.6 MDL (*.mdl)")
        if not out:
            return
        self._qc_save_target = Path(out)
        self._run_async(
            f"编译 QC → {self._qc_save_target.name}...",
            compile_qc,
            self._on_qc_compiled,
            self.qc_file_path, self.qc_file_path.parent, None, True,
            self.mdl.path if self.mdl else None,
        )

    def _on_qc_compiled(self, comp: dict[str, Any]) -> None:
        self._log(comp["log"][-800:])
        if not comp["ok"]:
            QMessageBox.critical(self, '编译错误', f"{comp['hint']}\n\n{comp['log'][-1000:]}")
            return
        built_p = Path(comp["mdl_path"])
        target_p = getattr(self, "_qc_save_target", None)
        if target_p is not None:
            safe_copy_atomic(built_p, target_p, create_backup=True)
            built_p = target_p
            self._qc_save_target = None
        self._load_mdl(built_p, preserve_camera=True)
        QMessageBox.information(
            self, '已编译为 .mdl',
            f"模型已成功构建（{built_p.stat().st_size // 1024} KB)：\n{built_p}\n\n子模型（pev_body）和皮肤（pev_skin）可直接在左侧面板切换！"
            "",
        )

    def _dlg_export_amxx_all(self) -> None:
        if not self.mdl: return
        d = QFileDialog.getExistingDirectory(self, 'AMXX/ReAPI 导出文件夹 (TXT、JSON、CSV、.inc)')
        if not d: return
        res = export_amxx_package(self.mdl, d)
        QMessageBox.information(self, 'AMXX / ReAPI 导出', "\n".join(f"{k.upper()}: {v}" for k, v in res.items()))

    def _export_single_server_tree(self) -> None:
        if not self.mdl: return
        d = QFileDialog.getExistingDirectory(self, '用于创建 cstrike/models + FastDL 结构的文件夹')
        if not d: return
        res = export_server_directory_structure([self.mdl.path], d)
        QMessageBox.information(self, '完成', f"服务器结构已构建：\n{res['out_root']}\nFastDL: {res['fastdl_list']}")

    # --- Animation Timeline ---
    def _on_seq_changed(self, idx: int) -> None:
        if not self.mdl or not (0 <= idx < len(self.mdl.sequences)):
            return
        seq = self.mdl.sequences[idx]
        self.viewport.set_sequence(idx)
        self.spSeqFps.setValue(seq.fps)
        self.chkSeqLoop.setChecked(bool(seq.flags & 1))
        self.spTrimA.setValue(0)
        self.spTrimB.setValue(seq.numframes)
        if hasattr(self, "btnSeqEvents"):
            self.btnSeqEvents.setText(f"事件 / 声音 ({len(seq.events)})")

    def _toggle_play(self) -> None:
        self.viewport.anim_playing = not self.viewport.anim_playing
        self.btnPlay.setText(' 暂停' if self.viewport.anim_playing else ' 播放')
        self.btnPlay.setIcon(get_icon("pause" if self.viewport.anim_playing else "play", "#F6C85A", 14, "#F6C85A"))

    def _step_frame(self, delta: int) -> None:
        self.viewport.anim_playing = False
        self.btnPlay.setText(' 播放')
        self.btnPlay.setIcon(get_icon("play", "#F6C85A", 14, "#F6C85A"))
        if self.viewport.primary:
            cur = int(self.viewport.primary.anim_frame) + delta
            self.viewport.set_frame(max(0, cur))

    def _on_scrub(self, val: int) -> None:
        self.viewport.anim_playing = False
        self.btnPlay.setText(' 播放')
        self.btnPlay.setIcon(get_icon("play", "#F6C85A", 14, "#F6C85A"))
        self.viewport.set_frame(float(val))

    def _apply_anim_edit(self) -> None:
        if not self.mdl or not self.mdl.sequences:
            return
        idx = self.cbSeq.currentIndex()
        seq = self.mdl.sequences[idx]
        t_a = self.spTrimA.value() if self.spTrimA.value() > 0 else None
        t_b = self.spTrimB.value() if self.spTrimB.value() < seq.numframes else None
        out = self._next_work("anim") / self.mdl.path.name
        self._run_async(
            '应用动画编辑...',
            edit_mdl_sequence,
            lambda r: self._load_mdl(Path(r["mdl_path"]), preserve_camera=True),
            self.mdl.path, self._next_work("anim_w"), out, idx,
            new_fps=self.spSeqFps.value(), loop=self.chkSeqLoop.isChecked(), trim_start=t_a, trim_end=t_b,
        )

    # --- Pro Dialog Launchers ---
    def _open_server_opt(self) -> None:
        dlg = ServerOptimizerDialog(self)
        dlg.openModelRequested.connect(self.open_any_file)
        dlg.exec()

    def _open_batch_dlg(self) -> None:
        BatchProcessorDialog(self).exec()

    def _open_library_dlg(self) -> None:
        dlg = LibraryDialog(self.library, self)
        dlg.openModelRequested.connect(self.open_any_file)
        dlg.exec()

    def _open_render_dlg(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, "Render Studio", '请先打开 .mdl 模型以渲染预览。')
            return
        RenderStudioDialog(self.viewport, self).exec()

    # ------------------------------------------------------------------
    # v1.3.0 Features 1, 2, 3, 4, 5 Handlers
    # ------------------------------------------------------------------

    def _open_spr_dlg(self, initial_spr: str | None = None) -> None:
        dlg = SprManagerDialog(self.viewport, self.mdl, self)
        if initial_spr and Path(initial_spr).is_file():
            dlg._open_spr_path(initial_spr)
        dlg.exec()

    def _open_uv_editor_dlg(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '2D UV 编辑器', '请先打开带贴图的 .mdl 模型。')
            return
        h_uv = self.last_hit.uv if (self.last_hit and self.last_hit.tex_idx == self.selected_tex_idx) else None
        skin_f = self.viewport.primary.selected_skin if self.viewport.primary else 0
        dlg = UvEditorDialog(self.mdl, max(0, self.selected_tex_idx), skin_family=skin_f, highlight_uv=h_uv, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_seq_events_dlg(self) -> None:
        if not self.mdl or not self.mdl.sequences:
            QMessageBox.information(self, '动画事件', '请先打开带动画的 .mdl 模型。')
            return
        dlg = SequenceEventsDialog(self.mdl, self.cbSeq.currentIndex(), self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    # --- Feature 1: Live Player Mannequin & MOVETYPE_FOLLOW Baker ---
    def _pick_custom_mannequin(self) -> None:
        f, _ = QFileDialog.getOpenFileName(self, '选择 CS 1.6 玩家模型 (.mdl)', "", "CS 1.6 MDL (*.mdl *.MDL)")
        if not f:
            return
        p = Path(f)
        self.cbMannequinPlayer.addItem(p.name, str(p))
        self.cbMannequinPlayer.setCurrentIndex(self.cbMannequinPlayer.count() - 1)
        if self.chkMannequinShow.isChecked():
            self._toggle_mannequin(True)

    def _toggle_mannequin(self, on: bool) -> None:
        if not on:
            self.viewport.set_player_mannequin(None)
            self._log('CS 1.6 玩家人偶已隐藏。')
            return
        p_str = self.cbMannequinPlayer.currentData()
        if not p_str or not Path(p_str).is_file():
            self._pick_custom_mannequin()
            p_str = self.cbMannequinPlayer.currentData()
            if not p_str or not Path(p_str).is_file():
                self.chkMannequinShow.setChecked(False)
                return
        try:
            man_mdl = parse_mdl(p_str, decode_animations=True)
            bone = str(self.cbMannequinBone.currentData() or "Bip01 Head")
            self.viewport.set_player_mannequin(man_mdl, bone_name=bone, alpha=self.slMannequinAlpha.value() / 100.0)
            self._update_mannequin_pose()
            self._update_mannequin_live()
            self._log(f"已启用在玩家身上试穿 {man_mdl.path.name} （骨骼： {bone}).")
        except Exception as exc:
            self.chkMannequinShow.setChecked(False)
            QMessageBox.critical(self, '人偶加载错误', str(exc))

    def _update_mannequin_pose(self) -> None:
        pose = str(self.cbMannequinPose.currentData() or "idle")
        self.viewport.set_mannequin_pose(pose)

    def _update_mannequin_live(self) -> None:
        bone = str(self.cbMannequinBone.currentData() or "Bip01 Head")
        self.viewport.set_mannequin_bone(bone)
        sc = float(self.spManScale.value())
        self.viewport.mannequin_transform = (
            float(self.spManT[0].value()), float(self.spManT[1].value()), float(self.spManT[2].value()),
            float(self.spManR[0].value()), float(self.spManR[1].value()), float(self.spManR[2].value()),
            sc,
        )
        self.viewport.update()

    def _bake_mannequin_accessory(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, '配饰试戴', '请先打开帽子 / 翅膀 / p_ 武器模型。')
            return
        bone = str(self.cbMannequinBone.currentData() or "Bip01 Head")
        t_xyz = [float(sp.value()) for sp in self.spManT]
        r_xyz = [float(sp.value()) for sp in self.spManR]
        sc = float(self.spManScale.value())
        work = self._next_work("mannequin_bake")
        out = work / f"{self.mdl.path.stem}_fitted.mdl"

        def _done(res: dict[str, Any]) -> None:
            for sp in (*self.spManT, *self.spManR):
                sp.blockSignals(True); sp.setValue(0.0); sp.blockSignals(False)
            self.spManScale.blockSignals(True); self.spManScale.setValue(1.0); self.spManScale.blockSignals(False)
            self._update_mannequin_live()
            self._load_mdl(Path(res["mdl_path"]), preserve_camera=True)
            QMessageBox.information(
                self, '配件已烘焙！',
                f"模型已绑定到骨骼 '{res['bone']}' 用于 CS 1.6 中的 MOVETYPE_FOLLOW！\n三角形数： "
                f"{res['triangles']} | 文件： {Path(res['mdl_path']).name}",
            )

        self._run_async(
            f"正在将配件烘焙到骨骼 {bone}...",
            bake_accessory_on_player_bone,
            _done,
            self.mdl.path, bone, work, out, t_xyz, r_xyz, sc,
        )

    # --- Feature 3: Viewmodel 1st-Person Master ($origin & LH <-> RH Mirror) ---
    def _enter_viewmodel_fpv(self) -> None:
        self.viewport.set_camera_preset("fpv")
        self.chkFpvCrosshair.setChecked(True)
        if self.cbFpvGuide.currentData() == "off":
            self.cbFpvGuide.setCurrentIndex(1)  # 4:3 default CS 1.6 guide
        self.status.showMessage('CS 1.6 第一人称模式已激活：调整 $origin（X/Y/Z/Yaw）或镜像手臂（LH ↔ RH）。')

    def _update_viewmodel_live(self) -> None:
        self.viewport.preview_transform = (
            float(self.spVmOff[0].value()), float(self.spVmOff[1].value()), float(self.spVmOff[2].value()),
            0.0, 0.0, float(self.spVmYaw.value()),
            1.0, 1.0, 1.0,
        )
        self.viewport.update()

    def _bake_viewmodel_origin(self, mirror: bool = False) -> None:
        if not self.mdl:
            QMessageBox.information(self, 'v_ 武器向导', '请先打开 v_ 武器模型。')
            return
        off = [float(sp.value()) for sp in self.spVmOff]
        yaw = float(self.spVmYaw.value())
        work = self._next_work("vm_mirror" if mirror else "vm_origin")
        suf = "_lh_rh" if mirror else "_origin"
        out = work / f"{self.mdl.path.stem}{suf}.mdl"

        def _done(res: dict[str, Any]) -> None:
            for sp in self.spVmOff:
                sp.blockSignals(True); sp.setValue(0.0); sp.blockSignals(False)
            self.spVmYaw.blockSignals(True); self.spVmYaw.setValue(0.0); self.spVmYaw.blockSignals(False)
            self.viewport.preview_transform = (0, 0, 0, 0, 0, 0, 1, 1, 1)
            self._load_mdl(Path(res["mdl_path"]), preserve_camera=True)
            QMessageBox.information(
                self, 'v_ 模型已更新！',
                f"已烘焙：偏移={res['offset_xyz']}, Yaw={res['yaw_deg']}°，手臂镜像={'是 (LH↔RH)' if res['mirrored'] else '否'}.\n尺寸："
                f"{res['mdl_size'] // 1024} KB | 文件： {Path(res['mdl_path']).name}",
            )

        self._run_async(
            '手臂镜像（LH ↔ RH）...' if mirror else '将 $origin 烘焙到 v_ 模型...',
            bake_viewmodel_origin_and_mirror,
            _done,
            self.mdl.path, work, out, off, yaw, mirror,
        )

    # --- v1.4.0 Launchers: MDL Doctor, Hitbox Fair-Play & Modern 3D/PBR Porter ---
    def _open_mdl_doctor_dlg(self) -> None:
        dlg = MdlDoctorDialog(self.mdl, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=False))
        dlg.exec()

    def _open_hitbox_fairplay_dlg(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, '命中盒公平性检查', '先打开 CS 1.6 玩家 .mdl 模型。')
            return
        dlg = HitboxFairplayDialog(self.viewport, self.mdl, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_modern_port_dlg(self) -> None:
        dlg = ModernPortWizardDialog(parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), is_new_source=True, preserve_camera=False))
        dlg.exec()

    # --- v1.5.0 Launchers: Inspect/Anim Master, Weapon Skin Generator, Deep MDL Diff Inspector ---
    def _open_inspect_anim_dlg(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, '检视制作工具（Inspect）', '请先打开 CS 1.6 武器 .mdl 模型。')
            return
        dlg = InspectAnimDialog(self.mdl, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_weapon_skin_dlg(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '武器皮肤生成器', '请先打开带贴图的 .mdl 模型。')
            return
        dlg = WeaponSkinGeneratorDialog(self.mdl, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_mdl_diff_dlg(self) -> None:
        dlg = MdlDiffInspectorDialog(self.mdl, parent=self)

        def _compare_pair(pa: str, pb: str) -> None:
            self._load_mdl(Path(pa), is_new_source=True, preserve_camera=False)
            try:
                mb = parse_mdl(pb, decode_animations=True)
                self.viewport.set_compare_models([mb], mode="side_by_side")
                self._log(f"3D 并排比较： {Path(pa).name} ↔ {Path(pb).name}")
            except Exception as exc:
                QMessageBox.warning(self, '3D 比较', str(exc))

        dlg.compare3dRequested.connect(_compare_pair)
        dlg.exec()

    # --- v1.6.0 Launchers: Material Master, AMXX ReAPI Generator, Auto-Lay w_ Flat ---
    def _open_material_master_dlg(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '材质向导', '请先打开带贴图的 .mdl 模型。')
            return
        dlg = MaterialMasterDialog(self.mdl, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_amxx_gen_dlg(self) -> None:
        dlg = AmxxPluginGenDialog(self.mdl, parent=self)
        dlg.exec()

    def _auto_lay_w_flat(self) -> None:
        if not self.mdl:
            QMessageBox.information(self, 'w_ 模型摆放', '请先打开 w_ 武器或道具模型。')
            return
        work = self._next_work("w_flat")
        out = work / f"{self.mdl.path.stem}_flat.mdl"

        def _done(res: dict[str, Any]) -> None:
            self._load_mdl(Path(res["mdl_path"]), preserve_camera=False)
            QMessageBox.information(
                self,
                'w_ 模型已平放在地面上！',
                f"尺寸 (X×Y×Z)： {res['before_extents']} → {res['after_extents']}\n最低点严格位于地板 Z = 0.00，已重新计算精确的 $bbox。"
                f"",
            )

        self._run_async(
            f"自动排布 {self.mdl.path.name} 平放在地面上 (Z = 0)...",
            auto_lay_w_model_flat,
            _done,
            self.mdl.path,
            work,
            out,
        )

    # --- v1.7.0 / v3.0.0: Simple Beginner Mode + Categorized Quick Start Hub + Dedicated Studios ---

    def _build_tab_quickstart(self) -> QWidget:
        w = QWidget()
        w.setMaximumWidth(368)
        lay = QVBoxLayout(w)
        lay.setSpacing(6)
        lay.setContentsMargins(10, 10, 10, 10)

        hdr = QLabel('快速开始')
        hdr.setStyleSheet("font-size: 15px; font-weight: 700; color: #F5F8FD; background: transparent;")
        lay.addWidget(hdr)

        sub = QLabel('选择任务 — 工具将立即打开并引导每一步。')
        sub.setWordWrap(True)
        sub.setStyleSheet("color: #8CA0BC; font-size: 11px; background: transparent;")
        lay.addWidget(sub)

        # Live Quick-Search Filter Bar
        self.edQuickSearch = QLineEdit()
        self.edQuickSearch.setPlaceholderText('搜索工具（等离子、皮肤包、声音、地图...）')
        self.edQuickSearch.setClearButtonEnabled(True)
        self.edQuickSearch.setMinimumHeight(30)
        self.edQuickSearch.textChanged.connect(self._filter_quickstart_cards)
        lay.addWidget(self.edQuickSearch)

        self._qs_cat_groups: list[tuple[QLabel, list[tuple[QPushButton, str]]]] = []
        for cat_title, items in QUICK_START_CATEGORIES:
            clean_cat = cat_title.split(" ", 1)[1] if " " in cat_title else cat_title
            c_lbl = QLabel(clean_cat.upper())
            c_lbl.setStyleSheet(
                "font-size: 9.8px; font-weight: 700; color: #7C92B2; "
                "letter-spacing: 0.7px; padding-top: 8px; padding-bottom: 2px; background: transparent;"
            )
            lay.addWidget(c_lbl)
            cat_btns: list[tuple[QPushButton, str]] = []
            for key, heading, desc in items:
                clean_h = heading.split(" ", 1)[1] if " " in heading else heading
                short_h = clean_h if len(clean_h) <= 28 else (clean_h[:27] + "…")
                short_d = desc if len(desc) <= 62 else (desc[:61] + "…")
                wrapped_d = textwrap.fill(short_d, width=32)
                ic_name, ic_acc = QUICK_ACTION_ICONS.get(key, ("hub", "#F0BA49"))
                b = QPushButton(f"{short_h}\n{wrapped_d}")
                b.setIcon(get_icon(ic_name, "#E2ECF9", 19, ic_acc))
                b.setIconSize(QSize(20, 20))
                b.setMinimumHeight(58)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.setToolTip(f"{clean_h}\n{desc}")
                is_featured = key in ("overlay_meshes", "skin_pack")
                bg_idle = "#132230" if key == "overlay_meshes" else ("#1F1B15" if key == "skin_pack" else "#131925")
                bg_hov = "#183044" if key == "overlay_meshes" else ("#2A2218" if key == "skin_pack" else "#1B2435")
                brd_idle = ic_acc if is_featured else "#212D40"
                b.setStyleSheet(
                    f"QPushButton {{ text-align: left; padding: 6px 9px; font-size: 10.6px; "
                    f"background: {bg_idle}; border: 1px solid {brd_idle}; border-left: 3px solid {ic_acc}; "
                    f"border-radius: 8px; color: #E8F0FA; }} "
                    f"QPushButton:hover {{ background: {bg_hov}; border-color: {ic_acc}; color: #FFFFFF; }}"
                )
                b.clicked.connect(lambda _=False, k=key: self._handle_quick_action(k))
                lay.addWidget(b)
                cat_btns.append((b, f"{heading} {desc} {clean_cat}".lower()))
            self._qs_cat_groups.append((c_lbl, cat_btns))

        self.btnToggleUiMode = QPushButton(' 切换到专业模式')
        self.btnToggleUiMode.setIcon(get_icon("pro", "#DCE6F5", 15, "#F0BA49"))
        self.btnToggleUiMode.setMinimumHeight(34)
        self.btnToggleUiMode.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btnToggleUiMode.clicked.connect(self._toggle_ui_mode)
        lay.addWidget(self.btnToggleUiMode)
        lay.addStretch(1)
        return w

    def _filter_quickstart_cards(self, query: str) -> None:
        q = query.strip().lower()
        for c_lbl, btns in getattr(self, "_qs_cat_groups", []):
            any_vis = False
            for btn, hay in btns:
                vis = (not q) or (q in hay)
                btn.setVisible(vis)
                if vis:
                    any_vis = True
            c_lbl.setVisible(any_vis)

    def _apply_ui_mode(self, mode: str, save: bool = True) -> None:
        is_simple = (str(mode).lower() != "pro")
        self.ui_mode = "simple" if is_simple else "pro"
        if save:
            self.settings.setValue("ui_mode", self.ui_mode)

        self.simpleToolBar.setVisible(is_simple)
        self.mainToolBar.setVisible(not is_simple)
        self._vp_bar2_widget.setVisible(not is_simple)
        self._gb_scene_tree.setVisible(not is_simple)
        if hasattr(self, "btnToggleTimelineDetails"):
            self.btnToggleTimelineDetails.blockSignals(True)
            self.btnToggleTimelineDetails.setChecked(not is_simple)
            self.btnToggleTimelineDetails.blockSignals(False)
            self._toggle_timeline_details(not is_simple)
        if hasattr(self, "actSimpleUi"):
            self.actSimpleUi.blockSignals(True)
            self.actSimpleUi.setChecked(is_simple)
            self.actSimpleUi.blockSignals(False)

        # Keep tab indices 0..11 intact; hide advanced engineering tabs in Simple mode
        simple_visible = {0, 2, 3, 4, 10, 11}
        if hasattr(self.rightTabs, "setTabVisible"):
            for ti in range(self.rightTabs.count()):
                self.rightTabs.setTabVisible(ti, (ti in simple_visible) if is_simple else True)

        if is_simple:
            self.rightTabs.setCurrentIndex(10)
            self.btnToggleUiMode.setText(' 切换到专业模式（全部工具）')
            self.btnToggleUiMode.setIcon(get_icon("pro", "#DCE6F5", 15, "#F0BA49"))
            self.status.showMessage(
                '简单模式：将文件拖入窗口，或在右侧选择任务（图层 / 彩绘、皮肤包、精灵图、地图）。'
            )
        else:
            if self.rightTabs.currentIndex() == 10:
                self.rightTabs.setCurrentIndex(0)
            self.btnToggleUiMode.setText(' 返回简单模式（面向新手）')
            self.btnToggleUiMode.setIcon(get_icon("simple", "#DCE6F5", 15, "#3BD484"))
            self.status.showMessage('专业模式：显示所有面板、选项卡和工程工具。')
        self._update_beginner_guide()

    def _toggle_ui_mode(self) -> None:
        self._apply_ui_mode("pro" if self.ui_mode == "simple" else "simple", save=True)

    def _ensure_mdl_open(self, prompt_title: str) -> bool:
        if self.mdl is not None:
            return True
        f, _ = QFileDialog.getOpenFileName(self, prompt_title, "", "CS 1.6 MDL (*.mdl *.MDL)")
        if not f:
            return False
        self.open_any_file(f)
        return self.mdl is not None

    def _open_quick_start_dlg(self) -> None:
        cur_nm = self.mdl.path.name if self.mdl else ""
        dlg = QuickStartWizardDialog(cur_nm, simple_mode=(self.ui_mode == "simple"), parent=self)
        dlg.actionChosen.connect(self._handle_quick_action)
        dlg.exec()
        want_simple = dlg.chkSimple.isChecked()
        if want_simple != (self.ui_mode == "simple"):
            self._apply_ui_mode("simple" if want_simple else "pro", save=True)

    def _preview_pack_submodel(self, bp_idx: int, sm_idx: int) -> None:
        if not self.mdl or not (0 <= bp_idx < len(self.mdl.bodyparts)):
            return
        bp = self.mdl.bodyparts[bp_idx]
        if not (0 <= sm_idx < len(bp.submodels)):
            return
        self.cbBodyPart.blockSignals(True)
        self.cbBodyPart.setCurrentIndex(bp_idx)
        self.cbBodyPart.blockSignals(False)
        self._sync_submodel_combo()
        if 0 <= sm_idx < self.cbSubmodel.count():
            self.cbSubmodel.setCurrentIndex(sm_idx)

    def _open_skin_pack_manager(self) -> None:
        if not self._ensure_mdl_open('选择现成的皮肤包 (.mdl)，例如 cs-sparta_ct_1.mdl'):
            return
        assert self.mdl is not None
        dlg = SkinPackManagerDialog(self.mdl, parent=self)
        dlg.previewSubmodelRequested.connect(self._preview_pack_submodel)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        dlg.exec()

    def _open_skin_kitbash_dlg(self) -> None:
        if not self._ensure_mdl_open('选择要缝入帽子 / 翅膀 / 背包的玩家皮肤（.mdl）'):
            return
        assert self.mdl is not None
        dlg = SkinKitbashDialog(self.mdl, viewport=self.viewport, parent=self)
        dlg.mdlUpdated.connect(lambda p: self._load_mdl(Path(p), preserve_camera=True))
        try:
            dlg.exec()
        finally:
            self.viewport.set_kitbash_accessory(None)

    def _open_bsp_studio_dlg(self, initial_bsp: str | None = None) -> None:
        dlg = BspStudioDialog(initial_bsp=initial_bsp, parent=self)
        dlg.exec()

    def _open_sound_studio_dlg(self, initial_audio: str | None = None) -> None:
        dlg = SoundStudioDialog(initial_audio=initial_audio, parent=self)
        dlg.exec()

    def _open_spray_creator_dlg(self) -> None:
        dlg = SprayCreatorDialog(parent=self)
        dlg.exec()

    def _open_crosshair_studio_dlg(self) -> None:
        dlg = CrosshairStudioDialog(parent=self)
        dlg.exec()

    def _open_skybox_studio_dlg(self) -> None:
        dlg = SkyboxStudioDialog(parent=self)
        dlg.exec()

    def _open_server_auditor_dlg(self) -> None:
        dlg = ServerAuditorDialog(parent=self)
        dlg.exec()

    def _handle_quick_action(self, key: str) -> None:
        if key == "overlay_meshes":
            self._activate_overlay_mesh_tab()
        elif key == "skin_pack":
            self._open_skin_pack_manager()
        elif key == "skin_kitbash":
            self._open_skin_kitbash_dlg()
        elif key == "sprite_studio":
            self._open_spr_dlg()
        elif key == "crosshair_studio":
            self._open_crosshair_studio_dlg()
        elif key == "spray_creator":
            self._open_spray_creator_dlg()
        elif key == "bsp_studio":
            self._open_bsp_studio_dlg()
        elif key == "skybox_studio":
            self._open_skybox_studio_dlg()
        elif key == "sound_studio":
            self._open_sound_studio_dlg()
        elif key == "server_auditor":
            self._open_server_auditor_dlg()
        elif key == "team_recolor":
            if self._ensure_mdl_open('选择要重新着色的 .mdl 模型 (T / CT / VIP)'):
                self.rightTabs.setCurrentIndex(2)
        elif key == "weapon_skins":
            if self._ensure_mdl_open('选择武器模型 .mdl（例如 v_ak47.mdl）'):
                self._open_weapon_skin_dlg()
        elif key == "decal_logo":
            if self._ensure_mdl_open('选择要添加文字或标志的 .mdl 模型'):
                self._activate_decal_mode()
        elif key == "port_3d":
            self._open_modern_port_dlg()
        elif key == "optimize":
            if self._ensure_mdl_open('选择要压缩多边形的重型 .mdl 模型'):
                self.rightTabs.setCurrentIndex(0)
        elif key == "doctor_fairplay":
            if self._ensure_mdl_open('选择要检查和修复的 .mdl 模型'):
                self._open_mdl_doctor_dlg()
        elif key == "amxx_plugin":
            self._open_amxx_gen_dlg()

    # ------------------------------------------------------------------
    # v3.1.0: Beginner Context Guide Ribbon + Multi-Layer Overlay Meshes (Грим / Свечение / Плазма)
    # ------------------------------------------------------------------

    def _update_beginner_guide(self, _tab_idx: int | None = None) -> None:
        if not hasattr(self, "lblBeginnerGuide"):
            return
        if self.mdl is None:
            self.lblBeginnerGuide.setText(
                '步骤 1：将 .mdl / .spr / .bsp / .mp3 拖入窗口或点击「打开」  →  步骤 2：在右侧选择任务。'
            )
            return
        idx = self.rightTabs.currentIndex() if hasattr(self, "rightTabs") else 10
        tips = {
            0: 'Poly 优化：选择压缩百分比并点击「优化 Poly」— 骨骼和 UV 接缝受保护。',
            2: 'T / CT / VIP 换色：点击右侧任意现成预设——阴影、褶皱和面部会自动保留。',
            3: '文字与标志：一键选择区域（「背部」/「武器」），或直接点击 3D 模型。',
            4: '基于基础贴图的 3D 画笔：用鼠标左键在模型上绘制（Alt+左键 —「修补 / 克隆」，用于擦除旧标志）。',
            10: f"已打开 {self.mdl.path.name} ({self.mdl.model_role()})  ·  在右侧选择任务，或点击上方的「图层 / 妆容」。",
            11: '网格图层（原模型受保护）：点击「适配 PNG 图片」（把现成图片直接拖到贴图上）或「导出 PNG」→ Ctrl+S 自动同步 →「嵌入 .mdl」。',
        }
        self.lblBeginnerGuide.setText(
            tips.get(idx, f"已打开 {self.mdl.path.name} ({self.mdl.model_role()})  ·  左键：旋转 · 滚轮：缩放 · Ctrl+S：保存。")
        )

    def _activate_overlay_mesh_tab(self) -> None:
        if not self._ensure_mdl_open('选择要添加妆容 / 发光层的 .mdl 模型（武器或玩家）'):
            return
        self.rightTabs.setCurrentIndex(11)
        if not self._overlay_layers:
            self._ovl_add_layer("fullbright_masked", auto_paint=True)
        self._update_beginner_guide()

    def _build_tab_overlay_meshes(self) -> QWidget:
        w = QWidget()
        w.setMaximumWidth(368)
        lay = QVBoxLayout(w)
        lay.setSpacing(6)
        lay.setContentsMargins(8, 8, 10, 8)

        banner = QLabel(
            '模型上的多层网格：绘制妆容、弹匣中的发光等离子体（Fullbright）、霓虹光环（Additive）或你自己的 3D 网格——原始贴图不会被修改。'
        )
        banner.setWordWrap(True)
        banner.setStyleSheet(
            "background: #121B2B; border: 1px solid #22344F; border-left: 3px solid #39D2F7; "
            "border-radius: 7px; padding: 7px 9px; color: #CEE3FB; font-size: 11px;"
        )
        lay.addWidget(banner)

        # --- Block 1: Multi-Layer Stack ---
        gb1 = QGroupBox('1. 模型上方的网格图层')
        v1 = QVBoxLayout(gb1)
        v1.setSpacing(6)

        add_grid = QGridLayout()
        add_grid.setSpacing(5)
        bAddGlow = QPushButton(' + 发光')
        bAddGlow.setIcon(get_icon("spark", "#FFFFFF", 15, "#FFE38A"))
        bAddGlow.setProperty("accent", "sparta")
        bAddGlow.setMinimumHeight(31)
        bAddGlow.setCursor(Qt.CursorShape.PointingHandCursor)
        bAddGlow.setToolTip('带 Fullbright + {masked} 的新图层：弹匣中的等离子、发光眼睛、黑暗中的霓虹妆容！')
        bAddGlow.clicked.connect(lambda: self._ovl_add_layer("fullbright_masked", auto_paint=True))

        bAddAdd = QPushButton(' + 光环')
        bAddAdd.setIcon(get_icon("aura", "#EAFBFF", 15, "#6CE5FF"))
        bAddAdd.setProperty("accent", "cyan")
        bAddAdd.setMinimumHeight(31)
        bAddAdd.setCursor(Qt.CursorShape.PointingHandCursor)
        bAddAdd.setToolTip('新的半透明发光 / 能量 / 火焰图层（黑色在 CS 1.6 中 100% 不可见）')
        bAddAdd.clicked.connect(lambda: self._ovl_add_layer("additive_glow", auto_paint=True))

        bAddMakeup = QPushButton(' + 妆容')
        bAddMakeup.setIcon(get_icon("mask", "#D8E5F7", 15, "#F0BA49"))
        bAddMakeup.setMinimumHeight(30)
        bAddMakeup.setCursor(Qt.CursorShape.PointingHandCursor)
        bAddMakeup.setToolTip('带真实地图阴影的新图层（{masked}）：面部彩绘、伤疤、血迹、迷彩')
        bAddMakeup.clicked.connect(lambda: self._ovl_add_layer("normal_masked", auto_paint=True))

        bAddExt3d = QPushButton(' + 3D 网格')
        bAddExt3d.setIcon(get_icon("cube", "#D8E5F7", 15, "#5DA6FF"))
        bAddExt3d.setMinimumHeight(30)
        bAddExt3d.setCursor(Qt.CursorShape.PointingHandCursor)
        bAddExt3d.setToolTip('附加现成的外部 3D 网格 (.mdl/.obj/.glb/.stl)，带其贴图和标志')
        bAddExt3d.clicked.connect(self._ovl_add_external_mesh_layer)

        add_grid.addWidget(bAddGlow, 0, 0)
        add_grid.addWidget(bAddAdd, 0, 1)
        add_grid.addWidget(bAddMakeup, 1, 0)
        add_grid.addWidget(bAddExt3d, 1, 1)
        v1.addLayout(add_grid)

        self.listOvlLayers = QListWidget()
        self.listOvlLayers.setMinimumHeight(86)
        self.listOvlLayers.setMaximumHeight(124)
        self.listOvlLayers.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.listOvlLayers.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.listOvlLayers.currentRowChanged.connect(self._ovl_on_layer_selected)
        v1.addWidget(self.listOvlLayers)

        lblBaseLock = QLabel('底部始终保留模型原件（其贴图受保护）')
        lblBaseLock.setWordWrap(True)
        lblBaseLock.setStyleSheet("color: #7E92AE; font-size: 10.5px; background: transparent;")
        v1.addWidget(lblBaseLock)

        lr_row = QHBoxLayout()
        lr_row.setSpacing(4)
        bVis = QPushButton(' 可见')
        bVis.setIcon(get_icon("eye", "#D2DDEE", 14, "#39D2F7"))
        bVis.clicked.connect(self._ovl_toggle_visible)
        bUp = QPushButton("↑"); bUp.setMaximumWidth(30); bUp.clicked.connect(lambda: self._ovl_move_layer(-1))
        bDn = QPushButton("↓"); bDn.setMaximumWidth(30); bDn.clicked.connect(lambda: self._ovl_move_layer(1))
        bDel = QPushButton(' 已删除')
        bDel.setIcon(get_icon("trash", "#D2DDEE", 14, "#E85D68"))
        bDel.clicked.connect(self._ovl_delete_layer)
        lr_row.addWidget(bVis, 1); lr_row.addWidget(bUp); lr_row.addWidget(bDn); lr_row.addWidget(bDel, 1)
        v1.addLayout(lr_row)
        lay.addWidget(gb1)

        # --- Block 2: Fit PNG (Recommended!) / Export PNG + Live Sync / 3D Paint / Color Isolation ---
        gb2 = QGroupBox('2. PNG 图片、导出或画笔')
        v2 = QVBoxLayout(gb2)
        v2.setSpacing(6)

        bFitPng = QPushButton(' 适配 PNG 图片...')
        bFitPng.setIcon(get_icon("image_fit", "#FFFFFF", 16, "#FFF2C2"))
        bFitPng.setProperty("accent", "sparta")
        bFitPng.setMinimumHeight(34)
        bFitPng.setCursor(Qt.CursorShape.PointingHandCursor)
        bFitPng.setToolTip(
            '最方便的方法！将在贴图 + UV 网格上方打开可视化 2D 编辑器：\n拖入现成的 PNG/JPG，一键去除背景，用鼠标调整大小/旋转，并查看实时 3D 效果！'
        )
        bFitPng.clicked.connect(self._ovl_open_png_fitter)
        v2.addWidget(bFitPng)

        exp_sync_row = QHBoxLayout()
        exp_sync_row.setSpacing(5)
        self.btnOvlExportPng = QPushButton(' 导出 PNG ▾')
        self.btnOvlExportPng.setIcon(get_icon("export_png", "#DCE6F5", 14, "#F0BA49"))
        self.btnOvlExportPng.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btnOvlExportPng.setToolTip('导出贴图、UV 模板、透明 PNG 图层或可自动更新的 Photoshop 套件')
        self.btnOvlExportPng.clicked.connect(self._ovl_show_export_png_menu)

        self.btnOvlLiveWatch = QPushButton(' 自动同步')
        self.btnOvlLiveWatch.setIcon(get_icon("link", "#DCE6F5", 14, "#3BD484"))
        self.btnOvlLiveWatch.setCheckable(True)
        self.btnOvlLiveWatch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btnOvlLiveWatch.setToolTip(
            '与磁盘上的 PNG 实时联动：在 Photoshop / Paint.NET / GIMP 中保存文件（Ctrl+S）——\nSPARTA Studio 中的 3D 模型会在半秒内自动更新！'
        )
        self.btnOvlLiveWatch.clicked.connect(self._ovl_toggle_live_watch)
        exp_sync_row.addWidget(self.btnOvlExportPng, 1)
        exp_sync_row.addWidget(self.btnOvlLiveWatch, 1)
        v2.addLayout(exp_sync_row)

        mode_row = QHBoxLayout()
        mode_row.setSpacing(4)
        self.btnOvlPaintMode = QPushButton('绘制')
        self.btnOvlPaintMode.setIcon(get_icon("brush", "#EAFBFF", 13, "#6CE5FF"))
        self.btnOvlPaintMode.setCheckable(True)
        self.btnOvlPaintMode.setProperty("accent", "cyan")
        self.btnOvlPaintMode.setStyleSheet("padding: 5px 5px; font-size: 11px;")
        self.btnOvlPaintMode.setToolTip('启用直接用鼠标在 3D 模型上绘制（右键 — 移动，「相机」— 旋转）')
        self.btnOvlPaintMode.clicked.connect(self._ovl_start_paint)

        self.btnOvlPickColorMode = QPushButton('按颜色')
        self.btnOvlPickColorMode.setIcon(get_icon("target", "#DCE6F5", 13, "#F0BA49"))
        self.btnOvlPickColorMode.setCheckable(True)
        self.btnOvlPickColorMode.setStyleSheet("padding: 5px 5px; font-size: 11px;")
        self.btnOvlPickColorMode.setToolTip('点击弹匣中的液体 / 眼睛 / 3D 模型上的条纹 — 程序会自动将该区域裁成发光层！')
        self.btnOvlPickColorMode.clicked.connect(self._ovl_start_pick_color)

        bOrbit = QPushButton('相机')
        bOrbit.setIcon(get_icon("camera", "#DCE6F5", 13, "#9EB4D1"))
        bOrbit.setStyleSheet("padding: 5px 5px; font-size: 11px;")
        bOrbit.setToolTip('返回普通相机旋转 (Orbit)')
        bOrbit.clicked.connect(self._ovl_orbit_mode)

        mode_row.addWidget(self.btnOvlPaintMode, 1)
        mode_row.addWidget(self.btnOvlPickColorMode, 1)
        mode_row.addWidget(bOrbit, 1)
        v2.addLayout(mode_row)

        # 8 Vivid 1-click swatches with glowing circular color dots (zero OS emoji clutter!)
        sw_grid = QGridLayout()
        sw_grid.setSpacing(4)
        for s_idx, (s_lbl, s_hex) in enumerate(OVERLAY_BRUSH_SWATCHES):
            clean_sw = s_lbl.split(" ", 1)[1] if " " in s_lbl else s_lbl
            bs = QPushButton(f" {clean_sw}")
            bs.setIcon(make_color_dot_icon(s_hex, 13))
            bs.setCursor(Qt.CursorShape.PointingHandCursor)
            bs.setToolTip(f"选择颜色 {s_hex} 用于画笔和发光重新着色")
            bs.setStyleSheet(
                f"QPushButton {{ text-align: left; padding: 4px 8px; font-size: 11px; "
                f"background: #141B28; border: 1px solid #243146; border-radius: 6px; }} "
                f"QPushButton:hover {{ border-color: {s_hex}; background: #1A2436; }}"
            )
            bs.clicked.connect(lambda _=False, hx=s_hex: self._ovl_set_color(hx))
            sw_grid.addWidget(bs, s_idx // 2, s_idx % 2)
        v2.addLayout(sw_grid)

        t_row = QHBoxLayout()
        t_row.setSpacing(4)
        self.btnOvlCustomCol = QPushButton(" #00F0FF")
        self.btnOvlCustomCol.setIcon(make_color_dot_icon("#00F0FF", 13))
        self.btnOvlCustomCol.clicked.connect(self._ovl_pick_custom_color)
        self.btnOvlEraser = QPushButton(' 橡皮擦')
        self.btnOvlEraser.setIcon(get_icon("eraser", "#DCE6F5", 14, "#F0BA49"))
        self.btnOvlEraser.setCheckable(True)
        self.btnOvlEraser.clicked.connect(self._ovl_toggle_eraser)
        bUndoSt = QPushButton(' 取消')
        bUndoSt.setIcon(get_icon("undo", "#DCE6F5", 14, "#F0BA49"))
        bUndoSt.setToolTip('撤销当前图层上的上一笔刷涂抹')
        bUndoSt.clicked.connect(self._ovl_undo_stroke)
        t_row.addWidget(self.btnOvlCustomCol); t_row.addWidget(self.btnOvlEraser); t_row.addWidget(bUndoSt)
        v2.addLayout(t_row)

        f2 = QFormLayout()
        f2.setSpacing(4)
        self.spOvlRadius = QSpinBox(); self.spOvlRadius.setRange(1, 64); self.spOvlRadius.setValue(10); self.spOvlRadius.setSuffix(" px")
        self.spOvlHard = QSpinBox(); self.spOvlHard.setRange(10, 100); self.spOvlHard.setValue(75); self.spOvlHard.setSuffix("%")
        br_r = QHBoxLayout()
        br_r.addWidget(self.spOvlRadius); br_r.addWidget(QLabel('硬度：')); br_r.addWidget(self.spOvlHard)
        f2.addRow('画笔：', br_r)

        self.spOvlTol = QSpinBox(); self.spOvlTol.setRange(4, 90); self.spOvlTol.setValue(36)
        self.chkOvlConnected = QCheckBox('仅点击的区域'); self.chkOvlConnected.setChecked(True)
        self.chkOvlRecolorIso = QCheckBox('染成所选颜色')
        self.chkOvlSym = QCheckBox('手掌对称 (X)')
        f2.addRow('容差：', self.spOvlTol)
        f2.addRow(self.chkOvlConnected)
        f2.addRow(self.chkOvlRecolorIso)
        f2.addRow(self.chkOvlSym)
        v2.addLayout(f2)

        png_row = QHBoxLayout()
        png_row.setSpacing(5)
        bLoadPng = QPushButton(' 快速 PNG 1:1...')
        bLoadPng.setIcon(get_icon("open", "#DCE6F5", 14, "#39D2F7"))
        bLoadPng.setToolTip('将现成的透明 PNG 蒙版以精确 1:1 快速贴合到当前图层贴图')
        bLoadPng.clicked.connect(self._ovl_load_png_mask)
        bUvPng = QPushButton(' UV 编辑器')
        bUvPng.setIcon(get_icon("hub", "#DCE6F5", 14, "#F0BA49"))
        bUvPng.setToolTip('打开 2D UV 编辑器和展开工具')
        bUvPng.clicked.connect(self._open_uv_editor_dlg)
        png_row.addWidget(bLoadPng, 1); png_row.addWidget(bUvPng, 1)
        v2.addLayout(png_row)
        lay.addWidget(gb2)

        # --- Block 3: Material, Offset, Halo, Dark-Room Test & Binary Bake ---
        gb3 = QGroupBox('3. 图层材质、暗处测试与缝入')
        f3 = QFormLayout(gb3)
        f3.setSpacing(6)

        self.cbOvlMat = QComboBox()
        self.cbOvlMat.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.cbOvlMat.setMinimumContentsLength(10)
        self.cbOvlMat.setMaximumWidth(210)
        for mk, mcfg in OVERLAY_MATERIAL_PRESETS.items():
            self.cbOvlMat.addItem(mcfg["name_ru"], mk)
        self.cbOvlMat.currentIndexChanged.connect(self._ovl_on_props_changed)
        f3.addRow('材质：', self.cbOvlMat)

        self.lblOvlMatHint = QLabel(OVERLAY_MATERIAL_PRESETS["fullbright_masked"]["hint_ru"])
        self.lblOvlMatHint.setWordWrap(True)
        self.lblOvlMatHint.setStyleSheet("color: #8CA2BF; font-size: 10.5px; background: transparent;")
        f3.addRow(self.lblOvlMatHint)

        self.spOvlOffset = QDoubleSpinBox()
        self.spOvlOffset.setRange(0.02, 1.00)
        self.spOvlOffset.setSingleStep(0.02)
        self.spOvlOffset.setDecimals(2)
        self.spOvlOffset.setValue(0.10)
        self.spOvlOffset.setToolTip('新网格高出基础表面多少单位（消除 Z-fighting 闪烁并分隔图层）')
        self.spOvlOffset.valueChanged.connect(self._ovl_on_props_changed)

        self.spOvlHalo = QSpinBox()
        self.spOvlHalo.setRange(0, 12)
        self.spOvlHalo.setValue(0)
        self.spOvlHalo.setSuffix(" px")
        self.spOvlHalo.setToolTip('绘制的等离子/霓虹周围的柔和发光光晕')
        self.spOvlHalo.valueChanged.connect(self._ovl_on_props_changed)

        oh_row = QHBoxLayout()
        oh_row.addWidget(self.spOvlOffset)
        oh_row.addWidget(QLabel('光晕：'))
        oh_row.addWidget(self.spOvlHalo)
        f3.addRow('图层高度：', oh_row)

        self.btnOvlDarkTest = QPushButton(' 在黑暗中测试发光')
        self.btnOvlDarkTest.setIcon(get_icon("moon", "#DCE6F5", 15, "#39D2F7"))
        self.btnOvlDarkTest.setCheckable(True)
        self.btnOvlDarkTest.setMinimumHeight(33)
        self.btnOvlDarkTest.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btnOvlDarkTest.setToolTip('调暗 3D 窗口的光线（黑暗隧道）：基础模型变暗，而 Fullbright / Additive 图层明亮发光！')
        self.btnOvlDarkTest.clicked.connect(self._ovl_toggle_dark_test)
        f3.addRow(self.btnOvlDarkTest)

        bBakeOvl = QPushButton(' 将所有图层缝入 .mdl')
        bBakeOvl.setIcon(get_icon("save", "#E8FFF1", 16, "#7CF2AD"))
        bBakeOvl.setProperty("accent", "ok")
        bBakeOvl.setMinimumHeight(38)
        bBakeOvl.setCursor(Qt.CursorShape.PointingHandCursor)
        bBakeOvl.setToolTip('立即（<0.3 秒，无需 studiomdl.exe）将带独立 256 色贴图和标志的新网格添加到 .mdl — 不动原文件！')
        bBakeOvl.clicked.connect(self._ovl_bake_all_layers)
        f3.addRow(bBakeOvl)
        lay.addWidget(gb3)

        # --- Block 4: Existing Baked Meshes Inspector ---
        gb4 = QGroupBox('4. .mdl 文件内的网格')
        v4 = QVBoxLayout(gb4)
        v4.setSpacing(5)
        self.listBakedMeshes = QListWidget()
        self.listBakedMeshes.setMinimumHeight(70)
        self.listBakedMeshes.setMaximumHeight(115)
        self.listBakedMeshes.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.listBakedMeshes.setTextElideMode(Qt.TextElideMode.ElideRight)
        v4.addWidget(self.listBakedMeshes)
        bRmBaked = QPushButton(' 从 .mdl 删除所选图层')
        bRmBaked.setIcon(get_icon("trash", "#DCE6F5", 14, "#E85D68"))
        bRmBaked.setToolTip('安全地从 .mdl 文件中删除所选叠加网格（模型基础网格受保护）')
        bRmBaked.clicked.connect(self._ovl_remove_baked_mesh)
        v4.addWidget(bRmBaked)
        lay.addWidget(gb4)

        lay.addStretch(1)
        return w

    def _ovl_current_layer(self) -> OverlayLayerSpec | None:
        if not hasattr(self, "listOvlLayers"):
            return None
        row = self.listOvlLayers.currentRow()
        if 0 <= row < len(self._overlay_layers):
            return self._overlay_layers[row]
        return None

    def _ovl_refresh_layers_list(self, keep_row: int | None = None) -> None:
        if not hasattr(self, "listOvlLayers"):
            return
        cur = keep_row if keep_row is not None else self.listOvlLayers.currentRow()
        self.listOvlLayers.blockSignals(True)
        self.listOvlLayers.clear()
        for idx, lyr in enumerate(self._overlay_layers):
            pr = OVERLAY_MATERIAL_PRESETS.get(lyr.material_key, OVERLAY_MATERIAL_PRESETS["fullbright_masked"])
            vis_dot = "●" if lyr.visible else "○"
            short_mat = pr["short_ru"].split(" ", 1)[1] if " " in pr["short_ru"] else pr["short_ru"]
            if lyr.is_external:
                st_txt = f"3D: {Path(lyr.external_mesh_path or '').name}"
            else:
                tc = lyr.painted_tex_count()
                st_txt = f"贴图： {tc}" if tc > 0 else '在 3D 上绘制'
            item = QListWidgetItem(f"{vis_dot} #{idx + 1} {lyr.name}  ·  {short_mat} (+{lyr.offset_units:.2f}) [{st_txt}]")
            self.listOvlLayers.addItem(item)
        if self._overlay_layers:
            sel = max(0, min(len(self._overlay_layers) - 1, cur if cur >= 0 else len(self._overlay_layers) - 1))
            self.listOvlLayers.setCurrentRow(sel)
        self.listOvlLayers.blockSignals(False)
        self._ovl_on_layer_selected(self.listOvlLayers.currentRow())

    def _ovl_add_layer(self, material_key: str = "fullbright_masked", auto_paint: bool = False) -> None:
        if not self._ensure_mdl_open('请先打开 .mdl 模型，以便在其上添加图层'):
            return
        pr = OVERLAY_MATERIAL_PRESETS.get(material_key, OVERLAY_MATERIAL_PRESETS["fullbright_masked"])
        idx = len(self._overlay_layers) + 1
        base_off = float(pr["default_offset"])
        # Auto-stack each additional layer +0.06 units higher so multi-layer stacks NEVER z-fight!
        stack_off = round(min(0.80, base_off + 0.06 * len(self._overlay_layers)), 2)
        default_names = {
            "fullbright_masked": f"发光 #{idx}",
            "additive_glow": f"光环 / 等离子 #{idx}",
            "normal_masked": f"彩绘 #{idx}",
            "chrome_masked": f"镀铬镶嵌 #{idx}",
            "fullbright_solid": f"发光图层 #{idx}",
        }
        lyr = OverlayLayerSpec(
            name=default_names.get(material_key, f"图层 #{idx}"),
            material_key=material_key,
            offset_units=stack_off,
            visible=True,
            glow_halo_px=2 if material_key == "additive_glow" else 0,
        )
        self._overlay_layers.append(lyr)
        self._ovl_refresh_layers_list(keep_row=len(self._overlay_layers) - 1)
        if auto_paint:
            self._ovl_start_paint()
        self._log(f"已添加图层 '{lyr.name}' ({pr['short_ru']}，高度 +{stack_off:.2f})。在 3D 上绘制或点击 🎯！")

    def _ovl_add_external_mesh_layer(self) -> None:
        if not self._ensure_mdl_open('请先打开基础模型 .mdl'):
            return
        assert self.mdl is not None
        dlg = AddExternalMeshLayerDialog(self.mdl, parent=self)
        if dlg.exec() and dlg.result_layer is not None:
            self._overlay_layers.append(dlg.result_layer)
            self._ovl_refresh_layers_list(keep_row=len(self._overlay_layers) - 1)
            self._log(f"已添加外部 3D 图层 '{dlg.result_layer.name}' ({dlg.result_layer.external_mesh_path}).")

    def _ovl_toggle_visible(self) -> None:
        lyr = self._ovl_current_layer()
        if lyr is None:
            return
        lyr.visible = not lyr.visible
        self._ovl_refresh_layers_list()
        self._ovl_schedule_preview(10)

    def _ovl_move_layer(self, delta: int) -> None:
        row = self.listOvlLayers.currentRow()
        nxt = row + delta
        if not (0 <= row < len(self._overlay_layers) and 0 <= nxt < len(self._overlay_layers)):
            return
        self._overlay_layers[row], self._overlay_layers[nxt] = self._overlay_layers[nxt], self._overlay_layers[row]
        self._ovl_refresh_layers_list(keep_row=nxt)
        self._ovl_schedule_preview(10)

    def _ovl_delete_layer(self) -> None:
        row = self.listOvlLayers.currentRow()
        if not (0 <= row < len(self._overlay_layers)):
            return
        removed = self._overlay_layers.pop(row)
        self._ovl_refresh_layers_list(keep_row=max(0, row - 1))
        self._ovl_schedule_preview(10)
        self._log(f"已删除工作图层 '{removed.name}'.")

    def _ovl_on_layer_selected(self, row: int) -> None:
        if not (0 <= row < len(self._overlay_layers)):
            return
        lyr = self._overlay_layers[row]
        self.cbOvlMat.blockSignals(True)
        mi = self.cbOvlMat.findData(lyr.material_key)
        if mi >= 0:
            self.cbOvlMat.setCurrentIndex(mi)
        self.cbOvlMat.blockSignals(False)
        self.spOvlOffset.blockSignals(True)
        self.spOvlOffset.setValue(float(lyr.offset_units))
        self.spOvlOffset.blockSignals(False)
        self.spOvlHalo.blockSignals(True)
        self.spOvlHalo.setValue(int(lyr.glow_halo_px))
        self.spOvlHalo.blockSignals(False)
        pr = OVERLAY_MATERIAL_PRESETS.get(lyr.material_key, OVERLAY_MATERIAL_PRESETS["fullbright_masked"])
        self.lblOvlMatHint.setText(pr["hint_ru"])

    def _ovl_on_props_changed(self) -> None:
        lyr = self._ovl_current_layer()
        if lyr is None:
            return
        mk = str(self.cbOvlMat.currentData() or "fullbright_masked")
        lyr.material_key = mk
        lyr.offset_units = float(self.spOvlOffset.value())
        lyr.glow_halo_px = int(self.spOvlHalo.value())
        pr = OVERLAY_MATERIAL_PRESETS.get(mk, OVERLAY_MATERIAL_PRESETS["fullbright_masked"])
        self.lblOvlMatHint.setText(pr["hint_ru"])
        self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
        self._ovl_schedule_preview(40)

    def _ovl_set_color(self, hex_str: str) -> None:
        self._ovl_brush_color = QColor(hex_str)
        hx = self._ovl_brush_color.name().upper()
        self.btnOvlCustomCol.setText(f" {hx}")
        self.btnOvlCustomCol.setIcon(make_color_dot_icon(hx, 13))
        self._ovl_paint_tool = "brush"
        self.btnOvlEraser.setChecked(False)

    def _ovl_pick_custom_color(self) -> None:
        c = QColorDialog.getColor(self._ovl_brush_color, self, '画笔 / 图层发光颜色')
        if c.isValid():
            self._ovl_set_color(c.name())

    def _ovl_toggle_eraser(self) -> None:
        self._ovl_paint_tool = "eraser" if self.btnOvlEraser.isChecked() else "brush"

    def _ovl_start_paint(self) -> None:
        if not self.mdl:
            return
        if not self._overlay_layers:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
        self.btnOvlPaintMode.setChecked(True)
        self.btnOvlPickColorMode.setChecked(False)
        idx = self.cbInteract.findData("overlay_paint")
        if idx >= 0:
            self.cbInteract.setCurrentIndex(idx)
        self.viewport.interaction_mode = "overlay_paint"
        self.status.showMessage('🎭 图层绘制模式：直接在 3D 模型上按住左键绘制！（右键 — 平移，「🎥 相机」按钮 — 旋转）')

    def _ovl_start_pick_color(self) -> None:
        if not self.mdl:
            return
        if not self._overlay_layers:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
        self.btnOvlPickColorMode.setChecked(True)
        self.btnOvlPaintMode.setChecked(False)
        idx = self.cbInteract.findData("overlay_pick_color")
        if idx >= 0:
            self.cbInteract.setCurrentIndex(idx)
        self.viewport.interaction_mode = "overlay_pick_color"
        self.status.showMessage('🎯 颜色选取模式：在 3D 模型上左键点击弹匣中的液体 / 眼睛 / 条纹！')

    def _ovl_orbit_mode(self) -> None:
        self.btnOvlPaintMode.setChecked(False)
        self.btnOvlPickColorMode.setChecked(False)
        idx = self.cbInteract.findData("orbit")
        if idx >= 0:
            self.cbInteract.setCurrentIndex(idx)
        self.viewport.interaction_mode = "orbit"

    def _ovl_undo_stroke(self) -> None:
        lyr = self._ovl_current_layer()
        if lyr and lyr.pop_undo():
            self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
            self._ovl_schedule_preview(10)
            self.status.showMessage(f"已撤销图层上的上一笔 '{lyr.name}'.")

    def _ovl_load_png_mask(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, 'PNG 图层蒙版', '请先打开带贴图的 .mdl 模型。')
            return
        lyr = self._ovl_current_layer()
        if lyr is None or lyr.is_external:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
            lyr = self._ovl_current_layer()
        assert lyr is not None
        f, _ = QFileDialog.getOpenFileName(
            self, '为图层选择 PNG 蒙版（彩绘 / 发光 / 图案）', "",
            '图片 (*.png *.tga *.bmp *.jpg *.jpeg *.webp);;所有文件 (*.*)',
        )
        if not f:
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        tex = self.mdl.textures[t_idx]
        lyr.push_undo()
        arr = load_png_into_overlay_rgba(f, tex.width, tex.height, auto_remove_bg=False)
        # If image is fully opaque (e.g. JPG on black/white), offer smart background cutout automatically
        if int(np.min(arr[..., 3])) >= 250 and OVERLAY_MATERIAL_PRESETS[lyr.material_key]["mode"] == "masked":
            arr = load_png_into_overlay_rgba(f, tex.width, tex.height, auto_remove_bg=True, bg_tolerance=36)
        lyr.canvases[t_idx] = arr
        self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
        self._ovl_schedule_preview(10)
        self._log(f"到图层 '{lyr.name}' 已加载 PNG 遮罩 {Path(f).name} （绑定到贴图 [{t_idx}] {tex.name}).")

    def _set_dark_test_state(self, on: bool) -> None:
        self._ovl_dark_test = bool(on)
        for btn in (getattr(self, "btnOvlDarkTest", None), getattr(self, "btnVpDarkTest", None)):
            if btn is not None:
                btn.blockSignals(True)
                btn.setChecked(self._ovl_dark_test)
                btn.blockSignals(False)
        if self._ovl_dark_test:
            cur_k = str(self.cbLightPreset.currentData() or "studio")
            if cur_k != "dark_tunnel":
                self._ovl_prev_light_key = cur_k
            idx = self.cbLightPreset.findData("dark_tunnel")
            if idx >= 0:
                self.cbLightPreset.setCurrentIndex(idx)
            self.viewport.set_map_lighting_preset("dark_tunnel")
            self.btnOvlDarkTest.setText(' 恢复普通影棚光线')
            self.btnOvlDarkTest.setIcon(get_icon("sun", "#F6C85A", 15, "#F6C85A"))
            if hasattr(self, "btnVpDarkTest"):
                self.btnVpDarkTest.setText('普通光线')
                self.btnVpDarkTest.setIcon(get_icon("sun", "#F6C85A", 14, "#F6C85A"))
            self.status.showMessage('已开启暗处测试：基础模型处于阴影中，而 Fullbright / Additive 图层明亮发光。')
        else:
            idx = self.cbLightPreset.findData(self._ovl_prev_light_key)
            if idx >= 0:
                self.cbLightPreset.setCurrentIndex(idx)
            self.viewport.set_map_lighting_preset(self._ovl_prev_light_key)
            self.btnOvlDarkTest.setText(' 在黑暗中测试发光')
            self.btnOvlDarkTest.setIcon(get_icon("moon", "#DCE6F5", 15, "#39D2F7"))
            if hasattr(self, "btnVpDarkTest"):
                self.btnVpDarkTest.setText('暗色测试')
                self.btnVpDarkTest.setIcon(get_icon("moon", "#DCE7F7", 14, "#39D2F7"))

    def _ovl_toggle_dark_test(self) -> None:
        self._set_dark_test_state(self.btnOvlDarkTest.isChecked())

    def _ovl_schedule_preview(self, delay_ms: int = 65) -> None:
        self._ovl_preview_timer.start(max(10, int(delay_ms)))

    def _ovl_refresh_gl_preview(self) -> None:
        if not self.mdl or not self.viewport.primary:
            self.viewport.clear_overlay_preview_meshes()
            return
        bp_i = max(0, self.cbBodyPart.currentIndex())
        sm_i = max(0, self.cbSubmodel.currentIndex())
        sf = self.viewport.primary.selected_skin
        sel_body = list(self.viewport.primary.selected_body)
        chunks = build_live_gl_preview_for_layers(
            self.mdl, self._overlay_layers, bp_idx=bp_i, sm_idx=sm_i, skin_family=sf, selected_body=sel_body
        )
        self.viewport.set_overlay_preview_meshes(chunks)

    def _on_overlay_stroke(self, hit: RayHit, is_new: bool) -> None:
        if not self.mdl or not (0 <= hit.tex_idx < len(self.mdl.textures)):
            return
        lyr = self._ovl_current_layer()
        if lyr is None or lyr.is_external:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
            lyr = self._ovl_current_layer()
        if lyr is None:
            return
        tex = self.mdl.textures[hit.tex_idx]
        col = (self._ovl_brush_color.red(), self._ovl_brush_color.green(), self._ovl_brush_color.blue(), 255)
        paint_overlay_stroke(
            lyr,
            hit.tex_idx,
            tex.width,
            tex.height,
            hit.uv[0],
            hit.uv[1],
            color_rgba=col,
            radius=int(self.spOvlRadius.value()),
            hardness=float(self.spOvlHard.value()) / 100.0,
            tool=self._ovl_paint_tool,
            symmetry_x=self.chkOvlSym.isChecked(),
            is_new_stroke=is_new,
        )
        if is_new:
            self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
        self._ovl_schedule_preview(45)

    def _on_overlay_color_picked(self, hit: RayHit) -> None:
        if not self.mdl or not (0 <= hit.tex_idx < len(self.mdl.textures)):
            return
        lyr = self._ovl_current_layer()
        if lyr is None or lyr.is_external:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
            lyr = self._ovl_current_layer()
        if lyr is None:
            return
        tex = self.mdl.textures[hit.tex_idx]
        base_rgba = tex.to_rgba_array()
        recol = self._ovl_brush_color.name() if self.chkOvlRecolorIso.isChecked() else None
        res = isolate_color_to_overlay_rgba(
            base_rgba,
            hit.uv[0],
            hit.uv[1],
            tolerance=int(self.spOvlTol.value()),
            connected_only=self.chkOvlConnected.isChecked(),
            recolor_hex=recol,
            boost_brightness=1.28,
            dilate_px=1,
        )
        if res["pixel_count"] <= 0:
            self.status.showMessage('🎯 区域未选中——请尝试增大「容差」。')
            return
        lyr.push_undo()
        existing = lyr.canvases.get(hit.tex_idx)
        if existing is not None and existing.shape == res["rgba"].shape:
            # Merge newly isolated region on top of existing layer strokes!
            mask = res["rgba"][..., 3] > 0
            merged = existing.copy()
            merged[mask] = res["rgba"][mask]
            lyr.canvases[hit.tex_idx] = merged
        else:
            lyr.canvases[hit.tex_idx] = res["rgba"]
        self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
        self._ovl_refresh_gl_preview()
        self.status.showMessage(
            f"🎯 已选中 {res['pixel_count']} px ({res['coverage_pct']}%) 来自贴图 {tex.name} 到图层 '{lyr.name}'! 点击 🌙 检查发光效果！"
        )
        self._log(f"按颜色选择在 {tex.name}: {res['pixel_count']} px ({res['coverage_pct']}%) → 图层 '{lyr.name}'.")

    def _ovl_bake_all_layers(self) -> None:
        if not self.mdl:
            return
        active = [lyr for lyr in self._overlay_layers if lyr.visible and lyr.has_paint()]
        if not active:
            QMessageBox.information(
                self,
                '图层上没有图案',
                '请先在 3D 模型上绘制区域（🖌）、选取部件颜色（🎯）、加载 PNG 遮罩（🖼），或添加 3D 网格（📦）！',
            )
            return
        bp_i = max(0, self.cbBodyPart.currentIndex())
        sm_i = max(0, self.cbSubmodel.currentIndex())
        sf = self.viewport.primary.selected_skin if self.viewport.primary else 0
        sel_body = list(self.viewport.primary.selected_body) if self.viewport.primary else None
        out_p = self._next_work("overlay_layers") / f"{self.mdl.path.stem}_layers.mdl"

        def _done(res: dict[str, Any]) -> None:
            self._ovl_orbit_mode()
            self._load_mdl(Path(res["mdl_path"]), preserve_camera=True)
            lines = [
                f"✅ 已添加新网格： {res['added_meshes']} (+{res['added_tris']} 多边形，+{res['added_verts']} 顶点）",
                f"原始贴图：100% 未触碰 | 贴图总数： {res['texture_count']} | 动画： {res['sequences_count']}",
                f"蓝色边缘 #0000FF 泄漏：{res['blue_halo_leaks']}",
            ]
            if res["overflow_bodyparts"]:
                lines.append(f"2048 顶点上限自动保护：已创建额外 bodyparts = {res['overflow_bodyparts']}")
            lines.append("")
            for lr in res["layer_reports"]:
                lines.append(f"• {lr['name']} ({lr['material']}): {lr['texture']} — {lr['tris']} 个多边形。")
            lines.append('\n点击 🌙「在暗处检查发光」，或用 Ctrl+S 保存成品 .mdl！')
            QMessageBox.information(self, '网格图层已成功嵌入 .mdl！', "\n".join(lines))

        self._run_async(
            f"二进制嵌入 {len(active)} 个网格图层到 .mdl...",
            bake_overlay_layers_binary_mdl,
            _done,
            self.mdl.path,
            active,
            out_p,
            bp_idx=bp_i,
            sm_idx=sm_i,
            skin_family=sf,
            create_backup=False,
            selected_body=sel_body,
        )

    def _refresh_baked_mesh_layers_ui(self) -> None:
        if not hasattr(self, "listBakedMeshes"):
            return
        self.listBakedMeshes.clear()
        if not self.mdl:
            return
        bp_i = max(0, self.cbBodyPart.currentIndex()) if hasattr(self, "cbBodyPart") else 0
        sm_i = max(0, self.cbSubmodel.currentIndex()) if hasattr(self, "cbSubmodel") else 0
        sf = self.viewport.primary.selected_skin if self.viewport.primary else 0
        sel_body = list(self.viewport.primary.selected_body) if self.viewport.primary else None
        rows = inspect_mdl_mesh_layers(self.mdl, bp_idx=bp_i, sm_idx=sm_i, skin_family=sf, selected_body=sel_body)
        for r in rows:
            tag = '✨ 图层' if r["is_overlay"] else '🔒 基础'
            it = QListWidgetItem(f"{tag} | {r['tex_name']} [{r['flags_str']}] ({r['tris']} tris)")
            it.setData(Qt.ItemDataRole.UserRole, r)
            self.listBakedMeshes.addItem(it)

    def _ovl_remove_baked_mesh(self) -> None:
        if not self.mdl or not hasattr(self, "listBakedMeshes"):
            return
        it = self.listBakedMeshes.currentItem()
        if it is None:
            QMessageBox.information(self, '删除网格', '选择上方列表中添加的网格（✨ 图层）。')
            return
        meta = it.data(Qt.ItemDataRole.UserRole)
        if not meta:
            return
        if not meta.get("is_overlay"):
            ans = QMessageBox.question(
                self, '模型基础网格',
                f"网格 '{meta['tex_name']}' 是模型的基础网格。仍要删除它吗？",
            )
            if ans != QMessageBox.StandardButton.Yes:
                return
        out_p = self._next_work("remove_ovl") / f"{self.mdl.path.stem}_rmlayer.mdl"
        try:
            remove_mdl_mesh_layer_binary(
                self.mdl.path, int(meta["bp_idx"]), int(meta["sm_idx"]), int(meta["mesh_idx"]), out_p, create_backup=False
            )
            self._load_mdl(out_p, preserve_camera=True)
            self._log(f"已删除网格 '{meta['tex_name']}' 已从模型中删除（可通过 Ctrl+Z 撤销）。")
        except Exception as exc:
            QMessageBox.warning(self, '删除网格', str(exc))

    # ------------------------------------------------------------------
    # v3.3.0: 1-Click PNG Export (Left Dock + Layers Tab), Visual PNG Fitter & Live Ctrl+S Sync
    # ------------------------------------------------------------------

    def _on_textures_context_menu(self, pos) -> None:
        if not self.mdl or not self.mdl.textures:
            return
        menu = QMenu(self)
        a_png = menu.addAction(get_icon("export_png", "#DCE6F5", 14, "#F0BA49"), '将所选贴图导出为 PNG...')
        a_uv = menu.addAction(get_icon("hub", "#DCE6F5", 14, "#39D2F7"), '将贴图 + UV 网格导出为 PNG...')
        menu.addSeparator()
        a_fit = menu.addAction(get_icon("image_fit", "#DCE6F5", 14, "#F0BA49"), '将 PNG 图片适配到图层（彩绘 / 发光）...')
        a_kit = menu.addAction(get_icon("link", "#DCE6F5", 14, "#3BD484"), 'Photoshop/Paint.NET 套件 + 自动更新 (Ctrl+S)...')
        menu.addSeparator()
        a_all = menu.addAction(get_icon("open", "#DCE6F5", 14, "#39D2F7"), '将模型全部贴图导出到文件夹 (PNG)...')
        a_rep = menu.addAction(get_icon("save", "#DCE6F5", 14, "#F0BA49"), '从 PNG/BMP 替换基础贴图...')

        chosen = menu.exec_(self.listTextures.viewport().mapToGlobal(pos))
        if chosen == a_png:
            self._export_selected_texture_png_quick()
        elif chosen == a_uv:
            self._export_selected_texture_uv_png_quick()
        elif chosen == a_fit:
            self.rightTabs.setCurrentIndex(11)
            self._ovl_open_png_fitter()
        elif chosen == a_kit:
            self.rightTabs.setCurrentIndex(11)
            self._ovl_export_photoshop_kit_and_watch()
        elif chosen == a_all:
            self._export_all_textures_png_quick()
        elif chosen == a_rep:
            self._replace_selected_texture()

    def _export_selected_texture_png_quick(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '导出 PNG', '请先打开带贴图的 .mdl 模型。')
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        tex = self.mdl.textures[t_idx]
        stem = Path(tex.name).stem.replace("{", "_") or f"tex_{t_idx}"
        default_p = str(self.mdl.path.parent / f"{stem}.png")
        p, _ = QFileDialog.getSaveFileName(self, f"导出贴图 {tex.name} 导出为 PNG", default_p, "PNG (*.png)")
        if not p:
            return
        tex.to_pil_rgba().save(p, format="PNG")
        self._log(f"贴图 [{t_idx}] {tex.name} ({tex.width}×{tex.height}) 已导出为 PNG： {p}")
        self.status.showMessage(f"PNG 已保存： {Path(p).name} ({tex.width}×{tex.height})")

    def _export_selected_texture_uv_png_quick(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '导出 PNG + UV', '请先打开带贴图的 .mdl 模型。')
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        tex = self.mdl.textures[t_idx]
        stem = Path(tex.name).stem.replace("{", "_") or f"tex_{t_idx}"
        sf = self.viewport.primary.selected_skin if self.viewport.primary else 0
        default_p = str(self.mdl.path.parent / f"{stem}_base_UV.png")
        p, _ = QFileDialog.getSaveFileName(self, f"导出 {tex.name} + UV 网格导出为 PNG", default_p, "PNG (*.png)")
        if not p:
            return
        im = render_uv_wireframe_png(self.mdl, t_idx, skin_family=sf, include_texture=True, scale=2)
        im.save(p, format="PNG")
        self._log(f"贴图 + UV 网格 [{t_idx}] {tex.name} 已保存为 PNG ({im.width}×{im.height}): {p}")
        self.status.showMessage(f"PNG + UV 已保存：{Path(p).name}")

    def _export_all_textures_png_quick(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '把所有贴图导出为 PNG', '请先打开带贴图的 .mdl 模型。')
            return
        d = QFileDialog.getExistingDirectory(self, f"选择用于导出所有 {len(self.mdl.textures)} 个贴图到 PNG", str(self.mdl.path.parent))
        if not d:
            return
        sf = self.viewport.primary.selected_skin if self.viewport.primary else 0
        res = export_all_mdl_textures_png(self.mdl, d, include_uv=False, skin_family=sf)
        self._log(f"已导出 {res['count']} 张模型贴图 {self.mdl.path.name} 转 PNG：{res['out_dir']}")
        QMessageBox.information(
            self,
            '所有贴图已导出为 PNG！',
            f"已保存 PNG 贴图：{res['count']} 个\n文件夹： {res['out_dir']}",
        )
        open_folder_in_file_manager(res["out_dir"])

    def _ovl_open_png_fitter(self, initial_image: str | None = None) -> None:
        if not self._ensure_mdl_open('先打开要适配 PNG 图片的 .mdl 模型'):
            return
        assert self.mdl is not None
        if not self.mdl.textures:
            QMessageBox.information(self, '适配 PNG 图片', '已打开的模型中没有贴图。')
            return
        lyr = self._ovl_current_layer()
        if lyr is None or lyr.is_external:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
            lyr = self._ovl_current_layer()
        if lyr is None:
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        sf = self.viewport.primary.selected_skin if self.viewport.primary else 0
        hl_uv = self.last_hit.uv if (self.last_hit is not None and self.last_hit.tex_idx == t_idx) else None

        dlg = OverlayPngFitDialog(
            self.mdl,
            lyr,
            tex_idx=t_idx,
            skin_family=sf,
            highlight_uv=hl_uv,
            initial_image_path=initial_image,
            parent=self,
        )

        def _on_live(ti: int, rgba_arr) -> None:
            lyr.canvases[int(ti)] = rgba_arr
            self._ovl_schedule_preview(20)

        dlg.livePreviewUpdated.connect(_on_live)
        accepted = bool(dlg.exec())
        self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
        self._ovl_refresh_gl_preview()
        if accepted:
            self._log(f"PNG 图片已适配并应用到图层 '{lyr.name}'（贴图 #{dlg.tex_idx}).")
            self.status.showMessage(
                f"PNG 图片已应用到图层 '{lyr.name}'！点击「暗处测试」或「将所有图层缝入 .mdl」。"
            )

    def _ovl_show_export_png_menu(self) -> None:
        if not self.mdl or not self.mdl.textures:
            QMessageBox.information(self, '导出 PNG', '先打开 .mdl 模型。')
            return
        menu = QMenu(self)
        a_kit = menu.addAction(get_icon("link", "#DCE6F5", 14, "#3BD484"), 'Photoshop/Paint.NET 套件 + 自动更新 (Ctrl+S)...')
        menu.addSeparator()
        a_base = menu.addAction(get_icon("export_png", "#DCE6F5", 14, "#F0BA49"), '模型基础贴图 → PNG...')
        a_uv = menu.addAction(get_icon("hub", "#DCE6F5", 14, "#39D2F7"), '基础贴图 + UV 网格 → PNG...')
        a_lyr = menu.addAction(get_icon("layers", "#DCE6F5", 14, "#39D2F7"), '当前图层 → 透明 PNG...')
        menu.addSeparator()
        a_all = menu.addAction(get_icon("open", "#DCE6F5", 14, "#F0BA49"), '将模型所有贴图导出到文件夹 (PNG)...')

        pt = self.btnOvlExportPng.mapToGlobal(self.btnOvlExportPng.rect().bottomLeft())
        chosen = menu.exec_(pt)
        if chosen == a_kit:
            self._ovl_export_photoshop_kit_and_watch()
        elif chosen == a_base:
            self._export_selected_texture_png_quick()
        elif chosen == a_uv:
            self._export_selected_texture_uv_png_quick()
        elif chosen == a_lyr:
            self._ovl_export_layer_png_only()
        elif chosen == a_all:
            self._export_all_textures_png_quick()

    def _ovl_export_layer_png_only(self) -> None:
        if not self.mdl or not self.mdl.textures:
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        tex = self.mdl.textures[t_idx]
        lyr = self._ovl_current_layer()
        stem = Path(tex.name).stem.replace("{", "_") or f"tex_{t_idx}"
        p, _ = QFileDialog.getSaveFileName(self, '保存图层的透明 PNG', str(self.mdl.path.parent / f"{stem}_layer.png"), "PNG (*.png)")
        if not p:
            return
        if lyr is not None and t_idx in lyr.canvases and lyr.canvases[t_idx].shape[:2] == (tex.height, tex.width):
            im = Image.fromarray(np.ascontiguousarray(lyr.canvases[t_idx], dtype=np.uint8), mode="RGBA")
        else:
            im = Image.new("RGBA", (tex.width, tex.height), (0, 0, 0, 0))
        im.save(p, format="PNG")
        self._log(f"图层透明 PNG 已保存（{tex.width}×{tex.height}): {p}")
        self.status.showMessage(f"图层已保存为 PNG：{Path(p).name}")

    def _ovl_export_photoshop_kit_and_watch(self) -> None:
        if not self.mdl or not self.mdl.textures:
            return
        lyr = self._ovl_current_layer()
        if lyr is None or lyr.is_external:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
            lyr = self._ovl_current_layer()
        if lyr is None:
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        tex = self.mdl.textures[t_idx]
        sf = self.viewport.primary.selected_skin if self.viewport.primary else 0
        default_dir = str(self.mdl.path.parent)
        out_dir = QFileDialog.getExistingDirectory(self, f"PNG 套件文件夹 ({tex.name})", default_dir)
        if not out_dir:
            return
        res = export_overlay_png_kit(self.mdl, t_idx, out_dir, layer=lyr, skin_family=sf, uv_scale=2)
        self._ovl_start_live_watch(Path(res["layer_png"]), t_idx, lyr.layer_id)
        open_folder_in_file_manager(res["out_dir"])
        QMessageBox.information(
            self,
            'PNG 套件就绪 + 自动同步已开启！',
            f"已保存 3 个文件，可在 Photoshop / Paint.NET / GIMP 中编辑：\n• "
            f"{Path(res['base_png']).name} — 纯净基础（{tex.width}×{tex.height})\n"
            f"• {Path(res['uv_png']).name} — 带 UV 网格的底图（参考）\n• "
            f"{Path(res['layer_png']).name} — 你的透明图层（与 3D 关联！）\n\n操作方法：在编辑器中将图片叠加到基础层上，隐藏基础层，然后按 Ctrl+S 保存到文件 «"
            f"{Path(res['layer_png']).name}» — SPARTA Studio 中的 3D 模型将在半秒后自动更新！",
        )

    def _ovl_toggle_live_watch(self) -> None:
        if not self.btnOvlLiveWatch.isChecked():
            self._ovl_stop_live_watch()
            self.status.showMessage('PNG 自动同步已关闭。')
            return
        if not self.mdl or not self.mdl.textures:
            self._ovl_stop_live_watch()
            QMessageBox.information(self, 'PNG 自动同步', '先打开 .mdl 模型。')
            return
        lyr = self._ovl_current_layer()
        if lyr is None or lyr.is_external:
            self._ovl_add_layer("fullbright_masked", auto_paint=False)
            lyr = self._ovl_current_layer()
        if lyr is None:
            self._ovl_stop_live_watch()
            return
        f, _ = QFileDialog.getOpenFileName(
            self, '选择用于实时自动同步的 PNG 文件 (Ctrl+S → 3D)', str(self.mdl.path.parent),
            'PNG / 图像 (*.png *.tga *.webp *.bmp *.jpg);;所有文件 (*.*)',
        )
        if not f:
            self._ovl_stop_live_watch()
            return
        t_idx = max(0, min(len(self.mdl.textures) - 1, self.selected_tex_idx))
        self._ovl_start_live_watch(Path(f), t_idx, lyr.layer_id)
        self._ovl_poll_watched_png(force=True)

    def _ovl_start_live_watch(self, png_path: Path, tex_idx: int, layer_id: str) -> None:
        self._ovl_watch_path = png_path
        self._ovl_watch_tex_idx = int(tex_idx)
        self._ovl_watch_layer_id = str(layer_id)
        try:
            st = png_path.stat()
            self._ovl_watch_sig = (int(st.st_mtime_ns), int(st.st_size))
        except Exception:
            self._ovl_watch_sig = (0, 0)
        self._ovl_watch_timer.start(450)
        if hasattr(self, "btnOvlLiveWatch"):
            self.btnOvlLiveWatch.blockSignals(True)
            self.btnOvlLiveWatch.setChecked(True)
            self.btnOvlLiveWatch.setProperty("accent", "ok")
            self.btnOvlLiveWatch.setText(' 同步：开')
            self.btnOvlLiveWatch.style().unpolish(self.btnOvlLiveWatch)
            self.btnOvlLiveWatch.style().polish(self.btnOvlLiveWatch)
            self.btnOvlLiveWatch.blockSignals(False)
        self._log(f"PNG 实时自动同步已启用： {png_path.name} → 贴图 #{tex_idx}")

    def _ovl_stop_live_watch(self) -> None:
        if hasattr(self, "_ovl_watch_timer"):
            self._ovl_watch_timer.stop()
        self._ovl_watch_path = None
        self._ovl_watch_tex_idx = -1
        self._ovl_watch_layer_id = ""
        self._ovl_watch_sig = (0, 0)
        if hasattr(self, "btnOvlLiveWatch"):
            self.btnOvlLiveWatch.blockSignals(True)
            self.btnOvlLiveWatch.setChecked(False)
            self.btnOvlLiveWatch.setProperty("accent", "")
            self.btnOvlLiveWatch.setText(' 自动同步')
            self.btnOvlLiveWatch.style().unpolish(self.btnOvlLiveWatch)
            self.btnOvlLiveWatch.style().polish(self.btnOvlLiveWatch)
            self.btnOvlLiveWatch.blockSignals(False)

    def _ovl_poll_watched_png(self, force: bool = False) -> None:
        p = self._ovl_watch_path
        if p is None or not self.mdl or not p.is_file():
            return
        try:
            st = p.stat()
            sig = (int(st.st_mtime_ns), int(st.st_size))
        except Exception:
            return
        if not force and sig == self._ovl_watch_sig:
            return
        if sig[1] <= 0:
            return
        target_lyr = next((x for x in self._overlay_layers if x.layer_id == self._ovl_watch_layer_id), None)
        if target_lyr is None or not (0 <= self._ovl_watch_tex_idx < len(self.mdl.textures)):
            self._ovl_stop_live_watch()
            return
        tex = self.mdl.textures[self._ovl_watch_tex_idx]
        try:
            arr = load_png_into_overlay_rgba(p, tex.width, tex.height, auto_remove_bg=False)
            if int(np.min(arr[..., 3])) >= 250 and OVERLAY_MATERIAL_PRESETS[target_lyr.material_key]["mode"] == "masked":
                arr = load_png_into_overlay_rgba(p, tex.width, tex.height, auto_remove_bg=True, bg_tolerance=36)
        except Exception:
            # File may still be mid-flush by Photoshop/Paint.NET — retry on next 450ms tick
            return
        self._ovl_watch_sig = sig
        target_lyr.canvases[self._ovl_watch_tex_idx] = arr
        self._ovl_refresh_layers_list(keep_row=self.listOvlLayers.currentRow())
        self._ovl_refresh_gl_preview()
        self.status.showMessage(f"自动同步：已从以下位置更新 {p.name} ({time.strftime('%H:%M:%S')})")
        self._log(f"PNG 自动同步：已加载来自以下位置的更改 {p.name}")
