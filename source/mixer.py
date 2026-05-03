<<<<<<< HEAD:source/mixer.py
=======
# Mixer 01
# Gallowsky 272 920 4
# Gruppe 2
# 22.06.2025

# This programme imports the prepared tracks from the file handler and calculates the start and end of my chosen song extract
# I designed a mixer in QT to manipulate the files in real time

# Pawel Maciwoda - One of the First

>>>>>>> ab17700c2d062a39c08dc721892684a12800f41c:source/gallowsky/mixer_01.py
import threading
import numpy as np
import sounddevice as sd
from file_handler import tracks
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QApplication, QWidget, QHBoxLayout, QVBoxLayout,
                              QLabel, QDial, QPushButton, QSlider)
import render_mix

samplerate = tracks["KickIn"]["samplerate"]
beginning = 0
min_track_length = min(track["data"].shape[0] for track in tracks.values())
end = min_track_length

frames = 512
pan_lock = threading.Lock()
stop_event = threading.Event()
finished_event = threading.Event()
is_playing = False


def callback(outdata, frames, time, status):
    global frame_idx

    if status:
        print(status)

    if stop_event.is_set():
        raise sd.CallbackStop

    mix = np.zeros((frames, 2), dtype=np.float32)
    solo_active = any(track["solo"] for track in tracks.values())

    for name, track in tracks.items():
        data = track["data"]
        block = data[frame_idx:frame_idx + frames]

        if block.ndim == 1:
            block = np.stack((block, block), axis=-1)

        if len(block) < frames:
            block = np.pad(block, ((0, frames - len(block)), (0, 0)), mode='constant')

        if solo_active:
            if not track["solo"]:
                continue
        else:
            if track["mute"]:
                continue

        block = block * track["volume"]

        with pan_lock:
            pan = track["pan"]
        p = (100 + pan) / 200
        block = block * np.array([np.sqrt(1 - p), np.sqrt(p)])

        mix += block

    max_val = np.max(np.abs(mix))
    if max_val > 1.0:
        mix /= max_val

    outdata[:] = mix
    frame_idx += frames

    if frame_idx >= end:
        finished_event.set()
        raise sd.CallbackStop


class MixerGUI(QWidget):

    def __init__(self, tracks):
        super().__init__()
        self.tracks = tracks
        self.setWindowTitle("Multitrack Mixer")
        self.mainlayout = QVBoxLayout()
        self.mixerlayout = QHBoxLayout()

        for name in self.tracks.keys():
            vbox = QVBoxLayout()

            label = QLabel(name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            dial = QDial()
            dial.setMinimum(-100)
            dial.setMaximum(100)
            dial.setValue(self.tracks[name]["pan"])
            dial.setNotchesVisible(True)
            dial.setWrapping(False)

            initial_pan = self.tracks[name]["pan"]
            if initial_pan < 0:
                pan_text = f"L{abs(initial_pan)}"
            elif initial_pan > 0:
                pan_text = f"R{initial_pan}"
            else:
                pan_text = "C"

            pan_label = QLabel(pan_text)
            pan_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            dial.valueChanged.connect(self.make_pan_handler(name, pan_label))

            solo_btn = QPushButton("Solo")
            solo_btn.setCheckable(True)
            solo_btn.setChecked(self.tracks[name]["solo"])
            solo_btn.clicked.connect(self.make_solo_handler(name))

            mute_btn = QPushButton("Mute")
            mute_btn.setCheckable(True)
            mute_btn.setChecked(self.tracks[name]["mute"])
            mute_btn.clicked.connect(self.make_mute_handler(name))

            vol_slider = QSlider(Qt.Orientation.Vertical)
            vol_slider.setMinimum(-60)
            vol_slider.setMaximum(0)
            vol_slider.setMinimumHeight(150)
            initial_db = 20 * np.log10(self.tracks[name]["volume"]) if self.tracks[name]["volume"] > 0 else -60
            initial_db = max(-60, min(0, int(initial_db)))
            vol_slider.setValue(initial_db)

            vol_label = QLabel(f"{initial_db} dB")
            vol_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

            vol_slider.valueChanged.connect(self.make_volume_handler(name, vol_label))

            vbox.addWidget(label)
            vbox.addWidget(dial)
            vbox.addWidget(pan_label)
            vbox.addWidget(solo_btn)
            vbox.addWidget(mute_btn)
            vbox.addWidget(vol_slider)
            vbox.addWidget(vol_label)

            self.mixerlayout.addLayout(vbox)

        info_layout = QVBoxLayout()
        self.info = QLabel("Ready")
        info_layout.addWidget(self.info)

        btn_layout = QVBoxLayout()

        start_btn = QPushButton("Start")
        start_btn.clicked.connect(self.start_stream)

        stop_btn = QPushButton("Stop")
        stop_btn.clicked.connect(self.stop_stream)

        export_btn = QPushButton("Export mix")
        export_btn.clicked.connect(self.export_mix)

        btn_layout.addWidget(start_btn)
        btn_layout.addWidget(stop_btn)
        btn_layout.addWidget(export_btn)

        self.mainlayout.addLayout(self.mixerlayout)
        self.mainlayout.addLayout(info_layout)
        self.mainlayout.addLayout(btn_layout)
        self.setLayout(self.mainlayout)

    def make_pan_handler(self, track_name, pan_label):
        def handler(value):
            self.tracks[track_name]["pan"] = value
            if value < 0:
                pan_label.setText(f"L{abs(value)}")
            elif value > 0:
                pan_label.setText(f"R{value}")
            else:
                pan_label.setText("C")
        return handler

    def make_solo_handler(self, track_name):
        def handler(checked):
            self.tracks[track_name]["solo"] = checked
        return handler

    def make_mute_handler(self, track_name):
        def handler(checked):
            self.tracks[track_name]["mute"] = checked
        return handler

    def make_volume_handler(self, track_name, vol_label):
        def handler(value_db):
            self.tracks[track_name]["volume"] = 10 ** (value_db / 20)
            vol_label.setText(f"{value_db} dB")
        return handler

    def start_stream(self):
        global frame_idx, is_playing
        if is_playing:
            return
        is_playing = True
        stop_event.clear()
        finished_event.clear()
        frame_idx = beginning
        self.info.setText("Playing")

        def stream_thread():
            global is_playing
            try:
                with sd.OutputStream(samplerate=samplerate, channels=2,
                                     callback=callback, blocksize=frames):
                    while not stop_event.is_set() and not finished_event.is_set():
                        sd.sleep(500)
            finally:
                is_playing = False
                self.info.setText("Stopped")

        threading.Thread(target=stream_thread, daemon=True).start()

    def stop_stream(self):
        stop_event.set()
        self.info.setText("Stopped")

    def export_mix(self):
        def render_thread():
            try:
                render_mix.render_current_mix()
                self.info.setText("Mix exported to output/multitrack_mix.wav")
            except Exception as e:
                self.info.setText(f"Export failed: {e}")

        threading.Thread(target=render_thread, daemon=True).start()
        self.info.setText("Exporting...")


if __name__ == "__main__":
    app = QApplication([])
    gui = MixerGUI(tracks)
    gui.show()
    app.exec()
