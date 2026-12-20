# led-response-agent · Quantum-dot LED data analysis

[简体中文](./README.md) · **English**

How closely do simulated and measured external quantum efficiency (EQE) curves agree at the same voltage? This Codex skill uses Python to extract, fit, and compare curves. It can also use Origin to produce editable plots.

The included example reproduces Figures 5b and 5d from Jung et al. The paper and plotting template are included, so you can run the example without supplying your own data.

## Features

- **Choose a data source.** Check supplementary files and original measurements first. For image-derived curves, preserve the source panel and pixel coordinates.
- **Compare curves.** Fit the experimental and simulated curves separately, sample their overlapping voltage range at 0.1 V intervals, and compute mean absolute error (MAE) and root mean square error (RMSE).
- **Save the evidence.** Export CSV and JSON files, PDF, SVG, and PNG plots, and an editable project when using Origin.
- **Analyze other LED datasets.** Check DC operating points, compare optical output at matched current density, and estimate modulation bandwidth. See the [data schema](./references/schema.md).

## Quick start

Select **Code → Download ZIP** on GitHub and extract the archive. Open the directory containing `SKILL.md` and `requirements.txt`. Use **Python 3.10 or later**, preferably in a virtual environment.

Run the following commands to extract the curves and compute errors without Codex or Origin. Substitute `python3` for `python` if needed.

```sh
python -m pip install -r requirements.txt
python scripts/digitize_figure5.py --paper assets/benchmark_paper.pdf --out results --no-plots
```

Check `results/digitization_results.json` against the values below. Use a new or empty output directory for each run.

| Device | Voltage range | Matched points | MAE (percentage points) | RMSE (percentage points) |
| --- | ---: | ---: | ---: | ---: |
| Red | 1.5–5.9 V | 45 | 0.491 | 0.679 |
| Green | 2.2–7.5 V | 54 | 0.331 | 0.426 |
| Blue | 4.0–7.8 V | 39 | 0.042 | 0.056 |

These estimates come from digitizing the published figure. The script does not solve the charge transport model again. The differences describe the published curves and cannot establish predictive performance on independent data.

## Install in Codex

For natural-language interaction, install the dependencies above and choose **one** method.

**Manual installation on any platform.** Rename the extracted skill folder to `led-response-agent` and copy it to `.agents/skills/` under your home directory. Verify that the path ends in `.agents/skills/led-response-agent/SKILL.md`. For project-only use, place it under the project's `.agents/skills/` directory instead.

**Windows installer.** Open PowerShell in the project root and run

```powershell
.\install_skill.ps1
```

The installer copies the skill to `$CODEX_HOME/skills/led-response-agent`. If that variable is unset, it uses `.codex/skills/led-response-agent` under your home directory. It stops if the destination already exists.

Start a new Codex chat and type `$led-response-agent`. If it does not appear, restart Codex and check the [skills guide](https://developers.openai.com/codex/skills/). Ensure the Python environment used by Codex has the dependencies installed.

## Example prompts

**Reproduce the bundled paper**

> $led-response-agent Use the bundled paper to extract EQE curves for red, green, and blue devices from Figures 5b and 5d. Compare only overlapping voltages, calculate MAE and RMSE, save the fitted data, and identify where the curves differ most.

**Analyze a new paper**

> $led-response-agent Check the attached paper, supplementary material, and two CSV files. Verify device labels, units, and voltage ranges. Prefer the original numbers. If digitization is necessary, explain how you will calibrate the axes.

The pixel calibration is specific to the supplied paper. **New papers require panel identification, axis calibration, and adaptation of the extraction script.** For original data from the same case, supply both `--experiment-data` and `--simulation-data`. Each CSV must include `color,voltage_V,EQE_percent`. Use `red`, `green`, or `blue` for the color.

## Plotting and verification

On Windows, double-click [run_demo.cmd](./run_demo.cmd) to generate a new directory under `runs/`. The script uses the included template when Origin is available. If Origin is absent, choose Python when prompted or run

```sh
python scripts/digitize_figure5.py --paper assets/benchmark_paper.pdf --out figures --missing-origin python
```

The fallback flag applies only when Origin is absent. Python plotting requires the Arial font. See [plotting settings](./references/plotting.md).

- `digitized_eqe.csv` records pixel locations and converted voltage and EQE values for image input.
- `fitted_eqe.csv` lets you recompute differences by device, source, and voltage.
- `digitization_results.json` records provenance, calibration, metrics, and limitations.
- `plots.opju` contains worksheets and curves when using Origin.

Run `python -m unittest discover -s tests -v` to check the implementation. The generic CSVs in `examples/` contain synthetic test data, separate from the paper results.

## Source and attribution

S.-M. Jung et al. [Modelling charge transport and electro-optical characteristics of quantum dot light-emitting diodes](https://doi.org/10.1038/s41524-021-00591-9). *npj Computational Materials* **7**, 122 (2021).

The [bundled PDF](./assets/benchmark_paper.pdf) is unchanged. © The Author(s) 2021. The article is available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), except where third-party material is credited otherwise. Digitized values and redrawn curves are derived from the article. This license statement covers the article only.
