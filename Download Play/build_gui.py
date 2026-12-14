"""Simple Windows file picker for the local Download Play builder."""

from pathlib import Path
from tkinter import Tk, filedialog, messagebox

from build_bin import CONFIG, ROOT, build


def main():
    root = Tk()
    root.withdraw()
    station = filedialog.askopenfilename(
        title="Select your DS Download Station Volume 1 (USA) dump",
        filetypes=[("Nintendo DS image", "*.nds"), ("All files", "*")])
    if not station:
        return
    bios = filedialog.askopenfilename(
        title="Select your 16 KiB retail GBA BIOS",
        filetypes=[("BIOS image", "*.bin"), ("All files", "*")])
    if not bios:
        return
    output = filedialog.asksaveasfilename(
        title="Save ESP32 firmware image", initialdir=str(ROOT),
        initialfile=CONFIG["output_name"], defaultextension=".bin",
        filetypes=[("ESP32 firmware image", "*.bin")])
    if not output:
        return
    try:
        destination, size, digest = build(Path(station), Path(bios), Path(output))
    except (OSError, ValueError, IndexError, KeyError) as error:
        messagebox.showerror("Build failed", str(error))
        return
    messagebox.showinfo("Build complete", f"{destination}\n{size:,} bytes\nSHA-256 {digest}")


if __name__ == "__main__":
    main()
