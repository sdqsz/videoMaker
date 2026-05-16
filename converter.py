"""
video_crop.py
=============
Кроп видео 16:9 → 4:3 (или любое соотношение) с выбором активного спикера.

Два режима:
  "smart"  — FaceLandmarker определяет движение губ, камера следует за говорящим.
             При двух людях на разных сторонах выбирается тот, кто говорит.
  "simple" — простой центральный кроп без детекции.

Структура папок:
  C:/VideoMaker/temp/
      cutted/     ← source=1
      glassed/    ← source=2
      cropped/    ← output

Зависимости:
    pip install opencv-python mediapipe numpy

ffmpeg должен быть установлен и доступен в PATH.

Модель FaceLandmarker скачивается автоматически при первом запуске в smart-режиме
и кэшируется рядом со скриптом (face_landmarker.task, ~30 MB).
"""
# ИСПРАВЛЕНИЯ (v4):
# 1. _open_writer: замена list + pop(0) O(n) на deque(maxlen=) O(1) для дрейна stderr.
# 2. _open_reader: stderr=DEVNULL → stderr=PIPE + фоновый дрейн,
#    ошибки reader'а теперь видны при диагностике.
# 3. _ActiveSpeakerTracker.select(): удалена недостижимая ветка
#    `if not detections: return None` (после цикла detections гарантированно непуст).
# 4. Комментарий размера модели: ~1 MB → ~30 MB.

from __future__ import annotations

import json
import math
import subprocess
import threading
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.core import base_options as mp_base_options
from mediapipe.tasks.python.vision.core.vision_task_running_mode import (
    VisionTaskRunningMode,
)

# ---------------------------------------------------------------------------
# Модель FaceLandmarker — скачивается один раз и кэшируется рядом со скриптом
# ---------------------------------------------------------------------------

_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "face_landmarker/face_landmarker/float16/1/face_landmarker.task"
)
_MODEL_PATH = Path(__file__).parent / "face_landmarker.task"

_model_available: bool | None = None  # None = ещё не проверялось
_model_lock = threading.Lock()


def _ensure_model() -> bool:
    """
    Гарантирует наличие файла модели. Возвращает True если файл готов.
    Скачивает из публичного GCS при первом вызове.
    Thread-safe: только один поток скачивает, остальные ждут.
    """
    global _model_available
    with _model_lock:
        if _model_available is not None:
            return _model_available
        if _MODEL_PATH.exists() and _MODEL_PATH.stat().st_size > 0:
            _model_available = True
            return True
        # FIX 4: уточнён реальный размер модели (~30 MB, не ~1 MB)
        print("  [i] Скачивание модели FaceLandmarker (~30 MB)...")
        try:
            urllib.request.urlretrieve(_MODEL_URL, _MODEL_PATH)
            if _MODEL_PATH.stat().st_size > 0:
                print(f"  [i] Модель сохранена: {_MODEL_PATH}")
                _model_available = True
                return True
            _MODEL_PATH.unlink(missing_ok=True)
            raise RuntimeError("Скачанный файл пуст")
        except Exception as e:
            print(f"  [!] Не удалось скачать модель FaceLandmarker: {e}")
            _model_available = False
            return False


# ---------------------------------------------------------------------------
# Thread-local хранилище для FaceLandmarker.
# FaceLandmarker не thread-safe — каждый поток держит свой экземпляр.
# ---------------------------------------------------------------------------

_tl = threading.local()

# Индексы губных ориентиров в 478-точечной модели FaceLandmarker
_LIP_UPPER = 13  # внутренняя верхняя губа
_LIP_LOWER = 14  # внутренняя нижняя губа


