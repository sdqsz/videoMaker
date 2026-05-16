import json

def read(file):
    with open(file,'r',encoding="utf-8") as file:
        data = json.load(file)
    return data

def upload(file,info):
    with open(file,'w',encoding="utf-8") as file:
        json.dump(info,file,indent=4)

def settings():
    global COLOR,SIZE,FONTNAME
    return COLOR,SIZE,FONTNAME

def setSettings(color=None, size=None, fontname=None):
    global COLOR, SIZE, FONTNAME
    COLOR = color
    SIZE = size
    FONTNAME = fontname

def runCFG():
    data = read("subtitles/cfg.json")
    setSettings(data["color"], data["size"],data["fontName"])
    _settings = settings()
    return _settings

def hex_to_ass(hex_color, alpha='00'):
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 6:
        rr, gg, bb = hex_color[0:2], hex_color[2:4], hex_color[4:6]
    elif len(hex_color) == 8:  # С альфой #AARRGGBB
        alpha, rr, gg, bb = hex_color[0:2], hex_color[2:4], hex_color[4:6], hex_color[6:8]

    return f'&H{str(alpha)}{str(bb)}{str(gg)}{str(rr)}&'.upper()


def saveCFG(color = None,size = None, fontName =None,border=None):
    data = read("subtitles/cfg.json")
    if color!=None and "&" not in color:
        data["color"] = hex_to_ass(color)
    if size!= None:
        data["size"] = int(size)
    if fontName!= "":
        data["fontName"] = fontName

    upload("subtitles/cfg.json",data)

COLOR = None
SIZE = None
FONTNAME = None


