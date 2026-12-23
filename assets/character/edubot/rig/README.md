# EduBot semantic rig

`rig.json` maps extracted component filenames to semantic body-part names and facial variants.

Validate it from the repository root:

```bash
python tools/edubot_rig.py
python -m unittest discover -s tests -v
```

## Important calibration status

The extracted sprite sheet contains 24 alpha-connected components. The mapping is a first semantic classification based on the uploaded preview. Pivot values are normalized initial estimates, not final joint measurements.

Before implementing animation, calibrate:
- overall character scale and neutral placement;
- head/neck and shoulder anchors;
- elbow and wrist anchors;
- hip, knee, and ankle anchors;
- overlap order and limb attachment offsets.

The default head component already contains a face. The blank screen component is an alternative base for a future expression compositor; do not draw it over the default head. Facial overlay parts are separate assets and still need positional calibration.
