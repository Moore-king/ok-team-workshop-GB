# NOTICE / 修改说明

本仓库 = Ryshcyn/ok-team-workshop 1.1.4（AGPL-3.0）的延续分支，外加 OKWW-GB 本地
补丁（WorkshopNet 镜像竞速 / 换仓库 / 缓存，见 LOCAL_PATCH.md 历史记录）。

相对 1.1.4 的合并改造（v1.2.0）：

1. `WorkshopTab.WORKSHOP_INDEX_URLS` 加入 wk321425/coco-ww-char-code（主源），
   保留 derek3411888 / yamadafz 快照（备源）；
2. `fetch_all_workshop_teams` 从"单索引取第一个成功"改为**多源并集合并**
   （按队伍 slug、代码文件名去重；同名代码优先 coco 主源 URL）；
3. 插件内自更新源指向 Moore-king/ok-team-workshop-GB；
4. manifest 版本 1.2.0。

衍生链：ok-oldking/ok-wuthering-waves `CharacterCodeTab.py` → Ryshcyn/ok-team-workshop
（WorkshopTab.py、TeamCodeCompat.py、vendor/CustomCharLoader.py，AGPL-3.0）→ 本仓库。
数据源仓库（coco-ww-char-code 及各快照）的内容归各自作者所有，不在本仓库内。
- v1.4.0（2027-01-01）起 `ok_team_workshop/vendor/` 下的 `CustomCharLoader.py`、`TeamDetails.py`、
  `TeamVariants.py`、`MacroKit.py`、`team_details_i18n.py`、`builtin_code_history.json` 取自
  [wk321425/coco-ww](https://github.com/wk321425/coco-ww) v4.0.18（AGPL-3.0，作者乐山 / wk321425）；
  `TeamDetails.py` 内联了宿主 ok-ww 没有的少量角色常量（四星名单/漂泊者形态/中文名），
  `CustomCharLoader.py` 改为指向同目录 `MacroKit.py`，其余为原样或按许可证保留说明的适配。
