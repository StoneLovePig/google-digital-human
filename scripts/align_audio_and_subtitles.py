#!/usr/bin/env python3
"""Mode A helper: Inspect Flow vs cloned-voice timing envelopes, align speech segments
pitch-preservingly onto the full Flow video duration (never truncating tail smile),
and overlay native 1080x1920 Chinese SVG subtitles via rsvg-convert + ffmpeg.

Usage examples:
  1) Compare RMS timing envelopes (read-only):
     python3 align_audio_and_subtitles.py envelope \
       --flow-video flow_1080p_25fps.mp4 --cloned-audio indextts2_out.wav

  2) Align two-clause cloned audio to exact Flow duration & render subtitled MP4:
     python3 align_audio_and_subtitles.py build \
       --flow-video flow_1080p_25fps.mp4 \
       --cloned-audio indextts2_out.wav \
       --target-dur 8.0 \
       --segments "0.18:3.28->0.50:4.15,3.68:6.40->4.55:7.45" \
       --subtitles "0.48:2.22:会员每个月送的积分|2.25:4.18:其实能直接做数字人|4.52:6.28:今天我就用谷歌全家桶|6.32:7.55:给大家跑一遍" \
       --out-audio indextts2_aligned_8s.wav \
       --out-video final_aligned_subtitled.mp4
"""

import argparse
import math
import os
import struct
import subprocess
import tempfile
import wave


def read_wav_mono(path: str):
    with wave.open(path, "rb") as w:
        sr = w.getframerate()
        ch = w.getnchannels()
        n = w.getnframes()
        raw = w.readframes(n)
    if ch == 1:
        samples = struct.unpack(f"<{n}h", raw)
    else:
        all_s = struct.unpack(f"<{n * ch}h", raw)
        samples = [all_s[i * ch] for i in range(n)]
    return sr, samples


def rms_envelope(path: str, step_s: float = 0.25):
    sr, s = read_wav_mono(path)
    step = max(1, int(sr * step_s))
    rows = []
    for i in range(0, len(s), step):
        seg = s[i : i + step]
        r = math.sqrt(sum(x * x for x in seg) / len(seg)) / 32768.0
        rows.append((i / sr, (i + len(seg)) / sr, r))
    return len(s) / sr, rows


def cmd_envelope(args):
    with tempfile.TemporaryDirectory() as td:
        flow_wav = os.path.join(td, "flow.wav")
        subprocess.run(
            ["ffmpeg", "-y", "-i", args.flow_video, "-ac", "1", "-ar", "16000", flow_wav],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )
        df, ef = rms_envelope(flow_wav, args.step)
        dc, ec = rms_envelope(args.cloned_audio, args.step)
    print(f"Flow orig dur: {df:.3f}s | Cloned dur: {dc:.3f}s")
    print(f"{'t (s)':<11} | {'Flow orig':<27} | {'Cloned':<27}")
    print("-" * 71)
    for k in range(max(len(ef), len(ec))):
        ts = f"{k * args.step:4.2f}-{(k + 1) * args.step:4.2f}"
        fb = ("#" * min(18, int(ef[k][2] * 120)) + f" {ef[k][2]:.3f}") if k < len(ef) else ""
        cb = ("#" * min(18, int(ec[k][2] * 90)) + f" {ec[k][2]:.3f}") if k < len(ec) else "(CUT!)"
        print(f"{ts:<11} | {fb:<27} | {cb:<27}")


def parse_segments(spec: str):
    """Parse 'srcStart:srcEnd->dstStart:dstEnd,...'."""
    segs = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        src, dst = part.split("->")
        s0, s1 = [float(x) for x in src.split(":")]
        d0, d1 = [float(x) for x in dst.split(":")]
        if s1 <= s0 or d1 <= d0:
            raise ValueError(f"Invalid segment: {part}")
        segs.append((s0, s1, d0, d1))
    segs.sort(key=lambda x: x[2])
    return segs


def atempo_chain(factor: float) -> str:
    """Build chained ffmpeg atempo filter supporting any positive factor."""
    filters = []
    f = factor
    while f < 0.5:
        filters.append("atempo=0.5")
        f /= 0.5
    while f > 2.0:
        filters.append("atempo=2.0")
        f /= 2.0
    filters.append(f"atempo={f:.4f}")
    return ",".join(filters)


