# 开发与维护

[返回首页](../README.md)

本指南面向修改脚本、前端和投稿自动化的开发者与维护者。分享译本使用 [贡献指南](CONTRIBUTING.md)；客户端读取数据使用 [接入指南](integration.md)。

## 环境与验证入口

CI 使用 Python 3.13 和 Node.js 24。数据校验与静态网站构建使用 Python 标准库，不需要 npm 依赖。仅在本地执行会清理旧仓库文件的维护操作时，Windows 需要 `pywin32`，Linux 需要可用的 `gio trash`；无法回收时应保留文件，并根据错误中的具体路径处理。

在仓库根目录运行：

```bash
python -m compileall -q workflow-scripts
python workflow-scripts/check_repository.py
```

仓库检查覆盖 Catalog、实际 BIN/JSON、语言与成就元数据、派生 JSON 和统计图的一致性。默认检查可能对既有 BIN 的不完整语言字段报告警告；新投稿和发生修改的游戏仍有严格覆盖检查，不应通过放宽检查绕过错误。

非翻译投稿 PR 的 CI 还会检查所有 JavaScript 模块语法并完整构建网站。翻译投稿 PR 则以待入库元数据覆盖 Catalog 后检查，避免要求它们提前修改共享目录。涉及授权、`/update` 或 `/force-refresh` 的修改，需验证对应事件路径；编译和文件校验不证明真实 GitHub 事件或 Steam 显示行为正确。

## 代码与数据职责