def _get_face_landmarker(confidence: float) -> mp_vision.FaceLandmarker | None:
    """
    Возвращает (или создаёт) поток-локальный FaceLandmarker.
    Возвращает None если модель недоступна.
    """
    stored_conf = getattr(_tl, "face_lm_confidence", None)
    existing    = getattr(_tl, "face_lm", None)
    if existing is not None and stored_conf == confidence:
        return existing

    _close_face_landmarker()

    if not _ensure_model():
        return None

    opts = mp_vision.FaceLandmarkerOptions(
        base_options=mp_base_options.BaseOptions(
            model_asset_path=str(_MODEL_PATH)
        ),
        running_mode=VisionTaskRunningMode.VIDEO,
        num_faces=4,
        min_face_detection_confidence=confidence,
        min_face_presence_confidence=confidence,
        min_tracking_confidence=0.5,
        output_face_blendshapes=False,
        output_facial_transformation_matrixes=False,
    )
    _tl.face_lm            = mp_vision.FaceLandmarker.create_from_options(opts)
    _tl.face_lm_confidence = confidence
    return _tl.face_lm


def _close_face_landmarker() -> None:
    """Явно закрывает поток-локальный FaceLandmarker, освобождая нативную память."""
    fl = getattr(_tl, "face_lm", None)
    if fl is not None:
        try:
            fl.close()
        except Exception:
            pass
        _tl.face_lm            = None
        _tl.face_lm_confidence = None


# ---------------------------------------------------------------------------
# Получение метаданных видео через ffprobe
# ---------------------------------------------------------------------------

def _probe_video(path: str) -> tuple[int, int, float]:
    """
    Возвращает (width, height, fps) через ffprobe.
    Выбрасывает RuntimeError если файл не читается или нет видеопотока.
    """
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate",
        "-of", "json",
        path,
    ]
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=15)
    except (subprocess.CalledProcessError, FileNotFoundError, subprocess.TimeoutExpired) as e:
        raise RuntimeError(f"ffprobe не смог прочитать файл: {e}") from e

    data = json.loads(out)
    streams = data.get("streams", [])
    if not streams:
        raise RuntimeError("Видеопоток не найден")

    s = streams[0]
    w = int(s.get("width", 0))
    h = int(s.get("height", 0))
    if w <= 0 or h <= 0:
        raise RuntimeError(f"Некорректные размеры кадра: {w}x{h}")

    fps_str = s.get("r_frame_rate", "0/1")
    try:
        num, den = fps_str.split("/")
        fps = float(num) / float(den)
    except (ValueError, ZeroDivisionError):
        fps = 0.0

    if not (math.isfinite(fps) and fps > 0):
        print(f"    [!] {Path(path).name}: не удалось определить FPS ({fps_str!r}), используется 25.0")
        fps = 25.0

    return w, h, fps


# ---------------------------------------------------------------------------
# Детекция всех лиц + оценка движения губ
# ---------------------------------------------------------------------------

def _detect_all_faces(
    frame: np.ndarray,
    confidence: float,
    padding: float,
    frame_idx: int,
    fps: float,
) -> list[tuple[int, int, int, int, float]]:
    """
    Возвращает список (fx, fy, fw, fh, lip_score) для каждого лица в кадре.

    lip_score — степень открытия рта, нормализованная по высоте лица.
    frame_idx и fps нужны для timestamp_ms (требование VIDEO running mode).
    """
    h, w = frame.shape[:2]

    landmarker = _get_face_landmarker(confidence)
    if landmarker is None:
        return []

    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

    # timestamp_ms должен монотонно расти
    timestamp_ms = int(frame_idx * 1000.0 / fps)

    results = landmarker.detect_for_video(mp_image, timestamp_ms)

    if not results.face_landmarks:
        return []

    detections: list[tuple[int, int, int, int, float]] = []
    for face_lm in results.face_landmarks:
        xs = [p.x for p in face_lm]
        ys = [p.y for p in face_lm]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)

        # Эпсилон 1e-3: защита от деления на ноль при повёрнутом лице
        face_h_rel = max_y - min_y + 1e-3
        face_w_rel = max_x - min_x + 1e-3

        lip_score = abs(face_lm[_LIP_UPPER].y - face_lm[_LIP_LOWER].y) / face_h_rel

        pad_x = face_w_rel * padding
        pad_y = face_h_rel * padding
        fx  = int(max(0.0, (min_x - pad_x) * w))
        fy  = int(max(0.0, (min_y - pad_y) * h))
        fx2 = int(min(float(w), (max_x + pad_x) * w))
        fy2 = int(min(float(h), (max_y + pad_y) * h))
        fw, fh = fx2 - fx, fy2 - fy

        if fw > 20 and fh > 20:
            detections.append((fx, fy, fw, fh, lip_score))

    return detections