def align_audio(cloned_audio: str, segments, target_dur: float, out_audio: str):
    # Read source sample rate so silence pads match cleanly
    with wave.open(cloned_audio, "rb") as w:
        src_sr = w.getframerate()

    parts = []
    inputs = []
    idx = 0
    cursor = 0.0
    for s0, s1, d0, d1 in segments:
        if d0 > cursor:
            gap = d0 - cursor
            parts.append(f"aevalsrc=0:d={gap:.4f}:s={src_sr}[g{idx}]")
            inputs.append(f"[g{idx}]")
            idx += 1
        src_len = s1 - s0
        dst_len = d1 - d0
        tempo = src_len / dst_len  # <1 slows down, >1 speeds up
        parts.append(
            f"[0:a]atrim=start={s0:.4f}:end={s1:.4f},asetpts=PTS-STARTPTS,"
            f"{atempo_chain(tempo)}[p{idx}]"
        )
        inputs.append(f"[p{idx}]")
        idx += 1
        cursor = d1

    if target_dur > cursor:
        gap = target_dur - cursor
        parts.append(f"aevalsrc=0:d={gap:.4f}:s={src_sr}[gtail]")
        inputs.append("[gtail]")

    fc = (
        ";".join(parts)
        + f";{''.join(inputs)}concat=n={len(inputs)}:v=0:a=1,"
        + f"apad=whole_dur={target_dur:.4f},atrim=0:{target_dur:.4f},aresample=48000[aout]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            cloned_audio,
            "-filter_complex",
            fc,
            "-map",
            "[aout]",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            out_audio,
        ],
        check=True,
    )


def render_sub_png(text: str, out_png: str, width: int = 1080, height: int = 1920, y_top: int = 1490):
    font_size = 56 if width >= 1000 else 38
    char_w = int(font_size * 1.07)
    pad_x = int(font_size * 0.93)
    box_w = min(width - 100, len(text) * char_w + pad_x * 2)
    box_h = int(font_size * 1.85)
    box_x = (width - box_w) // 2
    text_y = y_top + int(font_size * 1.27)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <filter id="shadow" x="-10%" y="-20%" width="120%" height="140%">
      <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#000000" flood-opacity="0.45"/>
    </filter>
  </defs>
  <rect x="{box_x}" y="{y_top}" width="{box_w}" height="{box_h}" rx="22" ry="22" fill="#0d1117" fill-opacity="0.68" filter="url(#shadow)"/>
  <text x="{width // 2}" y="{text_y}" text-anchor="middle" font-family="PingFang SC, STHeiti, sans-serif" font-size="{font_size}" font-weight="600" letter-spacing="2" fill="#FFFFFF">{text}</text>
</svg>"""
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as tf:
        tf.write(svg)
        svg_path = tf.name
    try:
        subprocess.run(
            ["rsvg-convert", "-w", str(width), "-h", str(height), svg_path, "-o", out_png],
            check=True,
        )
    finally:
        os.unlink(svg_path)


def cmd_build(args):
    audio_path = args.out_audio
    if args.segments:
        segs = parse_segments(args.segments)
        align_audio(args.cloned_audio, segs, args.target_dur, audio_path)
        print("Aligned audio saved:", audio_path)
    else:
        audio_path = args.cloned_audio

    subs = []
    if args.subtitles:
        for item in args.subtitles.split("|"):
            item = item.strip()
            if not item:
                continue
            t0, t1, text = item.split(":", 2)
            subs.append((float(t0), float(t1), text))

    with tempfile.TemporaryDirectory() as td:
        cmd = ["ffmpeg", "-y", "-i", args.flow_video, "-i", audio_path]
        pngs = []
        for i, (_, _, text) in enumerate(subs):
            png = os.path.join(td, f"sub_{i}.png")
            render_sub_png(text, png, width=args.width, height=args.height, y_top=args.sub_y)
            cmd.extend(["-i", png])
            pngs.append(png)

        if pngs:
            chain = []
            prev = "0:v"
            for i, (t0, t1, _) in enumerate(subs):
                nxt = f"v{i}"
                chain.append(f"[{prev}][{i + 2}:v]overlay=0:0:enable='between(t,{t0:.3f},{t1:.3f})'[{nxt}]")
                prev = nxt
            cmd.extend(["-filter_complex", ";".join(chain), "-map", f"[{prev}]"])
        else:
            cmd.extend(["-map", "0:v:0"])

        cmd.extend([
            "-map", "1:a:0",
            "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-t", f"{args.target_dur:.3f}",
            "-movflags", "+faststart",
            args.out_video,
        ])
        subprocess.run(cmd, check=True)
    print("Final video saved:", args.out_video)


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)

    pe = sp.add_parser("envelope", help="Print side-by-side RMS timing envelopes")
    pe.add_argument("--flow-video", required=True)
    pe.add_argument("--cloned-audio", required=True)
    pe.add_argument("--step", type=float, default=0.25)
    pe.set_defaults(func=cmd_envelope)

    pb = sp.add_parser("build", help="Align audio segments and overlay SVG subtitles")
    pb.add_argument("--flow-video", required=True)
    pb.add_argument("--cloned-audio", required=True)
    pb.add_argument("--target-dur", type=float, default=8.0)
    pb.add_argument("--segments", default="", help="srcStart:srcEnd->dstStart:dstEnd,...")
    pb.add_argument("--subtitles", default="", help="t0:t1:text|t0:t1:text")
    pb.add_argument("--out-audio", default="aligned_audio.wav")
    pb.add_argument("--out-video", required=True)
    pb.add_argument("--width", type=int, default=1080)
    pb.add_argument("--height", type=int, default=1920)
    pb.add_argument("--sub-y", type=int, default=1490)
    pb.set_defaults(func=cmd_build)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
