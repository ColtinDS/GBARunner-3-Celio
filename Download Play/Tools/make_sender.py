#!/usr/bin/env python3
"""Build the DS Download Play sender: a HaxxStation-patched DS Download Station.

This is a Python port of Gericom's dspatch (https://github.com/Gericom/dspatch),
limited to what DSGBALink needs, so the sender can be built on Windows and Linux.
It produces byte-identical output to dspatch.exe.

    make_sender.py STATION.nds CLIENT.nds OUTPUT.nds

STATION is your own dump of "DS Download Station - Volume 1 (USA)". CLIENT is
the .nds the sender delivers over DS Download Play.

The HaxxStation exploit (by Gericom, shutterbug2000 and Apache Thunder) works
like this: the Download Station normally sends RSA-signed demos to other DS
systems. Its menu file is replaced with one that lists the client, and the
client's header is rewritten so the receiving DS loads a small piece of code
over the signature check, which then jumps into the unsigned client.

dspatch has no license file, so its binary data (HaxxStation server, icon and
exploit code) is not copied into this repository. It is read from Gericom's
published source, downloaded once from a fixed commit and cached.
"""
import argparse
import hashlib
import re
import struct
import sys
import urllib.request
from pathlib import Path

STATION_SHA1 = "f18b55f3e1259c03e10d0ecb549693b42905ceb5"

DSPATCH_COMMIT = "32856c4b68c8e45d90fe135d5555a4596fbd2955"
DSPATCH_SOURCE_URL = (f"https://raw.githubusercontent.com/Gericom/dspatch/{DSPATCH_COMMIT}"
                      "/dspatch/DownloadStationPatcher.cs")
DSPATCH_SOURCE_SHA1 = "0fd5749108579405287008de14fc6eaaeb1e8a25"
CACHE_DIR = Path(__file__).resolve().parent.parent / "build" / "cache"

CREDIT_TOUCH_1 = "HaxxStation by Gericom,"
CREDIT_TOUCH_2 = "shutterbug2000, Apache Thunder"
STATION_TITLE = "HaxxStation\nBy Gericom, shutterbug2000\nand Apache Thunder"
# The original demos removed from the Download Station's ds_demo folder.
REMOVED_DEMOS = ("ANDEdemo", "AGFEdemo", "AMFEclip", "AMTEdemo", "APTEdemo",
                 "ATTEdemo", "ATTEpush", "testcode", "AMCEdemo")


# ---- CRC16 (Nintendo DS header / banner) ------------------------------------

def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc


# ---- HaxxStation data from Gericom's dspatch source -------------------------

def load_haxxstation_data():
    """Return the byte arrays dspatch embeds, from the pinned upstream source."""
    cached = CACHE_DIR / f"DownloadStationPatcher-{DSPATCH_COMMIT[:12]}.cs"
    if not cached.is_file():
        print(f"Downloading HaxxStation data from {DSPATCH_SOURCE_URL}")
        with urllib.request.urlopen(DSPATCH_SOURCE_URL, timeout=30) as response:
            source = response.read()
        if hashlib.sha1(source).hexdigest() != DSPATCH_SOURCE_SHA1:
            raise ValueError("The downloaded dspatch source does not match the expected file")
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cached.write_bytes(source)
    if hashlib.sha1(cached.read_bytes()).hexdigest() != DSPATCH_SOURCE_SHA1:
        raise ValueError(f"{cached} is damaged; delete it to download it again")
    text = cached.read_text(encoding="utf-8-sig")
    arrays = {}
    for name in ("haxxStationIconImage", "haxxStationIconPltt", "haxxStationServer",
                 "exploitData", "arm7Fix"):
        match = re.search(r"byte\[\]\s+" + name + r"\s*=\s*\{(.*?)\};", text, re.S)
        if not match:
            raise ValueError(f"{cached.name} does not contain {name}; delete it to download again")
        arrays[name] = bytes(int(value, 16) for value in re.findall(r"0x([0-9A-Fa-f]{2})", match.group(1)))
    expected = {"haxxStationIconImage": 512, "haxxStationIconPltt": 32, "haxxStationServer": 330,
                "exploitData": 92, "arm7Fix": 56}
    for name, size in expected.items():
        if len(arrays[name]) != size:
            raise ValueError(f"{name} is {len(arrays[name])} bytes, expected {size}")
    return arrays


