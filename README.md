# HotspotFinder

**English** · [한국어](README_KO.md)

HotspotFinder identifies protein–protein interfaces in a PDB complex and compares how different local tools predict the effect of replacing each interface residue with alanine. Use the residue heatmap, sequence and 3D structure to inspect candidates and see where the tools agree. Use the **한국어 / English** buttons in the top bar to switch the interface language. The browser remembers your choice.

**[Step-by-step user guide](docs/USER_GUIDE.md)**

[Development notes (Korean)](docs/DEVELOPMENT_NOTES.md) — implementation issues, solutions, testing, project structure, execution units, and design decisions.

## Quick start

**Offline demo** — Extract the GitHub ZIP and double-click [HotspotFinder-Demo.html](HotspotFinder-Demo.html). This single file works without internet, Python or WSL. Explore the saved 1JDH heatmap, rankings, residue details and simplified 3D trace, or download the displayed rows as CSV. New calculations and imports require the full app.

**Full app on Windows** — Clone the repository or extract the ZIP, then double-click [HotspotFinder.cmd](HotspotFinder.cmd). The launcher uses an existing WSL Ubuntu distribution, including versioned releases such as Ubuntu-24.04. If Ubuntu is missing, press **I** to install it and set up WSL if needed. Approve any Windows prompts and create the Ubuntu account when asked. If Windows needs a restart, double-click the launcher again afterwards. In Ubuntu you can also run `bash scripts/start.sh` or, with Python 3 installed, the command below.

```sh
python3 scripts/launch.py
```

Both `git clone` and GitHub **Download ZIP** include the built interface in `frontend/dist/`. Normal startup skips Node.js, npm and the UI build. The first setup needs internet access for Python dependencies and any missing system packages. On Ubuntu, the launcher uses apt and may ask for your `sudo` password. If setup fails, the saved demo is available directly from the HTML file.

On Windows, the CMD launcher copies the application to `~/.local/share/hotspotfinder/windows/<id>/` in Ubuntu. Each Windows project folder has its own workspace, shown in the console. Keep using the same folder to reuse the Python environment, saved analyses and tools. Existing `.hotspotfinder/` and `.engines/` directories in the original folder remain linked in place. On macOS and Linux the runtime stays in the project directory.

