import os

def glasser():
    if len(os.listdir('C:/VideoMaker/output/temp/cutted')) != 0:
        files = os.listdir('C:/VideoMaker/output/temp/cutted')
    else:
        print("Папка с нарезанными частями пустая!")
        return

    for i in files:
        glass(i)

def glass(file):
    os.system('ffmpeg -i C:/VideoMaker/output/temp/cutted/'+file+" -vf hflip C:/VideoMaker/output/temp/glassed/"+file)

