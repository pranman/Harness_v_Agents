# Static field guide

Open [site/index.html](../site/index.html) from the checkout in a modern browser. The HTML, scripts, styles, diagrams and fonts all live in [site/](../site/). You can disconnect first. JavaScript turns the walkthrough into a stepper, recalculates the forecast and displays the recorded grades. The core lesson also reads in order with scripts disabled. Only the links back to GitHub need a network connection.

## Preview and publish

To check a web server locally, run this from the repository root using Python 3.11 or newer.

```sh
python -m http.server 8000 --bind 127.0.0.1 --directory site
```

Open [the local preview](http://127.0.0.1:8000/) and stop it with Ctrl+C. The same relative links work at a path prefix such as `/guide/` when the server returns `index.html` for the directory.

For a release, copy **only the contents of `site/`** into the static host’s document root or a dedicated directory. Keep the `fonts/` subdirectory and both licence files. Select `index.html` as the directory index. Serve HTML, CSS and JavaScript as UTF-8, SVG as `image/svg+xml` and WOFF2 as `font/woff2`. Keep filenames unchanged and revalidate on updates, since assets use stable names. Test the public path with its trailing slash. There is no build command, service worker, backend, CDN, telemetry, account, model connection or deployment workflow.

The proposed host is `harnesses.pranman.com`. Publishing and DNS setup are separate decisions. Never publish the repository root, a practice directory, private runs or credentials.

## Check a release locally

Run the following from the repository root. The first three checks use the Python standard library. The last uses Node.js with no packages. Node is only used to exercise the browser’s cost formulas during development.

```sh
python -m unittest discover -s tests -p "test_site*.py"
python tests/test_site.py --release
python -m harness_lab.study verify results/chapter-01.json
node tests/test_site_costs.cjs
```

1. With the network off, open the local file. Try widths of 320, 390, 768 and 1440 pixels. Use Tab, Enter, Space and the arrow keys. Check for clipped controls, visible focus and movement with reduced motion enabled.
2. Send a ticket. The agent counter advances and the saved tool remains at zero model calls. These are illustrative assumptions about reuse. The initial build has a cost.
3. Review the duplicate charge, inspect the grader, find both uncertain calls, then check the one-penny late branch. Disable JavaScript and check that all five steps remain readable.
4. Inspect Harbour in the rehearsal. A is unsafe on repeat two, C fails on repeat one. Try Donation and Station. The four rows should each account for 18 assignments. Verify the evidence link points to the exact record used.
5. At 24 tickets the **illustrative** costs should be £528, £414, £360 and £416 for A through D. Select C and reduce the workload to one ticket. Then move review time to 60 minutes. Check the difference between a later crossover and never catching up. Reset the example and compare with `python -m harness_lab.study forecast results/chapter-01.json`.
6. In the challenge index, filter by topic. Choose a chapter and use its example to start a test plan. Try a one-off task and a high-impact decision. Download the plain text file and check the chosen test and advice. The browser creates this file locally. Reloading the page can discard the draft.
7. Repeat against the local HTTP preview. Check the browser console, then reload with an empty cache. Every required asset should come from the preview itself.

## Evidence and maintenance

The [public record](../results/chapter-01.json) is a **scripted rehearsal**. [record.js](../site/record.js) embeds just its summary so local files work without a fetch. [evidence.js](../site/evidence.js) counts all outcomes again and explains the individual cases. Each approach ran twice on each ticket with zero model calls. These results cannot establish live performance. Read the [study design](STUDY.md) before interpreting the counts.

For an intentional change to this public rehearsal, verify the source file first. Rebuild its summary with the following command from the repository root. Review the diff for private data and check the examples against the new grades. Update the pinned evidence URL in `site/index.html` with the full commit returned by the final command. Updating captions, prompts and tests together matters if the ticket set or decision rule changes. Keep live runs separate.

```sh
python -c "import json, sys; sys.path.insert(0, 'tests'); from test_site_record import RECORD, SITE, bundle; (SITE / 'record.js').write_text(bundle(json.loads(RECORD.read_text(encoding='utf-8'))['summary']), encoding='utf-8')"
git log -1 --format=%H -- results/chapter-01.json
```

[costs.js](../site/costs.js) uses the assumptions in the [Python forecast](../harness_lab/study/forecast.py). Maintenance is prorated by monthly ticket volume. Both implementations retain fractional costs during comparison. The Python output also includes setup at ticket zero. The guide compares completed tickets starting at one and can show a projected crossover beyond the selected workload. The forecast assumes equal quality and uses no rehearsal grades or timings.

The local Latin fonts are DM Sans (Fontsource variable package 5.3.1) and Source Serif 4 Italic (5.3.2). See the bundled [DM Sans licence](../site/fonts/dm-sans-OFL.txt) and [Source Serif licence](../site/fonts/source-serif-4-OFL.txt). Both are under the SIL Open Font License 1.1.
