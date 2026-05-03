import threading
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
from file_handler import file_pan
from PyQt6.QtCore import Qt, pyqtSignal, QMetaObject
from PyQt6.QtWidgets import (QApplication, QWidget, QSlider, QVBoxLayout,
                              QLabel, QPushButton, QButtonGroup)
from graph_handler import desk_curves
import warnings

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    samplerate, input_file = wav.read(file_pan)

input_file = input_file.astype(np.float32)

if input_file.ndim == 1:
    input_file = np.stack((input_file, input_file), axis=-1)

input_file /= np.max(np.abs(input_file))

frame_idx = 0
frames = 512
pan = 0
pan_lock = threading.Lock()
stop_event = threading.Event()
finished_event = threading.Event()
is_playing = False
position = "C"
panning_mode = "Linear"


def callback(outdata, frames, time, status):
    global frame_idx

    if status:
        print(status)

    if stop_event.is_set():
        raise sd.CallbackStop

    block = input_file[frame_idx:frame_idx + frames]

    with pan_lock:
        if panning_mode == "Linear":
            p = (100 + pan) / 200
            left_gain = 1 - p
            right_gain = p

        elif panning_mode == "Equal Power":
            p = (100 + pan) / 200
            left_gain = np.sqrt(1 - p)
            right_gain = np.sqrt(p)

        else:
            # desk curves only store right-channel values; mirror index for left
            idx = 100 + pan
            left_gain = 10 ** (desk_curves[panning_mode][200 - idx] / 10)
            right_gain = 10 ** (desk_curves[panning_mode][idx] / 10)

    if len(block) < frames:
        outdata[:len(block)] = block
        outdata[len(block):] = 0
        finished_event.set()
        QMetaObject.invokeMethod(gui, "file_ended", Qt.ConnectionType.QueuedConnection)
        raise sd.CallbackStop
    else:
        outdata[:] = block * [left_gain, right_gain]

    frame_idx += frames


class PannerGUI(QWidget):
    file_ended = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Stereo Panner")
        self.setFixedWidth(400)

        layout = QVBoxLayout()
        self.label = QLabel("Pan: C")

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(-100)
        self.slider.setMaximum(100)
        self.slider.setValue(0)
        self.slider.valueChanged.connect(self.update_pan)

        start_btn = QPushButton("Start")
        start_btn.clicked.connect(self.start_stream)

        stop_btn = QPushButton("Stop")
        stop_btn.clicked.connect(self.stop_stream)

        section = QLabel("Select panning algorithm")
        section.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        btn_layout = QVBoxLayout()
        for name in ["Linear", "Equal Power", "LAWO mc²", "SSL 9072J", "Stagetec Aurus", "Yamaha DM1000"]:
            btn = QPushButton(name)
            btn.setCheckable(True)
            btn_layout.addWidget(btn)
            self.button_group.addButton(btn)
        self.button_group.buttons()[0].setChecked(True)
        self.button_group.buttonClicked.connect(self.select_curve)

        self.file_ended.connect(self.on_file_ended)

        layout.addWidget(self.label)
        layout.addWidget(self.slider)
        layout.addWidget(start_btn)
        layout.addWidget(stop_btn)
        layout.addWidget(section)
        layout.addLayout(btn_layout)
        self.setLayout(layout)

    def update_pan(self, val):
        global pan, position
        with pan_lock:
            pan = val
        position = "L" if pan < 0 else "R" if pan > 0 else "C"
        self.label.setText(f"Pan: {position}" if pan == 0 else f"Pan: {position}{abs(pan)}")

    def start_stream(self):
        global frame_idx, is_playing
        if is_playing:
            return
        is_playing = True
        stop_event.clear()
        finished_event.clear()
        frame_idx = 0
        self.label.setText("Playing")

        def stream_thread():
            global is_playing
            try:
                with sd.OutputStream(samplerate=samplerate, channels=2,
                                     callback=callback, blocksize=frames):
                    while not stop_event.is_set() and not finished_event.is_set():
                        sd.sleep(500)
            finally:
                is_playing = False

        threading.Thread(target=stream_thread, daemon=True).start()

    def stop_stream(self):
        stop_event.set()
        self.label.setText("Stopped")

    def on_file_ended(self):
        self.label.setText("File ended")

    def select_curve(self, button):
        global panning_mode
        panning_mode = button.text()
        print(f"Panning mode: {panning_mode}")


if __name__ == "__main__":
    app = QApplication([])
    gui = PannerGUI()
    gui.show()
    app.exec()
