"""Montaż filmu 9:16 w FFmpeg: obrazy z powolnym zbliżeniem, lektor, muzyka i napisy."""

import os
import random
import subprocess
from pathlib import Path


def _run(args: list[str], cwd: Path) -> None:
    result = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args],
                            cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg zakończył się błędem:\n{result.stderr}")


def audio_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def render(work_dir: Path, images: list[Path], durations: list[float], voice: Path,
           subs: Path, out_path: Path, music_dir: Path, fonts_dir: Path, music_volume: float,
           width: int, height: int, fps: int) -> None:
    """Wszystkie ścieżki podajemy względem work_dir (cwd FFmpeg), bo filtr napisów
    źle znosi ścieżki z dwukropkiem, np. C:\\ na Windowsie."""
    clips = []
    for i, (img, dur) in enumerate(zip(images, durations), start=1):
        frames = max(1, round(dur * fps))
        clip = f"clip_{i:02d}.mp4"
        # Naprzemiennie zbliżenie i oddalenie, żeby kadry nie były statyczne.
        zoom = ("min(1.0+0.12*on/{f},1.12)" if i % 2 else "max(1.12-0.12*on/{f},1.0)").format(f=frames)
        vf = (
            f"scale={width * 2}:{height * 2}:force_original_aspect_ratio=increase,"
            f"crop={width * 2}:{height * 2},"
            f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={frames}:s={width}x{height}:fps={fps},"
            "eq=brightness=-0.04,format=yuv420p"
        )
        _run(["-loop", "1", "-i", img.name, "-vf", vf, "-frames:v", str(frames),
              "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", clip], work_dir)
        clips.append(clip)

    (work_dir / "clips.txt").write_text("".join(f"file '{c}'\n" for c in clips), encoding="utf-8")
    _run(["-f", "concat", "-safe", "0", "-i", "clips.txt", "-c", "copy", "slides.mp4"], work_dir)

    music = sorted(p for p in music_dir.glob("*") if p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg"))
    inputs = ["-i", "slides.mp4", "-i", voice.name]
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(random.choice(music).resolve())]
        audio_filter = (f"[2:a]volume={music_volume}[m];"
                        "[1:a][m]amix=inputs=2:duration=first:dropout_transition=0,"
                        "volume=2[a]")
    else:
        audio_filter = "[1:a]anull[a]"

    # Ścieżka względna do czcionek: bez dwukropka z litery dysku, którego filtr nie lubi.
    fonts = os.path.relpath(fonts_dir, work_dir).replace("\\", "/")
    _run([*inputs,
          "-filter_complex", f"[0:v]ass={subs.name}:fontsdir={fonts}[v];{audio_filter}",
          "-map", "[v]", "-map", "[a]",
          "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
          "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest",
          str(out_path.resolve())], work_dir)
