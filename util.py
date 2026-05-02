import os
import datetime
import shutil
from shutil import copy2
from subtitles import subtitles
from cutter import cutter
from glasser import glasser

def run(video_lenght,max_amountVideo,videoPath, originVideoDuration,glassed,subtitles):
    clip_lenght = checkVideoLenght(originVideoDuration,video_lenght)
    checkExistOutputFolder()
    deleteAllFilesFromFolder()
    deleteAllFilesFromOutput()
    maxAvailableAmountVideo = int(getMaxAvailableAmountVideo(clip_lenght,originVideoDuration,max_amountVideo)[0])
    maxAvailableAmountVideo_real = int(getMaxAvailableAmountVideo(clip_lenght,originVideoDuration,max_amountVideo)[1])
    run_cutter(clip_lenght,max_amountVideo,videoPath, originVideoDuration,glassed,subtitles,maxAvailableAmountVideo,maxAvailableAmountVideo_real)
    if glassed:
        run_glasser()
    if subtitles:
        run_subtitles()
    moveVideosToOutputFolder(glassed,subtitles)
    deleteAllFilesFromFolder()

def checkFolderToCopy(glassed,subtitles):
    if subtitles:
        return "subtitled"
    elif glassed:
        return "glassed"
    else:
        return "cutted"

def moveVideosToOutputFolder(glassed,subtitles):
    folder = checkFolderToCopy(glassed,subtitles)

    files = os.listdir(f"C:/VideoMaker/output/temp/{folder}")
    for i in files:
        try:
            shutil.copy2(f"C:/VideoMaker/output/temp/{folder}/{i}","C:/VideoMaker/output/output")
        except Exception as e:
            print(f"Ошибка! {e}")



def checkExistOutputFolder():
    if os.path.exists('C:/Program Files/VideoMaker'): pass
    else:
        try:
            os.mkdir('C:/VideoMaker')
            os.mkdir('C:/VideoMaker/output')
            os.mkdir('C:/VideoMaker/output/output')
            os.mkdir('C:/VideoMaker/output/temp')
            os.mkdir('C:/VideoMaker/output/temp/cutted')
            os.mkdir('C:/VideoMaker/output/temp/glassed')
            os.mkdir('C:/VideoMaker/output/temp/subtitled')
            os.mkdir('C:/VideoMaker/output/temp/subtitlesText')
        except:
            print("Произошла ошибка при создании папки")

def deleteAllFilesFromOutput():
    if len(os.listdir('C:/VideoMaker/output/output')) == 0:
        print("Directory is empty")
    else:
        for filename in os.listdir('C:/VideoMaker/output/output'):
            file_path = os.path.join('C:/VideoMaker/output/output', filename)
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f'Ошибка при удалении файла {file_path}. {e}')

def deleteAllFilesFromFolder():

    if len(os.listdir('C:/VideoMaker/output/temp/cutted')) == 0:
        print("Directory is empty")
    else:
        for filename in os.listdir('C:/VideoMaker/output/temp/cutted'):
            file_path = os.path.join('C:/VideoMaker/output/temp/cutted', filename)
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f'Ошибка при удалении файла {file_path}. {e}')


    if len(os.listdir('C:/VideoMaker/output/temp/glassed')) == 0:
        print("Directory is empty")
    else:
        for filename in os.listdir('C:/VideoMaker/output/temp/glassed'):
            file_path = os.path.join('C:/VideoMaker/output/temp/glassed', filename)
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f'Ошибка при удалении файла {file_path}. {e}')


    if len(os.listdir('C:/VideoMaker/output/temp/subtitled')) == 0:
        print("Directory is empty")
    else:
        for filename in os.listdir('C:/VideoMaker/output/temp/subtitled'):
            file_path = os.path.join('C:/VideoMaker/output/temp/subtitled', filename)
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f'Ошибка при удалении файла {file_path}. {e}')

    if len(os.listdir('C:/VideoMaker/output/temp/subtitlesText')) == 0:
        print("Directory is empty")
    else:
        for filename in os.listdir('C:/VideoMaker/output/temp/subtitlesText'):
            file_path = os.path.join('C:/VideoMaker/output/temp/subtitlesText', filename)
            try:
                if os.path.isfile(file_path):
                    os.remove(file_path)
            except Exception as e:
                print(f'Ошибка при удалении файла {file_path}. {e}')

def getMaxAvailableAmountVideo(video_lenght,originVideoDuration,max_AmountVideo):
    if originVideoDuration // video_lenght == 0 :
        max_amount_cutter = 0
        max_amount_real = 1
    elif originVideoDuration // video_lenght == 1 and originVideoDuration % video_lenght == 0:
        max_amount = 1
        max_amount_real = 1
    else:
        max_amount = originVideoDuration//video_lenght
        max_amount_real = originVideoDuration//video_lenght+1
    if max_amount>max_AmountVideo:
        return max_amount,max_amount_real
    else:
        return max_AmountVideo,max_amount_real

def checkVideoLenght(originVideoDuration,video_lenght):
    if originVideoDuration<video_lenght:
        return originVideoDuration
    else:
        return video_lenght

def run_cutter(video_lenght,max_amountVideo,videoPath, originVideoDuration,glassed,subtitles,maxAvailableAmountVideo,maxAvailableAmountVideo_real):
    cutter(video_lenght,videoPath,originVideoDuration,maxAvailableAmountVideo_real)



def getNormalizedTime(seconds):
    if seconds<36000:
        return "0"+str(datetime.timedelta(seconds=seconds))
    else:
        return str(datetime.timedelta(seconds=seconds))


def run_glasser():
    glasser()


def run_subtitles():
    subtitles()
