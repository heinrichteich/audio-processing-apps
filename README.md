# Audio Processing Apps

A collection of interactive audio processing tools built with Python, PyQt6, and sounddevice. The project covers three areas: stereo panning algorithm comparison, M/S-based stereo enhancement, and multitrack mixing.

## Tools

### Stereo Panner
Compares six panning algorithms side by side:
- **Linear** — direct L/R gain interpolation
- **Equal Power** — sqrt-law for constant perceived energy
- **Real-desk curves** — scanned panning curves from four consoles: LAWO mc², SSL 9072J, Stagetec Aurus, Yamaha DM1000

Interactive slider controls pan position during live playback. The desk curves were digitised from manufacturer data using VituixCAD2 and interpolated to a 201-point array (−100 to +100).

### Stereo Enhancer
Takes two mono sources and blends them into a stereo image, then optionally widens the result using M/S processing:
- Adjustable pan attenuation (dB) controls how much each source bleeds into the opposite channel
- Adjustable widening factor scales the Side signal; output is RMS-normalised to keep loudness constant
- Live correlation meter shows how the mix and widened signals compare to the dry sources
- Export current settings as a WAV file

### Multitrack Mixer
12-track mixer for a full band recording (kick, snare, hi-hat, overheads, bass, Rhodes, two electric guitars, lead vocal, double-track vocal):
- Per-track fader (dB), pan dial (equal-power), solo, and mute
- Starts with a tuned preset; all controls update the live mix in real time
- Export the current mix to `output/multitrack_mix.wav`

## Getting Started

```bash
pip install -r requirements.txt
python main.py
```

Select a tool from the launcher window, or use `Run All` to open them in sequence.

## Project Structure

```
audio-processing-apps/
├── main.py                   # launcher GUI
├── source/
│   ├── panner.py             # Stereo Panner
│   ├── stereo_enhancer.py    # Stereo Enhancer
│   ├── mixer.py              # Multitrack Mixer GUI
│   ├── render_mix.py         # offline mix renderer
│   ├── file_handler.py       # asset loading and track presets
│   └── graph_handler.py      # desk curve processing
├── assets/
│   ├── pinknoise.wav         # panner test signal
│   ├── 2-track/              # two mono sources for the enhancer
│   ├── multitrack/           # 12 individual track stems
│   └── curves/               # raw desk curve data (VituixCAD2 format)
├── output/                   # rendered files land here
└── requirements.txt
```

## Dependencies

- Python 3.9+
- numpy, scipy, matplotlib
- sounddevice, soundfile
- PyQt6
