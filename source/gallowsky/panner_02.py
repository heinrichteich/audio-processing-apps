# Panner 02
# Gallowsky 272 920 4
# Gruppe 2
# 28.06.2025

# This programme uses a linear, constant energy panning and four individual panning curves derived from four common sound desks and makes them comparable.
# A selection of sound files is possible through the file handler

import threading
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
from file_handler_g import file_pan
from PyQt6.QtCore import Qt, pyqtSignal, QMetaObject, QTimer
from PyQt6.QtWidgets import QApplication, QWidget, QSlider, QVBoxLayout, QLabel, QPushButton, QButtonGroup
from graph_handler import desk_curves
import warnings

# read audio file
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    samplerate, input_file = wav.read(file_pan)

input_file = input_file.astype(np.float32)

# mono to stereo
if input_file.ndim == 1:
    input_file = np.stack((input_file, input_file), axis=-1)

# normalise
input_file /= np.max(np.abs(input_file))

# globals
frame_idx = 0
frames = 512
pan = 0
pan_lock = threading.Lock()
stop_event = threading.Event()
finished_event = threading.Event()
is_playing = False
position = "C"
panning_mode = "Lineares Panning"
level_center = 0
level_left = 0
level_right = 0

def callback(outdata, frames, time, status):
    global frame_idx

    if status:
        print(status)

    #this reacts to the stop button getting pressed
    if stop_event.is_set():
        raise sd.CallbackStop

    def calc_level(left_gain, right_gain):
        def calc_level_center(left_gain, right_gain):
            global level_center
            level_center = 20 * np.log10((left_gain + right_gain) / 1)
            #print(f"Center level @ fullscale: {level_center:.1f} dB.")

        def calc_level_left(left_gain):
            global level_left
            level_left = 20 * np.log10(left_gain / 1)
            #print(f"Left level @ fullscale: {level_left:.1f} dB.")

        def calc_level_right(right_gain):
            global level_right
            level_right = 20 * np.log10(right_gain / 1)
            #print(f"Right level @ fullscale: {level_right:.1f} dB.")

        calc_level_left(left_gain)
        calc_level_right(right_gain)
        calc_level_center(left_gain, right_gain)

    block = input_file[frame_idx:frame_idx+frames]

    with pan_lock:
        if panning_mode == "Lineares Panning":
            locked_pan = (100 + pan) / 200
            left_gain = 1 - locked_pan
            right_gain = locked_pan
            calc_level(left_gain, right_gain)

        elif panning_mode == "Panning mit konstanter Leistung":
            locked_pan = (100 + pan) / 200
            left_gain = np.sqrt(1 - locked_pan)
            right_gain = np.sqrt(locked_pan)
            calc_level(left_gain, right_gain)

        # I only scanned the values of the curve for the right channel
        # that's why I need to read inverted for the left channel
        elif panning_mode == "LAWO mc²":
            locked_pan = 100 + pan
            left_gain = 10 ** ((desk_curves[panning_mode][200-locked_pan])/20)
            right_gain = 10 ** ((desk_curves[panning_mode][locked_pan])/20)
            calc_level(left_gain, right_gain)

        elif panning_mode == "SSL 9072J":
            locked_pan = 100 + pan
            left_gain = 10 ** ((desk_curves[panning_mode][200 - locked_pan]) / 20)
            right_gain = 10 ** ((desk_curves[panning_mode][locked_pan]) / 20)
            calc_level(left_gain, right_gain)

        elif panning_mode == "Stagetec Aurus":
            locked_pan = 100 + pan
            left_gain = 10 ** ((desk_curves[panning_mode][200 - locked_pan]) / 20)
            right_gain = 10 ** ((desk_curves[panning_mode][locked_pan]) / 20)
            calc_level(left_gain, right_gain)

        elif panning_mode == "Yamaha DM1000":
            locked_pan = 100 + pan
            left_gain = 10 ** ((desk_curves[panning_mode][200 - locked_pan]) / 20)
            right_gain = 10 ** ((desk_curves[panning_mode][locked_pan]) / 20)
            calc_level(left_gain, right_gain)

    if len(block) < frames:
        outdata[:len(block)] = block
        outdata[len(block):] = 0
        #here the finished event is set at the end of all blocks
        finished_event.set()
        #gives signal to QT
        QMetaObject.invokeMethod(gui, "file_ended", Qt.ConnectionType.QueuedConnection)
        #the callback gets stopped
        raise sd.CallbackStop
    else:
        outdata[:] = block * [left_gain, right_gain]

    frame_idx += frames

