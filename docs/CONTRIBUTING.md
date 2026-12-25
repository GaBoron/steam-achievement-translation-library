# 贡献指南

[返回首页](../README.md) · [English](CONTRIBUTING_EN.md)

欢迎分享 Steam 成就翻译。即使你不会编程、不熟悉 GitHub，也可以参与。你只需要准备合适的翻译文件，登录 GitHub 并填写投稿表单。文件检查、创建审核 PR 和入库由自动化及维护者完成。

这份指南从零开始介绍如何请求翻译、制作译本、提交稿件和修正审核问题。只想下载现成译本，请到[翻译库网站](https://gaboron.github.io/steam-achievement-translation-library/?lang=zh)。

## 要点速览

- **先查重：** 按 Steam App ID 查询翻译库和待审核 PR，已收录的游戏走更新表单，已投稿的游戏在原 PR 修改。
- **文件要求：** 推荐独立格式 2 JSON（`UserGameStatsSchema_<app_id>.json`），或包含真实 BIN 的同名 ZIP；单个附件不超过 32 MiB。App ID 必须一致。
- **保留原始数据：** 不改成就 ID、原文、解锁条件、数字和占位符，不虚构缺失的成就或伪造 BIN。
- **译文完整：** 保留已有语言，名称和描述分别做到所有声明语言均有内容或均为空；参考游戏官方术语，人工校对 AI 生成的译文。
- **按表单投稿：** 无需手动创建 PR 或修改索引。没有译本可发起请愿；有成品再提交新翻译或更新。
- **及时处理审核：** 收到修改意见后，在原 PR 的同一条评论中发送 `/update doc` 和修订附件。等待修改的 PR 连续 7 天无活动将自动关闭。

请继续阅读下方对应流程，确认满足完整要求后再勾选投稿表单中的确认项。

## 快速选择

先在[翻译库网站](https://gaboron.github.io/steam-achievement-translation-library/?lang=zh)和[待审核的 PR](https://github.com/GaBoron/steam-achievement-translation-library/pulls)中搜索游戏的 App ID，避免重复提交。

| 你现在遇到的情况 | 使用哪个入口 |
| --- | --- |
| 没有译本，希望有人制作 | [翻译请愿](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_petition_zh.yml) |
| 已完成译本，游戏还没有入库，也没有待审核投稿 | [提交新翻译](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_contribution_zh.yml) |
| 已完成新版译本，游戏已经在库中 | [更新已有翻译](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_update_zh.yml) |
| 已入库译本可能过期或不生效，但你没有修正版 | [报告文件错误](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=outdated_report_zh.yml) |

每种表单最前面都有两个必勾选的确认项：先确认游戏的收录或投稿状态，再确认已完整阅读本指南。请核实后再勾选。

**正在审核的 PR 不算已入库。** 如果同一游戏已有你提交的 PR，需要修改时直接在原 PR 操作，不需要重新投稿。

## 开始之前：认识几个名词

| 名词 | 实际含义 |
| --- | --- |
| App ID | Steam 为每个游戏分配的数字编号。它是投稿时识别游戏的依据，不是你的 Steam 账号 ID。 |
| 成就 API name | 游戏为每项成就定义的内部标识，例如 `ACH_FIRST`。用于匹配成就，不是需要翻译的成就名称。 |
| BIN（成就 schema） | Steam 客户端使用的原始二进制成就文件，包含比显示文字更多的游戏数据。 |
| JSON | 可阅读、可编辑的成就文本文件，支持多语言。适合制作译本及使用 SATLI lite 显示译文。 |
| ZIP | 用于将 BIN 或多版本译本打包上传的压缩文件。不是另一种翻译格式。 |
| Issue | GitHub 的请求或反馈表单。在本库中也用于上传投稿。 |
| PR（Pull Request） | 机器人为投稿创建的审核页面。维护者批准并合并后，译本才进入正式翻译库。 |

### 找到正确的 App ID

打开游戏的 Steam 商店页面，查看地址。例如下面这个虚构的地址：

```text
https://store.steampowered.com/app/123456/Example_Game/
```

`/app/` 后的数字 `123456` 就是 App ID。投稿表单、文件名、JSON 内部的 `app_id` 必须对应同一个游戏。不要填写整条网址、DLC 的编号或另一个游戏的 ID。

游戏名按 Steam 商店的显示名称填写。如果已有官方简体中文名称，优先采用该名称；如果没有中文显示名，可以在原名后用一个半角空格补充中文译名。

## 一、没有译本：发起翻译请愿

**无需拥有或安装游戏，也不需要自行制作文件。**

1. 打开[翻译请愿表单](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_petition_zh.yml)，登录 GitHub。
2. 将标题里的游戏名和 App ID 替换为实际信息。
3. 填写「游戏名」「Steam app ID」和「希望翻译到的语言」。
4. 原始 schema ZIP 是可选附件。如果已有真实 BIN，将它压缩成同名 ZIP 后上传；没有就留空。
5. 有术语偏好、游戏资料或其他要求，可以填在备注中。确认后提交 Issue。

常见 Steam 语言代码：

| 语言 | 代码 |
| --- | --- |
| 简体中文 | `schinese` |
| 繁体中文 | `tchinese` |
| 英语 | `english` |
| 日语 | `japanese` |
| 韩语 | `koreana` |

希望得到多种语言时，用半角逗号分隔，例如 `schinese,tchinese`；不要填 `zh-CN` 或「简体中文」代替代码。

机器人会尝试从 Steam 公开成就页面取得原文，提供待翻译的 JSON 草稿。有公开数据时，可以在机器人回复所指向的 `petition-json` 工作流附件中下载，附件保留 30 天，下载需要登录 GitHub。获取失败时请愿仍会保留，等待补充来源。若游戏已收录或已有审核中的 PR，机器人会提供现有入口并关闭重复请愿。

**草稿不是成品。** 目标语言字段尚未填写时不能直接投稿。你可以自己继续制作，也可以等待其他贡献者。投稿 PR 合并后，原请愿会收到通知并关闭。更多草稿获取方式见[生成可翻译草稿](translation-json.md#生成可翻译草稿)。

## 二、制作自己的译本

### 选择一种翻译文件

推荐初次投稿者使用独立**格式 2 JSON**：不需要安装游戏、不需要修改 Steam 文件，也不需要压缩。只要能取得可靠的成就原文，就可以制作。

| 手里的材料 | 推荐做法 | 最终上传 |
| --- | --- | --- |
| 只有 App ID，或已下载请愿草稿 | 使用 SATLI 的「翻译制作」，或用 Skill 获取公开原文并制作 JSON | `UserGameStatsSchema_123456.json` |
| 有真实的 Steam BIN | 使用 SATLI 或 Skill 编辑，并保存原文件 | 独立格式 2 JSON，或包含真实 BIN 的同名 ZIP |
| 已有完整的独立 JSON | 检查是否为格式 2、App ID 和各语言完整性 | 同名 JSON |
| 已有库里的格式 1 JSON | 另存一份，按[转换说明](translation-json.md#独立投稿已有文本)转为格式 2 | 同名 JSON（不可用它覆盖库里已有的 BIN 版本） |

上表文件名中的 `123456` 只是示例，请换成实际 App ID。JSON 是文字显示数据，不包含解锁状态、进度、完整 BIN 节点等，不能把扩展名改成 `.bin` 就当作 BIN 使用。公开数据可能缺少隐藏成就，不能由 AI 凭空补造。

### 方法 A：使用 SATLI（推荐普通 Windows 用户）

[下载 SATLI](https://github.com/GaBoron/SATLI/releases/latest)或在 Microsoft Store 安装。操作步骤可参考[SATLI 使用指南](https://github.com/GaBoron/SATLI/blob/main/docs/USAGE.md)。

1. 打开 SATLI，在侧栏找到「翻译制作」。
2. 选择从 Steam 公开成就数据创建工程，或导入已有 JSON；也可使用在线译本创建工程。
3. 添加所需的目标语言，逐项翻译成就名称和描述。若已有真实 BIN，也可以从「本地」页面选择游戏并编辑。
4. 如需 AI 辅助，使用编辑器中的「AI 翻译」。可以复制提示词到自己常用的聊天应用，再粘贴完整 JSON 回复，不必配置收费 API 或购买订阅才能投稿。
5. 对照原文及游戏资料逐项检查。确认完成后导出独立 JSON；若要提交 BIN，则导出标准投稿 ZIP。

SATLI 的导出不会自动提交到 GitHub，也不会把 JSON 工程写入 BIN。保留可编辑的草稿和原始文件，以便收到审核意见时修改。

### 方法 B：使用 Steam Achievement Localizer Skill（适合有编程助手的用户）

[查看 Skill 和安装方法](https://github.com/GaBoron/steam-achievement-localizer-skill)。需要支持安装并执行 Skill 的 AI 编程助手；普通聊天应用不一定具有执行文件和脚本的能力。

1. 按该仓库的 README 安装最新发布的 Skill。
2. 将实际 App ID 或原始 BIN 交给助手，说明目标语言。
3. 要求助手获取真实原文、研究游戏术语，并完成翻译与校验。
4. 检查工程目录的 `final/`，其中的独立 JSON 可直接投稿；真实 BIN 项目还会输出 BIN 和标准 ZIP。
5. 保留来源、翻译说明和校验报告，以便在投稿备注中说明。

例如，可以把下面的要求发给支持该 Skill 的助手（替换成你的真实 App ID）：

```text
使用 steam-achievement-localizer Skill 制作 Steam App ID 123456 的简体中文成就翻译。
优先使用可靠的原始成就数据，核对游戏内官方术语、其他语言和可信资料。
保留真实成就 ID，不虚构隐藏成就或缺失原文，不改变解锁条件、数字和占位符。
完成后校验并导出格式 2 JSON，说明来源与实际检查结果。
不要自动投稿，我会先审核译文。
```

如果助手不能执行 Skill，只能辅助翻译文字，也可以使用方法 A 的手动复制/粘贴功能。不要让聊天模型从空白开始猜测整套成就 ID 或生成伪造 BIN。

### 方法 C：使用其他编辑器或手动制作 JSON

任何编辑器生成的文件只要满足规范都可以投稿。下面是一个**仅用于说明结构的虚构示例**：

```json
{
  "version": 2,
  "app_id": "123456",
  "variant_id": "default",
  "languages": ["english", "schinese"],
  "achievements": {
    "ACH_FIRST": {
      "translations": {
        "english": {
          "name": "First step",
          "description": "Complete the tutorial."
        },
        "schinese": {
          "name": "第一步",
          "description": "完成教程。"
        }
      }
    }
  }
}
```

- `version` 必须为数字 `2`；`app_id` 是实际游戏的数字字符串。
- 普通单版本游戏的 `variant_id` 为 `default`。既有多版本游戏按对应版本填写。
- `languages` 包含文件中所有语言代码，排序且不重复。
- 每项成就使用它真实的 API name 作为键。只翻译 `name` 和 `description` 的内容，不翻译结构键或修改成就 ID。
- 格式 2 不含 `source_sha256`；不要加入额外字段或把原文另存成重复的顶层对象。

完整限制详见[翻译 JSON 格式](translation-json.md)。示例不能作为实际游戏的投稿附件。

### 翻译质量检查

通过机器人文件检查不代表译文准确。正式提交前，请逐项检查：

- **成就完整性：** 使用可靠的原始数据、真实 API name，不漏掉已知成就，不虚构缺失成就。公开列表不等于完整游戏 schema。
- **游戏背景：** 优先采用游戏内或开发者的官方中文术语；核对角色、道具、地点、技能、关卡、剧情、难度和系列惯用译名。有疑问时记录实际参考来源。
- **解锁条件：** 不改变数字、单位、计数范围、累计/单次、至少/超过、时限及前置条件。保留原文中的占位符。
- **语言覆盖：** 每项成就的名称和描述分别检查。某字段只要有一种语言非空，所有声明语言的该字段都必须非空。如果原有全部语言的描述为空，就让目标语言的描述也为空，不需要编造。
- **人工校对：** AI 的结果需要人工检查，尤其是专有名词和条件。不要把原文直接复制到目标语言来伪装翻译，也不要宣称未经实际 Steam 验证的文件已经在 Steam 中测试成功。

## 三、提交前准备附件

### 普通单版本游戏

只需要下面任意一种附件，不要同时上传：

| 提交方式 | 附件名 | 内部要求 |
| --- | --- | --- |
| 独立 JSON（推荐） | `UserGameStatsSchema_123456.json` | 格式 2，内容已翻译且符合 [JSON 规范](translation-json.md) |
| BIN 压缩包 | `UserGameStatsSchema_123456.zip` | ZIP 根目录仅包含 `UserGameStatsSchema_123456.bin` |
| JSON 压缩包 | `UserGameStatsSchema_123456.zip` | ZIP 根目录仅包含 `UserGameStatsSchema_123456.json`（格式 2） |

对单版本 ZIP，正确结构如下：

```text
UserGameStatsSchema_123456.zip
└── UserGameStatsSchema_123456.bin
```

不要把一个文件夹连同 BIN 一起压缩进去，也不要附带说明文本、截图、其他游戏文件或 `report.json`。备注与参考来源写在表单里。请特别注意 Windows 可能隐藏文件扩展名，确保没有误命名成 `.json.txt` 或 `.zip.zip`。

- 附件及单个 BIN/JSON 文件不得超过 32 MiB。
- 多版本 ZIP 中所有解压后的 schema 文件总量不得超过 64 MiB。
- 只提交你有权分享的内容，贡献许可见 [LICENSE.md](../LICENSE.md)。
- 不同游戏应分别投稿。需要提交同一游戏不同分支或版本时，参见[多版本游戏](#多版本游戏)。

## 四、填写 GitHub 投稿表单

### 新游戏投稿

1. 再确认[翻译库网站](https://gaboron.github.io/steam-achievement-translation-library/?lang=zh)和[待审核 PR](https://github.com/GaBoron/steam-achievement-translation-library/pulls)中不存在相同 App ID。
2. 打开[提交新翻译](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_contribution_zh.yml)。
3. 按表单填写下列信息。

| 表单字段 | 怎么填（示例仅作说明） |
| --- | --- |
| 标题 | `[翻译投稿] 游戏名 (123456)` |
| 游戏名 | Steam 商店上的实际游戏名 |
| Steam app ID | `123456`，只填数字 |
| 翻译 JSON 或 schema ZIP | 将准备好的文件拖入附件文本框，或点击上传，等待附件链接出现 |
| 备注（可选） | 原文来源、译文制作方式、术语参考、实际测试结果及需要审核者注意的内容 |

在提交前检查附件已上传，表单中的 ID 与文件名和内部数据一致，然后点击 **Create / Submit new issue**（提交新 Issue）。不需要手动创建 PR，也不需要把 JSON 全文粘贴进表单。

### 更新已有译本

如游戏已正式收录，应使用[更新已有翻译](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_update_zh.yml)，不要再走新投稿：

- 游戏名、App ID、文件和备注同新投稿。
- 标题使用 `[翻译更新] 游戏名 (123456)`。
- 「更新内容摘要」必须说明实质变化，例如「新增 3 项成就；修正 2 项描述中的解锁数量；补充简体中文」。
- 只有游戏存在多个版本且你只替换其中一个时，才填写「要更新的版本 ID」；普通单版本或整包更新留空。
- 如果附件与库里当前文件完全一致，机器人会拒绝。更新格式须符合[更新时的格式限制](#更新时的格式限制)。

### 只报告问题，不提交译本

使用[报告文件错误](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=outdated_report_zh.yml)：

1. 填写已入库游戏名和 App ID。
2. 选择「文件可能过期」或「文件可能不生效」。
3. 写清游戏/Steam 更新日期、成就变化、使用的客户端版本、安装或替换步骤、实际结果。
4. 有公告、截图或其他证据时，在参考来源中附链接。

此入口只修改索引状态，不替换文件。如果已准备好修正版，直接走更新投稿。

## 五、提交后如何查看进度

1. **已提交 Issue：** 机器人先检查附件、文件结构、成就 ID 格式和语言覆盖。BIN 还检查能否无损解析并重新写出原始字节；格式 2 JSON 会自动规范化后保存。
2. **机器人检查通过：** 自动创建审核 PR，并关闭、锁定来源 Issue。按照机器人回复中的链接前往 PR；Issue 被关闭在此时是正常现象，不代表投稿被拒绝。
3. **等待人工审核：** 维护者结合备注、游戏资料和 PR 的 **Files changed** 中生成的 `achievements.md` 检查译文；更新稿会显示修改前后的值。
4. **审核通过、合并与发布：** 必要检查通过后，由自动化合并并发布索引及网站。正式收录后可在网站预览文件和贡献者信息；临时 `achievements.md` 会在发布后清理。

不需要自己运行 GitHub Actions、修改正式索引或创建提交；也不用反复发新的 Issue。机器人回复和 PR 中的状态是判断进度的依据。

## 六、收到审核意见后怎么修改

### 还没有生成 PR

如果 Issue 仍打开，请根据机器人回复编辑原 Issue，修正字段或重新上传附件。不要修改或删除表单生成的 `###` 字段标题。修正后等待自动化处理，不要重复创建表单。

### 已生成 PR

在原 PR 页面修改已有投稿，不是重新提交翻译 Issue。进入 PR 的 **Conversation**，在最下方新建一条评论。

如果需要替换译本文件，先在本地改好并重新导出 JSON 或 ZIP，在评论中输入：

```text
/update doc
```

**在同一条评论中上传新附件**（等待上传完成），然后点击 **Comment**。机器人会校验并更新原 PR。只评论「我改好了」或者把命令和附件分开发送，不能完成自动替换。

每个 PR 中，每位用户首次发送不含命令的评论时，机器人会提醒一次可用更新命令（仓库所有者和机器人除外）。无需更新 PR 时忽略即可。

其他可用命令按需要使用：

| 命令 | 适用情况 |
| --- | --- |
| `/update doc` + JSON 或 ZIP 附件 | 替换整个投稿文件或完整多版本包 |
| `/update doc beta` + JSON 或 ZIP 附件 | 仅替换已有的 `beta` 版本（将示例换成实际版本 ID） |
| `/update id 123456` | 修正尚未入库的新游戏 ID；已入库游戏的更新不能更改 ID |
| `/update name 游戏名` | 修改投稿游戏名 |
| `/update summary 修正译文与新增成就` | 修改已有译本更新的摘要 |
| `/force-refresh` | 内容正确但自动化状态异常时，请维护流程重新同步主分支、刷新 schema 元数据和审核对照表，并重试检查 |

只有原投稿者、PR 中列出的贡献者或维护者可以使用这些命令。命令参数中的示例值要替换成你的实际值；具体错误及可用命令以机器人回复为准。若新文件仍检查失败，先按反馈修正，而不是反复执行 `/force-refresh`。

**修改期限：** 收到维护者的 Request changes 后，请在 7 天内更新投稿或回复说明进度。当前版本仍需修改且连续 7 天没有 PR 活动时，机器人会在每日巡检中自动关闭并留言；等待维护者审核或已批准的 PR 不会因此关闭。关闭后保留 PR 和讨论记录，自动清理未变化且未被其他 PR 使用的投稿分支。修订完成后可重新投稿。

## 多版本游戏

大多数游戏只需要一个 `default` 版本。如果同一个 App ID 的正式版、测试版或不同游戏分支有不同的成就集合，才需要多版本。**多种语言不等于多版本**，同一个 JSON/BIN 本身可以包含多种语言。

完整的多版本集合以 ZIP 投稿，在根目录放 `translation-variants.json`，默认文件位于根目录，其他版本放入与版本 ID 同名的目录。以下为示例：

```text
UserGameStatsSchema_123456.zip
├── translation-variants.json
├── UserGameStatsSchema_123456.bin
└── branch-name/
    └── UserGameStatsSchema_123456.bin
```

```json
{
  "variants": {
    "default": {
      "label": {
        "zh": "正式分支",
        "en": "Stable branch"
      }
    },
    "branch-name": {
      "label": {
        "zh": "测试分支",
        "en": "Beta branch"
      },
      "description": {
        "zh": "适用于游戏的公开测试分支",
        "en": "For the game's public beta branch"
      }
    }
  }
}
```

- 支持 1–16 个版本，必须包含 `default`；对象 key 就是版本 ID，`default` 是默认选择。
- 版本 ID 匹配 `[a-z0-9][a-z0-9-]{0,63}`；非默认版本与子目录同名。文件路径由版本 ID 自动推导，不要在清单中填写。
- 每个版本都要填写简短的双语 `label`；只有确实需要进一步解释适用范围时才添加双语 `description`。
- 不要填写版本号、`primary`、文件路径、哈希、大小、成就数、语言、App ID、贡献者、时间或 Issue/PR；这些都由自动化推导。不同版本不能是相同文件。
- 完整更新必须重新提交整个版本集合。只替换一个已有版本时，在更新表单填写版本 ID 并上传独立 JSON 或普通单版本 ZIP。
- 每个版本可以使用 BIN 或格式 2 JSON，目录与示例相同，只将对应文件扩展名改为 `.json`；同一版本不能同时上传两者，BIN 的格式 1 JSON 由机器人生成。JSON 的 `variant_id` 必须与目录一致。
- 每个版本分别自动识别语言和成就数；它们可以因适用的游戏版本不同而不同。

## 更新时的格式限制

如果一个游戏版本已经以独立 JSON 收录，之后取得真实 BIN，可以用更新投稿或 `/update doc` 升级为 BIN 版本：

- 保持同一版本 ID，原有贡献者和首次收录时间会保留。
- 真实 BIN 必须保留已经接受的各语言译文，自动化将重新生成格式 1 JSON。
- 已有 BIN 版本不能用独立 JSON 覆盖；如确实需要同时保留不同格式的版本，请按多版本规则新增适用版本。
- 不接受与现有文件完全相同的更新。

## 常见问题

**我不会写代码，可以投稿吗？** 可以，推荐使用 SATLI 的图形界面导出 JSON，使用 GitHub 表单上传即可。

**没有游戏或没有 BIN，可以翻译吗？** 可以，从可靠的公开成就数据开始制作独立 JSON，但要说明数据来源及其实际完整性限制。

**为什么文件名字正确还是检查失败？** 文件名只是其中一项检查。查看机器人指出的具体错误，重点检查 App ID、版本 ID、JSON 格式、成就 ID、语言覆盖、ZIP 内部结构。

**为什么通过机器人检查但还没有入库？** 机器人检查的是结构，不是人工翻译质量。还需要维护者审核及通过必需检查，最后合并发布。

**旧译本的问题应该重新开 Issue 还是修改 PR？** 已入库时使用更新或错误报告表单；尚在审核时，在现有 PR 中用对应命令修正。

技术参考：[翻译 JSON 格式](translation-json.md) · [数据接入指南](integration.md) · [开发与维护](development.md)
