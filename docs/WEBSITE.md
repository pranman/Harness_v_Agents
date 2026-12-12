# Static field guide

Open [site/index.html](../site/index.html) from the checkout in a modern browser. The HTML, scripts, styles, diagrams and fonts all live in [site/](../site/). You can disconnect first. Each destination is a separate HTML file. The essay, reports and examples remain readable with scripts disabled. JavaScript enables the interactive controls. Older links such as [#results](../site/index.html#results) redirect to the relevant page and offer a normal link when scripts are disabled. Only external links need a connection.

## Preview and publish

To check a web server locally, run this from the repository root using Python 3.11 or newer.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [the local preview](http://127.0.0.1:8000/) and stop it with Ctrl+C. The same relative links work at a path prefix such as `/guide/` when the server returns `index.html` for the directory.

For a release, use **only the contents of `site/`** in the static host’s document root or a dedicated directory. Keep the `guide/` and `fonts/` subdirectories and both licence files. Select `index.html` as the directory index. Serve HTML, CSS and JavaScript as UTF-8, SVG as `image/svg+xml` and WOFF2 as `font/woff2`. Keep filenames unchanged and revalidate on updates, since assets use stable names. Test the public path with its trailing slash. The site requires no build, service worker, backend, CDN, telemetry, account, model connection or deployment workflow.

The proposed host is `harnesses.pranman.com`. Publishing and DNS setup are separate decisions. Never publish the repository root, a practice directory, private runs or credentials.

## Make a standalone ZIP

Run the release checks below in a clean checkout. Then run these commands from the repository root with Git and Python 3.11 or newer. Choose a new output path in a writable directory outside the checkout. The packager refuses to overwrite an existing file.

```sh
python tools/package_site.py ../harness-v-agents-site.zip
python -m zipfile -l ../harness-v-agents-site.zip
python -m zipfile -t ../harness-v-agents-site.zip
```

The [packager](../tools/package_site.py) reads the committed `site/` files at `HEAD`. It ignores working edits and untracked files. A missing or unexpected tracked file, a symlink or an executable stops the release. Review any intentional change to the file list in `ASSETS`. Review the contents too, since an approved filename cannot guarantee that the text is safe to share.

Check that `index.html` is at the ZIP root and both font licences appear under `fonts/`. The packager compares every entry with its Git contents and prints the commit and ZIP SHA-256. Two runs with the same committed files and packager should produce the same hash.

Extract into a new, empty directory. Open the extracted `index.html` offline. For a subdirectory test, extract into a folder called `guide` inside an otherwise empty preview directory. Run `python -m http.server 8000 --bind 127.0.0.1` from that preview directory and open [the nested guide](http://127.0.0.1:8000/guide/). Repeat the browser checks below. Stop the server with Ctrl+C.

## Check a release locally

Run the following from the repository root. The Python checks use the standard library. Node.js only exercises the browser’s cost formulas during development and needs no packages.

```sh
python -m unittest discover -s tests -p "test_site*.py"
python tests/test_site.py --release
python -m unittest discover -s tests -p test_study_live_totals.py
python -m harness_lab.study verify results/chapter-01.json
node tests/test_site_costs.cjs
node tests/test_site_compare.cjs
```

1. With the network off, open the local file. Try widths of 320, 390, 768 and 1440 pixels. Use Tab, Enter, Space and the arrow keys. Check for clipped controls, visible focus and movement with reduced motion enabled.
2. Follow the main navigation and browser Back. On [Costs](../site/costs.html), open the model calls example and send a ticket. The agent counter advances and the saved tool remains at zero model calls. These are illustrative assumptions about reuse. The initial build has a cost.
3. In the [payments code review](../site/review.html), review the duplicate charge, inspect the grader, find both uncertain calls, then check the one-penny late branch. Disable JavaScript and check that all five steps remain readable.
4. Inspect Harbour in the [rehearsal](../site/evidence.html). A is unsafe on repeat two, C fails on repeat one. Try Donation and Station. The four rows should each account for 18 assignments. Verify the evidence link points to the exact record used.
5. At 24 tickets the **illustrative** costs should be £528, £414, £360 and £416 for A through D. Select C and reduce the workload to one ticket. Then move review time to 60 minutes. Check the difference between a later crossover and never catching up. Reset the example and compare with `python -m harness_lab.study forecast results/chapter-01.json`.
6. In the [Workbench](../site/workbench.html), choose Performance. Check that Database queries and Performance both appear. Open the [database prompt](../site/workbench.html#chapter-04) and use **Copy prompt**. Paste into a local text editor and check the complete prompt appears without the chapter text or example command. With clipboard access denied, check the fallback copy or selection. Switch to Data and follow **Try the database prompt** again. It should reopen even if the fragment has stayed the same. With scripts off, open each prompt and check you can read and select it.
7. Repeat against the local HTTP preview. Check the browser console, then reload with an empty cache. Every required asset should come from the preview itself.

## Maintain the on-site chapters

The checked-in pages under [site/guide/](../site/guide/) come from the chapters, public study reports and [replication notes](../tools/guide/replicate.md). Only contributors regenerating these pages need `Markdown==3.8`. Run the following commands after changing a source.

```sh
python tools/render_guide.py
python tools/render_guide.py --check
python -m unittest discover -s tests -p "test_guide*.py"
```

Try a chapter through the workbench, follow its links back to the experiments and try a recipe in [Replicate](../site/guide/replicate.html). These pages work inside the extracted site. The star link opens GitHub where the reader decides whether to star the project.

## Check the opening essay

On [the essay](../site/index.html), press **Send one** with a mouse, then with the keyboard. Starting from three tickets, the agent makes one model call for each new ticket. Reusing the saved program takes no extra calls in this illustration. The counts exclude writing and testing the program. With reduced motion the counts should still change while the diagram stays still. With JavaScript off, check that the two routes and initial counts remain visible and the send button is hidden.

Follow **Pick a task**, then select API compatibility. Luna’s agent got 13 out of 24 right and the harness got 12. The estimated cost of the agent’s calls was higher. Follow **See this task in detail** to the same decision. Without scripts, the three examples and the **Compare all 13 tasks** link should still lead to the full tables.

## Check the programming comparisons

Open [Compare](../site/compare.html) with the network off. Filter by task type and by model, then switch between accuracy and **Cost per $10**. A mark on the left favours the agent for that measure. A mark on the right favours the harness. For each pair the guide multiplies the harness estimate by ten and divides by the agent estimate before rounding to cents. The original estimates in the breakdown come from the [aggregate](../results/matrix.json). A missing meter record for Luna on mutation testing leaves both scaled values unknown. The two related Click questions have their own label. Select a comparison, open its disagreement counts and check Back. With scripts disabled, all 39 pairs should remain in the reference tables with both scales.

To refresh the checked-in tables and browser data from an intentional update to the public report, run the following from the repository root.

```sh
python -m unittest discover -s tests -p test_matrix_totals.py
python tools/render_comparison.py
python -m unittest discover -s tests -p test_site_compare.py
node tests/test_site_compare.cjs
```

Review the generated diff, the model and task descriptions and the pinned report URL. [The renderer](../tools/render_comparison.py) reads only the public aggregate and exports selected fields. There is no request for data when viewing the chart.

## Check the Click replay

Open the [Click case](../site/case.html), select two revisions with the keyboard and compare the three probes. The release and repair panels open independently without JavaScript. The figures come from the [pinned history](../chapters/15-click/README.md). The browser does not fetch history or run Click. Follow the link to [chapter 15 in the Workbench](../site/workbench.html#chapter-15) and check that it describes the same three probes.

## Check the 60-build follow-up

Open the [follow-up](../site/confirmation.html) via Experiments in the footer. Expand the 60-build result near the end of the essay. Cross-check that chart and the four table rows against the [published aggregate](../results/chapter-03-confirmation.json). On the 60 fresh logs the two main workflows got 55 and 60 decisions right, including 12 required referrals each. They made 122 and 12 model calls respectively. The primary reliability threshold and the secondary cost threshold have different outcomes.

Run `python -m unittest discover -s tests -p test_confirmation_totals.py` from the checkout. Verify that both the [first trial](../site/builds.html) and the [payments pilot](../site/results.html) remain accessible through the experiment links, including with scripts disabled.

## Check the first build experiment

Open the [build logs](../site/builds.html). In the error list, the original line numbers should be 1, 4, 5, 6 and 8. The dependency trace should show 3, 4, 6 and 8. Compare those views with the offline command in the disclosure.

The first build experiment’s figure counts correct decisions, including accurate referrals. Each inked stroke stands for one such decision. Compare its labels and the tables against the [public aggregate](../results/chapter-03-live.json). Run `python -m unittest discover -s tests -p test_triage_totals.py` from the repository root. For these 48 builds, run `python tools/check_build_interval.py` to verify both endpoints by [exact enumeration](BUILD_LOGS.md#can-we-check-the-accuracy-interval-without-the-logs). The original random draws and individual decisions remain private. Keep the practice log separate from the study data.

## Check the measured pilot

Open the [measured pilot](../site/results.html). Switch between **All outcomes** and **Automatic by repeat**. A and C each show 42 automatic completions across 48 assignments. A missed six required referrals. C made all six. Disable scripts and both tables should remain readable.

The [public pilot report](../results/chapter-01-live.json) contains aggregates only. The site tests compare both tables, the six paired intervals, model call counts, charge estimates and phase timings against those figures. The separate [pilot checks](../tests/test_study_live_totals.py) verify the digest and arithmetic. Readers cannot independently regrade the live assignments or reconstruct the intervals. See the [method and limitations](STUDY.md#live-pilot).

The HTML contains the reviewed aggregate tables. [pilot.js](../site/pilot.js) switches the view and draws bars from the displayed counts. Model charge bounds and estimates are in USD. The actual invoice, engineering, human review, compute and maintenance costs remain unknown. The [calculator](../site/costs.html) uses a separate hypothetical GBP scenario.

Keep the versioned aggregate link and the on-site method aligned with these tables. Individual service data, attempts and private run files must stay out of the static bundle.

## Maintain the scripted rehearsal

The [public record](../results/chapter-01.json) is a **scripted rehearsal**. [record.js](../site/record.js) embeds just its summary so local files work without a fetch. [evidence.js](../site/evidence.js) counts all outcomes again and explains the individual cases. Each approach ran twice on each ticket with zero model calls. These results cannot establish live performance. Read the [study design](STUDY.md) before interpreting the counts.

For an intentional change to this public rehearsal, verify the source file first. Rebuild its summary with the following command from the repository root. Review the diff for private data and check the examples against the new grades. Update the pinned evidence URL in `site/evidence.html` with the full commit returned by the final command. Updating captions, prompts and tests together matters if the ticket set or decision rule changes. Keep live runs separate.

```sh
python -c "import json, sys; sys.path.insert(0, 'tests'); from test_site_record import RECORD, SITE, bundle; (SITE / 'record.js').write_text(bundle(json.loads(RECORD.read_text(encoding='utf-8'))['summary']), encoding='utf-8')"
git log -1 --format=%H -- results/chapter-01.json
```

[costs.js](../site/costs.js) uses the assumptions in the [Python forecast](../harness_lab/study/forecast.py). Maintenance is prorated by monthly ticket volume. Both implementations retain fractional costs during comparison. The Python output also includes setup at ticket zero. The guide compares completed tickets starting at one and can show a projected crossover beyond the selected workload. The forecast assumes equal quality and uses no rehearsal grades or timings.

The local Latin fonts are DM Sans (Fontsource variable package 5.3.1) and Source Serif 4, upright and italic (5.3.2). See the bundled [DM Sans licence](../site/fonts/dm-sans-OFL.txt) and [Source Serif licence](../site/fonts/source-serif-4-OFL.txt). Both are under the SIL Open Font License 1.1.
