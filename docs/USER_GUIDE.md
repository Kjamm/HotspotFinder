# HotspotFinder user guide

**English** · [한국어](USER_GUIDE_KO.md) · [Project README](../README.md)

[Development notes (Korean)](DEVELOPMENT_NOTES.md)

Choose **Open 1JDH results** to explore saved predictions while the engines install. Choose **Load 1JTG example** to set up and run a new calculation.

## 1. Launch the app

**Offline demo** — Save [HotspotFinder-Demo.html](../HotspotFinder-Demo.html) in advance and open it in a browser. This single file lets you search and sort 53 residues, select rows to inspect the scores and highlighted Cα position, drag to rotate the trace and export the visible rows with all three engine scores. The initial thresholds and Flex ddG averages are illustrative.

**Full app on Windows** — Connect to the internet for initial setup.

1. Clone the repository or extract the entire ZIP, then double-click [HotspotFinder.cmd](../HotspotFinder.cmd). If WSL lists Ubuntu or a versioned release such as Ubuntu-24.04, the launcher uses the first match without changing the default distribution.
2. If Ubuntu is missing, press **I** to install it. The launcher requests administrator approval if WSL needs setup. If prompted to restart, restart Windows and double-click the launcher again. Select **I** again if Ubuntu is still missing.
3. Create your Ubuntu username and password when prompted. If Ubuntu is not registered yet, open Ubuntu from the Start menu, finish setup and press **R** in the launcher.
4. The launcher installs missing Ubuntu packages with apt. Enter your Ubuntu password if prompted for `sudo`. Both the clone and ZIP include the web interface. Normal startup needs no Node.js or npm. If dependency setup fails, the launcher tries to open the offline demo.
5. The CMD launcher shows the Ubuntu workspace under `~/.local/share/hotspotfinder/windows/<id>/`. Reopen the same Windows folder to reuse its environment and analyses. A different project path gets a separate workspace. Existing data directories in older Windows checkouts stay in place.

From an Ubuntu terminal, you can also run `bash scripts/start.sh` in the project directory.

If you already have Python 3, you can use the following command.

```sh
python3 scripts/launch.py
```

