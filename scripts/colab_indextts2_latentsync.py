#!/usr/bin/env python3
"""Reference Colab A100/L4 pipeline for IndexTTS-2 voice cloning + optional LatentSync-1.6 lip-sync.

Key verified safeguards (Colab default Python 3.13 + CUDA 13):
1. Isolate both repos in separate `uv` virtual environments (Python 3.11 / 3.10).
2. IndexTTS-2 uses `use_fp16=True` (NOT `use_bf16`). Inspect __init__ signature first.
3. LatentSync-1.6 relaxes `mediapipe==0.10.11` -> `>=0.10.14,<0.10.22`, skips `gradio`,
   installs `torch==2.5.1 torchvision==0.20.1` from cu121 index first, and runs with
   `MPLBACKEND=Agg` to avoid Colab's inline backend crash.
4. Keep audio aligned to the FULL video duration (e.g., 8.00s / 200 frames at 25fps)
   BEFORE LatentSync so `-shortest` never clips the closing smile.
5. Remux video stream with ORIGINAL cloned WAV (48kHz AAC 256k, no double-compression).
6. Check `df -h /` at every stage (stop immediately if > 80%), build mouth-crop QA sheet,
   and compute InsightFace cosine likeness similarity.
"""

import inspect
import os
import shutil
import subprocess
import sys
import time


def check_disk(label: str, max_pct: int = 80):
    total, used, free = shutil.disk_usage("/")
    pct = used * 100.0 / total
    print(f"[DISK {label}] {used / 1e9:.1f} GB / {total / 1e9:.1f} GB ({pct:.1f}% used, {free / 1e9:.1f} GB free)")
    if pct >= max_pct:
        raise RuntimeError(f"Disk usage {pct:.1f}% exceeded safety threshold {max_pct}%!")


def setup_and_run_indextts2(ref_wav: str, text: str, out_wav: str):
    check_disk("before IndexTTS-2")
    if not os.path.exists("/content/index-tts"):
        subprocess.run(
            ["git", "clone", "--depth", "1", "https://github.com/index-tts/index-tts.git", "/content/index-tts"],
            check=True,
        )
    subprocess.run(["bash", "-c", "cd /content/index-tts && uv sync --all-extras"], check=True)
    check_disk("after IndexTTS-2 uv sync")

    dl_code = (
        "import os; from huggingface_hub import snapshot_download; "
        "os.makedirs('/content/index-tts/checkpoints', exist_ok=True); "
        "snapshot_download('IndexTeam/IndexTTS-2', local_dir='/content/index-tts/checkpoints')"
    )
    subprocess.run(["bash", "-c", f"cd /content/index-tts && uv run --no-sync python -c \"{dl_code}\""], check=True)
    check_disk("after IndexTTS-2 weights")

    infer_py = f"""
import inspect, time, soundfile as sf, numpy as np
from indextts.infer_v2 import IndexTTS2

sig = inspect.signature(IndexTTS2.__init__)
kwargs = {{"cfg_path": "checkpoints/config.yaml", "model_dir": "checkpoints"}}
if "use_fp16" in sig.parameters:
    kwargs["use_fp16"] = True
if "use_cuda_kernel" in sig.parameters:
    kwargs["use_cuda_kernel"] = False

t0 = time.time()
tts = IndexTTS2(**kwargs)
print(f"IndexTTS2 loaded in {{time.time() - t0:.1f}}s")

t1 = time.time()
tts.infer(spk_audio_prompt={ref_wav!r}, text={text!r}, output_path={out_wav!r})
dt = time.time() - t1
wav, sr = sf.read({out_wav!r}, dtype="float32")
dur = len(wav) / sr
print(f"SYNTH DONE: sr={{sr}}Hz dur={{dur:.2f}}s infer={{dt:.2f}}s RTF={{dt/dur:.2f}} rms={{float(np.sqrt(np.mean(wav**2))):.4f}} peak={{float(np.max(np.abs(wav))):.4f}}")
"""
    with open("/tmp/run_indextts2.py", "w") as f:
        f.write(infer_py)
    subprocess.run(["bash", "-c", "cd /content/index-tts && uv run --no-sync python /tmp/run_indextts2.py"], check=True)
    check_disk("after IndexTTS-2 infer")


