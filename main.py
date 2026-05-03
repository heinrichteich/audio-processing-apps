import matplotlib
matplotlib.use('TkAgg')

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os
import warnings
import subprocess

warnings.filterwarnings("ignore", category=UserWarning, module="matplotlib")

sys.path.append(os.path.join(os.path.dirname(__file__), 'source'))


def run_script(script_name, output_path):
    env = os.environ.copy()
    env['OUTPUT_SUBDIR'] = output_path
    subprocess.run([sys.executable, os.path.join('source', script_name)], env=env)


class AudioAppGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Audio Processing Apps")
        self.root.geometry("900x600")
        self.root.configure(bg='#2b2b2b')

        self.style = ttk.Style()
        self.style.theme_use('clam')
        self.style.configure('Main.TFrame', background='#2b2b2b')
        self.style.configure('Main.TLabel', background='#2b2b2b', foreground='#ffffff', font=('Segoe UI', 10))
        self.style.configure('Title.TLabel', background='#2b2b2b', foreground='#ffffff', font=('Segoe UI', 16, 'bold'))

        self.setup_ui()

    def setup_ui(self):
        main_frame = ttk.Frame(self.root, style='Main.TFrame')
        main_frame.pack(fill='both', expand=True, padx=20, pady=20)

        title = ttk.Label(main_frame, text="Audio Processing Apps", style='Title.TLabel')
        title.pack(pady=(0, 30))

        desc = ttk.Label(
            main_frame,
            text=(
                "A collection of audio processing tools: stereo panning, stereo enhancement via M/S processing, "
                "and a multitrack mixer. Select a tool below. Output files are saved to output/.\n\n"
                "Check the console for status messages."
            ),
            style='Main.TLabel',
            wraplength=800,
            justify='center'
        )
        desc.pack(pady=(0, 20))

        btn_frame = ttk.Frame(main_frame, style='Main.TFrame')
        btn_frame.pack(fill='x', pady=(0, 30))

        self.create_btn(btn_frame, "Panner",
                        "Compare linear, equal-power, and real-desk panning curves (LAWO, SSL, Stagetec, Yamaha)",
                        self.run_panner)
        self.create_btn(btn_frame, "Stereo Enhancer",
                        "M/S-based stereo widening with adjustable factor and correlation readout",
                        self.run_enhancer)
        self.create_btn(btn_frame, "Multitrack Mixer",
                        "12-track mixer with faders, panning, solo/mute, and mix export",
                        self.run_mixer)
        self.create_btn(btn_frame, "Run All",
                        "Launch all three tools in sequence",
                        self.run_all)

        self.status = ttk.Label(main_frame, text="Ready — select a tool to launch", style='Main.TLabel')
        self.status.pack(pady=(0, 0))

    def create_btn(self, parent, text, desc, command):
        btn_container = ttk.Frame(parent, style='Main.TFrame')
        btn_container.pack(fill='x', pady=8)

        btn = tk.Button(btn_container,
                        text=text,
                        command=command,
                        bg='#4a90e2',
                        fg='#ffffff',
                        font=('Segoe UI', 10, 'bold'),
                        relief='flat',
                        padx=20,
                        pady=10,
                        cursor='hand2')
        btn.pack(fill='x')

        desc_label = ttk.Label(btn_container, text=desc, style='Main.TLabel',
                               foreground='#cccccc', wraplength=800, justify='left')
        desc_label.pack(pady=(8, 0))

        btn.bind('<Enter>', lambda e: btn.configure(bg='#357abd'))
        btn.bind('<Leave>', lambda e: btn.configure(bg='#4a90e2'))

    def run_panner(self):
        self.run_scripts(['panner.py'], 'panner')

    def run_enhancer(self):
        self.run_scripts(['stereo_enhancer.py'], 'stereo_enhancer')

    def run_mixer(self):
        self.run_scripts(['mixer.py'], 'mixer')

    def run_all(self):
        self.run_scripts(['panner.py', 'stereo_enhancer.py', 'mixer.py'], 'all')

    def run_scripts(self, scripts, output_subdir):
        self.status.config(text=f"Launching {output_subdir} ...")
        self.root.config(cursor='wait')
        self.root.update()
        try:
            for script in scripts:
                run_script(script, output_subdir)
            self.status.config(text=f"{output_subdir} closed.")
            self.root.config(cursor='')
        except Exception as e:
            self.status.config(text=f"Error in {output_subdir}")
            self.root.config(cursor='')
            messagebox.showerror("Error", str(e))


def main():
    root = tk.Tk()
    app = AudioAppGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
