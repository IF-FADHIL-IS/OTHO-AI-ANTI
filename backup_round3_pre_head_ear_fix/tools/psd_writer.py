"""Pure-Python Adobe Photoshop PSD (v1, 8-bit RGB+Alpha, PackBits RLE) writer and validator.

Compatible with Adobe Photoshop, Clip Studio Paint, Photopea, Krita, and Live2D Cubism.
Supports nested layer groups, layer opacity, initial visibility (e.g. bag toggle),
and full Unicode layer names (`luni`).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import List, Optional, Tuple
import numpy as np
from PIL import Image


def _packbits_encode_row(row: bytes) -> bytes:
    """Encode a single scanline using TIFF PackBits RLE (PSD compression type 1)."""
    out = bytearray()
    n = len(row)
    i = 0
    while i < n:
        # Check for run of identical bytes (min 3 to be worthwhile, max 128)
        run_len = 1
        while i + run_len < n and run_len < 128 and row[i + run_len] == row[i]:
            run_len += 1
        if run_len >= 3:
            out.append((257 - run_len) & 0xFF)
            out.append(row[i])
            i += run_len
        else:
            # Literal run (max 128)
            lit_start = i
            i += 1
            while i < n and (i - lit_start) < 128:
                if i + 2 < n and row[i] == row[i + 1] == row[i + 2]:
                    break
                i += 1
            lit_len = i - lit_start
            out.append((lit_len - 1) & 0xFF)
            out.extend(row[lit_start:i])
    return bytes(out)


def _encode_channel_rle(channel_2d: np.ndarray) -> bytes:
    """Encode a 2D uint8 array as PSD compression=1 (PackBits RLE)."""
    h, w = channel_2d.shape
    if h == 0 or w == 0:
        return struct.pack(">H", 0)
    rows = []
    counts = []
    for y in range(h):
        enc = _packbits_encode_row(channel_2d[y].tobytes())
        rows.append(enc)
        counts.append(len(enc))
    header = struct.pack(">H", 1) + struct.pack(f">{h}H", *counts)
    return header + b"".join(rows)


def _pascal_name_padded4(name: str) -> bytes:
    ascii_bytes = name.encode("ascii", errors="replace")[:255]
    raw = struct.pack(">B", len(ascii_bytes)) + ascii_bytes
    pad = (4 - (len(raw) % 4)) % 4
    return raw + (b"\x00" * pad)


def _luni_block(name: str) -> bytes:
    utf16 = name.encode("utf-16-be")
    data = struct.pack(">I", len(name)) + utf16 + b"\x00\x00"
    if len(data) % 2 == 1:
        data += b"\x00"
    return b"8BIMluni" + struct.pack(">I", len(data)) + data


def _lsct_block(divider_type: int) -> bytes:
    # 1 = open folder, 2 = closed folder, 3 = bounding section divider
    data = struct.pack(">I", divider_type)
    return b"8BIMlsct" + struct.pack(">I", len(data)) + data


@dataclass
class PSDLayer:
    name: str
    image: Optional[Image.Image] = None  # RGBA image (may be full canvas or cropped)
    offset: Tuple[int, int] = (0, 0)     # (left, top)
    opacity: int = 255                   # 0..255
    visible: bool = True
    blend_mode: bytes = b"norm"
    divider_type: Optional[int] = None   # None=normal pixel layer, 1=open group, 2=closed group, 3=end group

    def _cropped_rgba(self, canvas_w: int, canvas_h: int) -> Tuple[int, int, int, int, np.ndarray]:
        if self.image is None or self.divider_type is not None:
            return 0, 0, 0, 0, np.zeros((0, 0, 4), dtype=np.uint8)
        arr = np.array(self.image.convert("RGBA"), dtype=np.uint8)
        ox, oy = self.offset
        # Trim fully transparent margins for much smaller PSD size
        alpha = arr[:, :, 3]
        ys, xs = np.where(alpha > 0)
        if len(xs) == 0:
            return 0, 0, 0, 0, np.zeros((0, 0, 4), dtype=np.uint8)
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        sub = arr[y0:y1, x0:x1]
        left = ox + x0
        top = oy + y0
        right = ox + x1
        bottom = oy + y1
        # Keep clipped inside or allow slightly outside? Cubism prefers clipped to canvas.
        if left < 0:
            sub = sub[:, -left:]; left = 0
        if top < 0:
            sub = sub[-top:, :]; top = 0
        if right > canvas_w:
            sub = sub[:, :-(right - canvas_w)]; right = canvas_w
        if bottom > canvas_h:
            sub = sub[:-(bottom - canvas_h), :]; bottom = canvas_h
        if sub.size == 0:
            return 0, 0, 0, 0, np.zeros((0, 0, 4), dtype=np.uint8)
        return top, left, bottom, right, sub


class PSDBuilder:
    """Builds a layered PSD bottom-to-top."""

    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.layers: List[PSDLayer] = []  # stored bottom-to-top (PSD native order)
        self._group_stack: List[Tuple[str, bool]] = []

    def add_layer(
        self,
        name: str,
        image: Image.Image,
        offset: Tuple[int, int] = (0, 0),
        opacity: int = 255,
        visible: bool = True,
        blend_mode: bytes = b"norm",
    ) -> None:
        self.layers.append(
            PSDLayer(
                name=name,
                image=image,
                offset=offset,
                opacity=opacity,
                visible=visible,
                blend_mode=blend_mode,
            )
        )

    def begin_group(self, name: str, visible: bool = True, closed: bool = False) -> None:
        """Open a group going bottom-to-top (writes divider end marker first, open marker on end_group)."""
        self.layers.append(PSDLayer(name="</Layer group>", visible=True, divider_type=3))
        self._group_stack.append((name, visible, closed))  # type: ignore

    def end_group(self) -> None:
        name, visible, closed = self._group_stack.pop()  # type: ignore
        self.layers.append(
            PSDLayer(
                name=name,
                visible=visible,
                divider_type=2 if closed else 1,
            )
        )

    def compose_merged(self) -> Image.Image:
        """Flatten all visible layers in bottom-to-top order for the PSD composite preview."""
        canvas = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        # Track group visibility correctly top-to-bottom
        visible_flags: List[bool] = [True] * len(self.layers)
        group_vis_stack: List[bool] = []
        for idx in range(len(self.layers) - 1, -1, -1):
            layer = self.layers[idx]
            parent_vis = all(group_vis_stack)
            if layer.divider_type in (1, 2):
                group_vis_stack.append(layer.visible)
                visible_flags[idx] = False
            elif layer.divider_type == 3:
                if group_vis_stack:
                    group_vis_stack.pop()
                visible_flags[idx] = False
            else:
                visible_flags[idx] = parent_vis and layer.visible

        for idx, layer in enumerate(self.layers):
            if not visible_flags[idx] or layer.image is None:
                continue
            im = layer.image.convert("RGBA")
            if layer.opacity < 255:
                arr = np.array(im, dtype=np.float32)
                arr[:, :, 3] *= (layer.opacity / 255.0)
                im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")
            if im.size == (self.width, self.height) and layer.offset == (0, 0):
                canvas.alpha_composite(im)
            else:
                tmp = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
                tmp.paste(im, layer.offset)
                canvas.alpha_composite(tmp)
        return canvas

    def save(self, path: str) -> dict:
        if self._group_stack:
            raise ValueError(f"Unclosed PSD groups: {self._group_stack}")

        records_bytes = bytearray()
        channels_bytes = bytearray()
        layer_summary = []

        for layer in self.layers:
            top, left, bottom, right, sub = layer._cropped_rgba(self.width, self.height)
            # Encode channels: R(0), G(1), B(2), A(-1)
            if sub.size == 0:
                ch_data = {
                    -1: struct.pack(">H", 0),
                    0: struct.pack(">H", 0),
                    1: struct.pack(">H", 0),
                    2: struct.pack(">H", 0),
                }
            else:
                ch_data = {
                    -1: _encode_channel_rle(sub[:, :, 3]),
                    0: _encode_channel_rle(sub[:, :, 0]),
                    1: _encode_channel_rle(sub[:, :, 1]),
                    2: _encode_channel_rle(sub[:, :, 2]),
                }

            flags = 0 if layer.visible else 2  # PSD spec bit 1: 1 = irrelevant/hidden
            extra = bytearray()
            extra.extend(struct.pack(">I", 0))  # Layer Mask Data length
            extra.extend(struct.pack(">I", 0))  # Layer Blending Ranges length
            extra.extend(_pascal_name_padded4(layer.name))
            extra.extend(_luni_block(layer.name))
            if layer.divider_type is not None:
                extra.extend(_lsct_block(layer.divider_type))

            records_bytes.extend(struct.pack(">iiii", top, left, bottom, right))
            records_bytes.extend(struct.pack(">H", 4))
            for cid in (-1, 0, 1, 2):
                records_bytes.extend(struct.pack(">hI", cid, len(ch_data[cid])))
            records_bytes.extend(b"8BIM")
            records_bytes.extend(layer.blend_mode)
            records_bytes.extend(struct.pack(">BBBB", layer.opacity, 0, flags, 0))
            records_bytes.extend(struct.pack(">I", len(extra)))
            records_bytes.extend(extra)

            for cid in (-1, 0, 1, 2):
                channels_bytes.extend(ch_data[cid])

            layer_summary.append({
                "name": layer.name,
                "divider": layer.divider_type,
                "bounds": [left, top, right, bottom],
                "visible": layer.visible,
                "opacity": layer.opacity,
            })

        # Layer info section (padded to even byte count)
        layer_info = bytearray()
        # Negative count tells readers merged result has transparency channel
        layer_info.extend(struct.pack(">h", -len(self.layers)))
        layer_info.extend(records_bytes)
        layer_info.extend(channels_bytes)
        if len(layer_info) % 2 == 1:
            layer_info.append(0)

        # Layer and Mask Info section
        lmi = bytearray()
        lmi.extend(struct.pack(">I", len(layer_info)))
        lmi.extend(layer_info)
        lmi.extend(struct.pack(">I", 0))  # Global layer mask info length

        # Merged composite image data (RGBA, planar PackBits RLE)
        merged = self.compose_merged()
        marr = np.array(merged, dtype=np.uint8)
        row_counts = []
        row_payloads = []
        for c in (0, 1, 2, 3):
            for y in range(self.height):
                enc = _packbits_encode_row(marr[y, :, c].tobytes())
                row_counts.append(len(enc))
                row_payloads.append(enc)
        img_data = struct.pack(">H", 1) + struct.pack(f">{len(row_counts)}H", *row_counts) + b"".join(row_payloads)

        # Assemble complete PSD
        with open(path, "wb") as f:
            # Header (26 bytes)
            f.write(b"8BPS")
            f.write(struct.pack(">H", 1))
            f.write(b"\x00" * 6)
            f.write(struct.pack(">H", 4))  # RGBA
            f.write(struct.pack(">II", self.height, self.width))
            f.write(struct.pack(">H", 8))  # 8-bit
            f.write(struct.pack(">H", 3))  # RGB color mode
            # Color mode data
            f.write(struct.pack(">I", 0))
            # Image resources
            f.write(struct.pack(">I", 0))
            # Layer and Mask Info
            f.write(struct.pack(">I", len(lmi)))
            f.write(lmi)
            # Merged Image Data
            f.write(img_data)

        return {
            "path": path,
            "width": self.width,
            "height": self.height,
            "layer_count": len(self.layers),
            "layers": layer_summary,
        }


def validate_psd(path: str) -> dict:
    """Quick structural validator checking PSD signature, dimensions, layer table & EOF alignment."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"8BPS":
        raise ValueError("Invalid PSD signature")
    version = struct.unpack(">H", data[4:6])[0]
    channels, h, w, depth, mode = struct.unpack(">HIIHH", data[12:26])
    pos = 26
    cm_len = struct.unpack(">I", data[pos:pos + 4])[0]; pos += 4 + cm_len
    ir_len = struct.unpack(">I", data[pos:pos + 4])[0]; pos += 4 + ir_len
    lmi_len = struct.unpack(">I", data[pos:pos + 4])[0]; pos += 4
    lmi_end = pos + lmi_len
    li_len = struct.unpack(">I", data[pos:pos + 4])[0]; pos += 4
    l_count = abs(struct.unpack(">h", data[pos:pos + 2])[0]); pos += 2
    names = []
    ch_lengths_total = 0
    for _ in range(l_count):
        top, left, bottom, right = struct.unpack(">iiii", data[pos:pos + 16]); pos += 16
        nch = struct.unpack(">H", data[pos:pos + 2])[0]; pos += 2
        for _c in range(nch):
            _cid, clen = struct.unpack(">hI", data[pos:pos + 6]); pos += 6
            ch_lengths_total += clen
        sig = data[pos:pos + 4]; pos += 4
        if sig != b"8BIM":
            raise ValueError(f"Expected 8BIM at {pos - 4}, got {sig!r}")
        pos += 8  # blendMode(4) + opacity,clip,flags,filler(4)
        extra_len = struct.unpack(">I", data[pos:pos + 4])[0]; pos += 4
        ep = pos
        mask_len = struct.unpack(">I", data[ep:ep + 4])[0]; ep += 4 + mask_len
        br_len = struct.unpack(">I", data[ep:ep + 4])[0]; ep += 4 + br_len
        nlen = data[ep]
        nm = data[ep + 1:ep + 1 + nlen].decode("ascii", errors="replace")
        names.append(nm)
        pos += extra_len
    assert pos + ch_lengths_total <= lmi_end, "Channel data overflows LMI section"
    assert lmi_end < len(data), "Missing merged composite image data"
    return {
        "valid": True,
        "version": version,
        "width": w,
        "height": h,
        "channels": channels,
        "depth": depth,
        "mode": mode,
        "layer_count": l_count,
        "file_bytes": len(data),
        "sample_layers": names[:10],
    }
