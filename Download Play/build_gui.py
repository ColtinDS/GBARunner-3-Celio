#!/usr/bin/env python3
"""A small window for build.py: pick your two files, check them, build.

It shows the SHA-1 each file must have and the SHA-1 of the file you picked,
so a wrong dump is easy to spot before building.
"""
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

# The bundled Windows Python does not add the script's folder to the path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

FILES = (
    ("GBA BIOS (16 KiB)", build.BIOS_SHA1, [("BIOS files", "*.bin"), ("All files", "*")]),
    ("DS Download Station - Volume 1 (USA or EUR)",
     (build.STATION_SHA1, build.STATION_SHA1_EUR),
     [("Nintendo DS files", "*.nds"), ("All files", "*")]),
)
TARGETS = {
    "GBARunner 3 flashcart sender (.nds)": "nds",
    "ESP32-S3 sender (.bin)": "esp32",
    "All senders, standalone runners and relay": "all",
}


class FileRow:
    """A file picker with the expected and the actual SHA-1."""

    def __init__(self, parent, label, expected, filetypes):
        self.expected = expected
        self.filetypes = filetypes
        self.path = tk.StringVar()
        self.actual = tk.StringVar(value="No file selected.")
        ttk.Label(parent, text=label, font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        row = ttk.Frame(parent)
        row.pack(fill="x", pady=(3, 2))
        ttk.Entry(row, textvariable=self.path).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Browse…", command=self.pick).pack(side="left", padx=(8, 0))
        accepted = (expected,) if isinstance(expected, str) else expected
        for region, digest in zip(("USA", "EUR") if len(accepted) > 1 else ("",), accepted):
            ttk.Label(parent, text=f"Expected SHA-1 {region}:  {digest}",
                      font=("TkFixedFont", 9)).pack(anchor="w")
        self.result = ttk.Label(parent, textvariable=self.actual, font=("TkFixedFont", 9))
        self.result.pack(anchor="w", pady=(0, 12))
        self.path.trace_add("write", lambda *_: self.check())

    def pick(self):
        selected = filedialog.askopenfilename(filetypes=self.filetypes)
        if selected:
            self.path.set(selected)

    def check(self):
        path = Path(self.path.get())
        if not path.is_file():
            self.actual.set("No file selected.")
            self.result.configure(foreground="")
            return False
        try:
            actual = build.sha1(path)
        except OSError:
            self.actual.set("Could not read this file.")
            self.result.configure(foreground="red")
            return False
        accepted = (self.expected,) if isinstance(self.expected, str) else self.expected
        matches = actual in accepted
        self.actual.set(f"This file:       {actual}  {'matches' if matches else 'does NOT match'}")
        self.result.configure(foreground="green" if matches else "red")
        return matches


class BuildWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("GBLink-DS-LinkCable-Emu Patcher")
        self.geometry("820x560")
        self.minsize(700, 460)
        self.events = queue.Queue()
        main = ttk.Frame(self, padding=16)
        main.pack(fill="both", expand=True)
        ttk.Label(main, text="Build a Download Play sender",
                  font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        ttk.Label(main, text="Choose your own GBA BIOS and DS Download Station dump. "
                             "Both files are processed locally.").pack(anchor="w", pady=(4, 14))
        self.rows = [FileRow(main, *spec) for spec in FILES]
        ttk.Label(main, text="Output").pack(anchor="w")
        self.target = ttk.Combobox(main, values=list(TARGETS), state="readonly", width=46)
        self.target.current(0)
        self.target.pack(anchor="w", pady=(3, 0))
        self.target.bind("<<ComboboxSelected>>", lambda _event: self.update_source_status())
        self.button = ttk.Button(main, text="Build", command=self.start)
        self.button.pack(anchor="w", pady=(8, 10))
        self.status = tk.StringVar(value="Choose your two files.")
        ttk.Label(main, textvariable=self.status).pack(anchor="w", pady=(0, 8))
        frame = ttk.Frame(main)
        frame.pack(fill="both", expand=True)
        self.log = tk.Text(frame, state="disabled", wrap="word", font=("TkFixedFont", 9))
        self.log.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(frame, command=self.log.yview)
        scroll.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scroll.set)
        self.update_source_status()
        self.after(100, self.drain)

    def update_source_status(self):
        missing = build.missing_source_paths(TARGETS[self.target.get()])
        self.button.configure(state="disabled" if missing else "normal")
        if missing:
            self.status.set("Source snapshot incomplete. See the missing paths below.")
            self.append("Missing source paths for this output:\n" +
                        "".join(f"  {name}\n" for name in missing))
        else:
            self.status.set("Choose your two files.")

    def append(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text)
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        missing = build.missing_source_paths(TARGETS[self.target.get()])
        if missing:
            messagebox.showerror("Incomplete source", "Missing source paths:\n" +
                                 "\n".join(missing))
            return
        if not all(row.check() for row in self.rows):
            messagebox.showerror("Wrong files", "Both files must match their expected SHA-1.")
            return
        bios, station = (row.path.get() for row in self.rows)
        command = [sys.executable, "-u", str(build.ROOT / "build.py"), "--bios", bios,
                   "--station", station, "--target", TARGETS[self.target.get()]]
        self.button.configure(state="disabled")
        self.status.set("Building…")
        threading.Thread(target=self.work, args=(command,), daemon=True).start()

    def work(self, command):
        try:
            with subprocess.Popen(command, cwd=build.ROOT, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, bufsize=1) as process:
                for line in process.stdout:
                    self.events.put(("log", line))
                self.events.put(("done", process.wait()))
        except OSError as error:
            self.events.put(("log", f"{error}\n"))
            self.events.put(("done", 1))

    def drain(self):
        while not self.events.empty():
            kind, value = self.events.get_nowait()
            if kind == "log":
                self.append(value)
                continue
            self.update_source_status()
            if value == 0:
                self.status.set(f"Build complete. Files are in {build.OUT}")
                messagebox.showinfo("Build complete", f"Files are in {build.OUT}")
            else:
                self.status.set("Build failed. See the log below.")
        self.after(100, self.drain)


if __name__ == "__main__":
    BuildWindow().mainloop()
