import numpy as np
import soundfile as sf
from pathlib import Path
from file_handler import tracks

ROOT = Path(__file__).parent.parent.resolve()
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)


def render_current_mix():
    import copy
    tracks_copy = {
        name: {
            "samplerate": t["samplerate"],
            "data": t["data"].copy(),
            "volume": t["volume"],
            "pan": t["pan"],
            "solo": t["solo"],
            "mute": t["mute"],
        }
        for name, t in tracks.items()
    }

    sr = next(iter(tracks_copy.values()))["samplerate"]
    max_len = max(t["data"].shape[0] for t in tracks_copy.values())
    mix = np.zeros((max_len, 2), dtype=np.float32)
    solo = any(t["solo"] for t in tracks_copy.values())

    for t in tracks_copy.values():
        if (solo and not t["solo"]) or (not solo and t["mute"]):
            continue

        seg = t["data"][:max_len]
        actual_len = seg.shape[0]

        if seg.ndim == 1:
            seg = np.stack([seg, seg], axis=1)
        elif seg.shape[1] == 1:
            seg = np.repeat(seg, 2, axis=1)

        seg = seg * t["volume"]

        p = (100 + t["pan"]) / 200
        seg[:, 0] *= np.sqrt(1 - p)
        seg[:, 1] *= np.sqrt(p)

        mix[:actual_len] += seg

    if np.max(np.abs(mix)) > 1:
        mix = np.clip(mix, -1, 1)

    sf.write(OUT / "multitrack_mix.wav", mix, sr)
    return OUT / "multitrack_mix.wav"


if __name__ == "__main__":
    sr = next(iter(tracks.values()))["samplerate"]
    min_len = min(t["data"].shape[0] for t in tracks.values())
    mix = np.zeros((min_len, 2), dtype=np.float32)
    solo = any(t["solo"] for t in tracks.values())

    for t in tracks.values():
        if (solo and not t["solo"]) or (not solo and t["mute"]):
            continue

        seg = t["data"][:min_len]

        if seg.shape[0] < min_len:
            pad = (min_len - seg.shape[0],) + seg.shape[1:]
            seg = np.concatenate([seg, np.zeros(pad, dtype=seg.dtype)], axis=0)

        if seg.ndim == 1:
            seg = np.stack([seg, seg], axis=1)
        elif seg.shape[1] == 1:
            seg = np.repeat(seg, 2, axis=1)

        seg = seg * t["volume"]

        p = (100 + t["pan"]) / 200
        seg[:, 0] *= np.sqrt(1 - p)
        seg[:, 1] *= np.sqrt(p)

        mix += seg

    if np.max(np.abs(mix)) > 1:
        mix = np.clip(mix, -1, 1)

    sf.write(OUT / "multitrack_mix.wav", mix, sr)
    print("Rendered to output/multitrack_mix.wav")
