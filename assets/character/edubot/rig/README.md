# EduBot semantic rig and assembly

`rig.json` maps extracted sprite components to semantic body-part names.
`layout.json` provides the first neutral assembly layout on a transparent 560x640 canvas.

Run from the repository root:

```bash
python tools/edubot_rig.py
python tools/edubot_assemble.py
python -m unittest discover -s tests -v
```

The assembler writes `assembly.png` (transparent) and `assembly_preview.png` (checkerboard preview). Use `--show-pivots` to display approximate joint anchors.

## Calibration status

The layout is an initial visual-fit estimate based on the extracted sprite preview. It is not yet a production skeleton. Review the assembled preview and adjust layer centers/sizes in `layout.json`, then calibrate joint pivots and overlap order before adding rotation or animation.

The head component includes the default face. The blank face screen and eye/mouth pieces are alternatives for a later expression compositor; do not overlay them on the default head.
