from wm.detector import detect
from wm.watermark import watermark


def forge_with_key(text, key, threshold=0.62, target=0.70, max_seconds=900):
    out, info = watermark(text, key, target=target, max_seconds=max_seconds)
    d = detect(out, key, threshold)
    return dict(text=out, flagged=d.flagged, green_fraction=d.green_fraction,
                n_edits=info["n_edits"], n_edit_types=info["n_edit_types"], seconds=info["seconds"])