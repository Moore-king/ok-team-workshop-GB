# ok-team-workshop-GB 相对原版 coco-ww 的改动总账

> **上游基线**：`D:\automated software\coco-ww`（`wk321425/coco-ww`）**v4.0.18**，主要对照文件
> `src/gui/CharacterCodeTab.py`（2678 行）、`src/char/TeamDetails.py`、`src/char/CustomCharLoader.py`、
> `src/char/TeamVariants.py`、`src/char/builtin_code_history.json`、`src/combat/MacroKit.py`、
> `src/gui/team_details_i18n.py`、`src/char/Workshop.py`。
> **本插件版本**：**v1.4.0**（rev6 / 2027-01-02；维护者 2027-01-02 审核通过并发布，GitHub Release v1.4.0）。
> **配套文档**：本仓 `README.md` / `CHANGELOG.md` / `NOTICE.md`、`OKWW-GB/docs/OKWWGB-vs-upstream.md`
> （宿主相对 ok-ww）、`ok_coco_battle/docs/适配改动总账.md`（插件相对 coco-ww）、
> `OKWW-GB/docs/OKWWGB-vs-upstream.md` 与 `开发者工作流程.md` §15（三方交互）。
> 维护规则：每次对照原版 coco-ww 更新/改界面前先读本账；改完同步更新本账 + `CHANGELOG.md` + `README.md`；
> 只写有代码/测试证据的条目，不凭印象。

## 1. 文件映射（上游 coco-ww → 本插件）

| 上游文件 | 本插件位置 | 关系 |
|---|---|---|
| `src/gui/CharacterCodeTab.py` | `ok_team_workshop/WorkshopTab.py`（`CharacterCodeTab` 类，由 `manifest.json` `custom_tabs: [["WorkshopTab","CharacterCodeTab"]]` 注册） | 插件化独立页签版；界面/队伍逻辑按 v4.0.18 逐项对齐，另含 GB 适配与本地功能（§3） |
| `src/char/TeamDetails.py` | `vendor/TeamDetails.py` | 去掉 `src.endgame.characters` 导入 → 内联常量（`FOUR_STARS`/`ROVER`/`ROVER_FORM_ZH`/`ROVER_FORM_BY_TEAMMATE`/`ZH_NAMES`/`zh_name`，取值照上游 v4.0.18；`Elements` 取宿主 `src.char.BaseChar`） |
| `src/char/CustomCharLoader.py` | `vendor/CustomCharLoader.py` | 仅 `SHARED_TEAM_MODULES["src.combat.MacroKit"]` 改指向同目录 `vendor/MacroKit.py`（宿主没有 `src/combat/MacroKit.py`）；其余逐字 |
| `src/char/TeamVariants.py` | `vendor/TeamVariants.py` | **逐字同上游** |
| `src/combat/MacroKit.py` | `vendor/MacroKit.py` | **逐字同上游**（1521 行） |
| `src/gui/team_details_i18n.py` | `vendor/team_details_i18n.py` | **逐字同上游**（148 行，五语言词条） |
| `src/char/builtin_code_history.json` | `vendor/builtin_code_history.json` | 上游条目 + **OKWW-GB 宿主内置角色代码摘要 8 条**（工坊在 OKWW-GB 里新建/切内置队伍写出的副本来自宿主内置代码，coco 引擎靠这份摘要认作内置副本），只加不删 |
| `src/char/Workshop.py` | 不直接导入；网络/索引实现在 `ok_team_workshop/WorkshopNet.py` + `WorkshopTab.py`（`WORKSHOP_INDEX_URLS`/`workshop_team_urls`/`fetch_all_workshop_teams`/`fetch_workshop_codes`/`_merged_cache_read`/`_merged_cache_write`） | GB 版为三源并集 + 镜像/jsDelivr 候选 + 合并缓存（§3.1），与上游单源不同 |
| `assets/coco_annotations.json` + `assets/images/0..50.png`（51 张）+ `assets/char_heads/*.png`（121 张） | 不随插件包携带；由宿主 `OKWW-GB/.../working/assets/` 提供（插件按 cwd 读 `Path("assets")`） | rev6 起 51 张特性参考图已补进宿主；取不到时 `_get_char_head_image`/`_get_char_feature_image` 返回 None 不崩（§5） |