| 位置 | 职责与修改入口 |
| --- | --- |
| [catalog_v2.py](../workflow-scripts/catalog_v2.py) | 公开 Catalog V2 的结构、路径与规范化序列化 |
| [steam_schema.py](../workflow-scripts/steam_schema.py)、[standalone_translation.py](../workflow-scripts/standalone_translation.py)、[translation_json.py](../workflow-scripts/translation_json.py) | 无损 BIN 解析、独立格式 2 JSON 校验、从真实 BIN 派生格式 1 JSON |
| [submission_inputs.py](../workflow-scripts/submission_inputs.py)、[submission_validation.py](../workflow-scripts/submission_validation.py)、[schema_package.py](../workflow-scripts/schema_package.py) | 表单与附件读取、投稿校验、多版本包解析及文件保存 |
| [library_submission_bot.py](../workflow-scripts/library_submission_bot.py)、[translation_pr_maintenance.py](../workflow-scripts/translation_pr_maintenance.py) | issue 和 PR 事件入口；评论命令由相应 issue/PR 处理模块执行 |
| [pr_submission_data.py](../workflow-scripts/pr_submission_data.py)、[catalog_refresh.py](../workflow-scripts/catalog_refresh.py)、[catalog_finalization.py](../workflow-scripts/catalog_finalization.py) | 待入库元数据、派生数据刷新、合并后的 Catalog 发布 |
| [repository_validation.py](../workflow-scripts/repository_validation.py)、[translation_pr_validation.py](../workflow-scripts/translation_pr_validation.py) | 已发布仓库与投稿 PR 的不同验证边界 |
| [web/](../web/)、[website_build.py](../workflow-scripts/website_build.py) | 网站界面与静态资源打包，具体模块见 [前端职责与约束](#前端职责与约束) |

`index-v2.json` 是唯一公开 Catalog。正式文件位于 `files/<app_id>/<variant_id>/`，包括 BIN 与派生格式 1 JSON，或独立格式 2 JSON。客户端只读取 Catalog 列出的已发布版本。

修改相关处理时，保留这些数据约束：

- BIN 解析和序列化必须字节级 roundtrip，保留节点顺序、重复键、数值字节及非目标内容。
- 每项成就的名称与描述独立检查：每个字段在所有检测到的语言中都有内容，或在所有语言中均为空。
- App ID、商店链接、语言、成就数和文件元数据从可靠的文件或包数据推导。格式 1 JSON 来自 BIN；格式 2 JSON 自身是源数据。
- 版本 ID 和公开路径保持稳定。不要恢复 V1 `index.json`、游戏根目录 BIN 副本或逐游戏 `manifest.json`。
- README 与贡献指南的中英文版本保持语义一致；保留 [许可证及第三方声明](../LICENSE.md)。

## 投稿如何进入公开目录

1. `.github/ISSUE_TEMPLATE/` 收集投稿、更新、请愿和错误报告。**Translation library automation** 处理 issue、评论命令、PR 审核和合并后的发布。创建及维护 PR 使用内置的 `github-actions[bot]` 身份。
2. 投稿校验后生成只涉及 `files/<app_id>/` 的审核 PR。`submission.json` 保存该游戏的待入库 Catalog 提案，每个版本的 `achievements.md` 提供审核对照。创建或更新投稿分支后，**Repository checks** 可提前给出校验结果。维护者批准 PR 后，同一工作流对被批准的提交运行关联到 PR 的必需 `validate`。投稿人无需操作 Actions。
3. 投稿 PR 检查在内存中叠加待入库提案，并核对实际文件。审核期间的文件可能与正式 Catalog 不同，因此不能用修改正式索引的方式规避检查。
4. 维护者批准且必需检查通过后，自动化合并 PR，并在 `main` 上启动发布。发布任务读取最新 `main` 上的所有待入库提案，刷新 Catalog、派生 JSON 和统计图，再清理已发布的临时审核元数据。部署密钥用于推送 Catalog 提交，该次推送触发 Pages 部署。

不同游戏可以独立审核。自动合并遇到基分支并发更新时，重新获取最新 `main`，核对批准仍对应当前 head、重新验证后有界重试；真实冲突、审核失效或其他错误不得绕过。发布遇到推送竞争时，从最新 `main` 重新生成共享数据；不要把旧 PR 正文覆盖回已发布的条目。同一游戏的真实内容冲突需要维护者处理，`/force-refresh` 不保证解决此类冲突。

每天 UTC 00:08（北京时间 08:08），自动化根据当前 head 的维护者审核状态同步「等待更新」标签。仍需修改且最近 PR 更新与审核活动均已过去 7 天的投稿会被关闭并留言；新提交等待复审、已获批准或正在自动合并的 PR 不受影响。关闭后清理未变化且未被其他开放 PR 使用的投稿分支，不锁定讨论、不发布 Catalog。可使用 `translation_pr_maintenance.py --close-stale --dry-run` 配合仓库和令牌参数进行只读检查。

投稿内容提交以来源 issue 的 GitHub 账号署名，通过 `/update` 写入的内容提交以执行命令的账号署名。自动合并时为来源 issue 作者和本次 PR 的内容提交者添加 `Co-authored-by`，使用 GitHub 的 `noreply` 地址。同步主分支和发布 Catalog 的提交由自动化署名。

`/update` 与 `/force-refresh` 有投稿归属、用户权限和打开状态检查。保留这些边界；PR 刷新通过合并主分支保留历史。App ID 修正仅适用于尚未入库的新游戏，并须同步独立 JSON 内的 ID。JSON-only 升级 BIN 的文本保留约束见 [贡献指南](CONTRIBUTING.md#更新时的格式限制)。

## Steam 公开成就巡检

[Steam achievement audit](../.github/workflows/steam-audit.yml) 每周二 UTC 03:17 正式运行。维护者也可在 Actions → Steam achievement audit → Run workflow 选择 `main`。留空 `app_id` 检查全库，填写一个已入库的数字 App ID 检查单个游戏。默认勾选 `dry_run` 只生成报告，取消勾选才会尝试自动发布。其他分支不能执行这两个作业。

### 本地只读预览

使用 Python 3.13，在干净的 main 快照上运行。以下各行分别用于全量、单游戏和分批运行。全量与分批示例使用不同的报告目录。

```bash
git fetch origin main
git worktree add --detach ../audit-main FETCH_HEAD
python workflow-scripts/steam_audit_report.py --root ../audit-main --output ../audit-all
python workflow-scripts/steam_audit_report.py --root ../audit-main --app-id 630 --output ../audit-one
python workflow-scripts/steam_audit_report.py --root ../audit-main --limit 100 --output ../audit-batch
python workflow-scripts/steam_audit_report.py --root ../audit-main --limit 100 --output ../audit-batch --resume
```

每完成一个游戏就原子替换输出目录的 `report.json`。重复最后一行可继续下一批。断点仅对同一提交和检查范围有效，每个游戏最多一条记录。恢复时保留旧结果并标为 `cached`，禁止用于发布。省略 `--resume` 会重新请求并替换同目录报告。正式任务每次从头检查，单次扫描预算为 60 分钟。超过预算后保留已完成的结果和未完成数量。

### 判定与报告

- `steam_audit.py` 只按固定提交的 `index-v2.json` 读取正式文件。核对 SHA-256，校验独立 JSON，或解析 BIN 并核对其声明的派生 JSON。对同一游戏的所有版本复用一次 Steam 英文公开清单。请求串行，默认间隔至少一秒，超时 12 秒，429 和 5xx 指数退避，最多三次尝试。
- 逐版本列出公开新增的 API name（`added`）和疑似移除项（`removal_candidates`）。相同数量也会比对 ID。若有匹配版本则保留游戏状态。任何缺项、分页、身份或完整性异常均不能作为自动标记依据。缺少可信的同语言历史原文，`original_text` 固定为 `unverified`，不比较译文或存档公开原文。
- 仅有一个无版本标签和说明的 default 译本，且两次成功请求的 ID 集合相同、严格包含正式译本的所有 ID 时，才判定为确认过期。多版本范围不明确、归档或非公开组、仅有疑似移除或增删并存均交由人工复核。仅 `current` 可自动改为 `outdated`。已有状态不清除，恢复沿用投稿审核发布流程。
- Actions Summary 按游戏统计。跳过数是确认过期中因状态、断点或发布复核而排除的数量。下载保留 7 天的 `steam-audit-*` 检查快照、时间、来源、文件哈希和差异。如有发布作业，查看 `steam-publication-*` 的 `marked` 和各游戏的 `skip`。未验证项可用单游戏预览重试。遇到大面积不可用先核对 Steam 页面与限流情况。

### 正式发布与恢复

检测作业只有仓库读取权限。存在候选且正式运行时，`steam_audit_publish.py` 在已有 `catalog-publication` 环境使用 `CATALOG_DEPLOY_KEY`，与投稿共用 `translation-library-main-finalize` 队列。发布前重新获取 main，核对祖先关系、游戏完整记录和文件。证据超过两小时、记录变化或仍有待发布投稿时跳过。检查通过后只提交 Catalog 状态，由 main 推送触发现有网站部署。无变化不提交。校验失败或并发推送冲突时不会强推。等待投稿发布完成后重新发起巡检，勿单独重跑失败的发布作业或复用旧 Artifact。

定向回归命令为 `python -m unittest discover -s test -p test_steam_audit.py`，不依赖 Steam 登录或网络。

## 网站构建与部署

[翻译库网站](https://gaboron.github.io/steam-achievement-translation-library/) 的源码位于 `web/`，使用原生 JavaScript 模块，无需 npm、框架或后端。网站消费已发布 Catalog 和译本。

### 本地构建与预览

在仓库根目录运行：

```bash
python workflow-scripts/build_website.py
python -m http.server 8000 --directory _site
```

打开 `http://localhost:8000/`。模块需要通过 HTTP 加载，不能直接打开 HTML 文件。构建输出默认是已被 Git 忽略的 `_site/`，不修改源文件。

构建要求输出目录不存在或为空，不会清空已有文件。再次构建时，将旧输出移至系统回收站，或选择新的空目录：

```bash
python workflow-scripts/build_website.py --output _site/preview
python -m http.server 8000 --directory _site/preview
```

仓库内的自定义输出必须位于 `_site/` 下，也可使用仓库外的新目录；服务器的 `--directory` 与构建路径保持一致。`--refresh-covers` 会联网刷新输出中的 Steam 封面地址，失败时保留快照；默认构建无需联网。

### 前端职责与约束

| 模块 | 职责 |
| --- | --- |
| `app.js`、`preferences.js`、`i18n.js` | 路由与页面组合、界面偏好、中英文文案 |
| `catalog.js`、`translation-integrity.js` | Catalog 适配、检索、预览读取与格式对应的完整性校验 |
| `list.js`、`detail.js`、`detail-tabs.js`、`preview.js` | 检索列表、游戏详情、下载与预览标签页、语言文本预览 |
| `translation-files.js`、`compatibility.js` | 文件下载项、校验信息、已发布客户端的格式兼容性 |
| `controls.js`、`filter-group.js`、`select.js`、`pagination.js` | 筛选、选择菜单与共用分页 |
| `tokens.css`、`styles.css`、`catalog.css`、`detail.css` | 设计变量、共用控件与页面布局 |
| `game-covers.js`、`steam-covers.json` | 列表和详情共用的封面加载与地址快照 |

资源使用相对路径，保证仓库子路径部署正常。分享链接采用 `#/game/<app_id>`，指定版本时追加 `/<variant_id>`；界面语言使用 `?lang=zh` 或 `?lang=en`。

修改界面时保留浅深主题、窄屏布局、可见焦点和减弱动态效果支持。可选菜单、分页和过渡复用现有模块；尺寸与样式以 CSS 为准，避免在文档中维护另一份样式规格。Inter 字体自托管，字体来源与完整许可见 [LICENSE.md](../LICENSE.md#bundled-fonts)。

`compatibility.js` 是下载项客户端兼容性说明的来源。它按文件类型显示真实最低发布版本，未适配客户端省略，没有适配客户端时显示“暂无适配”。只在兼容客户端正式发布后更新登记；格式定义与旧客户端限制见 [接入指南](integration.md)。

### 构建的数据边界

`build_website.py` 调用 `website_build.py`，先检查资源引用和 Catalog，再打包网站及其引用的译本：

- BIN 校验大小、SHA-256、语言与成就数；格式 1 JSON 与 BIN 派生内容逐字节比较。
- 独立格式 2 JSON 按 Catalog 中的 JSON 大小、哈希、语言和成就数校验，不要求不存在的 BIN。
- Windows checkout 扩展的 JSON 换行在输出中恢复为标准 LF，源文件不变。
- 输出仅含网站资源、Catalog、引用的 BIN/JSON 和构建元数据。`site-meta.json` 记录构建提交，用于固定 GitHub 源文件链接；构建不处理投稿或更新源 Catalog。

运行 [仓库检查](#环境与验证入口) 可先定位数据错误。成功构建和 JavaScript 语法检查不替代实际页面验收；界面修改需在本地检查检索、筛选、详情、两类 JSON 预览与下载，兼顾中英文、浅深主题和窄屏。

### GitHub Pages 部署

维护者首次配置时，在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**，再在 Actions 手动运行 **Translation library website**。`github-pages` 环境如有部署分支限制，应允许 `main`。继续使用仓库子路径，无需额外发布分支或自定义域名；参阅 [GitHub Pages 配置说明](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)。

有提交推送到 `main`（包括 Catalog 发布），或维护者在 `main` 上手动运行时，[pages.yml](../.github/workflows/pages.yml) 构建并部署网站。

构建总是检出最新 `main`，不执行触发工作流的 PR 代码或读取其构件。构建与部署共用串行队列，重复触发不取消已有运行。Pages 构件保存在 Actions，不提交到主分支；失败构建不覆盖已发布网站。该静态构建无需 `configure-pages` 步骤，Pages 仍须按上述方式启用。

## 维护与故障定位

维护者在仓库设置中配置一个有写权限的 Deploy key，把私钥存为 `catalog-publication` 环境的 `CATALOG_DEPLOY_KEY` secret，并将环境的部署分支限制为 `main`。在 **Require PR and checks** 规则集的绕过名单为 **Deploy keys** 选择 **Always allow**。该例外适用于仓库的所有可写部署密钥，因此只保留 Catalog 发布所需的可写密钥。**Protect main** 继续拦截删除和非快进推送。

需要更新已提交的派生数据时，在修改源文件后运行：

```bash
python workflow-scripts/catalog_refresh.py
python workflow-scripts/check_repository.py
```

刷新命令会写入 Catalog、JSON 和统计图，应检查完整差异。不要手改 BIN 派生格式 1 JSON 或统计 SVG。单独修改说明文档无需重新生成这些数据。

- **投稿检查失败时**，从 issue/PR 的具体错误定位附件、表单或对应校验模块。若批准后缺少必需的 `validate`，查看由该 PR 审核触发的 **Repository checks**，确认审核指向当前提交。提交者的修正入口见 [贡献指南](CONTRIBUTING.md)。
- **PR 已合并但网站未出现译本时**，先检查 **Translation library automation** 的 `finalize-merged-pr` 是否完成 Catalog 发布，再检查 **Translation library website** 的部署。旧投稿的审批运行若漏发发布请求，**Catalog publication recovery** 会核对已合并的 PR 和提交，再从 `main` 补发请求。
- **发布未完成时**，维护者可在 `main` 上手动运行 **Translation library automation**，指定已合并的翻译 PR 编号 `pr_number` 或投稿分支 `head_branch`。此操作会发布待入库数据并完成该 PR 的通知和锁定。
- **网站构建失败：** 按[本地构建与预览](#本地构建与预览)的方式复现，检查 Catalog、文件校验与资源路径；不要直接修改生成的网站目录来修复源数据。
- **输出目录非空：** 选择新的输出路径或回收旧输出，不要清理源目录来重试。
- **本地预览无法加载：** 确认使用 HTTP，服务器指向实际构建目录；查看开发者工具中的具体资源或 Catalog 错误。
- **封面或头像加载失败：** 检查远程图片可达性。封面有旧地址与占位图回退，头像失败时保留用户图标；这不等同于译本下载失败。

GitHub 事件处理脚本会修改 issue、PR 或仓库，不应当作普通本地检查直接运行。工作流触发条件与权限以 [.github/workflows/](../.github/workflows/) 为准。
