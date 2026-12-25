"""工坊导入前 COCO 引擎预检单测（tests/ 不进插件包）。

跑法（宿主内置 python，PYTHONPATH 指向 ok_coco_battle 插件目录让 coco_src 可导入）：
    cd OKWW-GB/ok-ww/data/apps/ok-ww/working
    PYTHONPATH="<...>/ok_coco_battle;<...>/ok-team-workshop-GB/tests;<...>/working" \
        QT_QPA_PLATFORM=offscreen <python> -m unittest test_team_precheck
"""
import importlib.util
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def _load_precheck():
    path = ROOT / "ok_team_workshop" / "TeamCodePrecheck.py"
    spec = importlib.util.spec_from_file_location("ok_team_workshop_teamcodeprecheck", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GOOD_ANNA = "from src.char.BaseChar import BaseChar\n\n\nclass Anna(BaseChar):\n    pass\n"


class TeamCodePrecheckTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        import coco_src.char.CharFactory  # noqa: F401  coco 引擎命名空间进 sys.modules
        cls.precheck = _load_precheck()

    def test_good_code_passes(self):
        result = self.precheck.check_codes({"Anna": GOOD_ANNA}, ["Anna"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["engine"], "coco_src")
        self.assertEqual(result["issues"], [])

    def test_syntax_error_is_reported(self):
        result = self.precheck.check_codes({"Anna": "class Anna(BaseChar)\n    pass\n"}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        name, message = result["issues"][0]
        self.assertEqual(name, "Anna")
        self.assertIn("SyntaxError", message)

    def test_class_name_mismatch_is_reported(self):
        code = "from src.char.BaseChar import BaseChar\n\n\nclass NotAnna(BaseChar):\n    pass\n"
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        self.assertIn("must define class Anna", result["issues"][0][1])

    def test_wrong_base_class_is_reported(self):
        result = self.precheck.check_codes({"Anna": "class Anna(object):\n    pass\n"}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        self.assertIn("must inherit BaseChar", result["issues"][0][1])

    def test_missing_coco_module_is_reported(self):
        code = ("from src.char.NotARealChar import NotARealChar\n\n\n"
                "class Anna(NotARealChar):\n    pass\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        self.assertIn("NotARealChar", result["issues"][0][1])

    def test_unknown_role_is_reported(self):
        result = self.precheck.check_codes({"Nobody": GOOD_ANNA}, ["Nobody"])
        self.assertEqual(result["status"], "issues")
        self.assertIn("COCO 引擎没有角色 Nobody", result["issues"][0][1])

    def test_empty_code_is_reported(self):
        result = self.precheck.check_codes({"Anna": "   "}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        self.assertIn("缺少该角色的代码", result["issues"][0][1])

    def test_reports_every_broken_member_and_ignores_good_one(self):
        codes = {
            "Anna": GOOD_ANNA,
            "Mornye": "from src.char.BaseChar import BaseChar\n\n\nclass Mornye(:\n    pass\n",
            "Nobody": GOOD_ANNA,
        }
        result = self.precheck.check_codes(codes, ["Anna", "Mornye", "Nobody"])
        self.assertEqual(result["status"], "issues")
        self.assertEqual(sorted(name for name, _ in result["issues"]), ["Mornye", "Nobody"])

    def test_skips_when_coco_engine_not_loaded(self):
        with mock.patch.object(self.precheck, "_engine", return_value=None):
            result = self.precheck.check_codes({"Anna": GOOD_ANNA}, ["Anna"])
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["issues"], [])
        self.assertIn("ok_coco_battle", result["reason"])

    def test_class_names_default_to_code_keys(self):
        result = self.precheck.check_codes({"Anna": GOOD_ANNA})
        self.assertEqual(result["status"], "ok")


    def test_undefined_self_attribute_is_reported(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    def do_perform(self):\n"
                "        self.ember_ready()\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        self.assertEqual(result["issues"][0][0], "Anna")
        message = result["issues"][0][1]
        self.assertIn("静态检查", message)
        self.assertIn("self.ember_ready", message)
        self.assertIn("第 6 行", message)

    def test_defined_self_attributes_and_base_helpers_pass(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    LIMIT = 3\n"
                "    def __init__(self, *args, **kwargs):\n"
                "        super().__init__(*args, **kwargs)\n"
                "        self.counter = 0\n"
                "    def handle(self):\n"
                "        return self.counter\n"
                "    def do_perform(self):\n"
                "        self.counter = self.LIMIT\n"
                "        self.task.next_frame()\n"
                "        self.click_resonance()\n"
                "        value = self.handle()\n"
                "        return value\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "ok", result["issues"])

    def test_dynamic_attributes_are_not_flagged(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    def do_perform(self):\n"
                "        setattr(self, 'late_attr', 1)\n"
                "        self.__dict__['other_attr'] = 2\n"
                "        self.__dict__.update({'third_attr': 3})\n"
                "        return self.late_attr + self.other_attr + self.third_attr\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "ok", result["issues"])

    def test_class_with_getattr_skips_static_check(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    def __getattr__(self, name):\n"
                "        raise AttributeError(name)\n"
                "    def do_perform(self):\n"
                "        return self.whatever\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "ok", result["issues"])

    def test_missing_helper_in_custom_class_is_reported(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    def do_perform(self):\n"
                "        self._no_such_helper()\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "issues")
        self.assertIn("self._no_such_helper", result["issues"][0][1])

    def test_property_and_base_instance_attributes_pass(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    @property\n"
                "    def ready(self):\n"
                "        return bool(self.task)\n"
                "    def do_perform(self):\n"
                "        if self.ready:\n"
                "            self.sleep(0.1)\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        self.assertEqual(result["status"], "ok", result["issues"])

    def test_static_issues_deduplicated_by_attribute(self):
        code = ("from src.char.BaseChar import BaseChar\n\n\n"
                "class Anna(BaseChar):\n"
                "    def do_perform(self):\n"
                "        self.missing_one()\n"
                "        self.missing_one()\n"
                "        self.missing_two()\n")
        result = self.precheck.check_codes({"Anna": code}, ["Anna"])
        messages = [message for _, message in result["issues"]]
        self.assertEqual(len(messages), 2)
        self.assertEqual(sum("self.missing_one" in m for m in messages), 1)
        self.assertEqual(sum("self.missing_two" in m for m in messages), 1)

    def test_static_check_failure_does_not_block_import(self):
        with mock.patch.object(self.precheck, "static_self_attribute_issues", side_effect=RuntimeError("boom")):
            result = self.precheck.check_codes({"Anna": GOOD_ANNA}, ["Anna"])
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["issues"], [])
        self.assertIn("boom", result.get("static_error", ""))


if __name__ == "__main__":
    unittest.main()