# ---- Text helpers matching .NET's ASCII / UTF-16 handling --------------------

def ascii_bytes(text):
    """Encode like .NET Encoding.ASCII: anything outside ASCII becomes '?'."""
    return text.encode("ascii", errors="replace")


def read_ascii(data):
    return data.decode("ascii", errors="replace").replace("�", "?").replace("\0", "")


def read_utf16(data):
    return data.decode("utf-16-le", errors="replace").replace("\0", "")


def align(out, boundary, fill):
    while len(out) % boundary:
        out.append(fill)


# ---- NDS file system (a directory tree, like dspatch's SFSDirectory) --------

class Directory:
    def __init__(self, name, parent=None):
        self.name = name
        self.parent = parent
        self.subdirs = []
        self.files = []  # [name, data]
        self.dir_id = 0

    def walk_files(self):
        """Files in NitroFS order: this directory's files, then each subdirectory."""
        yield from self.files
        for subdir in self.subdirs:
            yield from subdir.walk_files()

    def count_dirs(self):
        return len(self.subdirs) + sum(d.count_dirs() for d in self.subdirs)

    def subdir(self, name):
        return next(d for d in self.subdirs if d.name == name)

    def file(self, name):
        return next(f for f in self.files if f[0] == name)


# ---- NDS ROM ------------------------------------------------------------------

