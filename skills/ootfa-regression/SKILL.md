---
name: ootfa-regression
description: Verify Ootbugfix Persian Ocarina of Time USA Rev 2 BPS releases after menu, dialogue, SRAM, camera, controller or gameplay changes. Use for checking translated ROM builds, save recovery, emulator regressions and Epona fixes in this project.
---

Run from the Ootbugfix checkout. Follow NEXT.md for setup and QA.md for emulator assumptions. Store personal inputs and generated game files under ignored private/ or in a disposable local build directory. Preserve the previous release until validation passes.

Run the bundled scripts/check.sh with the absolute paths to the Plus build tree, pinned OoTFA reference and Flips executable. It checks hosts, localized assets and patch reproducibility. Only run with both private/us12.z64 and private/ootfa-us12-plus.z64 available. For a source-only checkout run python3 -m unittest -q and report which checks need private data.

For emulator testing run python3 qa/suite.py private/start.sra "$tree/build/ntsc-1.2/oot-ntsc-1.2.map" "$ref" with a backup of a normal save. Use --prefix for a local Debian Mupen64Plus installation. Select a subset via --only during debugging. Run all 13 scenarios for release. Use --resume only to continue a matching run on the same host with unchanged drivers. Report fresh and reused results separately. For suspected intermittent failures omit --resume.

Inspect final frames and ownership for east, west and south. Distinguish injected starting conditions from full gameplay. Check dialogue or menu captures separately for visual changes. Report the patch hash, remaining coverage and the next open item from ROADMAP.md. Stage only release patches, source, tests and guides.
