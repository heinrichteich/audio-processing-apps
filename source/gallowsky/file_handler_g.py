# File Handler
# Gallowsky 272 920 4
# Gruppe 2
# 21.06.2025

# This programme prepares the individual files for the different tasks.
# For the multitrack it was the easiest to normalise and write all files into arrays here already.
# Also I packed them in dictionaries with more parameters to access them from QT later for the mixer functions.
# After having found a suitable mix I saved start values for the mixer.

from pathlib import Path

import numpy as np
import scipy.io.wavfile as wav

import warnings

def normalise(file):
    file /= np.max(np.abs(file))
    return file

# Path manager
root_path = Path(__file__).parent.parent.parent.resolve()

# assets file path
file_path = root_path / "assets" / "gallowsky"

# panner files // comment in what you like to hear in the panner
#file_pan = file_path / "pink_noise_300_3000.wav"
file_pan = file_path / "counting.wav"
#file_pan = file_path / "bards_song_gtr.wav"

# 2-track path
two_track = file_path / "2-track"

# 2-track files
wav_file_l = two_track / "mandolin.wav"
wav_file_r = two_track / "acoustic_guitar.wav"

# multitrack path
multitrack = file_path / "multitrack"

# multitrack files
file_names = {
    "Kick": "01_Kick.wav",
    "Snare Top": "02_SnareUp.wav",
    "OH": "03_Overheads.wav",
    "Tom 1": "04_Tom1.wav",
    "Tom 2": "05_Tom2.wav",
    "Standtom": "06_Tom3.wav",
    "A-GTR": "07_AcousticGtr.wav",
    "E-GTR": "08_ElecGtr.wav",
    "Bass": "09_Bass.wav",
    "Bass Solo": "10_Bass_solo.wav",
    "Sax": "11_Sax.wav",
    "Piano": "12_Piano.wav"
}

tracks = {}

# package samplerate and normalise to 32 bit data // prepare for desk automation
for name, file_name in file_names.items():
    file_path = multitrack / file_name
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        samplerate, data = wav.read(file_path)
    data = data.astype(np.float32)
    data = normalise(data)
    tracks[name] =  {
        "samplerate": samplerate,
        "data": data,
        "volume": 1,
        "pan": 0,
        "solo": 0,
        "mute": 0
    }

# set start values acquired by trial & error
tracks["Kick"]["volume"] = 10 ** (-12/20)
tracks["Snare Top"]["volume"] = 10 ** (-16/20)
tracks["OH"]["volume"] = 10 ** (-26/20)
tracks["Tom 1"]["volume"] = 10 ** (-22/20)
tracks["Tom 2"]["volume"] = 10 ** (-28/20)
tracks["Standtom"]["volume"] = 10 ** (-24/20)
tracks["A-GTR"]["volume"] = 10 ** (-14/20)
tracks["E-GTR"]["volume"] = 10 ** (-11/20)
tracks["Bass"]["volume"] = 10 ** (-9/20)
tracks["Bass Solo"]["volume"] = 10 ** (-5/20)
tracks["Sax"]["volume"] = 10 ** (-8/20)
tracks["Piano"]["volume"] = 10 ** (-3/20)

tracks["Tom 1"]["pan"] = -60
tracks["Tom 2"]["pan"] = -50
tracks["A-GTR"]["pan"] = 100
tracks["E-GTR"]["pan"] = -100
tracks["Bass Solo"]["pan"] = -30
tracks["Sax"]["pan"] = 30