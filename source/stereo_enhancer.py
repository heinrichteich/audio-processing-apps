import threading
import numpy as np
import sounddevice as sd
import scipy.io.wavfile as wav
from file_handler import wav_file_l, wav_file_r
import warnings

from PyQt6.QtCore import Qt, pyqtSignal, QMetaObject, QTimer
from PyQt6.QtWidgets import (QApplication, QWidget, QSlider, QVBoxLayout,
                              QLabel, QPushButton, QButtonGroup, QHBoxLayout)

samplerate = 44100
frame_idx = 0
frames = 2048
pan_db = -7
widening_factor = 2
state_lock = threading.Lock()
stop_event = threading.Event()
finished_event = threading.Event()
is_playing = False
panning_mode = "Dry Mix"
channel = "Stereo"
file_correlation = 0
mix_correlation = 0
enhanced_mix_correlation = 0

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    samplerate_l, file_l = wav.read(wav_file_l)
    samplerate_r, file_r = wav.read(wav_file_r)

if samplerate_l == samplerate_r:
    samplerate = samplerate_l
else:
    print(f"Sample rate mismatch: left={samplerate_l}, right={samplerate_r}")

file_l = file_l.astype(np.float64)
file_r = file_r.astype(np.float64)
file_l /= np.max(np.abs(file_l))
file_r /= np.max(np.abs(file_r))


def calc_correlation(a, b):
    num = np.sum(a * b)
    denom = np.sqrt(np.sum(a ** 2) * np.sum(b ** 2))
    return num / denom if denom != 0 else 0


def mix_mono(block_l, block_r, db):
    global mix_correlation
    gain = 10 ** (db / 20)
    left = block_l + block_r * gain
    right = block_r + block_l * gain
    with state_lock:
        mix_correlation = calc_correlation(left, right)
    return np.stack((left, right), axis=-1)


def widen(stereo, factor):
    global enhanced_mix_correlation
    rms_before = np.sqrt(np.mean(stereo ** 2))
    M = (stereo[:, 0] + stereo[:, 1]) / np.sqrt(2)
    S = (stereo[:, 0] - stereo[:, 1]) / np.sqrt(2)
    S_new = S * factor
    L_new = (M + S_new) / np.sqrt(2)
    R_new = (M - S_new) / np.sqrt(2)
    out = np.stack((L_new, R_new), axis=-1)
    rms_after = np.sqrt(np.mean(out ** 2))
    out *= rms_before / rms_after  # RMS normalise to keep loudness constant
    with state_lock:
        enhanced_mix_correlation = calc_correlation(out[:, 0], out[:, 1])
    return out


def callback(outdata, frames, time, status):
    global frame_idx, file_correlation

    if status:
        print(status)

    if stop_event.is_set():
        raise sd.CallbackStop

    block_l = file_l[frame_idx:frame_idx + frames]
    block_r = file_r[frame_idx:frame_idx + frames]

    with state_lock:
        file_correlation = calc_correlation(block_l, block_r)

    if len(block_l) < frames:
        block_l = np.pad(block_l, (0, frames - len(block_l)))
        block_r = np.pad(block_r, (0, frames - len(block_r)))

    stereo = mix_mono(block_l, block_r, pan_db)

    if panning_mode == "Widened Mix":
        stereo = widen(stereo, widening_factor)

    if channel == "L":
        stereo[:, 1] = 0
    elif channel == "R":
        stereo[:, 0] = 0

    outdata[:] = stereo
    frame_idx += frames

    if frame_idx + frames > len(file_l):
        finished_event.set()
        QMetaObject.invokeMethod(gui, "file_ended", Qt.ConnectionType.QueuedConnection)
        raise sd.CallbackStop


