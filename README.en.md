# Research Data Agent

[简体中文](./README.md)　|　**English**

Research Data Agent is a Codex skill for researchers across disciplines. Describe your question and share your own data, figures, or study design. The agent helps you plan data collection, check quality, compare results, and prepare figures and reports.

If you are still planning a study, ask for a blank collection sheet. If you already have data, start with a question such as “Are these groups comparable?” or “Which records drive the difference?”

## Install directly from GitHub

Paste this message into **Codex**. The built-in skill installer downloads the skill from this repository.

```text
$skill-installer Install research-data-agent from https://github.com/JobsCai/Keyanfangfalun/tree/main/research-data-agent for my user account. Verify that SKILL.md and scripts/compare.py are present. If the skill is already installed, keep the existing copy and report its location.
```

Start a new chat and try the prompt below. If the skill is missing from the picker, restart Codex.

```text
$research-data-agent Design a blank data collection sheet for repeated observations of the same samples over time. Include units and rules for detecting duplicates.
```

Planning requires no extra packages. The optional numerical checker uses the Python 3.10+ standard library.

<details>
<summary>Manual installation for offline environments</summary>

Download the [repository ZIP](https://github.com/JobsCai/Keyanfangfalun/archive/refs/heads/main.zip) on a connected device. Extract it and copy the inner [research-data-agent](./research-data-agent/) folder into `.agents/skills/` under your home directory or project root. Check that the resulting path ends in `.agents/skills/research-data-agent/SKILL.md`.

</details>

## Features

| Task | What the agent does | Possible outputs |
| --- | --- | --- |
| Plan data collection | Define observation units, groups, variables, units, and sampling rules | Blank template, data dictionary, validation rules |
| Prepare data | Check headers, units, matching keys, missing values, and duplicates | Cleaned data and an issue log |
| Extract plotted data | Calibrate readable axes, identify series, and verify selected points | Estimates with source locations and calibration notes |
| Compare and fit | Match observations, quantify differences, and choose a suitable fitting method | Paired data, error metrics, and fit results |
| Plot and verify | Create figures and document sources, transformations, and limitations | Figures, analysis reports, and reproducible scripts |

## First use

Attach files or point to a project directory. Replace the bracketed text with your research question.

> $research-data-agent I want to investigate [research question]. Inspect the variables, units, and groups in my files. Identify which records are comparable. Preserve the original files and save the valid records, exclusions with reasons, comparison plot, and findings in a new folder.

You can also ask for a single step.

**Compare results**

> $research-data-agent Match two files by sample ID and check units and missing values. Subtract the first file’s values from the second’s, plot the distribution of differences, and list unmatched records.

**Extract a curve**

> $research-data-agent I only have a plot. Check whether either axis is logarithmic, extract the readable points, overlay them on the source for verification, and flag uncertain readings.

## Optional numerical check

From the installed `research-data-agent` directory, run the built-in synthetic example.

```sh
python scripts/compare.py
```

Expect three valid pairs, one excluded row, a mean absolute error (MAE) of 1, and a root mean square error (RMSE) of approximately 1.291.

For a UTF-8 CSV with one matched pair per row, substitute your own column names for the unique identifier `sample`, reference `before`, and candidate `after`. Choose an output directory that does not yet exist.

```sh
python scripts/compare.py data.csv --key sample --reference before --candidate after --out results
```

The checker computes `after − before` and writes valid pairs to `pairs.csv`, exclusions to `excluded.csv`, and metrics to `summary.json`. It stops on missing or duplicate IDs. Codex handles multi-file matching, unit conversions, and fitting separately according to your task.

## Built-in Origin plotting template

The GitHub installer downloads the [Origin template](./research-data-agent/assets/bandwidth.otpu) and [style settings](./research-data-agent/assets/template_style.json) with the skill. No separate template upload is needed. For an older installation, update the entire skill folder.

> $research-data-agent Plot the paired data with the bundled Origin template. Use the units in my file, label both series, and save an editable Origin project.

Origin must be installed separately to create an editable project. Python plots can use the bundled style settings when Origin is unavailable.

## Data and tools

- You can provide CSVs, spreadsheets, images, PDFs, or exported tables. Readability depends on local tools and source quality. Export proprietary formats to a common format if necessary.
- Values extracted from figures are estimates. Verify unclear axes, incompatible units, and ambiguous group definitions before interpreting the results.
- Remove unnecessary sensitive information before sharing data.