Leave the terminal open. If the browser does not open automatically, open the [local app](http://127.0.0.1:8765/). Choose **English** in the top bar to match the labels in this guide. The browser remembers your choice.

On macOS you can also double-click `HotspotFinder.command`. On Linux, launch from a terminal. On Windows, run the command and install engines inside Ubuntu on WSL2, then open the local app in your Windows browser. End-to-end platform testing covers Apple Silicon macOS. User-reported verification recorded on 2026-11-28 also confirms normal operation on Windows, including EvoEF and SAAMBE-3D. FoldX and Flex ddG were excluded from the Windows check. Standalone Linux end-to-end testing remains pending.

EvoEF and SAAMBE-3D install automatically on first launch. On macOS, prepare Python 3 and Xcode Command Line Tools. Keep the server running until **Jobs** shows the installation and validation checks have finished. To skip scheduling new installations, use `HOTSPOT_AUTO_INSTALL=0 python3 scripts/launch.py`.

### Quick demo with saved 1JDH results

1. On Windows, use the launcher described above. Allow time for the first Python and system package downloads.
2. Select **Open 1JDH results**. Explore the structure and heatmap, then select a row in the ranking table to see its details. The comparison starts with 53 shared residues from FoldX, EvoEF and SAAMBE-3D.
3. The Flex ddG sample is the mean of the three scores in different units. It illustrates CSV import and is excluded from the default comparison. The initial consensus thresholds are unvalidated examples.
4. **Recent analyses → 1JDH · Demo** reopens your local copy. Opening the demo again preserves your edits. Deleting that copy and reopening the demo restores the bundled data. Local edits are lost on deletion.

## 2. Run your first analysis with 1JTG

1. Open **Interface analysis → Load 1JTG example**. Set **Partner 1** to A, **Partner 2** to B and **Chains to scan** to A. This asks which residues on chain A contact chain B.
2. Leave the interface cutoff at **5 Å** and click **Inspect interface**. The sequence, 3D view and residue heatmap appear. At this stage the app has identified contacts. The engine columns fill when calculations finish.
3. Follow installation and the example calculation under **Jobs**. Continue when EvoEF shows **Ready**. If you skipped automatic setup, choose **Engines → EvoEF → Install and validate**.
4. Reopen the example under **Recent analyses**. Eligible interface residues are initially checked. For a short first run, clear the header checkbox in **Per-residue results**, then check two or three eligible rows. Clicking a residue label focuses it in the structure. Its checkbox controls whether it will be calculated.
5. Under **Run calculations**, select EvoEF, leave **Repeats** at 1 and click **Calculate … residues**. Open **Jobs** to follow progress. Return to the analysis and click a scored residue to see the value, units and run details. With one successful repeat, the standard deviation (SD) is blank.
6. To compare another engine, select it and submit the same residues. Open **Results analysis** and check the two engines. With at least two shared, fully calculated residues, you can inspect their mean ranks.

## 3. Set up your own complex

Choose **Load PDB** or drop a `.pdb` or `.ent` file on the upload area. Use PDB format, up to 20 MB. For an mmCIF structure, export it as PDB first and check the chain identifiers after conversion.

| Control | How to choose |
| --- | --- |
| Structure model | Select the model whose coordinates you want to analyze. |
| Partner 1 / Partner 2 | Select the chains on each side of the interaction. Each group needs at least one chain and the groups must be disjoint. |
| Chains to scan | Choose which partner chains will receive alanine substitutions. To inspect the other side too, include its chains here. |
| Interface cutoff (Å) | The default is 5 Å, with 2–12 Å allowed. A residue qualifies when a heavy atom lies within this distance of a heavy atom on the opposite partner. |
| Include Gly→Ala | Off by default. Enable it if you want to include glycine substitutions, which add a side chain. Native alanine is always excluded from scanning. |

After **Inspect interface**, use **All residues / manual selection** to include eligible scan-chain residues outside the distance cutoff. Search by original PDB label, such as `A:Y105`. The header checkbox affects only the eligible rows currently displayed. Clearing a search or changing a filter can reveal additional checked residues, so review **Selected residues** before submitting.

## 4. Choose an engine and track the job

| Engine | Setup in **Engines** | Run settings and score |
| --- | --- | --- |
| EvoEF | The app compiles and checks EvoEF on first launch. | Native EvoEF binding score units. |
| FoldX | Obtain the official distribution for your platform and choose **Install from archive**. | Change in interaction energy for the selected partners, in kcal/mol. |
| SAAMBE-3D | The app prepares and checks the CPU environment and model on first launch. | Exactly one chain per partner. Selected residues run as a batch with one repeat. Predicted binding ΔΔG in kcal/mol. |
| Flex ddG | Install from a Rosetta archive containing the executable and database. | Check the residues of interest and use the separate **Flex ddG follow-up** panel. The default ensemble size is 35. Scores are in REU. |

For existing installations, enter the absolute executable path and any required data directory in advanced settings. Save and run the test calculation. **Ready** means the example input ran and its output could be read. End-to-end engine verification is still pending for Flex ddG. [Installation details and distribution links](../README.md#install-calculation-engines)

The default is one concurrent job. Adjust **Concurrent jobs** under **Engines** or set the per-job **Time limit (s)** before submission. Selecting SAAMBE-3D locks the standard run to one repeat. Submit other engines separately if you want multiple repeats. You can navigate away or close the browser while the local service runs. In **Jobs**, open **Log** for a failed job, resolve the reported issue and retry. Stop the app with Ctrl+C in the launch terminal after jobs finish.

### Import results calculated on a server

Above the residue table, choose the **Calculation tool** (such as Flex ddG), then click **Choose results CSV**. A template is optional. Use a UTF-8 text file with column headers and comma, semicolon or tab separators. For example:

```csv
residue,ddg
A:Y105,1.25
```

Use actual residue identifiers from your analysis. The preview detects common headers. Check the **Residue number or label** and **Score column** selections, or map unfamiliar headers manually. Bare numbers work when they identify a single residue on the scan chains. For ambiguous numbers, include chain and insertion code. Three-letter wild-type names in a separate column are also supported. For multiple tools in one file choose **Use tool column from CSV**. For a tool outside the list choose **Other tool** and enter its name and unit.

Check the score unit and click **Add to results**. A unit in the CSV takes precedence over the fallback unit. Enter final alanine-substitution scores for the same structure, model and partners, with positive values indicating weaker binding. Original Rosetta state energies must first be summarized into one final score per residue. Scores from the same tool share one column. When a residue has both local and imported scores, its cell lists each value and unit. Hover over a score to see its source. Imports are saved with the analysis. Reimporting the same filename replaces its previous dataset after all rows pass validation. The ZIP includes imports as `external_scores.json`. Consensus uses local jobs. **Results analysis** also counts imported scores for supported tools. Each tool uses one comparison source, defaulting to completed local results or the CSV covering the most residues. Switch files with **Comparison source**. A demonstration CSV of averaged scores retains its own unit and should be interpreted as a derived score.

Native mCSM-PPI2 CSV headers such as `res-number` and `mcsm-ppi2-prediction` are detected automatically. When no tool is selected, this format also selects mCSM-PPI2 and kcal/mol. Results on partner chains outside the selected scan chains are excluded only after their residue identities match the structure, and the import confirmation reports their count. Unknown or mismatched residues reject the import.

Select **mCSM-PPI2** in the import panel for externally computed results. Its native negative scores indicate weaker binding, so automatic mode reverses the sign for display and ranking. If your file is already normalized, choose **Input score convention → Positive means weaker binding (already normalized)**. [Official mCSM-PPI2 example](https://biosig.lab.uq.edu.au/mcsm_ppi2/results_prediction/example_list)

## 5. Read the results

- **Heatmap and Table.** A positive score indicates predicted weaker binding after the alanine substitution. A dash means no result is available. Read each column in its own units and compare residues within that column. Switch to **Table** to read the numbers without color. A count such as `2/3` means two of three planned repeats have completed. The displayed mean uses successful repeats, with sample SD from two or more.
- **Results analysis.** Check the engines you want to compare. The comparison uses residues with all repeats complete under the latest configuration in every selected engine. Open **Cohort and exclusions** if fewer residues appear than you expected. Spearman’s ρ measures agreement in rank. The top-K overlap counts ties at the boundary, and the Jaccard index is the intersection divided by the union. A lower mean rank places a residue nearer the top across engines. A large rank spread flags disagreement worth inspecting.
- **Consensus thresholds.** After an engine produces results, enter a positive threshold in its displayed units and record the benchmark, reference or protocol that supports it. The **Threshold sensitivity** preview shows how many residues would pass. Save the threshold to apply it. In **Consensus**, the three counts mean engines supporting the call / engines assessed / engines with a run for that residue. For example, `2 / 3 / 4` meets the rule because two of three assessed engines support the residue. The rule requires at least two assessed engines and support from at least two thirds of those assessed. A blank threshold leaves the score visible and excludes that engine from the call. A consensus candidate is a prediction for experimental follow-up.

## 6. Export or revisit an analysis

| Action | What you receive |
| --- | --- |
| **Per-residue results → CSV** | `hotspots.csv`, with a row per residue, engine and result source. Includes local and imported scores, units, repeat counts, status and threshold support, including rows for engines without scores. The source and score direction are recorded. If the same engine has several sources, select one source before reimporting. |
| **Results analysis → Comparison CSV** | The current comparison of shared completed residues, including ranks, SD and configuration fingerprints. The link appears when the comparison has shared results. |
| **Per-residue results → Full archive** | A ZIP with the original and normalized PDBs, residue mapping, analysis settings, results and available job files. |

To trace a score back to the structure, find its original chain, residue number and insertion code in `residue_mapping.csv`. Read the engine chain and number on the same row, then inspect the corresponding `jobs/<job-id>/result.json`. Reopen saved analyses from **Recent analyses**. The default local data directory is `.hotspotfinder/` under the active workspace.

To delete one analysis, select the trash icon next to it under **Recent analyses**. Confirming permanently removes its results, imported scores, and job history. The original PDB and other analyses of that file are preserved. Queued or running jobs must finish or be cancelled first.

## Troubleshooting

**If Windows setup stops**, read the error and retry with **I** when offered. If the launcher cannot find wsl.exe, check Windows updates. For manual setup, run `wsl --install -d Ubuntu` in Administrator PowerShell. WSL2 inside a Windows VM requires nested virtualization. [Microsoft WSL installation guide](https://learn.microsoft.com/en-us/windows/wsl/install) · [Virtualization troubleshooting](https://learn.microsoft.com/en-us/windows/wsl/troubleshooting)

If the WSL error menu appears, press **R** after setting up Ubuntu to retry the full app, **D** to open the saved demo or **Q** to quit.

| What you see | What to check |
| --- | --- |
| The calculation button is disabled | Check at least one eligible residue and a ready engine. For SAAMBE-3D, check the one-chain-per-partner setting. |
| No interface residues appear | Clear search and filters. Check the selected model, both partners and scan chains. Review the distance cutoff and confirm the chains physically contact in that structure. |
| The app reports missing atoms or unsupported cofactors | Expand the structure preparation record and inspect the original PDB. Prepare a supported structure and load it as a new analysis. The app preserves numbering gaps and does not build missing loops. |
| A score is visible but the comparison or consensus is empty | Check for unfinished repeats, different residue sets or older engine configurations. For consensus, also check that at least two engines have applicable saved thresholds. |
