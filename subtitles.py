import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from models import initialize_models,transcribe_video,clear_Model
from config import read
def subtitles():
    files_path = 0
    if len(os.listdir('C:/VideoMaker/output/temp/cropped')) != 0:
        video_files = os.listdir('C:/VideoMaker/output/temp/cropped')
        files_path = 3
        print(video_files)
    elif len(os.listdir('C:/VideoMaker/output/temp/glassed')) != 0:
        video_files = os.listdir('C:/VideoMaker/output/temp/glassed')
        files_path = 2
        print(video_files)
    else:
        if len(os.listdir('C:/VideoMaker/output/temp/cutted')) != 0:
            video_files = os.listdir('C:/VideoMaker/output/temp/cutted')
            files_path = 1
            print(video_files)
        else:
            print('Не найдено исходных файлов!')
            return

    initialize_models()

    with ThreadPoolExecutor(max_workers=os.cpu_count()) as executor:
        if files_path!=0 and files_path == 3:
            futures = [executor.submit(transcribe_video, "C:/VideoMaker/output/temp/cropped/"+video,"C:/VideoMaker/output/temp/subtitlesText/"+video[:-4]+'.srt') for video in video_files]
        elif files_path!=0 and files_path == 2:
            futures = [executor.submit(transcribe_video, "C:/VideoMaker/output/temp/glassed/"+video,"C:/VideoMaker/output/temp/subtitlesText/"+video[:-4]+'.srt') for video in video_files]
        elif files_path!=0 and files_path == 1:
            futures = [executor.submit(transcribe_video, "C:/VideoMaker/output/temp/cutted/" + video,
                                       "C:/VideoMaker/output/temp/subtitlesText/" + video[:-4]+ '.srt') for video in video_files]
        else:
            print('Ошибка при нахождении файлов!')
            return

        for future in as_completed(futures):
            try:
                result = future.result()
                print(f"Обработка завершена: {result}")
            except Exception as e:
                print(f"Ошибка: {e}")

    print("Все видео обработаны!")
    clear_Model()
    addSubtitles(files_path)
    print("На все видео были наложены субтитры!")


def addSubtitles(files_path):
    if files_path == 3 and files_path != 0 and len(os.listdir('C:/VideoMaker/output/temp/cutted')) != 0:
        folder = "cropped"
    elif files_path == 1 and files_path != 0 and len(os.listdir('C:/VideoMaker/output/temp/cutted')) != 0:
        folder = "cutted"
    elif files_path == 2 and files_path != 0 and len(os.listdir('C:/VideoMaker/output/temp/glassed')) != 0:
        folder = "glassed"
    else:
        print("Ошибка! Нету файлов для накладывания субтитров!")
        return
    video_files = os.listdir(f'C:/VideoMaker/output/temp/{folder}')

    srt_files = []
    for i in video_files:
        srt_files.append(str(i[:-4] + ".srt"))

    print(srt_files)

    run_RenderSubtitles(files_path, video_files, srt_files)

def run_RenderSubtitles(files_path, video_files, srt_files):
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as executor:
        if files_path == 1 or files_path == 2 or files_path ==3 and files_path != 0:
            futures = [executor.submit(renderSubtitles, files_path, str(video[:-4])) for video in video_files]
        else:
            print("Ошибка при нахождении файлов!")
            return

        for future in as_completed(futures):
            try:
                result = future.result()
                print(f"Рендер завершен! {result}")
            except Exception as e:
                print(f'Ошибка! {e}')

def renderSubtitles(files_path, file):
    video_file = file + ".mp4"
    srt_file = file + ".srt"
    if files_path == 3:
        folder = "cropped"
    elif files_path == 2:
        folder = "glassed"
    else:
        folder = "cutted"
    data = read("subtitles/cfg.json")
    os.system(f"""ffmpeg -i C:/VideoMaker/output/temp/{folder}/{video_file} -vf "subtitles=C:\\\\VideoMaker/output/temp/subtitlesText/{srt_file}:force_style='FontName={data["fontName"]},FontSize={data["size"]},PrimaryColour={data["color"]}'" C:/VideoMaker/output/temp/subtitled/{video_file}""")