# ---------------------------------------------------------------------------
# Трекер активного спикера
# ---------------------------------------------------------------------------

class _ActiveSpeakerTracker:
    """
    Принимает список лиц с lip_score на каждом кадре детекции,
    ведёт историю активности каждого лица и возвращает bbox
    наиболее активного говорящего.

    Лица идентифицируются по горизонтальному положению центра
    (разбивка на BUCKET_COUNT зон). Надёжно работает при ситуации
    «двое на разных сторонах экрана» без полноценного трекера.

    HISTORY_LEN  — длина скользящего окна (~2 сек при detect_every_sec=0.2).
    SWITCH_RATIO — гистерезис: новый спикер должен быть заметно активнее.
    FAST_SWITCH_THRESHOLD — если рот нового спикера явно открыт →
                            переключаемся немедленно без ожидания истории.
    """

    BUCKET_COUNT           = 12
    HISTORY_LEN            = 10
    SWITCH_RATIO           = 1.30
    DECAY                  = 0.88
    FAST_SWITCH_THRESHOLD  = 0.12

    def __init__(self, frame_w: int):
        self._bucket_size    = max(frame_w, 1) / self.BUCKET_COUNT
        self._histories: dict[int, deque[float]] = {}
        self._scores:    dict[int, float]        = {}
        self._instant:   dict[int, float]        = {}
        self._active_bucket: int | None          = None

    def _cx_to_bucket(self, cx: float) -> int:
        return max(0, min(int(cx / self._bucket_size), self.BUCKET_COUNT - 1))

    def select(
        self,
        detections: list[tuple[int, int, int, int, float]],
    ) -> tuple[int, int, int, int] | None:
        """
        Обновляет статистику и возвращает bbox активного спикера.
        Если никого нет — возвращает None (камера держит последнюю позицию).
        """
        seen: set[int] = set()

        for fx, fy, fw, fh, lip_score in detections:
            cx     = fx + fw / 2.0
            bucket = self._cx_to_bucket(cx)
            seen.add(bucket)

            if bucket not in self._histories:
                self._histories[bucket] = deque(maxlen=self.HISTORY_LEN)
            self._histories[bucket].append(lip_score)
            self._scores[bucket]  = sum(self._histories[bucket]) / len(self._histories[bucket])
            self._instant[bucket] = lip_score

        # Затухание для лиц, пропавших из кадра
        for bucket in list(self._scores):
            if bucket not in seen:
                self._scores[bucket] *= self.DECAY
                self._instant.pop(bucket, None)
                if self._scores[bucket] < 1e-4:
                    del self._scores[bucket]
                    self._histories.pop(bucket, None)

        # Все бакеты затухли до нуля — сбрасываем активного спикера
        if not self._scores:
            self._active_bucket = None
            return None

        # detections пустой, но в _scores ещё есть затухающие бакеты —
        # активного спикера не меняем, caller использует last_bbox
        if not detections:
            return None

        best_bucket = max(self._scores, key=lambda b: self._scores[b])

        if self._active_bucket is None or self._active_bucket not in self._scores:
            self._active_bucket = best_bucket
        elif best_bucket != self._active_bucket:
            current_score   = self._scores.get(self._active_bucket, 0.0)
            best_score      = self._scores[best_bucket]
            instant_best    = self._instant.get(best_bucket, 0.0)
            instant_current = self._instant.get(self._active_bucket, 0.0)

            fast_switch = (
                instant_best >= self.FAST_SWITCH_THRESHOLD
                and instant_best > instant_current * self.SWITCH_RATIO
            )
            slow_switch = best_score > current_score * self.SWITCH_RATIO

            if fast_switch or slow_switch:
                self._active_bucket = best_bucket

        def _dist(det: tuple[int, int, int, int, float]) -> int:
            fx, fy, fw, fh, _ = det
            return abs(self._cx_to_bucket(fx + fw / 2.0) - self._active_bucket)  # type: ignore[operator]

        best = min(detections, key=_dist)
        return best[0], best[1], best[2], best[3]


