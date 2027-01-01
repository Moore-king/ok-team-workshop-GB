# ok-team-workshop-GB

OK-WW / OKWW-GB 的**队伍工坊插件**（社区配队浏览 / 一键导入 / 角色代码编辑 / 内置与导入切换）。
本仓库是 [Ryshcyn/ok-team-workshop](https://github.com/Ryshcyn/ok-team-workshop) 的延续分支，
针对 OKWW-GB 与数据源现状做了合并改造。

## 与上游的差别：数据源并集

原插件只读旧 ok-ww 配队仓库的社区快照（2026-11-08 后停更）。本分支改为**多源并集**：

| 优先级 | 数据源 | 状态 | 规模（2026-12-24 实测） |
|---|---|---|---|
| 主源 | [wk321425/coco-ww-char-code](https://github.com/wk321425/coco-ww-char-code) | **持续更新**（coco-ww 官方工坊数据源，GitHub Actions 随 PR 自动重建） | 60 队 / 91 码（2027-01-01 实测，含定位/场景/配置） |
| 备源 | [derek3411888/ok-ww-char-code](https://github.com/derek3411888/ok-ww-char-code) | 社区快照 | 54 队 / 82 码 |
| 备源 | [yamadafz/ok-ww-char-code](https://github.com/yamadafz/ok-ww-char-code) | 社区快照 | 同上（另一镜像） |

两源格式完全一致（同 CI 产物），按队伍 slug、代码文件名做**并集合并**：coco 的
新队伍实时进得来，快照里 4 个 coco 没有的队伍也不会丢。主源失败自动用备源，
全部失败才报错。数据在打开工坊时实时拉取（本地缓存 12 小时），上游新增队伍/配队会自动出现。
中国加速沿用 ghfast / gh-proxy / jsDelivr 候选展开。

## 安装（OK-WW / OKWW-GB v3.8.4+）

1. 到 [Releases](https://github.com/Moore-king/ok-team-workshop-GB/releases) 下载最新的
   `ok-team-workshop-<版本>.zip`；
2. **完全退出** OK-WW / OKWW-GB；
3. 解压到安装目录 `data\apps\ok-ww\working\ok_import\`（升级覆盖前建议备份旧目录）；
4. 确认目录结构为 `ok_import\ok_team_workshop\manifest.json`；
5. 启动程序，左侧出现「队伍工坊」即成功。OKWW-GB 发行包已内置本插件并随整包更新；
   独立安装的用户从本仓库 Releases 下载新版 zip 覆盖即可。

> OKWW-GB 的发行包已内置本插件，无需手动安装。

## 安全提醒

配队本质是 Python 代码：导入前在预览里检查内容，只导入信任的来源。导入的队伍与
代码数据保存在主程序配置目录，更新/卸载插件不会清除。

## 许可证

[AGPL-3.0](LICENSE.txt)。`WorkshopTab.py` 衍生自 ok-oldking/ok-wuthering-waves 的
`CharacterCodeTab.py`（经 Ryshcyn/ok-team-workshop），合并改造的说明见 NOTICE.md。
社区配队内容由各自作者维护。

## 相对原版 coco-ww 的改动记录

本插件界面/数据模型对照上游 `coco-ww`（v4.0.18）的 `src/gui/CharacterCodeTab.py` 与 `src/char/*` 对齐；
相对原版做了哪些插件化/GB 适配改动、`vendor/` 与上游的逐文件差异，见
[docs/对上游coco-ww的改动总账.md](docs/对上游coco-ww的改动总账.md)。

## 与 OKWW-GB / ok_coco_battle 的配合

- 队伍数据目录与 ok_coco_battle 插件共用（`configs/custom_teams*`）：工坊负责浏览/导入导出/
  编辑/切换内置导入代码；ok_coco_battle 的深塔/矩阵/海墟打本会读取同一份队伍代码。
- 两边加载器对 `src` / `coco_src` 导入写法、内置代码副本摘要的识别已对齐；工坊切换代码模式
  时会清理过期的 `builtin_copies`，不会让另一侧误判为自定义代码。
- **v1.2.8 起队伍代码只由 COCO 引擎加载**：OKWW-GB v4.0.1.13 起自动战斗 / 刷 4C / 深塔 / 矩阵 /
  海墟统一由 ok_coco_battle 的 coco 引擎任务执行，导入的队伍代码在 coco 任务里生效；工坊不再
  把队伍代码注入宿主 ok-ww 的原生战斗任务（接口不同，避免 `AttributeError` 与跑乱轴）。
- **v1.2.9 起导入前做 COCO 引擎预检**：导入队伍时先用 coco 引擎的加载器试加载 3 个角色代码
  （`src`→`coco_src` 改写 + 类名/`BaseChar` 继承校验），缺角色/缺模块/语法错等导入期问题当场
  列出并确认，不等开打才发现宏没生效；`ok_coco_battle` 未启用时跳过预检。
- **v1.3.0 起预检加静态属性检查**：导入前再用 AST 检查宏里 `self.<属性/方法>` 是否在类内或基类里
  存在，旧宏调用已改名/删除的基类成员（`AttributeError`）不用等实战才暴露；动态属性（`setattr`/
  `__dict__`/`__getattr__`）按已定义处理，只列出并确认，不阻断导入。
- **v1.3.1 起「队伍创意工坊」弹窗按设计宽度显示（1100 宽六列表格）**：修复弹窗被宿主动画/布局逻辑
  压回默认 440 宽、只剩 队伍/描述/作者 三列可见并出现横向滚动条的问题；导出/导入/队伍信息/配置详情
  弹窗同步保留各自宽度。
- **v1.4.0 起对齐 coco-ww v4.0.18 队伍数据模型**：内置加载器/`TeamDetails`/`TeamVariants`/`MacroKit`
  与上游同源（`vendor/`，宿主没有的模块由 `TeamCodeCompat` 装成 `src.char.*`）。工坊与 `ok_coco_battle`
  共用同一份 `configs/custom_teams` 与 `configs/custom_team_variants`（存档库）：
  - 导入把原代码先收进存档（可在编辑区上方「存档」下拉换回），删队清生效标记；
  - 导出可填队伍配置（场景/定位/三张角色卡/共效），写 `team.json` 的 `details` 并自动拼说明，
    与 coco-ww v4.0.18 代码页/自动矩阵的「定位选轴」同一格式；本队已有配置时预填；
  - 工坊列表新增「定位」列并显示场景，弹窗内可按定位/场景筛选，搜索支持定位/场景；详情/导入/队伍信息
    显示配置卡片；队伍工坊左侧队伍列表可搜索、有定位的队伍名后带「· 轮椅」等标记。
- **v1.4.0 rev6（2027-01-02）**：角色特性参考图补全——宿主 `assets/images/` 放上游 51 张参考图（`coco_annotations.json` 引用），`_update_char_image` 先取 `_get_char_head_image`（52px 游戏内头像）再退特性参考图。
  - 所有内容弹窗（配置详情/导入/队伍信息/导出/删除存档/建队）整个正文放在滚动区里，按窗口高度动态
    限高：内容再长也不会超出屏幕，下半截可滚动查看，确定/关闭按钮始终固定可见。
  - rev4 起队伍列表每行显示三个角色头像（主C头像大一号、主C名加粗），同一主C的队排在一起、换主C处画分隔线；搜索框支持空格分词，
    角色中英文名、定位（轮椅/进阶/椰果/海墟上半）、场景（矩阵/深塔/海墟/刷4C/通用）都能搜；工坊列表队伍列带头像、悬停显示配置卡片。
