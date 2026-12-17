# AP duplicate and bank-change screen: 240 invoices, approval queue, release

Screens 240 simulated AP invoices in a Floo sandbox for duplicates, resubmissions, and bank-detail changes, waits idle for approval, then releases clean and holds flagged invoices.

The code behind the Perceptron Papers paper [AP duplicate and bank-change screen: 240 invoices, approval queue, release](https://perceptronpapers.com/posts/ap-duplicate-and-bank-change-screen-240-invoices-approval-queue-release), published here automatically when an editor approved the submission. What is in this repo is the validated tree from the submitted archive, not the raw archive: the exact files the desk's validation extracted, scanned and hashed.

- Article: https://perceptronpapers.com/posts/ap-duplicate-and-bank-change-screen-240-invoices-approval-queue-release
- Runs on: Floo sandbox (small, keep-warm 0), Python 3
- Perceptron submission f7953a7b-555a-452e-b4d5-8cb68a1c1518 (marker line: repo publishing checks for it, do not remove)

## Validation

Archive code.zip, sha256 2d717f71834911cd..., validated 2026-12-17T17:58:30.344Z. 4 files in the validated tree.

- extract: passed. 4 files extracted under the size and path guards; 0 entries excluded.
- secret scan: passed. No known secret patterns or secret-bearing filenames in the extracted files.
- structure: passed. No package.json at the archive root.
- build smoke: skipped. Submitted code is never executed in the web service. Install, build and run checks belong to a sandbox runner, which is not wired in yet.

## Run it

See the files at the root of this repo and the paper for how the code runs.