# ---------------------------------------------------------------------------
# Вычисление размера окна кропа
# ---------------------------------------------------------------------------

def _compute_crop_size(frame_w: int, frame_h: int, target_ar: float) -> tuple[int, int]:
    """
    Вычисляет размер окна кропа под заданное соотношение сторон.
    Гарантирует чётные размеры (требование H.264/H.265) и минимум 2×2.
    """
    crop_h = frame_h
    crop_w = int(frame_h * target_ar)
    if crop_w > frame_w:
        crop_w = frame_w
        crop_h = int(frame_w / target_ar)

    crop_w -= crop_w % 2
    crop_h -= crop_h % 2

    crop_w = max(crop_w, 2)
    crop_h = max(crop_h, 2)

    return crop_w, crop_h


# ---------------------------------------------------------------------------
# Плавный кроп — EMA по центру окна
# ---------------------------------------------------------------------------

class _CropSmoother:
    """
    Ведёт плавное движение окна кропа за активным спикером.
    alpha: 0.0 — камера стоит на месте; 1.0 — мгновенный прыжок.
    """

    def __init__(self, frame_w: int, frame_h: int,
                 target_ar: float, alpha: float):
        self.frame_w             = frame_w
        self.frame_h             = frame_h
        self.alpha               = alpha
        self.crop_w, self.crop_h = _compute_crop_size(frame_w, frame_h, target_ar)

        self._cx = float(np.clip(
            frame_w / 2.0,
            self.crop_w / 2.0,
            frame_w - self.crop_w / 2.0,
        ))
        self._cy = float(np.clip(
            frame_h / 2.0,
            self.crop_h / 2.0,
            frame_h - self.crop_h / 2.0,
        ))

    def update(self, bbox: tuple[int, int, int, int] | None) -> tuple[int, int, int, int]:
        if bbox is not None:
            fx, fy, fw, fh = bbox
            target_cx = float(np.clip(
                fx + fw / 2.0,
                self.crop_w / 2.0,
                self.frame_w - self.crop_w / 2.0,
            ))
            target_cy = float(np.clip(
                fy + fh / 2.0,
                self.crop_h / 2.0,
                self.frame_h - self.crop_h / 2.0,
            ))
            self._cx += self.alpha * (target_cx - self._cx)
            self._cy += self.alpha * (target_cy - self._cy)

        x = int(np.clip(self._cx - self.crop_w / 2.0, 0, self.frame_w - self.crop_w))
        y = int(np.clip(self._cy - self.crop_h / 2.0, 0, self.frame_h - self.crop_h))
        return x, y, self.crop_w, self.crop_h


# ---------------------------------------------------------------------------
# Центральный кроп (simple mode)
# ---------------------------------------------------------------------------

def _center_crop(frame_w: int, frame_h: int,
                 target_ar: float) -> tuple[int, int, int, int]:
    crop_w, crop_h = _compute_crop_size(frame_w, frame_h, target_ar)
    x = (frame_w - crop_w) // 2
    y = (frame_h - crop_h) // 2
    return x, y, crop_w, crop_h


# ---------------------------------------------------------------------------
# ffmpeg pipes
# ---------------------------------------------------------------------------

# FIX 1 + FIX 2: вспомогательная функция для фонового дрейна stderr.
# Используется как для reader'а, так и для writer'а.
# deque(maxlen=8) вместо list + pop(0): append/pop — O(1), не O(n).
def _start_stderr_drain(proc: subprocess.Popen) -> None:
    """
    Запускает фоновый поток, который читает stderr proc'а и хранит
    последние ~32 KB в proc._stderr_chunks (deque, O(1)-операции).
    """
    # FIX 1: deque с maxlen ограничивает размер буфера без O(n) pop(0)
    proc._stderr_chunks: deque[bytes] = deque(maxlen=8)  # type: ignore[attr-defined]
    proc._stderr_lock = threading.Lock()                  # type: ignore[attr-defined]

    def _drain() -> None:
        assert proc.stderr is not None
        for chunk in iter(lambda: proc.stderr.read(4096), b""):
            with proc._stderr_lock:                # type: ignore[attr-defined]
                proc._stderr_chunks.append(chunk)  # type: ignore[attr-defined]

    t = threading.Thread(target=_drain, daemon=True, name=f"stderr-drain-{proc.pid}")
    t.start()
    proc._stderr_drain_thread = t  # type: ignore[attr-defined]


