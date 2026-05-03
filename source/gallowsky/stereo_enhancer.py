# stereo enhancer
# Gallowsky 272 920 4
# Gruppe 2
# 29.06.2025

# Wolf's Head and Vixen Morris - Lament // Mandolin and Acoustic Guitar

import threading
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
from file_handler_g import wav_file_l, wav_file_r
import warnings

from PyQt6.QtCore import Qt, pyqtSignal, QMetaObject, QTimer
from PyQt6.QtWidgets import QApplication, QWidget, QSlider, QVBoxLayout, QLabel, QPushButton, QButtonGroup, QHBoxLayout

# globals
samplerate = 44100
frame_idx = 0
frames = 2048
pan_db = -7
widening_factor = 2.6
state_lock = threading.Lock()
stop_event = threading.Event()
finished_event = threading.Event()
is_playing = False
panning_mode = "Originalpanning"
channel = "Stereo"
file_correlation = 0
mix_correlation = 0
enhanced_mix_correlation = 0

# read audio files, normalise
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    samplerate_file_l, file_l = wav.read(wav_file_l)
    samplerate_file_r, file_r = wav.read(wav_file_r)

if samplerate_file_l == samplerate_file_r:
    samplerate = samplerate_file_l
else:
    print(f"Samplerates are not matching. The left file has a samplerate of {samplerate_file_l}"
          f"and the right file has a samplerate of {samplerate_file_r}.")

file_l = file_l.astype(np.float64)

# I invert the guitar phase, because the correlation of both entire signals is slightly negative
# that implies phase issues which are not uncommon when a cheap DI-Box is used.
# To my ears the summation also sounds slightly more even when the phase of the guitar is inverted
file_r = -file_r.astype(np.float64)

def normalise(file):
    file /= np.max(np.abs(file))
    return file

file_l = normalise(file_l)
file_r = normalise(file_r)

def callback(outdata, frames, time, status):
    global frame_idx, pan_db, widening_factor, file_correlation

    if status:
        print(status)

    #this reacts to the stop button getting pressed
    if stop_event.is_set():
        raise sd.CallbackStop

    # calculating correlation factor
    def calc_correlation_factor(file_1, file_2):
        num = np.sum(file_1 * file_2)
        denom = np.sqrt(np.sum(file_1 ** 2) * np.sum(file_2 ** 2))
        return num / denom if denom != 0 else 0

    # mixing the file L50, R50 according to PP3-3
    def mixing_mono_files(block_l, block_r, pan_db):
        global mix_correlation
        gain = 10 ** (pan_db / 20)
        left_signal = block_l + block_r * gain
        right_signal = block_r + block_l * gain

        with state_lock:
            mix_correlation = calc_correlation_factor(left_signal, right_signal)

        return np.stack((left_signal, right_signal), axis=-1)

    def widening_stereo(stereo_block, widening_factor):
        global enhanced_mix_correlation
        rms_before = np.sqrt(np.mean(stereo_block ** 2))

        # calculating M
        M = (stereo_block[:, 0] + stereo_block[:, 1]) / np.sqrt(2)

        # calculating S
        S = (stereo_block[:, 0] - stereo_block[:, 1]) / np.sqrt(2)

        S_new = S * widening_factor
        L_new = (M + S_new) / np.sqrt(2)
        R_new = (M - S_new) / np.sqrt(2)
        stereo_new = np.stack((L_new, R_new), axis=-1)

        rms_after = np.sqrt(np.mean(stereo_new ** 2))
        gain = rms_before / rms_after
        stereo_new = stereo_new * gain

        with state_lock:
            enhanced_mix_correlation = calc_correlation_factor(stereo_new[:, 0], stereo_new[:, 1])

        return stereo_new

    block_l = file_l[frame_idx:frame_idx+frames]
    block_r = file_r[frame_idx:frame_idx+frames]

    with state_lock:
        file_correlation = calc_correlation_factor(block_l, block_r)

    if len(block_l) < frames:
        block_l = np.pad(block_l, (0, frames - len(block_l)))
        block_r = np.pad(block_r, (0, frames - len(block_r)))

    if panning_mode == "Originalpanning":
        stereo_block = mixing_mono_files(block_l, block_r, pan_db)

    elif panning_mode == "Erweitertes Panning":
        stereo_block = mixing_mono_files(block_l, block_r, pan_db)
        stereo_block = widening_stereo(stereo_block, widening_factor)

    elif panning_mode == "Differenz erweitertes Panning zu voll gepannt":
        # calculate widening stereo
        stereo_block = mixing_mono_files(block_l, block_r, pan_db)
        stereo_enhanced = widening_stereo(stereo_block, widening_factor)

        # calculate fully panned signals
        left_full = np.stack((block_l, np.zeros_like(block_l)), axis=-1)
        right_full = np.stack((np.zeros_like(block_r), block_r), axis=-1)

        # calculate the difference
        stereo_block = stereo_enhanced - (left_full + right_full)

    if channel == "L":
        stereo_block[:, 1] = 0
    elif channel == "R":
        stereo_block[:, 0] = 0
    else:
        pass

    outdata[:] = stereo_block

    frame_idx += frames

    if frame_idx + frames > len(file_l):
        finished_event.set()
        QMetaObject.invokeMethod(gui, "file_ended", Qt.ConnectionType.QueuedConnection)
        raise sd.CallbackStop