Open the [local app](http://127.0.0.1:8765/) in your browser. Press Ctrl+C in the launch terminal to stop it.

**EvoEF and SAAMBE-3D install and validate automatically in the background on first launch.** Cloning the repository only downloads the project files. Saved results remain available if an engine download fails.

**To view saved results**, select **1JDH 결과 열기** (Open 1JDH results) on the home screen. The [bundled demo](examples/1JDH/) includes the structure and 159 precomputed FoldX, EvoEF and SAAMBE-3D scores across 53 residues. No calculation engines are needed. The Flex ddG sample contains illustrative averages and is excluded from comparisons by default. The initial consensus thresholds are for demonstration only.

| Platform | Launch method |
| --- | --- |
| macOS | Prepare Python 3 and Xcode Command Line Tools. Run the command above or double-click [HotspotFinder.command](HotspotFinder.command). |
| Linux | Run `bash scripts/start.sh` on Ubuntu. Prepare dependencies manually on systems without apt. |
| Windows | Double-click [HotspotFinder.cmd](HotspotFinder.cmd) to launch inside WSL2 Ubuntu and open the app in your Windows browser. |

End-to-end platform verification covers macOS on Apple Silicon. User-reported Windows verification, recorded on 2026-11-28, confirms normal operation of the app and the EvoEF and SAAMBE-3D engines. FoldX and Flex ddG were excluded from that Windows check and remain unverified on Windows. The Windows launch instructions use WSL2. Standalone Linux end-to-end verification remains pending.

## Install calculation engines

The app enables each engine after a local test calculation succeeds. You can open the 1JDH demo while setup runs. **Jobs** shows progress and logs. If setup fails or you cancel it, use **Jobs → Retry** after resolving the issue. Restarting preserves configured engines and does not repeat failed or cancelled installations. To skip scheduling new automatic installs, launch with `HOTSPOT_AUTO_INSTALL=0 python3 scripts/launch.py`. Manual installation remains available under **Engines**.

| Engine | Installation | Score for a single alanine substitution |
| --- | --- | --- |
| EvoEF 1.1 | Compile the pinned source from the app | Difference in `ComputeBinding` scores between paired mutant and wild-type structures, in native EvoEF units |
| FoldX | Select the official archive for your platform | Difference in `AnalyseComplex` interaction energies for the selected partners, in kcal/mol |
| Flex ddG | Select a Rosetta archive with the executable and database | Change in the bound–unbound score difference between mutant and wild type, in Rosetta energy units (REU) |
| SAAMBE-3D | Install the isolated CPU environment and regression model | Structure-based prediction of binding ΔΔG, in kcal/mol |

End-to-end engine verification is pending for Flex ddG. Windows verification also remains pending for FoldX.

EvoEF needs Git and a C++ compiler. On macOS, install Xcode Command Line Tools. On Ubuntu or WSL2, install Git and `build-essential`. The installer can reuse a matching local source checkout. [Pinned source versions](third_party/sources.json)

For FoldX and Rosetta, obtain an archive from the provider under the applicable terms. The app accepts archives up to 8 GiB compressed and 20 GiB extracted. Use the advanced settings to connect an existing installation or a larger distribution. [FoldX distribution](https://foldxsuite.crg.eu/licensing-and-services) · [Rosetta downloads](https://rosettacommons.org/software/download/)


## Analyze a complex

1. Load a PDB file or choose **Load 1JTG example** to open the bundled [1JTG example](examples/1JTG_AB.pdb).
2. Choose a model, the two binding partners, the chains to scan and an interface distance cutoff.
3. Review the interface residues, select the residues and engines, and start the calculation.
4. Select a residue in the default heatmap to inspect it in the sequence and 3D viewer. Switch to the table for a numerical view.
5. Optionally run Flex ddG on selected candidates for a follow-up analysis.
6. Export a CSV or a ZIP containing the original and normalized structures, residue mapping, settings, logs and file hashes.

### Interface definition and residue mapping

The default interface cutoff is **5 Å** (configurable from 2 to 12 Å). A residue on a scan chain belongs to the interface if any of its heavy atoms falls within the cutoff of a heavy atom on the opposite partner. The distance column reports the closest qualifying pair. Eligible interface residues are selected by default.

For residues with alternate locations, the app selects the conformer with the highest summed occupancy and retains shared atoms. The engine input uses normalized chain IDs and residue numbers. The mapping records the original model, chain, residue number and insertion code and preserves numbering gaps. Alanine is excluded from scanning and glycine is optional. Unsupported cofactors, nonstandard residues or missing backbone atoms in the selected partners require structure preparation.

### Score direction and consensus

A positive score indicates predicted weakening of binding upon alanine substitution. Each engine has its own threshold and supporting evidence. A residue qualifies for consensus when at least two engines have completed scores with applicable thresholds and at least two thirds of those engines meet or exceed their respective thresholds. Thresholds start empty.

## Compare with SAAMBE-3D

Wait for **SAAMBE-3D** to show **Ready** under **Engines**. The installer uses an available Conda or micromamba installation. If neither is present, it downloads micromamba for the platform and verifies the archive hash.

Choose one chain per binding partner. SAAMBE-3D processes the selected residues as a single batch with one repeat. The app passes experimental conditions from the original PDB remarks to the regression model, which applies its own defaults for missing fields. [Official model and usage](https://github.com/delphi001/SAAMBE-3D/tree/182a2746c8adb7434f1ac28c111e6b3f031c59e7)

## Interpret results

Under **결과 해석** (Results analysis), every engine with completed results is selected by default. Use the checkboxes to change the comparison. The statistics use residues with all planned repeats completed under the latest settings for every selected engine. Expand the exclusion summary to see which results were left out and why.

- **Score agreement.** The scatterplot shows each engine's scores in its own units. Spearman's ρ summarizes rank agreement on shared residues. Selecting two or more engines also displays a correlation matrix.
- **Top candidates.** Set the number of candidates (*K*) to see the shared residues and the Jaccard index (intersection size divided by union size). All ties at the cutoff are included.
- **Residue ranking.** The app ranks residues by descending score within each engine and averages the ranks with equal weight. Filter by rank spread or disagreement in sign, then select a residue to inspect its structure and scores.
- **Threshold sensitivity.** Enter a positive threshold to preview which residues meet or exceed it. To use the threshold for consensus, enter the supporting evidence and save it.
- **Comparison CSV.** Each row contains the original residue identity, engine, score, unit, rank, repeat count, standard deviation and a fingerprint identifying the calculation settings.

## Job execution and reproducibility

Analyses, jobs and managed installations are stored under `.hotspotfinder/`. Set `HOTSPOT_DATA` to use another directory. After installation, calculations, the bundled Mol* viewer and exports work locally. Jobs continue when the browser is refreshed or closed. Shutting down the app interrupts active jobs. After an abnormal shutdown, interrupted jobs are marked as failed and can be retried. The default concurrency is one job.

The FastAPI service and a separate worker share a local SQLite job queue. For each residue and engine, results aggregate successful repeats from the latest applicable configuration and repeat plan. A retry replaces the earlier attempt for the same repeat. The app reports the mean and, for two or more successful repeats, the sample standard deviation.

To trace an exported score, find the residue in `residue_mapping.csv`, then inspect the corresponding `jobs/<job-id>/result.json` in the ZIP. It records the engine configuration and fingerprint, normalized input hash, repeat number and raw output values. Use `file_hashes.json` to check the SHA-256 hashes of the archived job files.

## Development checks

From a development checkout, install the test dependencies before running pytest. To rebuild the interface locally, use Node.js 22 and npm. The [frontend workflow](.github/workflows/frontend-bundle.yml) rebuilds the UI when frontend sources change on `main` and commits changed assets to `frontend/dist/`. The repository must allow GitHub Actions to push to `main`. If a branch rule prevents this, include the rebuilt files in your own commit.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/pytest -q
npm --prefix frontend ci
npm --prefix frontend run build
```

With the app running, the following command installs EvoEF, runs an example through the app, compares its scores with direct engine output and checks the export.

```sh
.venv/bin/python scripts/smoke_local.py --install
```

[Product requirements and scientific references (Korean)](docs/PRODUCT_SPEC.md)
