# Reusable FreeCAD batch modeling

The Python 3.12+ package separates immutable drawing inputs from geometry creation, so a family can be built in one FreeCAD session rather than launching FreeCAD per drawing. It contains no project data; the examples are synthetic.

- `Sheet` builds a flat, editable SheetMetal plate using a source-backed closed sketch.
- `FoldedSheet` accepts editable pad/pocket steps and fits the actual finished shape to verified developed dimensions: closed wires, perimeter, net area, bend count and extents. It retains the linked native SheetMetal unfolding feature. The current family gate supports one exterior and internal cutouts; it is not a catch-all for every face, rolled part or split plate.
- `run_batch` rejects duplicate draw/revision and output paths before building, never overwrites saved models, and records per-piece durations and failures without preventing unrelated jobs from running. It does not publish or count files as delivered.
- No standard, material parameter, radius, geometry or drawing revision is inferred by the engine. Family parameters, source approvals, position comparison against original curves, delivery checks and any project information must be handled separately.

## Verify

Run `python3 -B -m unittest discover -s tests` from the directory containing this README. In FreeCAD with SheetMetal installed, add this directory to the Python search path and run `examples/smoke.py` and `examples/smoke_fold.py` in a clean test working copy. These generate only synthetic parts. A test output folder is intentionally not committed.