def _open_reader(path: str) -> subprocess.Popen:
    """
    Открывает ffmpeg для чтения raw BGR-кадров.
    stdin=DEVNULL — без этого ffmpeg наследует stdin родителя и может зависнуть.

    FIX 2: stderr=PIPE + фоновый дрейн вместо DEVNULL.
    Ошибки reader'а теперь доступны для диагностики через _get_reader_stderr().
    """
    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-i", path,
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
        ],
        stdout=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
        stderr=subprocess.PIPE,  # FIX 2: было DEVNULL
    )
    _start_stderr_drain(proc)
    return proc


def _open_writer(
    path: str, w: int, h: int, fps: float,
    audio_src: str, codec: str, preset: str, crf: int,
) -> subprocess.Popen:
    """
    Открывает ffmpeg для записи: принимает raw BGR через stdin,
    копирует аудио из audio_src (опционально).
    stderr дрейнится в фоновом потоке чтобы избежать deadlock
    при заполнении pipe-буфера (~64 KB).
    """
    ext = Path(path).suffix.lower()
    extra_flags = ["-movflags", "+faststart"] if ext in (".mp4", ".mov") else []

    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
            "-r", f"{fps:.6f}", "-i", "pipe:0",
            "-i", audio_src,
            "-map", "0:v:0",
            "-map", "1:a:0?",
            "-vcodec", codec, "-preset", preset, "-crf", str(crf),
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            *extra_flags,
            path,
        ],
        stdin=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    # FIX 1: дрейн через общую функцию с deque вместо list
    _start_stderr_drain(proc)
    return proc


def _get_stderr(proc: subprocess.Popen) -> str:
    """Возвращает накопленный stderr процесса без блокировки."""
    chunks = getattr(proc, "_stderr_chunks", None)
    lock   = getattr(proc, "_stderr_lock", None)
    if chunks is None:
        return ""
    if lock is not None:
        with lock:
            return b"".join(chunks).decode(errors="replace").strip()
    return b"".join(chunks).decode(errors="replace").strip()


def _close_pipes(
    reader: subprocess.Popen,
    writer: subprocess.Popen,
    force: bool = False,
) -> None:
    """
    Корректно завершает оба ffmpeg-процесса.
    stderr дрейнится фоновым потоком, поэтому закрываем его
    только после wait() и join() дрейнера — нет deadlock.
    """
    # --- Reader ---
    try:
        if reader.stdout and not reader.stdout.closed:
            reader.stdout.close()
    except Exception:
        pass
    try:
        if force:
            reader.kill()
        reader.wait(timeout=15)
    except subprocess.TimeoutExpired:
        reader.kill()
        reader.wait()
    except Exception:
        pass

    drain_thread_r = getattr(reader, "_stderr_drain_thread", None)
    if drain_thread_r is not None:
        drain_thread_r.join(timeout=5)
    try:
        if reader.stderr and not reader.stderr.closed:
            reader.stderr.close()
    except Exception:
        pass

    # --- Writer ---
    try:
        if writer.stdin and not writer.stdin.closed:
            writer.stdin.close()
    except Exception:
        pass

    try:
        if force:
            writer.kill()
        writer.wait(timeout=60)
    except subprocess.TimeoutExpired:
        writer.kill()
        writer.wait()
    except Exception:
        pass

    drain_thread_w = getattr(writer, "_stderr_drain_thread", None)
    if drain_thread_w is not None:
        drain_thread_w.join(timeout=5)
    try:
        if writer.stderr and not writer.stderr.closed:
            writer.stderr.close()
    except Exception:
        pass


