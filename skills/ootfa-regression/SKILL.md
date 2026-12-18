---
name: ootfa-regression
description: Verify Ootbugfix Persian Ocarina of Time USA Rev 2 BPS releases after menu, dialogue, camera, controller or gameplay changes. Use for checking translated ROM builds, SRAM compatibility and Epona regressions in this project.
---

Run from the Ootbugfix checkout. Read NEXT.md for setup and QA.md for emulator inputs. Keep all personal inputs and generated game files under ignored private/ or a disposable local build directory. Preserve the existing release until the candidate passes.

Run the bundled scripts/check.sh with the absolute paths to the Plus build tree, pinned OoTFA reference and Flips executable. It checks hosts, localized assets and patch reproducibility. Only run it when those sources and both private/us12.z64 and private/ootfa-us12-plus.z64 are available. For a source-only checkout, run python3 -m unittest -q and state which tests need private data.

For in-game changes run qa/emulator.py with a copy of the user's SRAM and the matching linker map. Check box and the east, west and south approaches with 4 and 8 MiB among runs. Review the final frame and ownership flag. Distinguish injected starting conditions from full gameplay. Check dialogue or menu captures separately for visual changes. Report the exact patch hash and remaining coverage. Stage only release patches, source, tests and guides.
