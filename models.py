import os
import whisperx
from datetime import timedelta

MODEL = None
MODEL_ALIGN = None
METADATA_ALIGN = None

def clear_Model():
    global MODEL, MODEL_ALIGN, METADATA_ALIGN
    del MODEL
    del MODEL_ALIGN
    del METADATA_ALIGN

def initialize_models():
    global MODEL, MODEL_ALIGN, METADATA_ALIGN
    batch_size = 32
    compute_type = "float32"
    device = "cpu"
    # Загружаем основную модель
    MODEL = whisperx.load_model("large-v2", device=device, compute_type=compute_type)
    # Для align_model: предполагаем, что language="ru" фиксирован
    MODEL_ALIGN, METADATA_ALIGN = whisperx.load_align_model(language_code="en", device=device)

def format_srt_time(seconds):
    """Форматирует время в SRT-формат: HH:MM:SS,mmm с ведущими нулями."""
    total_seconds = int(seconds)
    milliseconds = int((seconds - total_seconds) * 1000)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

def transcribe_video(input_video, output_srt=None):
    global MODEL, MODEL_ALIGN, METADATA_ALIGN

    # Если output_srt не указан, генерируем на основе input_video
    if output_srt is None:
        output_srt = f"{os.path.splitext(input_video)[0]}.srt"

    audio = whisperx.load_audio(input_video)

    # Транскрипция с использованием глобальной модели
    result = MODEL.transcribe(audio, batch_size=32, language="en")

    # Выравнивание
    result = whisperx.align(result["segments"], MODEL_ALIGN, METADATA_ALIGN, audio, device="cpu",
                            return_char_alignments=False)

    segments = result["segments"]

    # Если SRT-файл существует, удаляем его
    if os.path.exists(output_srt):
        os.remove(output_srt)

    subtitle_index = 1  # Глобальный индекс для всех субтитров
    max_words_per_subtitle = 3  # Максимум слов в одном субтитре (можно изменить на 2 или 1)

    for segment in segments:
        if 'words' in segment and segment['words']:
            words = segment['words']
            for i in range(0, len(words), max_words_per_subtitle):
                group = words[i:i + max_words_per_subtitle]
                if not group:
                    continue
                start = group[0]['start']
                end = group[-1]['end']
                text = ' '.join(word['word'] for word in group).strip()  # Соединяем слова, убираем лишние пробелы
                print(text)  # Печать в консоль для каждого подсегмента

                start_time = format_srt_time(start)
                end_time = format_srt_time(end)
                segment_str = f"{subtitle_index}\n{start_time} --> {end_time}\n{text}\n\n"

                with open(output_srt, 'a', encoding='utf-8') as srtFile:
                    srtFile.write(segment_str)

                subtitle_index += 1
        else:
            # Fallback, если нет word alignments (редко)
            start = segment['start']
            end = segment['end']
            text = segment['text'].strip()
            print(text)
            start_time = format_srt_time(start)
            end_time = format_srt_time(end)
            segment_str = f"{subtitle_index}\n{start_time} --> {end_time}\n{text}\n\n"

            with open(output_srt, 'a', encoding='utf-8') as srtFile:
                srtFile.write(segment_str)

            subtitle_index += 1

    return output_srt