# GUI
class PannerGUI(QWidget):
    #must be class attribute
    file_ended = pyqtSignal()

    def __init__(self):
        super().__init__()

        # creating and adjusting window
        self.setWindowTitle("Stereo Enhancer")
        #self.setFixedWidth(400)

        # creating layout
        self.layout = QVBoxLayout()

        # creating label
        self.label = QLabel(f"Start drücken, um Wiedergabe zu beginnen!")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # creating label
        self.pan_label = QLabel(f"Pan level in dB: {pan_db}")

        # creating pan_slider
        self.pan_slider = QSlider(Qt.Orientation.Horizontal)
        self.pan_slider.setMinimum(-32)
        self.pan_slider.setMaximum(0)
        self.pan_slider.setValue(-7)
        # connecting slider change to event
        self.pan_slider.valueChanged.connect(self.update_pan)

        # creating label
        self.enhance_label = QLabel(f"Stereoerweiterungsfaktor: {widening_factor} = {20 * np.log10(widening_factor):.1f} dB")

        # creating stereo_enhance_slider
        self.enhance_slider = QSlider(Qt.Orientation.Horizontal)
        self.enhance_slider.setMinimum(10)
        self.enhance_slider.setMaximum(200)
        self.enhance_slider.setValue(20)
        # connecting slider change to event
        self.enhance_slider.valueChanged.connect(self.update_widening_factor)

        # creating button
        self.start_button = QPushButton("Start")
        #connecting button press to event
        self.start_button.clicked.connect(self.start_stream)

        # creating button
        self.stop_button = QPushButton("Stop")
        #connecting button press to event
        self.stop_button.clicked.connect(self.stop_stream)

        # info text
        self.section = QLabel("Wahl des Pannings:")
        self.section.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # button section 1
        buttons_1 = ["Originalpanning", "Erweitertes Panning", "Differenz erweitertes Panning zu voll gepannt"]
        self.button_group_1 = QButtonGroup(self)
        self.button_group_1.setExclusive(True)

        self.button_layout_1 = QVBoxLayout()

        for name in buttons_1:
            btn = QPushButton(name)
            btn.setCheckable(True)
            self.button_layout_1.addWidget(btn)
            self.button_group_1.addButton(btn)

        first_button = self.button_group_1.buttons()[0]
        first_button.setChecked(True)

        self.button_group_1.buttonClicked.connect(self.select_panning_mode)

        # creating label
        self.output = QLabel(f"Wahl der Ausgabe:")
        self.output.setAlignment(Qt.AlignmentFlag.AlignCenter)

        # button section 2
        buttons_2 = ["L", "R", "Stereo"]
        self.button_group_2 = QButtonGroup(self)
        self.button_group_2.setExclusive(True)

        self.button_layout_2 = QVBoxLayout()

        self.inner_button_layout_2 = QHBoxLayout()

        for name in buttons_2:
            if name != "Stereo":
                btn = QPushButton(name)
                btn.setCheckable(True)
                self.inner_button_layout_2.addWidget(btn)
                self.button_group_2.addButton(btn)

        self.stereo_button = QPushButton("Stereo")
        self.stereo_button.setCheckable(True)

        self.button_layout_2.addWidget(self.stereo_button)
        self.button_group_2.addButton(self.stereo_button)
        self.button_layout_2.addLayout(self.inner_button_layout_2)

        self.button_group_2.buttons()[2].setChecked(True)

        self.button_group_2.buttonClicked.connect(self.select_channel)

        # write correlation factors
        self.files = QLabel(f"Starten, um Korrelationsgrad der Originaldateien anzuzeigen!")
        self.mix = QLabel(f"Starten, um Korrelationsgrad der Originalmischung anzuzeigen!")
        self.enhanced_mix = QLabel(f"Erweitertes Panning aktivieren, um Korrelationsgrad der erweiterten Mischung anzuzeigen!")

        # set timer
        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_labels)

        # use external signal to trigger event
        self.file_ended.connect(self.on_file_ended)

        # adding widgets to layout
        self.layout.addWidget(self.label)
        self.layout.addSpacing(20)
        self.layout.addWidget(self.pan_label)
        self.layout.addWidget(self.pan_slider)
        self.layout.addWidget(self.enhance_label)
        self.layout.addWidget(self.enhance_slider)
        self.layout.addWidget(self.start_button)
        self.layout.addWidget(self.stop_button)
        self.layout.addSpacing(20)
        self.layout.addWidget(self.section)
        self.layout.addLayout(self.button_layout_1)
        self.layout.addSpacing(20)
        self.layout.addWidget(self.output)
        self.layout.addLayout(self.button_layout_2)
        self.layout.addSpacing(20)
        self.layout.addWidget(self.files)
        self.layout.addWidget(self.mix)
        self.layout.addWidget(self.enhanced_mix)

        self.setLayout(self.layout)

    def update_pan(self, val):
        global pan_db
        with state_lock:
            pan_db = val
        self.pan_label.setText(f"Pan level in dB: {pan_db}")

    def update_widening_factor(self, val):
        global widening_factor
        with state_lock:
            widening_factor = val / 10
        self.enhance_label.setText(f"Stereoerweiterungsfaktor: {widening_factor:.1f} = {20 * np.log10(widening_factor):.1f} dB")

    def start_stream(self):
        global frame_idx, stop_event, is_playing

        # as long as sounddevice plays, a second press does nothing
        if is_playing:
            return

        self.timer.start()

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

    def select_panning_mode(self, button):
        global panning_mode
        panning_mode = button.text()

    def select_channel(self, button):
        global channel
        channel = button.text()

    def update_labels(self):
        global file_correlation, mix_correlation, enhance_correlation
        self.files.setText(f"Korrelationsfaktor der Orignaldateien: {file_correlation:.2f}")
        self.mix.setText(f"Korrelationsfaktor der Originalmischung: {mix_correlation:.2f}")
        self.enhanced_mix.setText(f"Korrelationsfaktor der erweiterten Mischung: {enhanced_mix_correlation:.2f}")

def enhancer_task():
    global gui
    app = QApplication([])
    gui = PannerGUI()
    gui.show()
    gui.raise_()
    app.exec()

if __name__ == "__main__":
    enhancer_task()