def setup_and_run_latentsync(video_25fps: str, audio_aligned_wav: str, out_hq_mp4: str, qa_jpg: str):
    check_disk("before LatentSync-1.6")
    if not os.path.exists("/content/LatentSync"):
        subprocess.run(
            ["git", "clone", "--depth", "1", "https://github.com/bytedance/LatentSync.git", "/content/LatentSync"],
            check=True,
        )

    # Download checkpoints using index-tts venv huggingface_hub
    dl_code = (
        "import os; from huggingface_hub import snapshot_download; "
        "os.makedirs('/content/LatentSync/checkpoints', exist_ok=True); "
        "snapshot_download('ByteDance/LatentSync-1.6', local_dir='/content/LatentSync/checkpoints')"
    )
    subprocess.run(["bash", "-c", f"cd /content/index-tts && uv run --no-sync python -c \"{dl_code}\""], check=True)
    check_disk("after LatentSync-1.6 weights")

    # Isolated Python 3.10 venv
    subprocess.run(["bash", "-c", "apt-get -qq -y install libgl1 > /dev/null 2>&1 || true"], check=False)
    if not os.path.exists("/content/LatentSync/.venv"):
        subprocess.run(["bash", "-c", "cd /content/LatentSync && uv venv --python 3.10 .venv"], check=True)
    subprocess.run(
        [
            "bash",
            "-c",
            "cd /content/LatentSync && uv pip install --python .venv/bin/python "
            "torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121",
        ],
        check=True,
    )
    lines = []
    with open("/content/LatentSync/requirements.txt") as f:
        for line in f:
            s = line.strip()
            if s.startswith(("torch==", "torchvision==", "--extra-index-url", "gradio==")):
                continue
            if s.startswith("mediapipe=="):
                lines.append("mediapipe>=0.10.14,<0.10.22")
                continue
            lines.append(line.rstrip("\n"))
    with open("/tmp/ls_reqs.txt", "w") as f:
        f.write("\n".join(lines) + "\n")
    subprocess.run(
        ["bash", "-c", "cd /content/LatentSync && uv pip install --python .venv/bin/python -r /tmp/ls_reqs.txt"],
        check=True,
    )
    check_disk("after LatentSync-1.6 env")

    env = os.environ.copy()
    env["MPLBACKEND"] = "Agg"

    raw_mp4 = "/content/lipsync_raw.mp4"
    t1 = time.time()
    subprocess.run(
        [
            "/content/LatentSync/.venv/bin/python",
            "-m",
            "scripts.inference",
            "--unet_config_path",
            "configs/unet/stage2_512.yaml",
            "--inference_ckpt_path",
            "checkpoints/latentsync_unet.pt",
            "--inference_steps",
            "20",
            "--guidance_scale",
            "1.5",
            "--enable_deepcache",
            "--video_path",
            video_25fps,
            "--audio_path",
            audio_aligned_wav,
            "--video_out_path",
            raw_mp4,
        ],
        cwd="/content/LatentSync",
        env=env,
        check=True,
    )
    print(f"LatentSync-1.6 inference done in {time.time() - t1:.1f}s")

    # Lossless remux with ORIGINAL aligned WAV (NO double compression; NO -shortest truncation!)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            raw_mp4,
            "-i",
            audio_aligned_wav,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-ar",
            "48000",
            out_hq_mp4,
        ],
        check=True,
    )

    # Mouth-crop contact sheet + InsightFace likeness score
    qa_code = f"""
import cv2, numpy as np
from insightface.app import FaceAnalysis

cap_o = cv2.VideoCapture({video_25fps!r})
cap_s = cv2.VideoCapture({out_hq_mp4!r})
total = int(min(cap_o.get(cv2.CAP_PROP_FRAME_COUNT), cap_s.get(cv2.CAP_PROP_FRAME_COUNT)))
tiles = []
for p in [0.10, 0.25, 0.45, 0.65, 0.85]:
    idx = int(total * p)
    cap_o.set(cv2.CAP_PROP_POS_FRAMES, idx)
    cap_s.set(cv2.CAP_PROP_POS_FRAMES, idx)
    _, fo = cap_o.read()
    _, fs = cap_s.read()
    h, w = fo.shape[:2]
    co = cv2.resize(fo[int(h*0.30):int(h*0.58), int(w*0.24):int(w*0.76)], (280, 280))
    cs = cv2.resize(fs[int(h*0.30):int(h*0.58), int(w*0.24):int(w*0.76)], (280, 280))
    cv2.putText(co, f'Flow t={{idx/25:.1f}}s', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 2)
    cv2.putText(cs, f'Sync t={{idx/25:.1f}}s', (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,180), 2)
    tiles.append(np.vstack([co, cs]))
cv2.imwrite({qa_jpg!r}, np.hstack(tiles), [int(cv2.IMWRITE_JPEG_QUALITY), 92])

app = FaceAnalysis(name='buffalo_l', root='/content/LatentSync/checkpoints/auxiliary', providers=['CPUExecutionProvider'])
app.prepare(ctx_id=0, det_size=(640, 640))
sims = []
for sec in [1.0, 2.5, 4.0, 5.5]:
    cap_o.set(cv2.CAP_PROP_POS_FRAMES, int(sec*25))
    cap_s.set(cv2.CAP_PROP_POS_FRAMES, int(sec*25))
    _, fo = cap_o.read()
    _, fs = cap_s.read()
    fo_faces, fs_faces = app.get(fo), app.get(fs)
    if fo_faces and fs_faces:
        sims.append(float(np.dot(fo_faces[0].normed_embedding, fs_faces[0].normed_embedding)))
print('InsightFace cosine sim:', [round(x, 4) for x in sims], 'mean:', round(sum(sims)/len(sims), 4) if sims else None)
"""
    with open("/tmp/qa_latentsync.py", "w") as f:
        f.write(qa_code)
    subprocess.run(["/content/LatentSync/.venv/bin/python", "/tmp/qa_latentsync.py"], env=env, check=True)
    check_disk("final")


if __name__ == "__main__":
    print("Import setup_and_run_indextts2 / setup_and_run_latentsync inside a Colab cell.")
    sys.exit(0)
