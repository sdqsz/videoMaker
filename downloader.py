import yt_dlp
import os

# Укажите путь для сохранения видео
download_path = "E:/Downloads/"

# Создайте директорию, если она не существует
os.makedirs(download_path, exist_ok=True)

# Введите URL видео
video_url = input("Введите URL видео: ")

# Опции для yt-dlp
ydl_opts = {
    'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',  # Скачивать в MP4
    'outtmpl': os.path.join(download_path, '%(title)s.%(ext)s'),  # Шаблон имени файла
    'noplaylist': True,  # Не скачивать плейлисты
}

try:
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        print(f"Скачивание видео с {video_url}")
        ydl.download([video_url])
        print(f"Видео скачано в: {download_path}")
except Exception as e:
    print(f"Ошибка: {str(e)}")