class Rom:
    """An NDS ROM, read and written the same way as dspatch's Nitro.NDS class."""

    def __init__(self, data):
        self.header = bytearray(data[:0x160])
        h = self.field
        main_offset, main_size = h(0x20), h(0x2C)
        self.arm9 = data[main_offset:main_offset + main_size]
        # A Nitro SDK footer may follow the ARM9 binary.
        footer = data[main_offset + main_size:main_offset + main_size + 12]
        self.arm9_footer = footer if footer[:4] == b"\x21\x06\xc0\xde" else None
        self.arm7 = data[h(0x30):h(0x30) + h(0x3C)]
        self.arm9_overlays = [data[h(0x50) + i:h(0x50) + i + 32] for i in range(0, h(0x54), 32)]
        self.arm7_overlays = [data[h(0x58) + i:h(0x58) + i + 32] for i in range(0, h(0x5C), 32)]
        fat = data[h(0x48):h(0x48) + h(0x4C)]
        self.file_data = []
        for i in range(0, len(fat), 8):
            top, bottom = struct.unpack_from("<II", fat, i)
            self.file_data.append(data[top:bottom])
        self.fnt = data[h(0x40):]  # parsed on demand by to_file_system()
        self.banner = None
        if h(0x68):
            self.banner = Banner(data[h(0x68):h(0x68) + 0x840])
        # dspatch keeps the 0x88 bytes after the ROM (RSA signature area) when present.
        rom_size = h(0x80)
        self.rsa_signature = data[rom_size:rom_size + 0x88] if rom_size + 0x88 <= len(data) else None

    def field(self, offset):
        return struct.unpack_from("<I", self.header, offset)[0]

    def set_field(self, offset, value):
        struct.pack_into("<I", self.header, offset, value)

    @property
    def overlay_count(self):
        return len(self.arm9_overlays) + len(self.arm7_overlays)

    # -- file name table <-> directory tree

    def to_file_system(self):
        fnt = self.fnt
        dir_count = struct.unpack_from("<H", fnt, 6)[0]
        entries = [struct.unpack_from("<IHH", fnt, i * 8) for i in range(dir_count)]
        dirs = [Directory("/")] + [Directory(None) for _ in range(1, dir_count)]
        for i in range(1, dir_count):
            parent = entries[i][2] - 0xF000
            if parent == i:
                raise ValueError("Unsupported file name table layout")
            dirs[i].parent = dirs[parent]
            dirs[parent].subdirs.append(dirs[i])
        file_id = entries[0][1]
        for i, (start, first_file, _) in enumerate(entries):
            pos = start
            while True:
                length = fnt[pos]
                pos += 1
                if length == 0:
                    break
                name = read_ascii(fnt[pos:pos + (length & 0x7F)])
                pos += length & 0x7F
                if length & 0x80:
                    child = struct.unpack_from("<H", fnt, pos)[0] - 0xF000
                    dirs[child].name = name
                    pos += 2
            # File ids are consecutive per directory, starting at first_file.
        file_id_by_dir = {}
        for i, (start, first_file, _) in enumerate(entries):
            pos, file_id = start, first_file
            while True:
                length = fnt[pos]
                pos += 1
                if length == 0:
                    break
                name = read_ascii(fnt[pos:pos + (length & 0x7F)])
                pos += length & 0x7F
                if length & 0x80:
                    pos += 2
                else:
                    dirs[i].files.append([name, self.file_data[file_id]])
                    file_id += 1
        # Keep subdirectory order as listed in the name table.
        for i, (start, _, _) in enumerate(entries):
            order, pos = [], start
            while fnt[pos]:
                length = fnt[pos]
                pos += 1 + (length & 0x7F)
                if length & 0x80:
                    order.append(struct.unpack_from("<H", fnt, pos)[0] - 0xF000)
                    pos += 2
            dirs[i].subdirs = [dirs[j] for j in order]
        return dirs[0]

    def from_file_system(self, root):
        overlays = self.file_data[:self.overlay_count]
        self.file_data = overlays + [data for _, data in root.walk_files()]

        # Directory table: root first, then depth-first.
        dirs = []

        def number(directory):
            directory.dir_id = 0xF000 + len(dirs)
            dirs.append(directory)
            for subdir in directory.subdirs:
                number(subdir)
        number(root)

        names = bytearray()
        table = [None] * len(dirs)
        offset = len(dirs) * 8
        file_id = self.overlay_count

        def add_names(directory):
            nonlocal offset, file_id
            table[directory.dir_id - 0xF000] = (offset, file_id)
            for subdir in directory.subdirs:
                name = ascii_bytes(subdir.name)
                names.append(len(subdir.name) | 0x80)
                names.extend(name)
                names.extend(struct.pack("<H", subdir.dir_id))
                offset += len(subdir.name) + 3
            for name, _ in directory.files:
                names.append(len(name))
                names.extend(ascii_bytes(name))
                offset += len(name) + 1
                file_id += 1
            names.append(0)
            offset += 1
            for subdir in directory.subdirs:
                add_names(subdir)
        add_names(root)

        fnt = bytearray()
        for i, directory in enumerate(dirs):
            start, first_file = table[i]
            parent = len(dirs) if directory is root else directory.parent.dir_id
            fnt.extend(struct.pack("<IHH", start, first_file, parent))
        self.fnt = bytes(fnt + names)
        self.fnt_length = len(self.fnt)

    # -- writing

    def write(self, multiboot=False):
        out = bytearray(0x4000)  # header area, filled in last
        fat = [None] * len(self.file_data)
        self.set_field(0x84, 0x4000)  # header size

        self.set_field(0x20, len(out))
        self.set_field(0x2C, len(self.arm9))
        out.extend(self.arm9)
        if self.arm9_footer:
            out.extend(self.arm9_footer)
        if self.arm9_overlays:
            align(out, 0x200, 0)
            self.set_field(0x50, len(out))
            self.set_field(0x54, len(self.arm9_overlays) * 32)
            for entry in self.arm9_overlays:
                out.extend(entry)
            self._write_overlay_files(out, fat, self.arm9_overlays)
        else:
            self.set_field(0x50, 0)
            self.set_field(0x54, 0)
        align(out, 0x200, 0xFF)

        self.set_field(0x30, len(out))
        self.set_field(0x3C, len(self.arm7))
        out.extend(self.arm7)
        if self.arm7_overlays:
            align(out, 0x200, 0)
            self.set_field(0x58, len(out))
            self.set_field(0x5C, len(self.arm7_overlays) * 32)
            for entry in self.arm7_overlays:
                out.extend(entry)
            self._write_overlay_files(out, fat, self.arm7_overlays)
        else:
            self.set_field(0x58, 0)
            self.set_field(0x5C, 0)
        align(out, 0x200, 0xFF)

        fnt = self.fnt if hasattr(self, "fnt_length") else self._original_fnt()
        self.set_field(0x40, len(out))
        out.extend(fnt)
        self.set_field(0x44, len(fnt))
        align(out, 0x200, 0xFF)

        fat_offset = len(out)
        self.set_field(0x48, fat_offset)
        self.set_field(0x4C, len(self.file_data) * 8)
        out.extend(bytes(len(self.file_data) * 8))  # written below

        if self.banner:
            align(out, 0x200, 0xFF)
            self.set_field(0x68, len(out))
            out.extend(self.banner.write())
        else:
            self.set_field(0x68, 0)

        for i in range(self.overlay_count, len(self.file_data)):
            align(out, 0x200, 0xFF)
            fat[i] = (len(out), len(out) + len(self.file_data[i]))
            out.extend(self.file_data[i])
        align(out, 4, 0)

        rom_size = len(out)
        self.set_field(0x80, rom_size)
        if multiboot:
            self.header[0x14] = 0x0B
        else:
            capacity = rom_size - 1
            for shift in (1, 2, 4, 8, 16):
                capacity |= capacity >> shift
            capacity = max(capacity + 1, 0x20000)
            self.header[0x14] = max(capacity.bit_length() - 1 - 17, 0)
        if self.rsa_signature:
            out.extend(self.rsa_signature)

        for i, entry in enumerate(fat):
            struct.pack_into("<II", out, fat_offset + i * 8, *entry)

        self._finish_header()
        out[:0x160] = self.header
        return bytes(out)

    def _write_overlay_files(self, out, fat, overlay_entries):
        for entry in overlay_entries:
            file_id = struct.unpack_from("<I", entry, 0x18)[0]
            align(out, 0x200, 0)
            fat[file_id] = (len(out), len(out) + len(self.file_data[file_id]))
            out.extend(self.file_data[file_id])

    def _original_fnt(self):
        """The name table as read, trimmed to its real length (header field 0x44)."""
        return self.fnt[:self.field(0x44)]

    def _finish_header(self):
        h = self.header
        # dspatch re-encodes the title, game code and maker code as ASCII with NULs removed.
        for offset, size in ((0x00, 12), (0x0C, 4), (0x10, 2)):
            h[offset:offset + size] = ascii_bytes(read_ascii(h[offset:offset + size])).ljust(size, b"\0")
        struct.pack_into("<H", h, 0x15C, crc16(h[0xC0:0x15C]))  # logo CRC
        struct.pack_into("<H", h, 0x15E, crc16(h[:0x15E]))       # header CRC


