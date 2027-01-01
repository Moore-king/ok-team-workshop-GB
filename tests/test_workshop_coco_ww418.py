"""工坊 v1.4.0：对齐 coco-ww v4.0.18 队伍数据模型（tests/ 不进插件包）。

覆盖：
- 内置的加载器/TeamDetails/TeamVariants 与 coco-ww v4.0.18 同 API（details、存档库、共享模块内联/折叠）；
- 导出带 details（场景/定位/成员卡）→ manifest.details + 自动拼 description；切代码模式不丢 details；
- from src.combat.MacroKit import 的代码导出时内联、导入时收回（vendor/MacroKit.py 与上游逐字一致）；
- 导入走存档语义（旧代码进 custom_team_variants）、切换存档、删除非生效存档、删队 forget_active；
- 导出对话框收集队伍配置并校验；工坊列表显示「定位」列（7 列）。

跑法（同其它工坊测试）：
    cd OKWW-GB/ok-ww/data/apps/ok-ww/working
    PYTHONPATH="<...>/ok_coco_battle;<...>/ok-team-workshop-GB/tests;<working>" \
        QT_QPA_PLATFORM=offscreen <python> -m unittest test_workshop_coco_ww418
"""
import importlib.util
import inspect
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]


def _load_workshop_tab():
    path = ROOT / "ok_team_workshop" / "WorkshopTab.py"
    spec = importlib.util.spec_from_file_location("ok_team_workshop_WorkshopTab_418", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _code_for(class_name, tag):
    return (
        "from src.char.BaseChar import BaseChar\n\n\n"
        f"class {class_name}(BaseChar):\n"
        f"    \"\"\"variant {tag}\"\"\"\n"
        "    pass\n"
    )


class Coco418Test(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        from ok.util.config import Config
        cls.Config = Config
        cls._old_folder = Config.config_folder
        cls.tmp = tempfile.mkdtemp(prefix="workshop418_")
        Config.config_folder = cls.tmp
        cls.WT = _load_workshop_tab()
        cls.loader = sys.modules["src.char.CustomCharLoader"]
        cls.details = sys.modules["src.char.TeamDetails"]
        cls.variants = sys.modules["src.char.TeamVariants"]

    @classmethod
    def tearDownClass(cls):
        cls.Config.config_folder = cls._old_folder
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _parent(self):
        from PySide6.QtWidgets import QWidget
        parent = QWidget()
        parent.resize(1920, 1080)
        parent.show()
        self.addCleanup(parent.deleteLater)
        return parent

    def _make_archive(self, folder, team, tag, details=None):
        """照 coco-ww 导出的样式造一份 zip（team.json + 三个 .py）并返回路径。"""
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        english = sorted((self.loader.get_english_char_name(name) for name in team), key=str.casefold)
        manifest = {
            "name": f"team_{tag}",
            "description": f"variant {tag} description",
            "author": "tester",
            "version": "1.0.0",
            "team": ", ".join(english),
        }
        if details is not None:
            manifest["details"] = details
        path = folder / f"{tag}.zip"
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("team.json", json.dumps(manifest, ensure_ascii=False, indent=2))
            for name in team:
                archive.writestr(f"{name}.py", _code_for(name, tag))
        return path

    def test_vendored_modules_match_coco_ww_418(self):
        for name in ("inline_shared_modules", "collapse_shared_modules", "axis_switched_off",
                     "read_folder_char_code", "team_runs_custom_code", "export_custom_team"):
            self.assertTrue(hasattr(self.loader, name), name)
        self.assertIn("details", inspect.signature(self.loader.export_custom_team).parameters)
        self.assertEqual(self.details.STYLES, ("coco", "advanced", "wheelchair", "wastes_upper"))
        for name in ("import_archive_as_active", "activate_variant", "delete_variant",
                     "forget_active", "list_variants", "stash_current"):
            self.assertTrue(hasattr(self.variants, name), name)
        self.assertIs(sys.modules["src.char.CustomCharLoader"], self.loader)

    def test_export_with_details_and_mode_switch_keeps_details(self):
        team = self.loader.normalize_team(("Anna", "Linnai", "Mornye"))
        folder = self.loader.create_custom_team(team)
        raw = {
            "scenes": ["matrix", "tower"], "style": "wheelchair", "any_slot": True,
            "members": [
                {"char": "Anna", "chain": 0, "weapon": "any", "refine": 5, "weapon_name": "", "er": None},
                {"char": "Linnai", "chain": 2, "weapon": "signature", "refine": 1, "weapon_name": "", "er": 130},
                {"char": "Mornye", "chain": 0, "weapon": "other", "refine": 5, "weapon_name": "奇幻变奏", "er": None},
            ],
            "notes": "第一行介绍\n实测备注",
        }
        details = self.details.clean_details(raw, team, need_style=True)
        description = self.details.compose_description(details, lambda text: text, lambda member: member["char"])
        self.assertIn("Rotation type: Easy", description)
        archive = self.loader.export_custom_team(
            team, Path(self.tmp) / "export", "My_Team", description, "tester", "1.0.0", details=details)
        with zipfile.ZipFile(archive) as zf:
            manifest = json.loads(zf.read("team.json").decode("utf-8"))
        self.assertEqual(manifest["details"]["style"], "wheelchair")
        self.assertEqual(self.details.code_style(manifest), "wheelchair")
        info = self.loader.inspect_team_archive(archive)
        self.assertEqual(self.details.read_details(info["manifest"])["members"][2]["weapon_name"], "奇幻变奏")
        # 导入过的队伍 team.json 里存着 details；切内置/导入不改 team.json 里别的键（details 还在）
        local = self.loader.read_team_manifest(team)
        local["details"] = details
        self.loader.write_team_manifest(team, local)
        self.loader.set_team_code_mode(team, self.loader.TEAM_CODE_MODE_BUILTIN)
        kept = self.loader.read_team_manifest(team)
        self.assertEqual((kept.get("details") or {}).get("style"), "wheelchair")
        self.assertTrue(folder.is_dir())

    def test_shared_macrokit_inline_and_collapse(self):
        team = self.loader.normalize_team(("Baizhi", "Verina", "ShoreKeeper"))
        folder = self.loader.create_custom_team(team)
        template = (
            "from src.char.BaseChar import BaseChar\n"
            "from src.combat.MacroKit import MacroKit\n\n\n"
            "class {name}(MacroKit, BaseChar):\n    pass\n"
        )
        for name in team:
            (folder / f"{name}.py").write_text(template.format(name=name), encoding="utf-8")
        archive = self.loader.export_custom_team(
            team, Path(self.tmp) / "export_macro", "Macro_Team", "macro team", "tester", "1.0.0")
        with zipfile.ZipFile(archive) as zf:
            shared = zf.read("Baizhi.py").decode("utf-8")
        self.assertIn("coco-ww 分享时把", shared)
        self.assertNotIn("\nfrom src.combat.MacroKit import MacroKit", shared)
        info = self.loader.inspect_team_archive(archive)
        restored = info["codes"]["Baizhi"]
        self.assertIn("from src.combat.MacroKit import MacroKit", restored)
        self.assertNotIn("coco-ww 分享时把", restored)

    def test_import_stashes_previous_code_and_switches_variants(self):
        team = self.loader.normalize_team(("Anna", "Baizhi", "Verina"))
        folder = self.loader.create_custom_team(team)
        for name in team:
            (folder / f"{name}.py").write_text(_code_for(name, "A"), encoding="utf-8")
        archive_b = self._make_archive(Path(self.tmp) / "incoming", team, "B")
        info_b = self.loader.inspect_team_archive(archive_b)
        active_id, stashed = self.variants.import_archive_as_active(info_b)
        self.assertTrue(stashed)
        self.assertIn("variant B", (folder / "Anna.py").read_text(encoding="utf-8"))
        variants = self.variants.list_variants(team)
        self.assertEqual(len(variants), 2)
        self.assertTrue(variants[0]["active"])
        self.assertEqual(variants[0]["id"], active_id)
        stored_id = variants[1]["id"]
        # 换回原来那份：A 没被覆盖，B 自动收进存档
        self.variants.activate_variant(team, stored_id)
        self.assertIn("variant A", (folder / "Anna.py").read_text(encoding="utf-8"))
        variants = self.variants.list_variants(team)
        self.assertEqual(variants[0]["id"], stored_id)
        self.assertEqual({item["id"] for item in variants}, {stored_id, active_id})
        # 删除非生效存档（B），再删队并 forget_active
        self.variants.delete_variant(team, active_id)
        self.assertEqual([item["id"] for item in self.variants.list_variants(team)], [stored_id])
        self.loader.delete_custom_team(team)
        self.variants.forget_active(team)
        state = Path(self.tmp) / "custom_team_variants" / self.loader.get_team_key(team) / "state.json"
        self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {})

    def test_export_dialog_collects_details(self):
        team = self.loader.normalize_team(("Anna", "Linnai", "Mornye"))
        parent = self._parent()
        dialog = self.WT.ExportTeamDialog(team, {"name": "Team_Anna", "author": "tester", "version": "1.0.0"}, parent)
        self.addCleanup(dialog.deleteLater)
        dialog.scene_buttons["matrix"].setChecked(True)
        dialog.scene_buttons["tower"].setChecked(True)
        dialog.style_buttons["advanced"].setChecked(True)
        dialog.any_slot_check.setChecked(True)
        cards = {card.class_name: card for card in dialog.cards}
        # 一张卡：专武 + 精炼 + 共效
        row2 = cards["Linnai"]
        row2.chain_combo.setCurrentIndex(row2.chain_combo.findData(2))
        row2.weapon_combo.setCurrentIndex(row2.weapon_combo.findData("signature"))
        row2.refine_combo.setCurrentIndex(row2.refine_combo.findData(3))
        row2.er_combo.setEditText("130")
        self.assertFalse(row2.refine_combo.isHidden())
        self.assertTrue(row2.weapon_name_edit.isHidden())
        # 另一张：其他武器 + 武器名 + 精炼 + 共效
        row3 = cards["Mornye"]
        row3.chain_combo.setCurrentIndex(row3.chain_combo.findData(1))
        row3.weapon_combo.setCurrentIndex(row3.weapon_combo.findData("other"))
        row3.weapon_name_edit.setText("奇幻变奏")
        row3.refine_combo.setCurrentIndex(row3.refine_combo.findData(5))
        row3.er_combo.setEditText("125")
        self.assertFalse(row3.weapon_name_edit.isHidden())
        row1 = cards["Anna"]
        row1.chain_combo.setCurrentIndex(row1.chain_combo.findData(0))
        row1.weapon_combo.setCurrentIndex(row1.weapon_combo.findData("any"))
        row1.er_combo.setEditText("260")
        dialog.notes_edit.setPlainText("first line\nnote")
        self.assertTrue(dialog.validate())
        values = dialog.values()
        details = values["details"]
        self.assertEqual(values["name"], "Team_Anna")
        self.assertEqual(values["author"], "tester")
        self.assertEqual(details["style"], "advanced")
        self.assertEqual(details["scenes"], ["matrix", "tower"])
        self.assertTrue(details["any_slot"])
        by_char = {m["char"]: m for m in details["members"]}
        self.assertEqual(by_char["Linnai"]["weapon"], "signature")
        self.assertEqual(by_char["Linnai"]["refine"], 3)
        self.assertEqual(by_char["Linnai"]["er"], 130)
        self.assertEqual(by_char["Mornye"]["weapon"], "other")
        self.assertEqual(by_char["Mornye"]["weapon_name"], "奇幻变奏")
        self.assertEqual(by_char["Mornye"]["refine"], 5)
        self.assertEqual(by_char["Anna"]["chain"], 0)
        self.assertIn("first line", values["description"])
        self.assertIn("Rotation type: Advanced", values["description"])
        # 整个正文在整页滚动区里，弹窗不超出窗口
        dialog._fit()
        self.assertIsNotNone(dialog._body_scroll)
        self.assertLessEqual(dialog.panel.height(), parent.height() - 48)
        # 导出的配置卡片带头像（和上游导出窗口一样的卡片式）
        self.assertTrue(all(card.head.pixmap() is not None for card in dialog.cards))
        # 「通用」和具体场景不同时选；定位四选一
        dialog.scene_buttons["general"].setChecked(True)
        self.assertFalse(dialog.scene_buttons["matrix"].isChecked())
        self.assertFalse(dialog.scene_buttons["tower"].isChecked())
        dialog.style_buttons["wheelchair"].setChecked(True)
        self.assertFalse(dialog.style_buttons["advanced"].isChecked())

    def test_workshop_dialog_columns_and_filters(self):
        team = ["Anna", "Linnai", "Mornye"]
        code_details = self.details.clean_details({
            "scenes": ["matrix", "tower"], "style": "wheelchair", "any_slot": True,
            "members": [
                {"char": "Anna", "chain": 2, "weapon": "signature", "refine": 1, "er": 260},
                {"char": "Linnai", "chain": 0, "weapon": "signature", "refine": 1, "er": 130},
                {"char": "Mornye", "chain": 6, "weapon": "signature", "refine": 1, "er": 125},
            ],
            "notes": "desc line",
        }, team, need_style=True)
        display_members = [self.loader.get_english_char_name(name) for name in team]
        code = {
            "name": "T", "description": "desc line", "author": "a", "version": "1.0.0",
            "members": display_members, "team": ", ".join(display_members),
            "style": "wheelchair", "scenes": ["matrix", "tower"], "details": code_details,
        }
        old = {
            "name": "Old", "description": "old desc", "author": "c", "version": "1.0.0",
            "members": ["Baizhi", "ShoreKeeper", "Verina"], "team": "Baizhi, ShoreKeeper, Verina",
        }
        dialog = self.WT.WorkshopDialog([code, old], parent=self._parent())
        self.addCleanup(dialog.deleteLater)
        WT = self.WT
        # 上游 8 列: 队伍 / 场景 / 定位 / 描述 / 作者 / 版本 / 修改时间 / 操作
        self.assertEqual(dialog.table.columnCount(), 8)
        self.assertEqual(dialog.table.item(0, 1).text(),
                         WT.translate_ui(WT.SCENE_TEXT["matrix"]) + "/" + WT.translate_ui(WT.SCENE_TEXT["tower"]))
        self.assertEqual(dialog.table.item(0, 2).text(), WT.translate_ui(WT.STYLE_TEXT["wheelchair"]))
        self.assertEqual(dialog.table.item(0, 3).text(), "desc line")
        self.assertEqual(dialog.table.item(1, 1).text(), "—")
        self.assertEqual(dialog.table.item(1, 2).text(), "—")
        # 搜索：定位/场景词也能搜（「wheelchair」「轮椅」都认），无结果时空
        dialog.search_edit.setText("wheelchair")
        self.assertEqual(dialog.table.rowCount(), 1)
        self.assertEqual(dialog.table.item(0, 3).text(), "desc line")
        dialog.search_edit.setText("轮椅")
        self.assertEqual(dialog.table.rowCount(), 1)
        dialog.search_edit.setText("nothing-like-this")
        self.assertEqual(dialog.table.rowCount(), 0)
        dialog.search_edit.setText("")
        self.assertEqual(dialog.table.rowCount(), 2)
        # 场景筛选（含「未标注」）
        dialog.scene_filter_combo.setCurrentIndex(dialog.scene_filter_combo.findData("matrix"))
        self.assertEqual(dialog.table.rowCount(), 1)
        self.assertEqual(dialog.table.item(0, 3).text(), "desc line")
        dialog.scene_filter_combo.setCurrentIndex(dialog.scene_filter_combo.findData("farm4c"))
        self.assertEqual(dialog.table.rowCount(), 0)
        dialog.scene_filter_combo.setCurrentIndex(dialog.scene_filter_combo.findData(WT.WORKSHOP_UNTAGGED))
        self.assertEqual(dialog.table.rowCount(), 1)
        self.assertEqual(dialog.table.item(0, 3).text(), "old desc")
        dialog.scene_filter_combo.setCurrentIndex(0)
        self.assertEqual(dialog.table.rowCount(), 2)
        # 只看当前队伍: 有这支队伍的工坊代码时默认勾上并只列它
        same = self.WT.WorkshopDialog([code, old], parent=self._parent(), team=team)
        self.addCleanup(same.deleteLater)
        self.assertIsNotNone(same.team_only_check)
        self.assertTrue(same.team_only_check.isChecked())
        self.assertEqual(same.table.rowCount(), 1)
        self.assertTrue(same.team_only_check.text().endswith("(1)"))
        same.team_only_check.setChecked(False)
        self.assertEqual(same.table.rowCount(), 2)

    def test_details_dialogs_are_capped_and_not_duplicated(self):
        team = ("Anna", "Linnai", "Mornye")
        notes = "第一行介绍\n" + "很长的说明文字，测试滚动。" * 30
        details = self.details.clean_details({
            "scenes": ["matrix"], "style": "wheelchair", "any_slot": True,
            "members": [
                {"char": "Anna", "chain": 2, "weapon": "signature", "refine": 1, "er": 260},
                {"char": "Linnai", "chain": 0, "weapon": "signature", "refine": 1, "er": 130},
                {"char": "Mornye", "chain": 6, "weapon": "signature", "refine": 1, "er": 125},
            ],
            "notes": notes,
        }, team, need_style=True)
        description = self.details.compose_description(details, lambda text: text, lambda member: member["char"])
        manifest = {"name": "T", "description": description, "author": "me", "version": "1.0.0",
                    "team": "Anna, Lynae, Mornye", "details": details}
        parent = self._parent()
        for dialog_cls in (self.WT.ImportTeamDialog, self.WT.TeamInfoDialog):
            dialog = dialog_cls(manifest, "安娜, 莉奈, 莫宁", parent)
            self.addCleanup(dialog.deleteLater)
            dialog._fit()
            # 卡不再套内层小滚动框，整个正文都在整页滚动区里
            self.assertIsNotNone(dialog._body_scroll)
            self.assertIsNone(dialog.description_text)
            self.assertLessEqual(dialog.panel.height(), parent.height() - 48, dialog_cls.__name__)
        old_manifest = {"name": "Old", "description": "line\n" * 40, "author": "me",
                        "version": "1.0.0", "team": "Anna, Lynae, Mornye"}
        old_dialog = self.WT.ImportTeamDialog(old_manifest, "x", parent)
        self.addCleanup(old_dialog.deleteLater)
        old_dialog._fit()
        self.assertIsNotNone(old_dialog.description_text)
        self.assertLessEqual(old_dialog.panel.height(), parent.height() - 48)

    def test_details_dialog_is_scrollable_and_fits_small_window(self):
        """双击工坊行的「配置详情」：内容再长、窗口再矮，弹窗也在屏幕内且能滚到底。"""
        team = ("Anna", "Linnai", "Mornye")
        notes = "第一行介绍\n" + "很长的说明文字，测试滚动。" * 60
        details = self.details.clean_details({
            "scenes": ["matrix"], "style": "wheelchair", "any_slot": True,
            "members": [
                {"char": "Anna", "chain": 2, "weapon": "signature", "refine": 1, "er": 260},
                {"char": "Linnai", "chain": 0, "weapon": "signature", "refine": 1, "er": 130},
                {"char": "Mornye", "chain": 6, "weapon": "signature", "refine": 1, "er": 125},
            ],
            "notes": notes,
        }, team, need_style=True)
        code = {
            "name": "很长的配置", "description": notes, "author": "me", "version": "1.0.0",
            "members": list(team), "team": "Anna, Lynae, Mornye", "details": details,
        }
        parent = self._parent()
        parent.resize(1100, 620)
        dialog = self.WT.WorkshopDialog([code], parent=parent)
        self.addCleanup(dialog.deleteLater)
        details_dialog = dialog._build_details_dialog(code, parent)
        self.addCleanup(details_dialog.deleteLater)
        details_dialog._fit()
        details_dialog.show()
        self.app.processEvents()
        scroll = details_dialog._body_scroll
        self.assertIsNotNone(scroll)
        # 面板整体在窗口内（上下各留 24px 边距），底部按钮可点
        panel = details_dialog.panel
        self.assertGreaterEqual(panel.y(), 24)
        self.assertLessEqual(panel.y() + panel.height(), parent.height() - 24 + 1)
        self.assertLessEqual(panel.height(), parent.height() - 48)
        # 正文比视口高 → 有滚动条，能滚到最底部看到「描述」框
        self.assertGreater(scroll.verticalScrollBar().maximum(), 0)
        scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
        self.app.processEvents()
        # 窗口再变矮：_fit 重新限高，仍然不越界
        parent.resize(1100, 480)
        self.app.processEvents()
        details_dialog._fit()
        self.assertLessEqual(panel.height(), parent.height() - 48)
        self.assertGreaterEqual(panel.y(), 24)
        self.assertLessEqual(panel.y() + panel.height(), parent.height() - 24 + 1)

    def test_all_workshop_dialogs_fit_window(self):
        """各类内容弹窗在 1280x720 小窗口下不超出窗口（不会再出现截断）。"""
        parent = self._parent()
        parent.resize(1280, 720)
        team = ("Anna", "Linnai", "Mornye")
        long_details = self.details.clean_details({
            "scenes": ["matrix"], "style": "advanced", "any_slot": True,
            "members": [
                {"char": "Anna", "chain": 0, "weapon": "any", "refine": 1},
                {"char": "Linnai", "chain": 2, "weapon": "signature", "refine": 1},
                {"char": "Mornye", "chain": 0, "weapon": "other", "refine": 5, "weapon_name": "奇幻变奏"},
            ],
            "notes": "说明" * 200,
        }, team, need_style=True)
        manifest = {"name": "T", "description": "说明" * 200, "author": "me", "version": "1.0.0",
                    "team": "Anna, Lynae, Mornye", "details": long_details}
        dialogs = [
            self.WT.ImportTeamDialog(manifest, "安娜, 莉奈, 莫宁", parent),
            self.WT.TeamInfoDialog(manifest, "安娜, 莉奈, 莫宁", parent),
            self.WT.ExportTeamDialog(team, {"name": "Team_Anna"}, parent),
        ]
        for dialog in dialogs:
            self.addCleanup(dialog.deleteLater)
            dialog._fit()
            self.assertLessEqual(dialog.panel.height(), parent.height() - 48, type(dialog).__name__)
            self.assertLessEqual(dialog.panel.y() + dialog.panel.height(), parent.height() - 24 + 1,
                                 type(dialog).__name__)


    def test_team_list_rows_grouped_by_main_c_with_avatars(self):
        from PySide6.QtCore import Qt
        WT = self.WT
        loader = self.loader
        team_a = loader.normalize_team(("Aemeath", "Linnai", "Mornye"))
        team_b = loader.normalize_team(("Aemeath", "ShoreKeeper", "Verina"))
        team_c = loader.normalize_team(("Augusta", "Baizhi", "Verina"))
        for team in (team_a, team_b, team_c):
            loader.create_custom_team(team)
            self.addCleanup(self.variants.forget_active, team)
            self.addCleanup(loader.delete_custom_team, team)
        # 给 Augusta 队配轮椅定位+矩阵场景（搜定位/场景用）
        details = self.details.clean_details({
            "scenes": ["matrix"], "style": "wheelchair", "any_slot": True,
            "members": [
                {"char": "Augusta", "chain": 0, "weapon": "any", "refine": 1},
                {"char": "Baizhi", "chain": 0, "weapon": "any", "refine": 1},
                {"char": "Verina", "chain": 0, "weapon": "any", "refine": 1},
            ],
            "notes": "测试",
        }, team_c, need_style=True)
        manifest = loader.read_team_manifest(team_c)
        manifest["details"] = details
        loader.write_team_manifest(team_c, manifest)
        # 主C排列: Aemeath / Augusta 是主C; 同主C的队挨在一起, Augusta 队另起一组
        self.assertEqual(WT.team_display_order(team_a, team_a)[0], "Aemeath")
        self.assertEqual(WT.team_display_order(team_c, team_c)[0], "Augusta")
        tab = WT.CharacterCodeTab()
        self.addCleanup(tab.deleteLater)
        tab.resize(1000, 640)
        tab.show()
        self.app.processEvents()
        tab._refresh_team_list()
        self.app.processEvents()
        items = [tab.team_list.item(i) for i in range(tab.team_list.count())]
        by_team = {tuple(item.data(Qt.UserRole)): row for row, item in enumerate(items)}
        # 我们建的三队都在, 同主C的两队相邻、另一主C的队在自己组的开头
        rows = [by_team[team_a], by_team[team_b], by_team[team_c]]
        self.assertLess(rows[0], rows[1])
        self.assertLess(rows[1], rows[2])
        self.assertEqual(items[rows[1]].data(WT.TEAM_ORDER_ROLE)[0], "Aemeath")
        self.assertEqual(items[rows[2]].data(WT.TEAM_ORDER_ROLE)[0], "Augusta")
        # 所有行都按主C分组排: 每行三个名字; 换主C的那一行上面才有分隔线
        previous_main = None
        for item in items:
            order = item.data(WT.TEAM_ORDER_ROLE)
            names = item.data(WT.TEAM_NAMES_ROLE)
            self.assertEqual(len(order), 3)
            self.assertEqual(len(names), 3)
            self.assertEqual(bool(item.data(WT.TEAM_GROUP_START_ROLE)), previous_main not in (None, order[0]))
            previous_main = order[0]
        # 委托能把行画出来(圆点+三个头像+名字; 头像缺图也不崩)
        pixmap = tab.team_list.grab()
        self.assertFalse(pixmap.isNull())

        # 搜索框: 空格/逗号分多个词都要命中; 定位/场景中英文都能搜
        def visible_teams():
            return [tuple(tab.team_list.item(i).data(Qt.UserRole)) for i in range(tab.team_list.count())
                    if not tab.team_list.item(i).isHidden()]

        def visible_group_starts_valid():
            previous = None
            for i in range(tab.team_list.count()):
                item = tab.team_list.item(i)
                if item.isHidden():
                    continue
                order = item.data(WT.TEAM_ORDER_ROLE)
                if bool(item.data(WT.TEAM_GROUP_START_ROLE)) != (previous not in (None, order[0])):
                    return False
                previous = order[0]
            return True

        tab.team_search_edit.setText("aemeath")
        shown = visible_teams()
        self.assertIn(team_a, shown)
        self.assertIn(team_b, shown)
        self.assertNotIn(team_c, shown)
        self.assertTrue(all("Aemeath" in team for team in shown))
        self.assertTrue(visible_group_starts_valid())
        tab.team_search_edit.setText("aemeath verina")
        self.assertEqual(visible_teams(), [team_b])
        self.assertTrue(visible_group_starts_valid())
        tab.team_search_edit.setText("augusta")
        self.assertEqual(visible_teams(), [team_c])
        tab.team_search_edit.setText("wheelchair augusta")
        self.assertEqual(visible_teams(), [team_c])
        tab.team_search_edit.setText("轮椅 矩阵 augusta")
        self.assertEqual(visible_teams(), [team_c])
        tab.team_search_edit.setText("")
        self.assertIn(team_a, visible_teams())
        self.assertIn(team_c, visible_teams())

    def test_workshop_table_shows_team_icons_and_detail_cards(self):
        team = ("Anna", "Linnai", "Mornye")
        notes = "第一行介绍\n" + "说明" * 30
        details = self.details.clean_details({
            "scenes": ["matrix"], "style": "advanced", "any_slot": True,
            "members": [
                {"char": "Anna", "chain": 2, "weapon": "signature", "refine": 1, "er": 260},
                {"char": "Linnai", "chain": 0, "weapon": "signature", "refine": 1, "er": 130},
                {"char": "Mornye", "chain": 6, "weapon": "signature", "refine": 1, "er": 125},
            ],
            "notes": notes,
        }, team, need_style=True)
        description = self.details.compose_description(details, lambda text: text, lambda member: member["char"])
        code = {"name": "T", "description": description, "author": "a", "version": "1.0.0",
                "members": list(team), "team": "Anna, Linnai, Mornye", "details": details}
        parent = self._parent()
        dialog = self.WT.WorkshopDialog([code], parent=parent)
        self.addCleanup(dialog.deleteLater)
        icon = dialog.table.item(0, 0).icon()
        self.assertFalse(icon.isNull())
        self.assertIsNotNone(dialog.table.item(0, 1).text())
        # 悬停: 有配置的条目显示配置卡片(含场景/共效/说明)
        tip = dialog.table.item(0, 0).toolTip()
        self.assertIn("<table", tip)
        self.assertIn("Scene", tip)
        self.assertIn("ER ", tip)
        self.assertIn("说明", tip)
        # 没有配置的旧条目: 悬停仍是原文
        old = {"name": "Old", "description": "旧说明文字", "author": "b", "version": "1.0.0",
               "members": list(team), "team": "Anna, Linnai, Mornye"}
        dialog2 = self.WT.WorkshopDialog([old], parent=parent)
        self.addCleanup(dialog2.deleteLater)
        self.assertEqual(dialog2.table.item(0, 0).toolTip(), "旧说明文字")

    def test_char_feature_images_and_head_fallback(self):
        from unittest import mock
        WT = self.WT
        base = Path("assets")
        # 上游 51 张特性参考图已放到宿主 assets/images（coco_annotations.json 引用的都在）
        self.assertEqual(len(list((base / "images").glob("*.png"))), 51)
        tab = WT.CharacterCodeTab()
        self.addCleanup(tab.deleteLater)
        self.assertTrue(tab.char_feature_index)
        self.assertIn("Augusta", tab.char_feature_index)
        feature = tab._get_char_feature_image("Augusta")
        self.assertIsNotNone(feature)
        self.assertFalse(feature.isNull())
        # 头像兜底：assets/char_heads/Anna.png 存在 → 52px 头像
        head = tab._get_char_head_image("Anna")
        self.assertIsNotNone(head)
        self.assertFalse(head.isNull())
        self.assertGreaterEqual(head.width(), 52)
        # _update_char_image 优先头像：没有特性参考图标签也能显示头像
        tab.show_char_feature_image = True
        tab.current_char_cls = "Anna"
        tab.char_label_by_cls = {}
        tab._update_char_image()
        self.assertFalse(tab.char_image_label.pixmap().isNull())
        # 既没头像也没特性图时不显示（不抛异常）
        tab.current_char_cls = "NoSuchChar"
        with mock.patch.object(tab, "_get_char_feature_image", return_value=None):
            tab._update_char_image()
        self.assertTrue(tab.char_image_label.pixmap().isNull())

if __name__ == "__main__":
    unittest.main()