## 2. 插件新增文件（原版 coco-ww 没有）

| 文件 | 作用 |
|---|---|
| `manifest.json` | 插件清单：`file_name=ok_team_workshop`、`script_name=队伍工坊`、`version=1.4.0`、`custom_tabs=[["WorkshopTab","CharacterCodeTab"]]`（无任务） |
| `TeamCodeCompat.py` | 宿主兼容层：宿主 ok-ww 没有 `src.char.CustomCharLoader`/`TeamDetails`/`TeamVariants` → 按 `TeamDetails → CustomCharLoader → TeamVariants` 顺序把 `vendor/` 装成 `src.char.*`；`CharFactory` 挂 `apply_team_char_classes`；`ensure_load_hook` 默认不启用（v1.2.8 起不向宿主任务注入队伍代码，战斗统一由 `ok_coco_battle` 的 coco 引擎加载） |
| `TeamCodePrecheck.py` | 导入前预检：COCO 引擎干跑加载 3 个角色代码 + AST 静态属性检查（GB 独有，上游没有） |
| `WorkshopNet.py` | 多源/镜像/加速网络层（`_jsdelivr`/`expand`/`repo_variants`/`is_allowed`/`_origin_index`/`_richness`/`_cache_path`…） |
| `WorkshopExtras.py` | 工坊页自更新按钮（发布源 `Moore-king/ok-team-workshop-GB`，下载后把 `# >>> ok-workshop compatibility` / `# >>> ok-workshop extras` 两段本地块合并进新版 `WorkshopTab.py` 并交给宿主 staging；`_install_workshop_extras()` 在文件尾部安装） |
| `README.md` / `NOTICE.md` / `LICENSE.txt` | 使用说明、来源与修改说明、AGPL-3.0 许可证 |
| `docs/对上游coco-ww的改动总账.md`（仓库根 `docs/`，不进包） | 本文件 |
| `tests/`（不进包） | `test_team_precheck.py` 18 项、`test_workshop_dialog_width.py` 3 项、`test_workshop_coco_ww418.py` 12 项 → 共 **33 项** |

## 3. `WorkshopTab.py` 相对 `CharacterCodeTab.py` 的改动

### 3.1 插件化与宿主适配（GB 固定差异）
- **独立插件页签**：`CharacterCodeTab(CustomTab)` 仍保留上游类名供宿主按 `custom_tabs` 找；页面标题「队伍工坊」、图标/`name()` 按宿主页签体系；不依赖 coco 主程序其它页签。
- **兼容层调用**：文件头 `# >>> ok-workshop compatibility` 段加载 `TeamCodeCompat.install(hooks=False)`；`load_sibling('WorkshopExtras')` 安装自更新按钮。
- **数据源并集（GB 原有多源）**：主源 `wk321425/coco-ww-char-code`（随上游持续更新，含定位/场景/配置）+ `derek3411888/ok-ww-char-code` + `yamadafz/ok-ww-char-code` 快照，按 slug/代码文件名并集合并；主源失败自动退备源；镜像（`ghfast.top`/`gh-proxy.com`）+ jsDelivr 候选；本地合并缓存 12 小时（`_merged_cache_read`/`_merged_cache_write`）。
- **网络层**：`WorkshopNet`（host 白名单、仓库变体、`_origin_index`、缓存路径）；上游 `src/char/Workshop.py` 的抓取/解析不直接导入。
- **导入前预检（GB 独有）**：`TeamCodePrecheck` 干跑 + AST 检查，在导入确认前把缺角色/语法/不存在的 `self.属性` 列出；`ok_coco_battle` 未启用时跳过。
- **保留的 GB 交互小项**：保留「问 AI」模板复制（`_copy_ask_ai_template`）、`_DialogBodyScroll` 整页滚动与 `TranslatedDialog(scroll_body=True)`（弹窗按窗口高度动态限高，修「内容太长看不到下面」）、后台线程任务（`_run_in_background`/`background_done`/`_set_workshop_busy`）。
- **存档库**：使用上游 `TeamVariants`（`import_archive_as_active`/`activate_variant`/`delete_variant`/`forget_active`）；删除存档对话框 `VariantDeleteDialog`；导出草稿 `load_export_drafts`/`save_export_draft`/`_export_prefill`。

