# Research Data Agent

[简体中文](./README.md)　|　**English**

Research Data Agent is a Codex skill for researchers across disciplines. Describe your question and share your own data, figures, or study design. The agent helps you plan data collection, check quality, compare results, and prepare figures and reports.

If you are still planning a study, ask for a blank collection sheet. If you already have data, start with a question such as “Are these groups comparable?” or “Which records drive the difference?”

## Features

| Task | What the agent does | Possible outputs |
| --- | --- | --- |
| Plan data collection | Define observation units, groups, variables, units, and sampling rules | Blank template, data dictionary, validation rules |
| Prepare data | Check headers, units, matching keys, missing values, and duplicates | Cleaned data and an issue log |
| Extract plotted data | Calibrate readable axes, identify series, and verify selected points | Estimates with source locations and calibration notes |
| Compare and fit | Match observations, quantify differences, and choose a suitable fitting method | Paired data, error metrics, and fit results |
| Plot and verify | Create figures and document sources, transformations, and limitations | Figures, analysis reports, and reproducible scripts |

## Installation

Use a version of [Codex that supports skills](https://developers.openai.com/codex/skills/). Planning alone requires no additional Python installation. The optional numerical checker uses the Python 3.10+ standard library.

1. Select **Code → Download ZIP** on GitHub and extract the archive.
2. Find the folder directly containing [SKILL.md](./SKILL.md). Rename it to `research-data-agent`, removing any `-main` suffix.
3. Copy the entire folder to one of the locations below. Create missing parent directories as needed.

| Scope | Final file path |
| --- | --- |
| Windows user | `%USERPROFILE%\.agents\skills\research-data-agent\SKILL.md` |
| macOS or Linux user | `~/.agents/skills/research-data-agent/SKILL.md` |
| Current project only | `<project-root>/.agents/skills/research-data-agent/SKILL.md` |

4. Open your research project in Codex, start a new chat, and type `$research-data-agent`. If the skill does not appear, check for an extra directory level and restart Codex.

## First use

Attach files or point to a project directory. Replace the bracketed text with your research question.

> $research-data-agent I want to investigate [research question]. Inspect the variables, units, and groups in my files. Identify which records are comparable. Preserve the original files and save the valid records, exclusions with reasons, comparison plot, and findings in a new folder.

You can also ask for a single step.

**Plan a study**

> $research-data-agent I will observe the same samples at several time points. Design a blank data sheet with separate fields for sample ID, time, and replicate number. Suggest rules to prevent duplicate entries.

**Compare results**

> $research-data-agent Match two files by sample ID and check units and missing values. Subtract the first file’s values from the second’s, plot the distribution of differences, and list unmatched records.

**Extract a curve**

> $research-data-agent I only have a plot. Check whether either axis is logarithmic, extract the readable points, overlay them on the source for verification, and flag uncertain readings.

## Optional numerical check

From the extracted skill folder, run the built-in synthetic example.

```sh
python scripts/compare.py
```

Expect three valid pairs, one excluded row, a mean absolute error (MAE) of 1, and a root mean square error (RMSE) of approximately 1.291.

For a UTF-8 CSV with one matched pair per row, substitute your own column names for the unique identifier `sample`, reference `before`, and candidate `after`. Choose an output directory that does not yet exist.

```sh
python scripts/compare.py data.csv --key sample --reference before --candidate after --out results
```

The checker computes `after − before` and writes valid pairs to `pairs.csv`, exclusions to `excluded.csv`, and metrics to `summary.json`. It stops on missing or duplicate IDs. Codex handles multi-file matching, unit conversions, and fitting separately according to your task.

## Data and tools

- You can provide CSVs, spreadsheets, images, PDFs, or exported tables. Readability depends on local tools and source quality. Export proprietary formats to a common format if necessary.
- Values extracted from figures are estimates. Verify unclear axes, incompatible units, and ambiguous group definitions before interpreting the results.
- Plotting can use available Python libraries. For an Origin project, install Origin and provide any required template. Remove unnecessary sensitive information before sharing data.
