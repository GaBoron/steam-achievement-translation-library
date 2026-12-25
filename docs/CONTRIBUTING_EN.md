# Contributing

[Home](../README_EN.md) · [简体中文](CONTRIBUTING.md)

Anyone can share Steam achievement translations, including people who have never written code or used GitHub before. You only need a suitable translation file and a GitHub account. The bot checks your file and creates a review request; maintainers review it and automation publishes accepted translations. You do not normally need to fork the repository.

If you only want to download translations, start with the [library website](https://gaboron.github.io/steam-achievement-translation-library/?lang=en).

## At a glance

- **Check for duplicates:** Search the library and open PRs by Steam App ID. Use the update form for an accepted game and the existing PR for a pending submission.
- **File requirements:** Prefer standalone format 2 JSON (`UserGameStatsSchema_<app_id>.json`) or a matching ZIP containing the original BIN. Each attachment must not exceed 32 MiB; App IDs must agree.
- **Preserve source data:** Keep achievement IDs, original text, unlock conditions, numbers, and placeholders. Do not invent missing achievements or fabricate a BIN.
- **Complete translations:** Preserve existing languages. Each name or description must be nonempty in every declared language or empty in every language. Use official game terminology and manually review AI-generated translations.
- **Use the forms:** Do not create a PR manually or edit the index. Request a missing translation or submit a finished new translation or update.
- **Respond to review:** Post `/update doc` and the corrected attachment in the same comment on the original PR. A PR awaiting revisions closes automatically after seven days of inactivity.

Continue with the relevant instructions below and confirm that you meet the full requirements before checking the form's confirmation boxes.

## Choose the right form

First search the [library website](https://gaboron.github.io/steam-achievement-translation-library/?lang=en) and [open PRs](https://github.com/GaBoron/steam-achievement-translation-library/pulls) by the game's App ID.

| What you have or want | Form |
| --- | --- |
| No translation; you would like someone to make one | [Translation petition](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_petition_en.yml) |
| A completed translation for a game not yet in the library, with no pending submission | [Submit a new translation](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_contribution_en.yml) |
| A revised translation for a game already in the library | [Update an accepted translation](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_update_en.yml) |
| An accepted translation that may be outdated or ineffective, but no replacement file | [Report a file issue](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=outdated_report_en.yml) |

Each form begins with two required confirmations: verify the game's submission or library status, and confirm that you have read this guide. Check them only after verifying both statements.

**An open PR is not an accepted translation.** If your submission is already under review, update the existing PR rather than opening another submission.

## Before you start

| Term | Meaning |
| --- | --- |
| App ID | Steam's numeric identifier for a game, not your Steam account ID. |
| Achievement API name | The internal identifier of an achievement, such as `ACH_FIRST`. It identifies the achievement; it is not display text to translate. |
| BIN (achievement schema) | Steam's original binary achievement data, including more than display text. |
| JSON | A readable, editable file containing multilingual achievement text. Compatible clients such as SATLI lite can display it. |
| ZIP | A compressed package used to upload a BIN or multiple translation variants. |
| Issue | A GitHub form for requests, submissions, or reports. |
| PR (Pull Request) | The review page created by the bot. A translation is published after the PR is approved and merged. |

### Find the game's App ID

Open the game's Steam store page. In an illustrative URL like this:

```text
https://store.steampowered.com/app/123456/Example_Game/
```

The number after `/app/` is the App ID. The form, filename, and JSON's internal App ID must all identify the same game. Enter only the number, not an entire URL, a DLC's ID, or a Steam account ID.

Use the game's Steam store name. Prefer the official Simplified Chinese name when it exists; otherwise, a Chinese translation may follow the original name, separated by a space.

## 1. Request a missing translation

**You do not need to own or install the game, or prepare a file.**

1. Sign in to GitHub and open the [translation petition form](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_petition_en.yml).
2. Replace the placeholder game name and App ID in the title.
3. Enter the game name, Steam App ID, and requested target languages.
4. If you have the original BIN, put it in a ZIP with the matching filename and attach it. This is optional.
5. Add terminology preferences or references in the notes, if useful, and submit the issue.

Use Steam language codes rather than ordinary language names or locale codes:

| Language | Code |
| --- | --- |
| English | `english` |
| Simplified Chinese | `schinese` |
| Traditional Chinese | `tchinese` |
| Japanese | `japanese` |
| Korean | `koreana` |

Separate multiple languages with commas, for example `schinese,tchinese`.

The bot attempts to obtain public achievement data from Steam. When available, its reply links to a `petition-json` workflow artifact containing a draft with blank target-language fields. Download requires a GitHub account, and the artifact expires after 30 days. If data is unavailable, the petition stays open awaiting a source. For an already indexed game or a pending PR, the bot links to the existing entry and closes the duplicate petition.

A draft is not a completed translation and cannot be submitted while target fields remain blank. Translate it yourself or wait for another contributor. The petition is notified and closed after a corresponding translation PR is merged. See [draft generation (Chinese)](translation-json.md#生成可翻译草稿) for alternatives.

## 2. Make a translation

### Choose a file format

For a first contribution, standalone **format 2 JSON** is recommended. You do not need to install the game, edit Steam files, or compress the JSON if you can obtain reliable achievement text.

| Your starting material | Recommended route | Upload |
| --- | --- | --- |
| App ID or a petition draft | SATLI's translation creation workspace or the Localizer Skill | `UserGameStatsSchema_123456.json` |
| Original, real Steam BIN | Edit with SATLI or the Skill; keep the original | Standalone format 2 JSON or a ZIP containing the real BIN |
| Completed standalone JSON | Verify its format, IDs, and language coverage | Matching JSON |
| Existing format 1 JSON from the library | Make a separate copy and [convert it to format 2 (Chinese)](translation-json.md#独立投稿已有文本) | Matching JSON; do not replace an existing BIN variant with it |

Replace illustrative `123456` with the actual App ID throughout. JSON contains display text, not unlock state, progress, icons, or complete BIN schema data. Changing its extension cannot turn it into a BIN. Public achievement lists may omit hidden achievements; do not invent missing data.

### Method A: SATLI for Windows

[Download SATLI](https://github.com/GaBoron/SATLI/releases/latest) or install it from the Microsoft Store. See the [SATLI user guide (Chinese)](https://github.com/GaBoron/SATLI/blob/main/docs/USAGE.md) for details.

1. Open SATLI and select its translation creation workspace.
2. Create a project from Steam's public achievement data, import an existing JSON, or start from an online translation. If you have a real BIN, you can also edit the corresponding game in the local library.
3. Add the target language and translate each achievement's name and description.
4. Optionally use the editor's AI translation feature. You can copy prompts into a chat application you already use and paste the complete JSON response back; a paid API is not required to contribute.
5. Review the translation against the original and game references. Export standalone JSON or, for a BIN submission, a standard submission ZIP.

Exporting does not submit anything to GitHub or write a JSON project into a BIN. Keep your editable draft and original file in case a review requests corrections.

### Method B: Steam Achievement Localizer Skill

[Read the Skill installation guide](https://github.com/GaBoron/steam-achievement-localizer-skill). You need an AI coding assistant capable of installing and executing the Skill; ordinary chat applications may not be able to run its scripts.

1. Install the latest published Skill using its README.
2. Give the assistant the actual App ID or real BIN and the target language.
3. Ask it to acquire reliable source text, research the game's terminology, translate, and validate the files.
4. Review the project's `final/` directory. The standalone JSON can be submitted directly; projects based on a real BIN also produce a BIN and standard ZIP.
5. Keep source references, translation notes, and validation reports for your submission notes.

Example prompt for a compatible assistant (replace the sample App ID):

```text
Use the steam-achievement-localizer Skill to translate achievements for Steam App ID 123456 into Simplified Chinese.
Use reliable source achievement data and check official in-game terminology, other languages, and relevant references.
Keep the real achievement IDs, unlock conditions, numbers, and placeholders; do not invent hidden achievements or missing original text.
Validate and export standalone format 2 JSON, and report the sources and checks actually performed.
Do not submit the translation automatically; I will review it first.
```

If your assistant cannot execute a Skill, use SATLI's manual copy-and-paste AI translation option. Do not ask a model to guess an entire list of achievement IDs or fabricate a BIN.

### Method C: another editor or manual JSON

Any editor is acceptable if the resulting file meets the format requirements. The following is a **fictional structure example**, not a real game's data:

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

- `version` is the number `2`; `app_id` is the actual game's numeric string.
- For an ordinary single-variant game, `variant_id` is `default`. Use the appropriate ID for an existing multi-variant game.
- Keep the full, sorted, duplicate-free language list.
- Use each real API name as its achievement key. Translate the text inside `name` and `description`, not the structural keys or achievement identifiers.
- Format 2 has no `source_sha256` or extra fields, and does not repeat the source data in a separate top-level object.

See the full [JSON format reference (Chinese)](translation-json.md). Do not submit the fictional example as real game data.

### Review translation quality

Passing the bot's structural checks does not establish translation accuracy. Before submitting:

- Use reliable original data and real IDs; do not omit known achievements or invent missing achievements or text. A public achievement list is not necessarily a complete schema.
- Research the game context. Prefer official in-game terminology; check characters, items, locations, abilities, levels, mechanics, and series conventions. Record references when needed.
- Preserve numeric values, units, thresholds, cumulative versus single attempts, time limits, prerequisites, and placeholders.
- For each achievement, check the name and description separately. A field must have text in every declared language or be empty in every language. If all original descriptions are empty, do not invent a description.
- Review AI translations yourself, particularly game terminology and unlock conditions. Do not copy the original into the target language as a fake translation, or claim real Steam testing that you did not perform.

## 3. Prepare the attachment

### Ordinary single-variant games

Choose **one** of these attachments:

| Submission type | Filename | Contents |
| --- | --- | --- |
| Standalone JSON (recommended) | `UserGameStatsSchema_123456.json` | Completed format 2 JSON meeting the [format requirements (Chinese)](translation-json.md) |
| BIN ZIP | `UserGameStatsSchema_123456.zip` | Only `UserGameStatsSchema_123456.bin` at the archive root |
| JSON ZIP | `UserGameStatsSchema_123456.zip` | Only matching format 2 `UserGameStatsSchema_123456.json` at the archive root |

Example:

```text
UserGameStatsSchema_123456.zip
└── UserGameStatsSchema_123456.bin
```

Do not place the file inside an extra parent directory or include screenshots, documentation, other games, or `report.json`. Include notes and references in the form. Watch for hidden Windows extensions such as `.json.txt` or `.zip.zip`.

- At most 32 MiB per attachment and per BIN/JSON file.
- At most 64 MiB of uncompressed schema data in a multi-variant ZIP.
- Submit only content you have the right to share; see [LICENSE.md](../LICENSE.md).
- Submit different games separately. See [multiple versions for one game](#multiple-versions-for-one-game) for variants.

## 4. Submit through GitHub

### New translations

1. Check the [library website](https://gaboron.github.io/steam-achievement-translation-library/?lang=en) and [open PRs](https://github.com/GaBoron/steam-achievement-translation-library/pulls) for duplicates.
2. Open the [new translation form](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_contribution_en.yml).
3. Fill the fields:

| Field | What to enter |
| --- | --- |
| Title | Replace the placeholder with the actual game name and App ID (e.g. `Game name (123456)`). |
| Game name | The actual Steam store name. |
| Steam app ID | Just the numeric ID, e.g. `123456`. |
| Translation JSON or schema ZIP | Drag the prepared file into the attachment field or select upload; wait for the attachment link to appear. |
| Notes (optional) | Original source, translation method, terminology references, actual test results, or anything reviewers should know. |

Check that the upload is complete and the IDs match, then click **Create / Submit new issue**. Do not paste an entire JSON file into the form or open a PR manually.

### Update an accepted translation

If the game is already in the library, use the [update form](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=translation_update_en.yml).

- Enter the game name, App ID, attachment, and notes as in a new submission.
- In the required update summary, describe meaningful changes, e.g. "Added three achievements, fixed two descriptions, and completed Simplified Chinese."
- Fill in the optional variant ID only if you are replacing one variant of an existing multi-variant game. Leave it blank for single-variant submissions or full-package updates.
- Identical submissions are rejected. Follow the [format restrictions on updates](#format-restrictions-on-updates).

### Report an issue without a new file

Open the [file issue report](https://github.com/GaBoron/steam-achievement-translation-library/issues/new?template=outdated_report_en.yml). Identify an already accepted game, choose "possibly outdated" or "may not work", describe the date and observed differences or reproduction steps, and add relevant supporting links if available. The report changes the index status, not the file itself; use the update form if you have a replacement.

## 5. Track your submission

1. **Issue submitted:** the bot checks the attachment, structure, achievement API names, and language coverage. A BIN must also roundtrip byte-for-byte through the Binary KeyValues reader/writer; format 2 JSON is normalized before storage.
2. **Checks pass:** the bot creates a review PR and closes and locks the source issue. Follow its link to the PR. Closing the issue at this stage does not mean rejection.
3. **Human review:** maintainers check your notes, references, and the generated `achievements.md` comparison under **Files changed**. Updates include before/after differences.
4. **Accepted and published:** after approval and required checks, automation merges the PR and publishes the catalog and website. Review-only `achievements.md` files are removed after publication; the published translation is available on the website.

You do not need to run GitHub Actions, edit the official index, or create commits yourself. Follow the bot's reply and the PR's status rather than submitting another issue.

## 6. Correct a submission after review

### Before a PR exists

If the source issue is open, edit its field values or replace the attachment as directed by the bot. Preserve the form's generated `###` headings. Wait for processing rather than creating a duplicate.

### After a PR exists

Work in the original PR's **Conversation**. To replace a translation, first correct and re-export the file, then enter:

```text
/update doc
```

**Attach the new JSON or ZIP to that same comment**, wait for upload, and click **Comment**. The bot validates it and updates the existing PR. A comment that merely says "fixed", or a command and attachment in different comments, is not an automatic replacement.

On each PR, the bot reminds each user once after their first non-command comment (excluding the repository owner and bots). Ignore the reminder if no PR update is needed.

| Command | When to use it |
| --- | --- |
| `/update doc` plus a JSON or ZIP attachment | Replace the submitted file or full multi-variant package. |
| `/update doc beta` plus an attachment | Replace one existing variant; use the actual variant ID instead of the example. |
| `/update id 123456` | Correct a new, unpublished game's App ID; accepted-game updates cannot change ID. |
| `/update name Game name` | Correct the game name. |
| `/update summary Corrected descriptions` | Update the summary for an accepted-file update. |
| `/force-refresh` | Resync with the base branch, refresh schema metadata and review tables, and retry checks if automation state is stale and the content is correct. |

Only the original issue author, listed contributors, or maintainers can modify a submission. Replace sample arguments with your actual values and follow the bot's specific error messages. Correct invalid files rather than repeatedly requesting a forced refresh.

**Revision deadline:** After a maintainer requests changes, update your submission or reply with your progress within seven days. If the current revision still requires changes and the PR has had no activity for seven days, the bot closes it and leaves a comment during its daily check. PRs awaiting maintainer review or already approved are unaffected. The PR and discussion remain available; the unchanged submission branch is deleted if no other PR uses it. Once your revision is ready, submit it again.

## Multiple Versions For One Game

Most games only need a `default` variant. Use multiple variants only when different game branches or versions within one App ID need separate translations. **Multiple languages do not require multiple variants.**

For a full multi-variant submission, put the set in a ZIP with `translation-variants.json` at its root. The default file is at the root; other files are in subdirectories matching their variant IDs:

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

- A package supports 1–16 variants and must contain `default`. Each object key is the variant ID, and `default` is the default choice.
- Variant IDs match `[a-z0-9][a-z0-9-]{0,63}`; non-default IDs match their subdirectories. File paths are derived from the IDs and must not be declared in the manifest.
- Every variant needs a short bilingual `label`. Add a bilingual `description` only when its compatibility or purpose needs more explanation.
- Do not declare a format version, `primary`, file paths, hashes, sizes, achievement counts, languages, app IDs, contributors, timestamps, or Issue/PR data; automation derives them. Two variants cannot contain identical files.
- A full update resubmits the complete version set. To replace one existing variant, enter its ID in the update form and upload standalone JSON or a normal single-version ZIP.
- Each variant may contain a BIN or format 2 JSON; use the same layout with `.json` instead of `.bin` for JSON variants. Do not upload both for a variant: the bot generates BIN-derived format 1 JSON. JSON `variant_id` must match its directory.
- Languages and achievement counts are detected for each variant independently and may differ when the variants target different game versions.

## Format Restrictions On Updates

An accepted JSON-only variant can be upgraded with a real BIN using an update submission or `/update doc`. Retain the same variant ID; initial submission time and contributors are preserved. The BIN must preserve accepted text in every declared language, and automation regenerates its format 1 JSON.

An existing BIN variant cannot be replaced by standalone JSON. If both are necessary for different applicable versions, add a variant following the multi-variant rules. Updates identical to accepted files are rejected.

## Common questions

**Do I need to know how to code?** No. Use SATLI to export JSON and upload it using the GitHub form.

**Do I need to own the game or have its BIN?** No. Reliable public achievement text can be used for standalone JSON, but disclose the source and any completeness limitations.

**Why did a correctly named attachment fail validation?** Names alone are not enough. Check the bot's error for the App ID, variant ID, format, achievement API names, language coverage, and ZIP layout.

**Why is a valid submission not published yet?** Structural validation is distinct from human translation review and final merge/publication.

**Should I open an issue or update the PR?** For accepted files, use the update or error report form. For a submission already under review, correct the existing PR with the commands above.

Technical references (Chinese): [Translation JSON format](translation-json.md) · [Data integration](integration.md) · [Development and maintenance](development.md)