### 3.2 已按上游 v4.0.18 对齐的界面/功能（rev2–rev6）
- **队伍列表**：`TeamListDelegate` 画状态圆点 + 三头像（主C大一号）+ 主C粗体/队友小字 + 换主C分隔线；`team_display_order`/`team_list_rows` 按主C分组拼音排序；`team_matches_search` 空格/逗号多词搜索（角色中英文名 + 定位/场景中英文）；`team_dot_state`/`team_state_tooltip`；`resolve_class_name`（工坊索引英文显示名 → 角色类名）。
- **工坊列表弹窗 `WorkshopDialog`**：8 列（队伍[三头像]/场景/定位/描述/作者/版本/修改时间/操作）；筛选行＝搜索 +「只看当前队伍(N)」+ 角色 + 场景（含「未标注」/「通用」通配）+ 数量；悬停显示带头像的配置卡片 `details_card_text`（`coco_annotations`/头像取宿主 assets）。
- **导出队伍 `ExportTeamDialog`**：名称/作者/版本一行；三张 `MemberCard`（号位下拉、52px 头像、漂泊者形态按钮、命座/武器+精炼/共效下拉、武器名，换号位对调）；场景/定位互斥小按钮；说明 +「预览」；`_export_prefill`（上次草稿 > 本地 team.json > 工坊同份 > 旧说明解析；版本 +0.0.1；角色库补命座）并写 `team.json` 的 `details`。
- **配置详情/导入/队伍信息**：带头像配置卡片（`details_card_label`/`_add_details_card`）；有配置卡时不再重复显示说明框；`TeamInfoDialog(..., details=)` 本地无配置时用工坊同份缓存 `_manifest_details` 补卡片；`_build_details_dialog` 可单测。
- **主页**：左栏 6 按钮 3×2 等宽网格；顶部一行＝角色下拉 +「存档」下拉 + 删存档 +「拉取同队」+ 队伍说明；搜索占位照上游；后台拉取/导入/打开工坊显示 连接中…/下载中…。
- **角色特性图（rev6）**：`_update_char_image` 先 `_get_char_head_image`（`assets/char_heads/<类名>.png`，52px 头像），无头像再 `_get_char_feature_image`（`coco_annotations.json` 裁 48px 特性参考图）；`_load_char_feature_index` 读 `assets/coco_annotations.json`；`showEvent` 触发 `_update_char_image`。
- **弹窗**：`TranslatedDialog` 继承上游同名类，加 `scroll_body=True` 整页滚动 + `_fit()` 按窗口高度动态限高（GB 扩展，见 §3.1）；`run_dialog`/`show_info_bar`/`confirmation_dialog` 同名兼容包装。

### 3.3 与上游函数级对照结论（2027-01-02）
- 上游 `CharacterCodeTab` 107 个方法，除 `_get_char_head_image`（rev6 已补）外全部有对应实现（含同名或 GB 合并版）；
- 本插件多出的方法为 GB 固定差异：`_install_body_scroll`/`_fit`/`minimumSizeHint`、`_team_strip`/`_team_icon_from_classes`、`fetch_one`、`_apply_team_filter` 相关、`_workshop_download_urls`/`_download_workshop_info`/`_precheck_team_archive`/`_build_details_dialog`/`_manifest_details`/`_team_search_extras`/`_copy_ask_ai_template`/`hideEvent` 等。

## 4. `vendor/` 逐文件差异（对照上游 v4.0.18）