def _close_reader(reader: subprocess.Popen) -> None:
    """Аварийно завершает только reader (когда writer не был создан)."""
    try:
        if reader.stdout and not reader.stdout.closed:
            reader.stdout.close()
    except Exception:
        pass
    drain_thread = getattr(reader, "_stderr_drain_thread", None)
    if drain_thread is not None:
        drain_thread.join(timeout=5)
    try:
        if reader.stderr and not reader.stderr.closed:
            reader.stderr.close()
    except Exception:
        pass
    try:
        reader.kill()
        reader.wait()
    except Exception:
        pass


def _make_output_path(output_path: str) -> str:
    """
    Гарантирует расширение .mp4 на выходе.
    MKV/WebM/AVI входные файлы перекодируются в H.264+AAC,
    поэтому выходной контейнер всегда MP4 (поддерживает faststart).
    """
    p = Path(output_path)
    if p.suffix.lower() not in (".mp4", ".mov"):
        return str(p.with_suffix(".mp4"))
    return output_path


# ---------------------------------------------------------------------------
# Обработка одного файла
# ---------------------------------------------------------------------------

def _process_single(
    input_path: str,
    output_path: str,
    mode: str,
    target_ar: float,
    smooth_alpha: float,
    face_padding: float,
    face_confidence: float,
    detect_every_sec: float,
    ffmpeg_codec: str,
    ffmpeg_preset: str,
    ffmpeg_crf: int,
) -> bool:
    """Обрабатывает один видеофайл. Thread-safe."""

    name = Path(input_path).name

    try:
        frame_w, frame_h, fps = _probe_video(input_path)
    except RuntimeError as e:
        print(f"  [✗] {name}: {e}")
        return False

    print(f"  [→] {name}  {frame_w}x{frame_h} @ {fps:.3f}fps  режим={mode}")

    # -------------------------------------------------------------------------
    # Простой режим: центральный кроп без детекции
    # -------------------------------------------------------------------------
    if mode == "simple":
        cx, cy, cw, ch = _center_crop(frame_w, frame_h, target_ar)
        out_w, out_h   = cw, ch
        frame_bytes    = frame_w * frame_h * 3
        actual_out     = _make_output_path(output_path)

        reader = _open_reader(input_path)
        try:
            writer = _open_writer(
                actual_out, out_w, out_h, fps,
                input_path, ffmpeg_codec, ffmpeg_preset, ffmpeg_crf,
            )
        except Exception as e:
            _close_reader(reader)
            print(f"  [✗] {name}: не удалось запустить ffmpeg writer: {e}")
            return False

        success = False
        try:
            while True:
                raw = reader.stdout.read(frame_bytes)  # type: ignore[union-attr]
                if len(raw) < frame_bytes:
                    break

                frame   = np.frombuffer(raw, np.uint8).reshape((frame_h, frame_w, 3)).copy()
                cropped = frame[cy:cy + ch, cx:cx + cw]

                if cropped.shape[1] != out_w or cropped.shape[0] != out_h:
                    cropped = cv2.resize(cropped, (out_w, out_h),
                                         interpolation=cv2.INTER_LANCZOS4)

                try:
                    writer.stdin.write(cropped.tobytes())  # type: ignore[union-attr]
                except BrokenPipeError:
                    err = _get_stderr(writer)
                    raise RuntimeError(
                        "ffmpeg writer неожиданно завершился (диск полон?)"
                        + (f"\nffmpeg: {err}" if err else "")
                    )

            if reader.stdout and not reader.stdout.closed:
                reader.stdout.close()
            reader.wait(timeout=15)

            if reader.returncode != 0:
                err = _get_stderr(reader)
                raise RuntimeError(
                    f"ffmpeg reader завершился с кодом {reader.returncode} "
                    "(файл повреждён или не поддерживается)"
                    + (f"\nffmpeg: {err}" if err else "")
                )
            success = True

        except Exception as e:
            print(f"  [✗] {name}: {e}")
        finally:
            _close_pipes(reader, writer, force=not success)

        if success:
            print(f"  [✓] {name}")
        return success

    # -------------------------------------------------------------------------
    # Умный режим: FaceLandmarker + активный спикер + плавный кроп
    # -------------------------------------------------------------------------
    smoother       = _CropSmoother(frame_w, frame_h, target_ar, smooth_alpha)
    tracker        = _ActiveSpeakerTracker(frame_w)
    out_w, out_h   = smoother.crop_w, smoother.crop_h
    frame_bytes    = frame_w * frame_h * 3
    detect_every_n = max(1, int(fps * detect_every_sec))
    last_bbox: tuple[int, int, int, int] | None = None
    frame_idx      = 0
    success        = False
    actual_out     = _make_output_path(output_path)

    reader = _open_reader(input_path)
    try:
        writer = _open_writer(
            actual_out, out_w, out_h, fps,
            input_path, ffmpeg_codec, ffmpeg_preset, ffmpeg_crf,
        )
    except Exception as e:
        _close_reader(reader)
        print(f"  [✗] {name}: не удалось запустить ffmpeg writer: {e}")
        return False

    try:
        while True:
            raw = reader.stdout.read(frame_bytes)  # type: ignore[union-attr]
            if len(raw) < frame_bytes:
                break

            frame = np.frombuffer(raw, np.uint8).reshape((frame_h, frame_w, 3)).copy()

            if frame_idx % detect_every_n == 0:
                detections = _detect_all_faces(
                    frame, face_confidence, face_padding, frame_idx, fps
                )
                selected = tracker.select(detections)
                if selected is not None:
                    last_bbox = selected

            cx, cy, cw, ch = smoother.update(last_bbox)
            cropped = frame[cy:cy + ch, cx:cx + cw]

            if cropped.shape[1] != out_w or cropped.shape[0] != out_h:
                cropped = cv2.resize(cropped, (out_w, out_h),
                                     interpolation=cv2.INTER_LANCZOS4)

            try:
                writer.stdin.write(cropped.tobytes())  # type: ignore[union-attr]
            except BrokenPipeError:
                err = _get_stderr(writer)
                raise RuntimeError(
                    "ffmpeg writer неожиданно завершился (диск полон?)"
                    + (f"\nffmpeg: {err}" if err else "")
                )

            frame_idx += 1

        if reader.stdout and not reader.stdout.closed:
            reader.stdout.close()
        reader.wait(timeout=15)

        if reader.returncode != 0:
            err = _get_stderr(reader)
            raise RuntimeError(
                f"ffmpeg reader завершился с кодом {reader.returncode} "
                "(файл повреждён или не поддерживается)"
                + (f"\nffmpeg: {err}" if err else "")
            )
        success = True

    except Exception as e:
        print(f"  [✗] {name}: {e}")
    finally:
        _close_pipes(reader, writer, force=not success)
        _close_face_landmarker()  # Сбрасываем трекинг-стейт между файлами

    if success:
        print(f"  [✓] {name}")
    return success


