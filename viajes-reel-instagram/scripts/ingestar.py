#!/usr/bin/env python3
"""Ingesta mecanica de un reel de Instagram para la skill viajes-reel-instagram.

Subcomandos:
  preparar <URL|fichero> [--dir BASE]
      descarga video + info, transcribe el audio (Whisper via transcribir-audio),
      extrae frames (1/2 s <=90 s; si no, escenas + 1/4 s) y montajes 2x3 (tile 540 px).
  ventana <URL|fichero> INICIO FIN [--fps 3] [--dir BASE]
      extrae frames densos de una ventana de tiempo (para leer un rotulo u objeto).
  limpiar <URL|fichero> [--dir BASE]
      borra el directorio de trabajo.

Solo biblioteca estandar. Imprime un JSON por stdout; los mensajes van por stderr.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

BASE_POR_DEFECTO = Path("/opt/data/viajoso")
FUENTE_TEXTO = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
UMBRAL_ESCENA = 0.3
TILE_W = 540
COLS, FILAS = 2, 3
MAX_FRAMES = 150
EXT_VIDEO = (".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi")
USER_AGENT = "viajes-reel-instagram/0.1 (Hermes Agent)"


class Falla(Exception):
    pass


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def salir_json(obj: dict, code: int = 0) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=1))
    sys.exit(code)


def sh(cmd: list[str], what: str, timeout: int = 1800) -> subprocess.CompletedProcess:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        raise Falla(f"no se encuentra {cmd[0]} en el PATH ({what})") from None
    except subprocess.TimeoutExpired:
        raise Falla(f"{what}: tiempo agotado ({timeout} s)") from None
    if res.returncode != 0:
        tail = "\n".join((res.stderr or res.stdout or "").strip().splitlines()[-10:])
        raise Falla(f"{what}: {tail}")
    return res


def es_url(valor: str) -> bool:
    return valor.startswith(("http://", "https://"))


def clave(entrada: str) -> str:
    norm = entrada.strip()
    if not es_url(norm):
        norm = str(Path(norm).expanduser().resolve())
    return "reel_" + hashlib.sha1(norm.encode("utf-8")).hexdigest()[:12]


def workdir_de(args) -> Path:
    return Path(args.dir).expanduser() / clave(args.entrada)


def comprobar_herramientas(necesita_ytdlp: bool) -> None:
    for exe in ("ffmpeg", "ffprobe"):
        if shutil.which(exe) is None:
            raise Falla(f"falta {exe} en el PATH: no instalo nada sin autorizacion")
    if necesita_ytdlp:
        try:
            import importlib.util
            if importlib.util.find_spec("yt_dlp") is None:
                raise Falla("falta yt-dlp (python3 -m yt_dlp): no instalo nada sin autorizacion")
        except ImportError:
            raise Falla("falta yt-dlp: no instalo nada sin autorizacion") from None


def duracion(video: Path) -> float:
    res = sh(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(video)], "ffprobe",
    )
    try:
        return float(res.stdout.strip())
    except ValueError:
        raise Falla(f"no pude leer la duracion de {video} (¿carrusel de fotos o sin video?)") from None


def buscar_video(work: Path) -> Path | None:
    for p in sorted(work.glob("video.*")):
        if p.suffix.lower() in EXT_VIDEO and not p.name.endswith(".info.json"):
            return p
    return None


def bajar(entrada: str, work: Path) -> tuple[Path, dict]:
    """Descarga el video con yt-dlp y devuelve (video, info_json)."""
    comprobar_herramientas(necesita_ytdlp=True)
    work.mkdir(parents=True, exist_ok=True)
    video = buscar_video(work)
    info_path = work / "video.info.json"
    info: dict = {}
    if info_path.exists():
        try:
            info = json.loads(info_path.read_text(encoding="utf-8"))
        except ValueError:
            info = {}
    if video is None:
        log(f"descargando {entrada} ...")
        cmd = [sys.executable, "-m", "yt_dlp", "--no-progress", "--no-playlist",
               "--write-info-json", "-f", "bv*+ba/b", "-o", str(work / "video.%(ext)s"), entrada]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if res.returncode != 0:
            err = (res.stderr or res.stdout or "")
            pista = ""
            if re.search(r"login|log in|rate.?limit|private", err, re.I):
                pista = " (¿enlace con login o privado? pide al usuario que lo descargue o comparta)"
            tail = "\n".join(err.strip().splitlines()[-8:])
            raise Falla(f"yt-dlp fallo{pista}: {tail}")
        video = buscar_video(work)
        if video is None:
            raise Falla("yt-dlp no dejo ningun video (¿carrusel de fotos?)")
        if info_path.exists():
            try:
                info = json.loads(info_path.read_text(encoding="utf-8"))
            except ValueError:
                info = {}
    if info.get("_type") == "playlist":
        raise Falla("la entrada es un playlist/carrusel: los carruseles de fotos no estan soportados")
    return video, info


def resumen_info(info: dict) -> dict:
    loc = info.get("location")
    if isinstance(loc, dict):
        loc = loc.get("name") or loc
    return {
        "description": info.get("description") or "",
        "hashtags": info.get("hashtags") or [],
        "location": loc,
    }


def script_transcribir() -> Path:
    raiz = Path(__file__).resolve().parents[3]  # <skills>/
    for cand in list(raiz.glob("media/transcribir-audio/scripts/transcribir.py")) + \
            list(raiz.glob("*/transcribir-audio/scripts/transcribir.py")):
        if cand.exists():
            return cand
    raise Falla("no encuentro la skill transcribir-audio (media/transcribir-audio/scripts/transcribir.py)")


def transcribir(video: Path, work: Path) -> dict:
    script = script_transcribir()
    out = work / "transcripcion"
    cmd = [sys.executable, str(script), str(video), "--language", "auto", "--out", str(out), "--json"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if res.returncode != 0:
        raise Falla("transcripcion fallo: " + "\n".join((res.stderr or "").strip().splitlines()[-6:]))
    try:
        data = json.loads(res.stdout)
    except ValueError:
        raise Falla("la transcripcion no devolvio JSON valido") from None
    return {
        "idioma": data.get("idioma", ""),
        "texto": data.get("texto", ""),
        "segmentos": data.get("segmentos") or [],
    }


def extraer_frame(video: Path, t: float, dst: Path) -> None:
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video),
        "-frames:v", "1", "-q:v", "2", str(dst)], f"ffmpeg frame {t:.1f}s")


def extraer_escenas(video: Path, work: Path) -> list[tuple[float, Path]]:
    out_dir = work / "frames"
    pat = out_dir / "esc_%04d.jpg"
    res = sh(["ffmpeg", "-hide_banner", "-loglevel", "info", "-y", "-i", str(video), "-vf",
              f"select='gt(scene,{UMBRAL_ESCENA})',showinfo", "-fps_mode", "vfr",
              "-pix_fmt", "yuvj420p", "-q:v", "2", str(pat)], "ffmpeg escenas")
    tiempos = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", res.stderr)]
    ficheros = sorted(out_dir.glob("esc_*.jpg"))
    return list(zip(tiempos, ficheros))[: len(ficheros)]


def crear_montajes(frames: list[tuple[float, Path]], work: Path) -> list[dict]:
    tiles = work / "tiles"
    monts = work / "montajes"
    if frames:
        tiles.mkdir(parents=True, exist_ok=True)
    monts.mkdir(parents=True, exist_ok=True)
    for viejo in list(tiles.glob("tile_*.jpg")) + list(monts.glob("montaje_*.jpg")):
        viejo.unlink(missing_ok=True)
    for i, (t, jpg) in enumerate(frames, 1):
        vf = (f"scale={TILE_W}:-2,drawtext=fontfile={FUENTE_TEXTO}:text='t={t:.1f}s':"
              f"x=10:y=h-th-10:fontsize=30:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6")
        sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(jpg), "-vf", vf,
            "-q:v", "3", str(tiles / f"tile_{i:03d}.jpg")], "ffmpeg miniatura")
    if not frames:
        return []
    sh(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "1", "-i",
        str(tiles / "tile_%03d.jpg"), "-vf", f"tile={COLS}x{FILAS}:margin=6:padding=6:color=black",
        "-q:v", "3", str(monts / "montaje_%02d.jpg")], "ffmpeg montajes")
    por = COLS * FILAS
    salida = []
    for k, jpg in enumerate(sorted(monts.glob("montaje_*.jpg"))):
        trozo = frames[k * por:(k + 1) * por]
        if not trozo:
            break
        salida.append({"jpg": str(jpg), "desde": trozo[0][0], "hasta": trozo[-1][0],
                       "frames": [t for t, _ in trozo]})
    return salida


def cmd_preparar(args) -> None:
    work = workdir_de(args)
    if es_url(args.entrada):
        video, info = bajar(args.entrada, work)
    else:
        comprobar_herramientas(necesita_ytdlp=False)
        ruta = Path(args.entrada).expanduser().resolve()
        if not ruta.is_file():
            raise Falla(f"no existe el fichero {ruta}")
        if ruta.suffix.lower() not in EXT_VIDEO:
            raise Falla(f"la entrada no es un video ({ruta.suffix}): los carruseles de fotos no estan soportados")
        work.mkdir(parents=True, exist_ok=True)
        video, info = ruta, {}
    (work / "fuente.txt").write_text(args.entrada + "\n", encoding="utf-8")

    dur = duracion(video)
    frames_dir = work / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for viejo in frames_dir.glob("*.jpg"):
        viejo.unlink(missing_ok=True)

    paso = 2.0 if dur <= 90 else 4.0
    n = int(dur // paso) + 1
    if n > MAX_FRAMES:
        paso = math.ceil(dur / MAX_FRAMES)
        log(f"muchos frames: amplio el paso a {paso} s")
    periodicos: list[tuple[float, Path]] = []
    for i in range(int(dur // paso) + 1):
        t = round(i * paso, 3)
        if t >= dur - 0.02:
            break
        dst = frames_dir / f"f_{t:06.2f}.jpg"
        extraer_frame(video, t, dst)
        periodicos.append((t, dst))

    log("detectando cambios de escena ...")
    escenas = extraer_escenas(video, work)

    log("transcribiendo audio ...")
    transc = transcribir(video, work)

    todos = sorted(periodicos + escenas, key=lambda x: x[0])
    log(f"montajes de {len(todos)} frames ...")
    montajes = crear_montajes(todos, work)

    salir_json({
        "estado": "ok",
        "entrada": args.entrada,
        "workdir": str(work),
        "video": str(video),
        "duracion_s": round(dur, 3),
        "info": resumen_info(info),
        "transcripcion": transc,
        "frames": {
            "periodicos": [{"t": t, "jpg": str(p)} for t, p in periodicos],
            "escenas": [{"t": round(t, 3), "jpg": str(p)} for t, p in escenas],
        },
        "montajes": montajes,
    })


def cmd_ventana(args) -> None:
    work = workdir_de(args)
    if es_url(args.entrada):
        video, _info = bajar(args.entrada, work)
    else:
        comprobar_herramientas(necesita_ytdlp=False)
        video = Path(args.entrada).expanduser().resolve()
        if not video.is_file():
            raise Falla(f"no existe el fichero {video}")
    if args.fin <= args.inicio:
        raise Falla("el fin debe ser mayor que el inicio")
    dur = duracion(video)
    out_dir = work / "ventana"
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = max(0.5, min(args.fps, 10.0))
    frames = []
    n = int((min(args.fin, dur) - args.inicio) * fps) + 1
    for i in range(n):
        t = args.inicio + i / fps
        if t >= dur - 0.02:
            break
        dst = out_dir / f"v_{args.inicio:06.1f}_{i:03d}.jpg"
        extraer_frame(video, t, dst)
        frames.append({"t": round(t, 3), "jpg": str(dst)})
    salir_json({"estado": "ok", "entrada": args.entrada, "workdir": str(work),
                "ventana": [args.inicio, args.fin], "fps": fps, "frames": frames})


def cmd_limpiar(args) -> None:
    work = workdir_de(args)
    existia = work.exists()
    shutil.rmtree(work, ignore_errors=True)
    salir_json({"estado": "limpio", "workdir": str(work), "existia": existia})


def main() -> int:
    ap = argparse.ArgumentParser(description="Ingesta de reels para viajes-reel-instagram.")
    ap.add_argument("--dir", default=str(BASE_POR_DEFECTO), help=f"directorio base ({BASE_POR_DEFECTO})")
    sub = ap.add_subparsers(dest="orden", required=True)

    p = sub.add_parser("preparar", help="descarga, transcribe y saca frames + montajes")
    p.add_argument("entrada")
    p.add_argument("--dir", default=argparse.SUPPRESS)

    v = sub.add_parser("ventana", help="frames densos de una ventana [inicio, fin] en segundos")
    v.add_argument("entrada")
    v.add_argument("inicio", type=float)
    v.add_argument("fin", type=float)
    v.add_argument("--fps", type=float, default=3.0)
    v.add_argument("--dir", default=argparse.SUPPRESS)

    l = sub.add_parser("limpiar", help="borra el directorio de trabajo")
    l.add_argument("entrada")
    l.add_argument("--dir", default=argparse.SUPPRESS)

    args = ap.parse_args()
    args.entrada = args.entrada.strip()
    try:
        if args.orden == "preparar":
            cmd_preparar(args)
        elif args.orden == "ventana":
            cmd_ventana(args)
        else:
            cmd_limpiar(args)
    except Falla as exc:
        log(f"error: {exc}")
        salir_json({"estado": "error", "detalle": str(exc)}, 1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