# GUI
class PannerGUI(QWidget):
    #must be class attribute
    file_ended = pyqtSignal()

    def __init__(self):
        super().__init__()

        # creating and adjusting window
        self.setWindowTitle("Stereo Panner")
        self.setFixedWidth(400)

        # creating layout
        self.layout = QVBoxLayout()

        # creating label
        self.label = QLabel("Pan: C")

        # creating slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(-100)
        self.slider.setMaximum(100)
        self.slider.setValue(0)
        # connecting slider change to event
        self.slider.valueChanged.connect(self.update_pan)

        # creating button
        self.start_button = QPushButton("Start")
        #connecting button press to event
        self.start_button.clicked.connect(self.start_stream)

        # creating button
        self.stop_button = QPushButton("Stop")
        #connecting button press to event
        self.stop_button.clicked.connect(self.stop_stream)

        # info text
        self.section = QLabel("Auswahl des Panning-Algorithmus")
        self.section.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # button section
        buttons = ["Lineares Panning", "Panning mit konstanter Leistung", "LAWO mc²", "SSL 9072J", "Stagetec Aurus", "Yamaha DM1000"]
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)

        self.button_layout = QVBoxLayout()

        for name in buttons:
            btn = QPushButton(name)
            btn.setCheckable(True)
            self.button_layout.addWidget(btn)
            self.button_group.addButton(btn)

        first_button = self.button_group.buttons()[0]
        first_button.setChecked(True)

        self.button_group.buttonClicked.connect(self.select_curve)

        self.center_label = QLabel("")
        self.left_label = QLabel("")
        self.right_label = QLabel("")

        # set timer
        self.timer = QTimer()
        self.timer.setInterval(500)
        self.timer.timeout.connect(self.update_labels)

        # use external signal to trigger event
        self.file_ended.connect(self.on_file_ended)

        # adding widgets to layout
        self.layout.addWidget(self.label)
        self.layout.addWidget(self.slider)
        self.layout.addSpacing(20)
        self.layout.addWidget(self.start_button)
        self.layout.addWidget(self.stop_button)
        self.layout.addSpacing(20)
        self.layout.addWidget(self.section)
        self.layout.addLayout(self.button_layout)
        self.setLayout(self.layout)

    def update_pan(self, val):
        global pan
        global position

        with pan_lock:
            pan = val

        if pan < 0:
            position = "L"
        elif pan > 0:
            position = "R"
        else:
            position = "C"
        if pan == 0:
            self.label.setText(f"Pan: {position}")
        else:
            self.label.setText(f"Pan: {position}{abs(pan)}")

    def start_stream(self):
        global frame_idx, stop_event, is_playing

        # as long as sounddevice plays, a second press does nothing
        if is_playing:
            return

        self.timer.start()
        self.layout.addSpacing(20)
        self.layout.addWidget(self.center_label)
        self.layout.addWidget(self.left_label)
        self.layout.addWidget(self.right_label)

        is_playing = True

        # clears stop_events
        stop_event.clear()
        finished_event.clear()

        # resets frame idex to read the file from the beginning
        frame_idx = 0

        #set label
        self.label.setText("Wiedergabe gestartet")

        # stream def
        def stream_thread():
            global is_playing
            try:
                with sd.OutputStream(samplerate=samplerate, channels=2, callback=callback, blocksize=frames):
                    while not stop_event.is_set() and not finished_event.is_set():
                        #relieves CPU-stress and only checks every 500 ms for stop events
                        sd.sleep(500)
            # when try is completely done finally sets in and changes flag to enable play again
            finally:
                is_playing = False
        # deamon = True ends the thread when the main thread gets interrupted (e.g. closing the GUI window)
        threading.Thread(target=stream_thread, daemon=True).start()

    def stop_stream(self):
        global stop_event
        stop_event.set()
        self.label.setText("Wiedergabe gestoppt")

    def on_file_ended(self):
        self.label.setText("Das File ist zu Ende")

    def select_curve(self, button):
        global panning_mode
        selection = button.text()
        panning_mode = selection
        print(f"Selected curve: {panning_mode}")

    def update_labels(self):
        global level_center, level_left, level_right
        self.center_label.setText(f"Rechnerischer Center-Pegel für 0dB Signal: {level_center:.1f} dB.")
        self.left_label.setText(f"Rechnerischer Links-Pegel für 0dB Signal: {level_left:.1f} dB.")
        self.right_label.setText(f"Rechnerischer Rechts-Pegel für 0dB Signal: {level_right:.1f} dB.")

def panner_task():
    global gui
    app = QApplication([])
    gui = PannerGUI()
    gui.show()
    gui.raise_()
    app.exec()

if __name__ == "__main__":
    panner_task()