# ---------------------------------------------------------------------------
# Главная функция
# ---------------------------------------------------------------------------

def run_crop(
    source: int                = 1,
    mode: str                  = "smart",
    temp_dir: str              = r"C:\VideoMaker\temp",
    output_subdir: str         = "cropped",
    target_ar: float           = 4 / 3,
    smooth_alpha: float        = 0.12,
    face_padding: float        = 0.35,
    face_confidence: float     = 0.5,
    detect_every_sec: float    = 0.2,
    max_workers: int           = 3,
    ffmpeg_codec: str          = "libx264",
    ffmpeg_preset: str         = "fast",
    ffmpeg_crf: int            = 23,
) -> dict[str, bool]:
    """
    Главная точка входа.

    Параметры
    ----------
    source           : 1 → папка cutted, 2 → папка glassed
    mode             : "smart" (следит за говорящим) | "simple" (центр)
    temp_dir         : корень временных папок
    output_subdir    : имя папки для результатов внутри temp_dir
    target_ar        : соотношение сторон (4/3 = 1.333...)
    smooth_alpha     : плавность камеры (0.0–1.0; меньше = плавнее)
    face_padding     : отступ вокруг лица (0.0–1.0)
    face_confidence  : порог уверенности FaceLandmarker (0.0–1.0]
    detect_every_sec : интервал детекции в секундах (> 0)
    max_workers      : параллельных потоков (>= 1)
    ffmpeg_codec     : 'libx264' | 'libx265' | 'h264_nvenc'
    ffmpeg_preset    : 'ultrafast' | 'fast' | 'medium' | 'slow'
    ffmpeg_crf       : качество (18–28)
    """

    folder_map = {1: "cutted", 2: "glassed"}
    if source not in folder_map:
        raise ValueError(f"source должен быть 1 или 2, получено: {source!r}")
    src_subdir = folder_map[source]

    if max_workers < 1:
        raise ValueError(f"max_workers должен быть >= 1, получено: {max_workers}")
    if target_ar <= 0:
        raise ValueError(f"target_ar должен быть > 0, получено: {target_ar}")
    if not (0.0 <= smooth_alpha <= 1.0):
        raise ValueError(f"smooth_alpha должен быть в [0.0, 1.0], получено: {smooth_alpha}")
    if detect_every_sec <= 0:
        raise ValueError(f"detect_every_sec должен быть > 0, получено: {detect_every_sec}")
    if not (0.0 <= face_padding <= 1.0):
        raise ValueError(f"face_padding должен быть в [0.0, 1.0], получено: {face_padding}")
    if not (0.0 < face_confidence <= 1.0):
        raise ValueError(f"face_confidence должен быть в (0.0, 1.0], получено: {face_confidence}")
    if mode not in ("smart", "simple"):
        raise ValueError(f"mode должен быть 'smart' или 'simple', получено: {mode!r}")

    input_dir  = Path(temp_dir) / src_subdir
    output_dir = Path(temp_dir) / output_subdir

    if input_dir.resolve() == output_dir.resolve():
        raise ValueError(
            f"output_subdir ({output_subdir!r}) совпадает с папкой источника ({src_subdir!r}). "
            "ffmpeg перезапишет исходные файлы. Укажите другой output_subdir."
        )

    if not input_dir.exists():
        print(f"[!] Папка не найдена: {input_dir}")
        return {}

    output_dir.mkdir(parents=True, exist_ok=True)

    video_exts = {".mp4", ".mov", ".avi", ".mkv", ".webm"}
    files = [f for f in input_dir.iterdir() if f.suffix.lower() in video_exts]

    if not files:
        print(f"[!] Нет видеофайлов в {input_dir}")
        return {}

    sep = "=" * 55
    print(f"\n{sep}")
    print(f"  Источник : {input_dir}  ({len(files)} файлов)")
    print(f"  Режим    : {mode}")
    print(f"  Выход    : {output_dir}")
    print(f"  Потоков  : {max_workers}")
    print(f"{sep}\n")

    results: dict[str, bool] = {}

    with ThreadPoolExecutor(max_workers=max_workers,
                            thread_name_prefix="crop") as pool:
        future_map = {
            pool.submit(
                _process_single,
                str(f), str(output_dir / f.name),
                mode, target_ar, smooth_alpha, face_padding, face_confidence,
                detect_every_sec, ffmpeg_codec, ffmpeg_preset, ffmpeg_crf,
            ): str(f)
            for f in files
        }

        for future in as_completed(future_map):
            src = future_map[future]
            try:
                ok = future.result()
            except Exception as e:
                print(f"  [✗] {Path(src).name}: необработанная ошибка: {e}")
                ok = False
            results[src] = ok

    ok_count   = sum(results.values())
    fail_count = len(results) - ok_count
    print(f"\n{sep}")
    print(f"  Готово: {ok_count} успешно, {fail_count} с ошибкой")
    print(f"{sep}\n")

    return results


# ---------------------------------------------------------------------------
# Примеры вызова
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    # Умный режим, папка cutted
    run_crop(
        source=1,
        mode="smart",
        temp_dir=r"C:\VideoMaker\temp",
        output_subdir="cropped",
        smooth_alpha=0.10,
        detect_every_sec=0.2,
        max_workers=3,
    )

    # Простой центральный кроп, папка glassed
    # run_crop(
    #     source=2,
    #     mode="simple",
    #     temp_dir=r"C:\VideoMaker\temp",
    #     output_subdir="cropped",
    #     max_workers=4,
    #     ffmpeg_preset="ultrafast",
    # )