| 文件 | 行数（上游 / vendor） | 差异 |
|---|---|---|
| `TeamDetails.py` | 557 / 591 | 删 `from src.endgame.characters import ...` → 内联 `FOUR_STARS`、`ROVER`、`ROVER_FORM_ZH`、`ROVER_FORM_BY_TEAMMATE`、`ZH_NAMES` + `zh_name()`；`from src.char.BaseChar import Elements`；`Elements` 文本照上游常量表 |
| `CustomCharLoader.py` | 1229 / 1231 | `SHARED_TEAM_MODULES` 的 `src.combat.MacroKit` 指 `vendor/MacroKit.py`（+2 行注释）；其余逐字 |
| `TeamVariants.py` | 297 / 297 | 逐字同上游 |
| `MacroKit.py` | 1521 / 1521 | 逐字同上游 |
| `team_details_i18n.py` | 148 / 148 | 逐字同上游 |
| `builtin_code_history.json` | 126 / 134 | 上游全部条目 + 宿主 OKWW-GB 内置角色代码摘要 8 条（`note` 注明来源；只加不删） |

`TeamCodeCompat.LOADER_REQUIRED` 额外校验 v4.0.18 新 API（`read_folder_char_code`、`inline_shared_modules`、`collapse_shared_modules`、`export_custom_team`、`team_runs_custom_code`），宿主旧内置副本会被拒装。

## 5. 资源依赖（不随插件包）

- **角色头像** 121 张（`assets/char_heads/`，含 `circles/`、`cards/` 实拍卡面）与 **特性参考图** 51 张（`assets/images/`）+ `assets/coco_annotations.json`：均放在宿主 `working/assets/`（`OKWW-GB` 发行包携带，`.gitignore` 里 char_heads 靠 `git add -f`）。单独安装工坊插件到无这些图的宿主时：列表头像为空、特性图不显示，但不报错（返回 None）。
- 工坊按当前工作目录相对路径 `Path("assets")` 读取，与 `ok_coco_battle`、宿主 `CharacterCodeTab` 同源。

## 6. 测试与验证

- `tests/test_team_precheck.py` 18 项（预检干跑/AST 静态检查规则）
- `tests/test_workshop_dialog_width.py` 3 项（工坊弹窗 8 列/宽 1100，导出 720）
- `tests/test_workshop_coco_ww418.py` 12 项：vendor 同上游 API、带 details 导出/模式切换、MacroKit 内联/折叠、导入存档/切换/删除、导出对话框收配置、工坊弹窗 8 列/筛选、弹窗高度与不重复、滚动与小窗口、全部弹窗适配、队伍列表按主C分组/头像/搜索、工坊表格图标与详情卡、51 张特性图/头像兜底
- 合计 **33 项**；运行命令见 `开发者工作流程.md` §14（在 `OKWW-GB/.../working` 下以 `PYTHONPATH` 指向插件 tests 执行）；不进插件包。
- 三方联动回归：`OKWW-GB/tools/tests/e2e_isolated_host.py`（真实宿主加载工坊页签）、以及工作流程 §15 检查项。

## 7. 维护提醒

1. 对照原版 coco-ww 更新时按本账 §1 逐文件比对 `src/gui/CharacterCodeTab.py`、`src/char/{TeamDetails,CustomCharLoader,TeamVariants}.py`、`src/char/builtin_code_history.json`、`src/combat/MacroKit.py`、`src/gui/team_details_i18n.py`、`src/char/Workshop.py`；
2. `vendor/` 更新后保持 §4 三处本地差异（TeamDetails 内联常量、CustomCharLoader 的 MacroKit 路径、builtin_code_history 的宿主摘要），并跑 `test_workshop_coco_ww418.py` 的 `test_vendored_modules_match_coco_ww_418`；
3. 改界面/交互后同步更新本账 §3、`README.md`、`CHANGELOG.md`、`ok_team_workshop/NOTICE.md`（若来源/许可见证变化）与 `开发者工作流程.md` §13；
4. 工坊包在 `ok-team-workshop-GB/ok_team_workshop/`；本账在仓库根 `docs/`，不进包。
