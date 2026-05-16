import PyQt5
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys
import cv2
from util import run
from custom import ColorButton
from config import runCFG, saveCFG


class UI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.resolution = QDesktopWidget().screenGeometry()
        if self.resolution.width()==1920:
            self.sizes_resolution=[32,round(self.resolution.height()//100*(1440/self.resolution.height()))]
        else:
            self.sizes_resolution=[round(self.resolution.width()//100*(3440/self.resolution.width())),round(self.resolution.height()//100*(1440/self.resolution.height()))]

        self.setGeometry(0,0,self.sizes_resolution[0]*60,self.sizes_resolution[1]*60)
        self.setWindowFlags(Qt.FramelessWindowHint)

        self._COLOR,self._SIZE,self._FONTNAME = runCFG()

        self.init_UI()

    def init_UI(self):
        self.setStyleSheet("background-color: black;"
                                                                         "font-family: Helvetica;"
                                                                         "border-radius: 10px;")

        self.video_length = 60
        self.amount_video = 1
        self.path_video = ""
        self.originVideoDuration = 1
        self.isContinueMenuOpen = False

        self.old_pos=None
        self.init_settings()
        self.move_screen()
        self.init_topbar()
        self.init_mainPart()
        self.init_continuePart()

    def init_settings(self):
        with open("settings/videoLength.settings",'r') as file:
            self.video_length = int(file.read())

        with open("settings/videoAmount.settings",'r') as file:
            self.amount_video = int(file.read())

        with open("settings/version.settings",'r') as file:
            self.version = file.read()
        self.setWindowTitle("VideoMaker "+str(self.version))

    def init_mainPart(self):
        self.mainHorizontalLayout = QHBoxLayout()
        self.leftMain_VertLayout = QVBoxLayout()


        self.video_pathLayout = QVBoxLayout()

        self.lbl_videoPath = QLabel("Путь к видео")
        self.lbl_videoPath.setStyleSheet("""color:whitesmoke;
        font-size:24px;
        font-family:Helvetica;
        font-weight:300;
        text-align:left;""")
        self.lbl_videoPath.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.video_pathLayout.addWidget(self.lbl_videoPath)

        self.btn_videoPath = QPushButton("Нажмите чтобы выбрать видео")
        self.btn_videoPath.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.btn_videoPath.setStyleSheet("""color:whitesmoke;
        font-size:19px;
        font-family:Helvetica;
        font-weight:200;
        border:1px solid whitesmoke;
        border-radius:10px;
        """)
        self.btn_videoPath.clicked.connect(self.pathVideoClicked)
        self.video_pathLayout.addWidget(self.btn_videoPath)

        self.video_pathWidget = QWidget()
        self.video_pathWidget.setLayout(self.video_pathLayout)
        self.video_pathWidget.setFixedSize(self.sizes_resolution[0]*26,self.sizes_resolution[1]*7)
        self.leftMain_VertLayout.addWidget(self.video_pathWidget)



        self.left_mainLyout = QVBoxLayout()



        self.lbl_lengthVideo = QLabel("Длина видео в секундах")
        self.lbl_lengthVideo.setStyleSheet("""color:whitesmoke;
        font-size:24px;
        font-family:Helvetica;
        font-weight:300;""")
        self.lbl_lengthVideo.setFixedSize(self.sizes_resolution[0]*10,self.sizes_resolution[1]*2)
        self.left_mainLyout.addWidget(self.lbl_lengthVideo)

        self.lengthVideoLayout = QHBoxLayout()

        self.slider_LengthVideo = QSlider(Qt.Orientation.Horizontal)
        self.slider_LengthVideo.setFixedSize(self.sizes_resolution[0]*10,self.sizes_resolution[1]*1)
        self.slider_LengthVideo.setRange(1,180)
        self.slider_LengthVideo.setValue(self.video_length)
        self.slider_LengthVideo.valueChanged.connect(self.lengthVideoChanged)
        self.lengthVideoLayout.addWidget(self.slider_LengthVideo)

        self.lbl_lengthVideo_value = QLabel(str(self.video_length))
        self.lbl_lengthVideo_value.setStyleSheet("""color:whitesmoke;
                font-size:22px;
                font-family:Helvetica;
                font-weight:300;
                margin-top:-5px;""")
        self.lbl_lengthVideo_value.setFixedSize(self.sizes_resolution[0] * 5, self.sizes_resolution[1] * 2)
        self.lengthVideoLayout.addWidget(self.lbl_lengthVideo_value)

        self.widget_lengthVideoLayout = QWidget()
        self.widget_lengthVideoLayout.setLayout(self.lengthVideoLayout)
        self.widget_lengthVideoLayout.setFixedSize(self.sizes_resolution[0]*16,self.sizes_resolution[1]*4)
        self.left_mainLyout.addWidget(self.widget_lengthVideoLayout)


        self.lbl_amountVideo = QLabel("Кол-во нарезок")
        self.lbl_amountVideo.setStyleSheet("""color:whitesmoke;
                font-size:24px;
                font-family:Helvetica;
                font-weight:300;""")
        self.lbl_amountVideo.setFixedSize(self.sizes_resolution[0] * 10, self.sizes_resolution[1] * 2)
        self.left_mainLyout.addWidget(self.lbl_amountVideo)

        self.amountVideoLayout = QHBoxLayout()

        self.slider_amountVideo = QSlider(Qt.Orientation.Horizontal)
        self.slider_amountVideo.setValue(self.amount_video)
        self.slider_amountVideo.setFixedSize(self.sizes_resolution[0] * 10, self.sizes_resolution[1] * 1)
        self.slider_amountVideo.setRange(1, 50)
        self.slider_amountVideo.valueChanged.connect(self.amountVideoChanged)
        self.amountVideoLayout.addWidget(self.slider_amountVideo)

        self.lbl_amountVideo_value = QLabel(str(self.amount_video))
        self.lbl_amountVideo_value.setStyleSheet("""color:whitesmoke;
                        font-size:22px;
                        font-family:Helvetica;
                        font-weight:300;
                        margin-top:-5px;""")
        self.lbl_amountVideo_value.setFixedSize(self.sizes_resolution[0] * 5, self.sizes_resolution[1] * 2)
        self.amountVideoLayout.addWidget(self.lbl_amountVideo_value)

        self.widget_amountVideoLayout = QWidget()
        self.widget_amountVideoLayout.setLayout(self.amountVideoLayout)
        self.widget_amountVideoLayout.setFixedSize(self.sizes_resolution[0] * 16, self.sizes_resolution[1] * 4)
        self.left_mainLyout.addWidget(self.widget_amountVideoLayout)

        self.leftMain_VertLayout.addLayout(self.left_mainLyout)

        self.mainHorizontalLayout.addLayout(self.leftMain_VertLayout)

        self.init_rightpart()

        self.mainWidget = QWidget(self)

        self.mainWidget.setGeometry(0,51,self.sizes_resolution[0]*60,self.sizes_resolution[1]*(60-2)-50)
        self.mainWidget.setLayout(self.mainHorizontalLayout)

    def init_rightpart(self):
        self.rightLayout = QVBoxLayout()

        self.firstFrameVideo = QLabel("1 кадр видео")
        self.firstFrameVideo.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*30)
        self.firstFrameVideo.setStyleSheet("""color:whitesmoke;
        font-size:20px;
        font-family:Helvetica;
        font-weight:200;
        text-align:center;
        border:1px solid whitesmoke;
        border-radius:0px;""")
        self.rightLayout.addWidget(self.firstFrameVideo)

        self.lbl_videoDuration = QLabel("Длина видео: ")
        self.lbl_videoDuration.setStyleSheet("""color:whitesmoke;
                        font-size:22px;
                        font-family:Helvetica;
                        font-weight:300;
                        margin-top:-5px;""")
        self.lbl_videoDuration.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.rightLayout.addWidget(self.lbl_videoDuration)

        self.btn_continue = QPushButton("Далее")
        self.btn_continue.setStyleSheet("background-color:#44944A;"
                                        "color:whitesmoke;"
                                        "font-size:24px;"
                                        "font-weight:300;"
                                        "font-family:Helvetica;")
        self.btn_continue.setFixedSize(self.sizes_resolution[0]*10,self.sizes_resolution[1]*3)
        self.btn_continue.clicked.connect(self.continue_action)
        self.continue_layout = QHBoxLayout()
        self.continue_layout.addWidget(self.btn_continue)
        self.rightLayout.addLayout(self.continue_layout)

        self.mainHorizontalLayout.addLayout(self.rightLayout)



    def continue_action(self):
        if self.isContinueMenuOpen == False:
            self.mainContinueWidget.setHidden(False)
            self.isContinueMenuOpen = True
        else:
            self.mainContinueWidget.setHidden(True)
            self.isContinueMenuOpen = False

    def init_converterPart(self):
        self.mainContinuePartWidget = QWidget()


    def init_continuePart(self):
        self.mainContinueWidget = QWidget()
        self.mainContinueWidget.setGeometry(self.sizes_resolution[0]*((100-60)//2),self.sizes_resolution[1]*((100-60)//2),self.sizes_resolution[0]*60,self.sizes_resolution[1]*60)
        self.mainContinueWidget.setStyleSheet("background-color:black;")
        self.mainContinueWidget.setWindowFlags(Qt.FramelessWindowHint)
        self.mainContinueWidget.move((self.resolution.width() // 2) - (self.frameSize().width() // 2),
                  (self.resolution.height() // 2) - (self.frameSize().height() // 2))
        self.continueMainLayout = QHBoxLayout()
        self.continueMainVertLayout = QVBoxLayout()

        self.continueLeftLayout = QVBoxLayout()
        self.continueRightLayout = QVBoxLayout()

        self.btn_closeContinue = QPushButton("← Назад")
        self.btn_closeContinue.setFixedSize(self.sizes_resolution[0]*60,self.sizes_resolution[1]*3)
        self.btn_closeContinue.setStyleSheet("QPushButton{"
                                     "color:whitesmoke;"
                                                                  "font-size: 30px;"
                                                                  "font-weight: 200;"
                                                                  "}"
                                                                  "QPushButton::hover{"
                                                                  "background-color:red;"
                                                                  "border:none;"
                                                                  "border-radius:10px;"
                                                                  "}")

        self.btn_closeContinue.clicked.connect(self.continue_action)
        self.continueMainVertLayout.addWidget(self.btn_closeContinue)


        #boolean flags for video
        self.continueLeftLayout.addStretch()

        self.flag_glassedVideo = QCheckBox("Отзеркалить видео")
        self.flag_glassedVideo.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.flag_glassedVideo.setStyleSheet("""color:whitesmoke;
        font-size:24px;
        font-family:Helvetica;
        font-weight:300;
        text-align:left;""")
        self.continueLeftLayout.addWidget(self.flag_glassedVideo)

        self.flag_subtitles = QCheckBox("Добавить субтитры")
        self.flag_subtitles.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.flag_subtitles.setStyleSheet("""color:whitesmoke;
        font-size:24px;
        font-family:Helvetica;
        font-weight:300;
        text-align:left;""")
        self.continueLeftLayout.addWidget(self.flag_subtitles)

        self.warning_subtitles = QLabel("Внимание! Для создания субтитров требуется много времени!\n (видео длиной ~1 минуты затребует ~5-10 минут обработки)")
        self.warning_subtitles.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*4)
        self.warning_subtitles.setWordWrap(True)
        self.warning_subtitles.setStyleSheet("""color:#9B111E;
        font-size:19px;
        font-family:Helvetica;
        font-weight:300;
        text-align:left;""")
        self.continueLeftLayout.addWidget(self.warning_subtitles)


        self.subtitles_color = ColorButton("Цвет субтитров")
        self.subtitles_color.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*2)
        self.subtitles_color.setStyleSheet("""color:whitesmoke;
        font-size:24px;
        font-family:Helvetica;
        font-weight:300;
        text-align:left;""")
        self.subtitles_color.setColor(self._COLOR)
        self.continueLeftLayout.addWidget(self.subtitles_color)

        self.slider_sizeSubtitles_label = QLabel("Размер субтитров в px:")
        self.slider_sizeSubtitles_label.setStyleSheet("""color:whitesmoke;
                        font-size:24px;
                        font-family:Helvetica;
                        font-weight:300;""")
        self.slider_sizeSubtitles_label.setFixedSize(self.sizes_resolution[0] * 10, self.sizes_resolution[1] * 2)
        self.continueLeftLayout.addWidget(self.slider_sizeSubtitles_label)

        slider_subtitlesSize_box = QHBoxLayout()

        self.slider_sizeSubtitles = QSlider(Qt.Orientation.Horizontal)
        self.slider_sizeSubtitles.setFixedSize(self.sizes_resolution[0] * 10, self.sizes_resolution[1] * 1)
        self.slider_sizeSubtitles.setRange(1, 70)
        self.slider_sizeSubtitles.setValue(self._SIZE)
        self.slider_sizeSubtitles.valueChanged.connect(self.subtitlesSizeChanged)
        slider_subtitlesSize_box.addWidget(self.slider_sizeSubtitles)

        self.lbl_subtitles_value = QLabel(str(self._SIZE))
        self.lbl_subtitles_value.setStyleSheet("""color:whitesmoke;
                                font-size:22px;
                                font-family:Helvetica;
                                font-weight:300;
                                margin-top:-5px;""")
        self.lbl_subtitles_value.setFixedSize(self.sizes_resolution[0] * 5, self.sizes_resolution[1] * 2)
        slider_subtitlesSize_box.addWidget(self.lbl_subtitles_value)


        nameFont_box = QHBoxLayout()
        self.lbl_NameFontSubtitles = QLabel("Название шрифта:")
        self.lbl_NameFontSubtitles.setStyleSheet("""color:whitesmoke;
                                font-size:22px;
                                font-family:Helvetica;
                                font-weight:300;
                                margin-top:-5px;""")
        self.lbl_NameFontSubtitles.setFixedSize(self.sizes_resolution[0]*12,self.sizes_resolution[1]*2)
        nameFont_box.addWidget(self.lbl_NameFontSubtitles)

        self.input_NameFontSubtitles = QLineEdit()
        self.input_NameFontSubtitles.setStyleSheet("""color:whitesmoke;
                                font-size:22px;
                                font-family:Helvetica;
                                font-weight:300;
                                margin-top:-5px;
                                border:none;""")
        self.input_NameFontSubtitles.setPlaceholderText(str(self._FONTNAME))
        self.input_NameFontSubtitles.setFixedSize(self.sizes_resolution[0]*13,self.sizes_resolution[1]*2)
        nameFont_box.addWidget(self.input_NameFontSubtitles)

        self.widget_subtitlesSize = QWidget()
        self.widget_subtitlesSize.setLayout(slider_subtitlesSize_box)
        self.widget_subtitlesSize.setFixedSize(self.sizes_resolution[0] * 16, self.sizes_resolution[1] * 4)
        self.continueLeftLayout.addWidget(self.widget_subtitlesSize)

        self.widget_SubtitlesNameFont = QWidget()
        self.widget_SubtitlesNameFont.setLayout(nameFont_box)
        self.widget_SubtitlesNameFont.setFixedSize(self.sizes_resolution[0] * 25, self.sizes_resolution[1] * 4)
        self.continueLeftLayout.addWidget(self.widget_SubtitlesNameFont)

        self.continueLeftLayout.addStretch()

        self.continue_videoLenght = QLabel("Длина исходного видео: ")
        self.continue_videoLenght.setStyleSheet("""color:whitesmoke;
                        font-size:22px;
                        font-family:Helvetica;
                        font-weight:300;
                        margin-top:-5px;""")
        self.continue_videoLenght.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueLeftLayout.addWidget(self.continue_videoLenght)

        self.lbl_continue_videoShortLeght = QLabel("Длина 1 нарезки: "+str(self.video_length)+" секунд")
        self.lbl_continue_videoShortLeght.setStyleSheet("""color:whitesmoke;
                        font-size:22px;
                        font-family:Helvetica;
                        font-weight:300;
                        margin-top:-5px;""")
        self.lbl_continue_videoShortLeght.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueLeftLayout.addWidget(self.lbl_continue_videoShortLeght)

        self.lbl_continue_maxAmountVideo = QLabel("Максимальное кол-во нарезок: "+str(self.amount_video))
        self.lbl_continue_maxAmountVideo.setStyleSheet("""color:whitesmoke;
                        font-size:22px;
                        font-family:Helvetica;
                        font-weight:300;
                        margin-top:-5px;""")
        self.lbl_continue_maxAmountVideo.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueLeftLayout.addWidget(self.lbl_continue_maxAmountVideo)

        self.continueLeftLayout.addStretch()

        self.lbl_warning = QLabel("Внимание! При нажатие кнопки 'начать нарезку' папка выхода очистится!")
        self.lbl_warning.setStyleSheet("""color:#9B111E;
        font-size:22px;
                        font-family:Helvetica;
                        font-weight:300;
                        margin-top:-5px;""")
        self.lbl_warning.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueLeftLayout.addWidget(self.lbl_warning)

        self.continueRightLayout.addStretch()
        self.lbl_continue_nameVideo = QLabel("")
        self.lbl_continue_nameVideo.setStyleSheet("""color:whitesmoke;
        font-size:22px;
        font-family:Helvetica;
        font-weight:200;
        text-align:center;
""")
        self.lbl_continue_nameVideo.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueRightLayout.addWidget(self.lbl_continue_nameVideo)

        self.continue_firstFrameVideo = QLabel("1 кадр видео")
        self.continue_firstFrameVideo.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*30)
        self.continue_firstFrameVideo.setStyleSheet("""color:whitesmoke;
        font-size:20px;
        font-family:Helvetica;
        font-weight:200;
        text-align:center;
        border:1px solid whitesmoke;
        border-radius:0px;""")
        self.continueRightLayout.addWidget(self.continue_firstFrameVideo)

        self.continueRightLayout.addStretch()

        self.lbl_continue_Result = QLabel("С этими настройками получится:")
        self.lbl_continue_Result.setStyleSheet("""color:whitesmoke;
        font-size:22px;
        font-family:Helvetica;
        font-weight:300;
        text-align:center;
        """)
        self.lbl_continue_Result.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueRightLayout.addWidget(self.lbl_continue_Result)

        self.lbl_continue_amountVideo = QLabel("")
        self.lbl_continue_amountVideo.setStyleSheet("""color:whitesmoke;
        font-size:22px;
        font-family:Helvetica;
        font-weight:300;
        text-align:center;
        """)
        self.lbl_continue_amountVideo.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*3)
        self.continueRightLayout.addWidget(self.lbl_continue_amountVideo)

        self.continueRightLayout.addStretch()

        self.btn_run = QPushButton("Начать нарезку")
        self.btn_run.setStyleSheet("background-color:#44944A;"
                                        "color:whitesmoke;"
                                        "font-size:24px;"
                                        "font-weight:300;"
                                        "font-family:Helvetica;"
                                   "border-radius:10px;")
        self.btn_run.setFixedSize(self.sizes_resolution[0]*25,self.sizes_resolution[1]*4)
        self.btn_run.clicked.connect(self.run_action)
        self.continueRightLayout.addWidget(self.btn_run)

        self.continueLeftWidget = QWidget()
        self.continueLeftWidget.setLayout(self.continueLeftLayout)
        self.continueLeftWidget.setFixedSize(self.sizes_resolution[0]*30,self.sizes_resolution[1]*57)
        self.continueMainLayout.addWidget(self.continueLeftWidget)
        self.continueRightWidget = QWidget()
        self.continueRightWidget.setLayout(self.continueRightLayout)
        self.continueRightWidget.setFixedSize(self.sizes_resolution[0]*30,self.sizes_resolution[1]*57)
        self.continueMainLayout.addWidget(self.continueRightWidget)

        self.continueMainVertLayout.addStretch()
        self.continueMainVertLayout.addLayout(self.continueMainLayout)
        self.mainContinueWidget.setLayout(self.continueMainVertLayout)

    def run_action(self):
        flag_glassed = self.flag_glassedVideo.isChecked()
        flag_subtitles = self.flag_subtitles.isChecked()
        saveCFG(str(self.subtitles_color.color()),self._SIZE,str(self.input_NameFontSubtitles.text()))
        print("run")
        run(self.video_length,self.amount_video,self.path_video,self.originVideoDuration,flag_glassed,flag_subtitles)

    def setResultVideo(self):
        result = ""
        if self.originVideoDuration//self.video_length > 0 and self.originVideoDuration%self.video_length == 0:
            if self.originVideoDuration//self.video_length <51:
                result = str(round(self.originVideoDuration//self.video_length ))+" видео длинною "+str(round(self.video_length))+" секунд"
            else:
                result ="50 видео длинною " + str(
                    round(self.video_length)) + " секунд"
            self.lbl_continue_amountVideo.setText(result)
            return
        elif self.originVideoDuration // self.video_length >0 and self.originVideoDuration%self.video_length >0:
            if self.originVideoDuration//self.video_length <50:
                result = str(round(self.originVideoDuration//self.video_length)) +" видео по "+str(round(self.video_length))+" секунд и 1 видео, длинною "+str(round(self.originVideoDuration%self.video_length))+" секунд"
            else:
                result ="49 видео по " + str(
                    round(self.video_length)) + " секунд и 1 видео, длинною " + str(
                    round(self.originVideoDuration % self.video_length)) + " секунд"

            self.lbl_continue_amountVideo.setText(result)
            return

        else:
            result = "1 видео длинною "+str(round(self.originVideoDuration))+" секунд"
            self.lbl_continue_amountVideo.setText(result)
            return



    def setVideoFrame(self):
        self.firstFrameVideo.setText("")
        self.continue_firstFrameVideo.setText("")
        cap = cv2.VideoCapture(self.path_video)
        if not cap.isOpened():
            self.firstFrameVideo.setText("Ошибка: Не удалось открыть видео")
            self.continue_firstFrameVideo.setText("Ошибка: Не удалось открыть видео")
            return
        cap.set(cv2.CAP_PROP_POS_MSEC, 1000)
        ret, frame = cap.read()
        if not ret:
            self.firstFrameVideo.setText("Ошибка: Не удалось прочитать кадр")
            self.continue_firstFrameVideo.setText("Ошибка: Не удалось прочитать кадр")
            cap.release()
            return
        frame = cv2.resize(frame, (self.sizes_resolution[0]*25, self.sizes_resolution[1]*30))
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = frame_rgb.shape
        bytes_per_line = ch * w
        bytes_per_line = ch * w
        q_image = QImage(frame_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(q_image)
        self.firstFrameVideo.setPixmap(pixmap)
        self.continue_firstFrameVideo.setPixmap(pixmap)
        self.lbl_continue_nameVideo.setText(str(self.path_video))
        cap.release()

    def getVideoLenght(self):
        video = cv2.VideoCapture(self.path_video)
        fps = video.get(cv2.CAP_PROP_FPS)
        total_frames = video.get(cv2.CAP_PROP_FRAME_COUNT)
        duration_seconds = total_frames / fps
        self.originVideoDuration = round(duration_seconds,-1)
        if self.originVideoDuration <60:
            self.lbl_videoDuration.setText("Длина видео: "+str(self.originVideoDuration)+" секунд(ы)")
            self.continue_videoLenght.setText("Длина исходного видео: " + str(self.originVideoDuration) + " секунд(ы)")
        elif self.originVideoDuration%60 == 0:
            self.lbl_videoDuration.setText("Длина видео: " + str(int(self.originVideoDuration//60)) + " минут(ы)")
            self.continue_videoLenght.setText("Длина исходного видео: " + str(int(self.originVideoDuration//60)) + " минут(ы)")
        elif self.originVideoDuration>60 and self.originVideoDuration%60!=0:
            self.lbl_videoDuration.setText("Длина видео: "+str(int(self.originVideoDuration//60))+" минут(ы), "+str(int(self.originVideoDuration%60))+" секунд(ы)")
            self.continue_videoLenght.setText("Длина исходного видео: "+str(int(self.originVideoDuration//60))+" минут(ы), "+str(int(self.originVideoDuration%60))+" секунд(ы)")

    def pathVideoClicked(self):
        file, _ = QFileDialog.getOpenFileName(self, "Open File", 'C:/','Video Files (*.mp4)',)
        if file:
            self.path_video = str(file)
            self.btn_videoPath.setText(self.path_video)
            self.setVideoFrame()
            self.getVideoLenght()
            self.setResultVideo()



    def subtitlesSizeChanged(self):
        self._SIZE = self.slider_sizeSubtitles.value()
        self.lbl_subtitles_value.setText(str(self._SIZE))

    def lengthVideoChanged(self):
        self.video_length = self.slider_LengthVideo.value()
        with open("settings/videoLength.settings",'w') as file:
            file.write(str(self.video_length))
        self.lbl_lengthVideo_value.setText(str(self.video_length))
        self.lbl_continue_videoShortLeght.setText("Длина 1 нарезки: "+str(self.video_length)+" секунд")

    def amountVideoChanged(self):
        self.amount_video = self.slider_amountVideo.value()
        with open("settings/videoAmount.settings",'w') as file:
            file.write(str(self.amount_video))
        self.lbl_amountVideo_value.setText(str(self.amount_video))
        self.lbl_continue_maxAmountVideo.setText("Максимальное кол-во нарезок: "+str(self.amount_video))

    def init_topbar(self):
        img = QPixmap("images/logo/logo.png")
        self.img_name = QLabel(self)
        self.img_name.setGeometry(10, 0, 50, 50)
        self.img_name.setPixmap(img)
        self.img_name.setScaledContents(True)

        self.name = QLabel("VideoMaker "+self.version, self)
        self.name.setStyleSheet("color:whitesmoke;"
                                                             "font-size:20px;"
                                                             "font-weight:200;")
        self.name.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.name.setGeometry(55, 10, self.sizes_resolution[0] * 20, self.sizes_resolution[1] * 2)

        self.btn_minimum = QPushButton("—", self)
        self.btn_minimum.setGeometry((self.sizes_resolution[0] * 60) - 50 * 2, 0, 50, 50)
        self.btn_minimum.clicked.connect(self.minim)
        self.btn_minimum.setStyleSheet("QPushButton{"
                                       "color:whitesmoke;"
                                                                    "font-size: 30px;"
                                                                    "font-weight: 200;"
                                                                    "}"
                                                                    "QPushButton::hover{"
                                                                    "background-color:red;"
                                                                    "border:none;"
                                                                    "border-radius:10px;"
                                                                    "}")

        self.btn_close = QPushButton("✕", self)
        self.btn_close.setGeometry((self.sizes_resolution[0] * 60) - 50, 0, 50, 50)
        self.btn_close.clicked.connect(self.close_app)
        self.btn_close.setStyleSheet("QPushButton{"
                                     "color:whitesmoke;"
                                                                  "font-size: 30px;"
                                                                  "font-weight: 200;"
                                                                  "}"
                                                                  "QPushButton::hover{"
                                                                  "background-color:red;"
                                                                  "border:none;"
                                                                  "border-radius:10px;"
                                                                  "}")

        self.text_made_by = QLabel("Made by sdqszX (sdqsz2)", self)
        self.text_made_by.setGeometry(0, self.sizes_resolution[1] * 58, self.sizes_resolution[0] * 60,
                                      self.sizes_resolution[1] * 2)
        self.text_made_by.setStyleSheet("color:whitesmoke;"
                                                                     "font-size:" + str(
            abs(round(self.sizes_resolution[0] - self.sizes_resolution[1]) * 1)) + "px;"
                                                                                   "font-family:Helvetica;")
        self.text_made_by.setAlignment(Qt.AlignCenter)


    def move_screen(self):
        self.move((self.resolution.width() // 2) - (self.frameSize().width() // 2),
                  (self.resolution.height() // 2) - (self.frameSize().height() // 2))

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.old_pos = event.pos()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.old_pos = None

    def mouseMoveEvent(self, event):
        if not self.old_pos:
            return

        delta = event.pos() - self.old_pos
        self.move(self.pos() + delta)

    def minim(self):
        self.showMinimized()

    def close_app(self):
        self.close()

def main():
    app = QApplication(sys.argv)

    window = UI()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