class Banner:
    """Version 1 banner: 32x32 icon and six titles (one per language)."""

    def __init__(self, data):
        self.header = bytearray(data[:32])
        self.image = data[32:32 + 512]
        self.palette = data[544:544 + 32]
        self.titles = [read_utf16(data[576 + i * 256:576 + (i + 1) * 256]) for i in range(6)]

    @staticmethod
    def _title(text):
        return text.ljust(128, "\0")[:128].encode("utf-16-le") if len(text) <= 128 else \
            text.encode("utf-16-le")

    def write(self):
        crc_data = bytearray(self.image) + self.palette
        for title in self.titles:
            crc_data += self._title(title)
        struct.pack_into("<H", self.header, 2, crc16(crc_data))
        out = bytearray(self.header) + self.image + self.palette
        # dspatch writes the first title into all six language slots (the CRC
        # above still covers all six). Kept so the output matches dspatch.exe.
        for _ in range(6):
            out += self._title(self.titles[0])
        return bytes(out)


# ---- Download Station menu ----------------------------------------------------

def menu_text(text, length, null_terminated=True):
    """A fixed-width ASCII field, truncated the way dspatch truncates it."""
    room = length - (1 if null_terminated else 0)
    if len(text) > room:
        return ascii_bytes(text[:room])
    return ascii_bytes(text.ljust(length, "\0"))


def menu_entry(name, image, palette, line1, line2):
    out = bytearray(image[:512]) + palette[:32]
    out += menu_text(line1, 0x80) + menu_text(line2, 0x80)
    out += bytes([1, 0x15])  # rating: everyone; guide: touch screen text only
    for _ in range(12):      # button help texts: unused
        out += menu_text("", 0x20)
    out += menu_text(CREDIT_TOUCH_1, 0x20) + menu_text(CREDIT_TOUCH_2, 0x20)
    out += bytes(0x40)
    out += menu_text(name, 0xA, null_terminated=False)
    return bytes(out)


