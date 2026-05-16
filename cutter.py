import os
import datetime
from datetime import date

def cutter(video_lenght,videoPath,originVideoDuration,maxAvailableAmountVideo):
    for i in range(maxAvailableAmountVideo):
        if (originVideoDuration-video_lenght*i)>video_lenght:
            clip_lenght = video_lenght
        else:
            clip_lenght = (originVideoDuration-video_lenght*i)
        name = str(datetime.datetime.now().time()).replace(":","_")+"."+str(date.today())
        output_path = "C:/VideoMaker/output/temp/cutted/"+name+".mp4"
        cut(videoPath,output_path,clip_lenght*i,clip_lenght)
        i+=1
    print("Резка была успешно выполнена!")

def cut(input_path,output_path,start_time,end_time):
    try:
        os.system("ffmpeg -i "+str(input_path)+" -ss "+str(start_time)+" -t "+str(end_time)+" -async -1 "+str(output_path))
    except:
        print("Ошибка при разрезании видео!")