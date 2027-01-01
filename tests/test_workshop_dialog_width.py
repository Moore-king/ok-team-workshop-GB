"""工坊对话框宽度回归（tests/ 不进插件包）。

2026-12-26 群友反馈「队伍工坊界面太窄」：宿主具体版本 Dialog._fit() 在 open() 时按 self._width
重设面板宽度；WorkshopDialog 之前只调 panel.setFixedWidth(1100)，被 _fit 重置回默认 440，
六列表格只剩三列可见带横向滚动条。修复：宽度经 Dialog.__init__(width=...) 传入。

v1.4.0：工坊列表加「定位」列（coco-ww v4.0.18 风格），6 列变 7 列，宽度断言同步改 7。

跑法（QT_QPA_PLATFORM=offscreen，PYTHONPATH 指向宿主 working + ok_coco_battle 插件）：
    cd OKWW-GB/ok-ww/data/apps/ok-ww/working
    PYTHONPATH="<...>/ok_coco_battle;<...>/ok-team-workshop-GB/tests;<working>" \
        QT_QPA_PLATFORM=offscreen <python> -m unittest test_workshop_dialog_width
"""
import importlib.util
import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]


def _load_workshop_tab():
    path = ROOT / "ok_team_workshop" / "WorkshopTab.py"
    spec = importlib.util.spec_from_file_location("ok_team_workshop_WorkshopTab_width", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class WorkshopDialogWidthTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        cls.WT = _load_workshop_tab()

    def _parent(self):
        from PySide6.QtWidgets import QWidget
        parent = QWidget()
        parent.resize(1920, 1080)
        parent.show()
        self.addCleanup(parent.deleteLater)
        return parent

    def _dialog(self, dialog):
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_workshop_dialog_stays_wide_after_open(self):
        from PySide6.QtWidgets import QWidget
        codes = [{
            "name": "T", "description": "d", "author": "a", "version": "1.0.0",
            "members": ["Anna", "Linnai", "Mornye"], "team": "安娜, 莉奈, 莫宁",
        }]
        dialog = self._dialog(self.WT.WorkshopDialog(codes, parent=self._parent()))
        dialog._fit()   # open() 先做的事：修复前这里会把面板宽度重置回 440
        self.assertEqual(dialog.panel.width(), 1100)
        self.assertEqual(dialog.table.columnCount(), 8)
        dialog.open()
        self.assertEqual(dialog.panel.width(), 1100)
        self.assertGreaterEqual(dialog.panel.height(), 560)

    def test_other_dialogs_keep_their_own_widths(self):
        parent = self._parent()
        export = self._dialog(self.WT.ExportTeamDialog(("Anna", "Linnai", "Mornye"), {}, parent))
        export._fit()
        self.assertEqual(export.panel.width(), 720)
        manifest = {"name": "n", "description": "d", "author": "a", "version": "1.0.0"}
        info = self._dialog(self.WT.TeamInfoDialog(manifest, ["安娜"], parent=parent))
        info._fit()
        self.assertEqual(info.panel.width(), 560)
        imported = self._dialog(self.WT.ImportTeamDialog(manifest, ["安娜"], parent=parent))
        imported._fit()
        self.assertEqual(imported.panel.width(), 560)

    def test_plain_translated_dialog_keeps_default_width(self):
        dialog = self._dialog(self.WT.TranslatedDialog(self._parent()))
        dialog._fit()
        self.assertEqual(dialog.panel.width(), 440)


if __name__ == "__main__":
    unittest.main()