def build_menu(entries):
    # The Download Station menu always shows at least three entries.
    while len(entries) < 3:
        entries.append(menu_entry(CLIENT_FILE_NAME, bytes(512), bytes(32), "", ""))
    return bytes([len(entries), 0, 0, 0]) + b"".join(entries) + bytes(4)


CLIENT_FILE_NAME = "rom0000d"


# ---- Patching -----------------------------------------------------------------

def prepare_client(client_data, haxx):
    """Rewrite the client's header so the receiving DS runs the exploit code."""
    client = Rom(client_data)
    if client.field(0x38) >= 0x03000000:
        # ARM7 code meant for WRAM: prepend a stub that copies it there.
        stub = bytearray(haxx["arm7Fix"])
        struct.pack_into("<III", stub, 0x28, client.field(0x34), client.field(0x38), client.field(0x3C))
        client.arm7 = bytes(stub) + client.arm7
        client.set_field(0x38, 0x02380000)
        client.set_field(0x34, 0x02380000)
    data = bytearray(client.write(multiboot=True))

    arm9_offset = struct.unpack_from("<I", data, 0x20)[0]
    arm9_load, arm9_size = struct.unpack_from("<II", data, 0x28)
    arm7_offset = struct.unpack_from("<I", data, 0x30)[0]
    # The "ARM9 binary" the Download Station loads becomes 0x100 bytes at 0x180,
    # placed over rsa_GetDecodedHash (0x02332C40) in the receiving DS's memory.
    struct.pack_into("<I", data, 0x20, 0x180)
    struct.pack_into("<II", data, 0x28, 0x02332C40, 0x100)
    struct.pack_into("<H", data, 0x15E, crc16(data[:0x15E]))
    data[0x180:0x180 + len(haxx["exploitData"])] = haxx["exploitData"]
    # The exploit code then loads the real binaries from these offsets.
    struct.pack_into("<IIII", data, 0x180 + 0x3C, arm7_offset, arm9_offset, arm9_load, arm9_size)
    return bytes(data), client.banner


def build_sender(station_data, client_data):
    if hashlib.sha1(station_data).hexdigest() != STATION_SHA1:
        raise ValueError("The Download Station image must be DS Download Station - Volume 1 (USA), "
                         f"SHA-1 {STATION_SHA1}")
    haxx = load_haxxstation_data()

    station = Rom(station_data)
    root = station.to_file_system()
    demos = root.subdir("ds_demo")
    demos.files = [f for f in demos.files if f[0] not in REMOVED_DEMOS]
    mb = root.subdir("mb")
    mb.file("server")[1] = haxx["haxxStationServer"]
    mb.file("icon.nbfc")[1] = haxx["haxxStationIconImage"]
    mb.file("icon.nbfp")[1] = haxx["haxxStationIconPltt"]
    station.banner.image = haxx["haxxStationIconImage"]
    station.banner.palette = haxx["haxxStationIconPltt"]
    station.banner.titles = [STATION_TITLE] * 6

    client, banner = prepare_client(client_data, haxx)
    if banner:
        lines = [line for line in banner.titles[1].split("\n") if line]
        line1 = lines[0] if lines else "Bannerless Homebrew"
        line2 = lines[1] if len(lines) > 1 else ""
        entry = menu_entry(CLIENT_FILE_NAME, banner.image, banner.palette, line1, line2)
    else:
        entry = menu_entry(CLIENT_FILE_NAME, bytes(512), bytes(32), "Bannerless Homebrew", "")
    demos.files.append([CLIENT_FILE_NAME, client])
    demos.file("demomenu")[1] = build_menu([entry])

    station.from_file_system(root)
    return station.write()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("station", type=Path, help="DS Download Station - Volume 1 (USA) .nds")
    parser.add_argument("client", type=Path, help="the .nds to send over DS Download Play")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        sender = build_sender(args.station.read_bytes(), args.client.read_bytes())
    except (OSError, ValueError) as error:
        sys.exit(f"make_sender: {error}")
    args.output.write_bytes(sender)
    print(f"Created {args.output}")


if __name__ == "__main__":
    main()