class StereoEnhancerGUI(QWidget):
    file_ended = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Stereo Enhancer")

        layout = QVBoxLayout()

        self.label = QLabel("Press Start to begin playback")
        self.label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.pan_label = QLabel(f"Pan attenuation: {pan_db} dB")

        self.pan_slider = QSlider(Qt.Orientation.Horizontal)
        self.pan_slider.setMinimum(-32)
        self.pan_slider.setMaximum(0)
        self.pan_slider.setValue(-7)
        self.pan_slider.valueChanged.connect(self.update_pan)

        self.enhance_label = QLabel(
            f"Widening factor: {widening_factor} ({20 * np.log10(widening_factor):.1f} dB)"
        )

        self.enhance_slider = QSlider(Qt.Orientation.Horizontal)
        self.enhance_slider.setMinimum(10)
        self.enhance_slider.setMaximum(200)
        self.enhance_slider.setValue(20)
        self.enhance_slider.valueChanged.connect(self.update_widening_factor)

        start_btn = QPushButton("Start")
        start_btn.clicked.connect(self.start_stream)

        stop_btn = QPushButton("Stop")
        stop_btn.clicked.connect(self.stop_stream)

        export_btn = QPushButton("Export current mix")
        export_btn.clicked.connect(self.export_mix)

        mode_label = QLabel("Mode:")
        mode_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        mode_layout = QVBoxLayout()
        for name in ["Dry Mix", "Widened Mix"]:
            btn = QPushButton(name)
            btn.setCheckable(True)
            mode_layout.addWidget(btn)
            self.mode_group.addButton(btn)
        self.mode_group.buttons()[0].setChecked(True)
        self.mode_group.buttonClicked.connect(self.select_mode)

        output_label = QLabel("Output:")
        output_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.ch_group = QButtonGroup(self)
        self.ch_group.setExclusive(True)
        ch_layout = QVBoxLayout()
        lr_layout = QHBoxLayout()
        for name in ["L", "R"]:
            btn = QPushButton(name)
            btn.setCheckable(True)
            lr_layout.addWidget(btn)
            self.ch_group.addButton(btn)
        stereo_btn = QPushButton("Stereo")
        stereo_btn.setCheckable(True)
        ch_layout.addWidget(stereo_btn)
        self.ch_group.addButton(stereo_btn)
        ch_layout.addLayout(lr_layout)
        self.ch_group.buttons()[2].setChecked(True)
        self.ch_group.buttonClicked.connect(self.select_channel)

        self.corr_source = QLabel("Start playback to see source correlation")
        self.corr_mix = QLabel("Start playback to see mix correlation")
        self.corr_wide = QLabel("Enable widening to see widened correlation")

        self.timer = QTimer()
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.update_corr_labels)

        self.file_ended.connect(self.on_file_ended)

        layout.addWidget(self.label)
        layout.addSpacing(20)
        layout.addWidget(self.pan_label)
        layout.addWidget(self.pan_slider)
        layout.addWidget(self.enhance_label)
        layout.addWidget(self.enhance_slider)
        layout.addWidget(start_btn)
        layout.addWidget(stop_btn)
        layout.addWidget(export_btn)
        layout.addSpacing(20)
        layout.addWidget(mode_label)
        layout.addLayout(mode_layout)
        layout.addSpacing(20)
        layout.addWidget(output_label)
        layout.addLayout(ch_layout)
        layout.addSpacing(20)
        layout.addWidget(self.corr_source)
        layout.addWidget(self.corr_mix)
        layout.addWidget(self.corr_wide)
        self.setLayout(layout)

    def update_pan(self, val):
        global pan_db
        with state_lock:
            pan_db = val
        self.pan_label.setText(f"Pan attenuation: {pan_db} dB")

    def update_widening_factor(self, val):
        global widening_factor
        with state_lock:
            widening_factor = val / 10
        self.enhance_label.setText(
            f"Widening factor: {widening_factor:.1f} ({20 * np.log10(widening_factor):.1f} dB)"
        )

    def start_stream(self):
        global frame_idx, is_playing
        if is_playing:
            return
        self.timer.start()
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

    def export_mix(self):
        try:
            import soundfile as sf
            from pathlib import Path

            output_dir = Path(__file__).parent.parent / "output"
            output_dir.mkdir(parents=True, exist_ok=True)

            sign = "+" if pan_db >= 0 else ""
            filename = (
                f"stereo_enhancer_pan{sign}{pan_db}dB"
                f"_widening{widening_factor:.1f}"
                f"_{panning_mode.replace(' ', '_')}_{channel}.wav"
            )
            length = min(len(file_l), len(file_r))
            gain = 10 ** (pan_db / 20)
            left = file_l[:length] + file_r[:length] * gain
            right = file_r[:length] + file_l[:length] * gain
            mixed = np.stack((left, right), axis=-1)

            if panning_mode == "Widened Mix":
                mixed = widen(mixed, widening_factor)

            if channel == "L":
                out = mixed[:, 0:1]
            elif channel == "R":
                out = mixed[:, 1:2]
            else:
                out = mixed

            if np.max(np.abs(out)) > 1.0:
                out = np.clip(out, -1, 1)

            sf.write(output_dir / filename, out, samplerate)
            self.label.setText(f"Exported: {filename}")
        except Exception as e:
            self.label.setText(f"Export failed: {e}")

    def on_file_ended(self):
        self.label.setText("File ended")

    def select_mode(self, button):
        global panning_mode
        panning_mode = button.text()

    def select_channel(self, button):
        global channel
        channel = button.text()

    def update_corr_labels(self):
        self.corr_source.setText(f"Source correlation:  {file_correlation:.2f}")
        self.corr_mix.setText(f"Mix correlation:     {mix_correlation:.2f}")
        self.corr_wide.setText(f"Widened correlation: {enhanced_mix_correlation:.2f}")


def enhancer_task():
    global gui
    app = QApplication([])
    gui = StereoEnhancerGUI()
    gui.show()
    gui.raise_()
    app.exec()


if __name__ == "__main__":
    enhancer_task()
