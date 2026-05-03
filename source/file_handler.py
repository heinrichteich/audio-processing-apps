from pathlib import Path
import numpy as np
import scipy.io.wavfile as wav
import warnings


def normalise(file):
    file /= np.max(np.abs(file))
    return file


root_path = Path(__file__).parent.parent.resolve()
assets = root_path / "assets"

file_pan = assets / "pinknoise.wav"

two_track = assets / "2-track"
wav_file_l = two_track / "03_UkeleleMic.wav"
wav_file_r = two_track / "07_LeadVox.wav"

multitrack = assets / "multitrack"

_track_files = {
    "KickIn":     "01_KickIn.wav",
    "KickOut":    "02_KickOut.wav",
    "SnareUp":    "03_SnareUp.wav",
    "SnareDown":  "04_SnareDown.wav",
    "HiHat":      "05_HiHat.wav",
    "OH":         "06_Overheads.wav",
    "Bass":       "09_Bass.wav",
    "Rhodes":     "10_Rhodes.wav",
    "E-GTR1":     "11_ElecGtr01.wav",
    "E-GTR2":     "13_ElecGtr02.wav",
    "LeadVox":    "14_LeadVox.wav",
    "LeadVoxDT":  "15_LeadVoxDT.wav",
}

tracks = {}

for name, filename in _track_files.items():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        samplerate, data = wav.read(multitrack / filename)
    data = normalise(data.astype(np.float32))
    tracks[name] = {
        "samplerate": samplerate,
        "data": data,
        "volume": 1,
        "pan": 0,
        "solo": 0,
        "mute": 0,
    }

# initial mix preset (tuned by ear)
tracks["KickIn"]["volume"]    = 10 ** (-2 / 20)
tracks["KickOut"]["volume"]   = 10 ** (-4 / 20)
tracks["SnareUp"]["volume"]   = 10 ** (-3 / 20)
tracks["SnareDown"]["volume"] = 10 ** (-7 / 20)
tracks["HiHat"]["volume"]     = 10 ** (-8 / 20)
tracks["OH"]["volume"]        = 10 ** (-8 / 20)
tracks["Bass"]["volume"]      = 10 ** (-4 / 20)
tracks["Rhodes"]["volume"]    = 10 ** (-10 / 20)
tracks["E-GTR1"]["volume"]    = 10 ** (-9 / 20)
tracks["E-GTR2"]["volume"]    = 10 ** (-7 / 20)
tracks["LeadVox"]["volume"]   = 10 ** (-1 / 20)
tracks["LeadVoxDT"]["volume"] = 10 ** (-3 / 20)

tracks["HiHat"]["pan"]   = -30
tracks["E-GTR1"]["pan"]  =  40
tracks["E-GTR2"]["pan"]  = -40
