"""Qt desktop UI. All external work uses daemon workers; widgets stay on the GUI thread."""
from __future__ import annotations

import argparse
from dataclasses import replace
import fcntl
import math
import os
from pathlib import Path
import queue
import random
import shutil
import sys
import threading
import time

from PySide6.QtCore import Qt, QTimer, QPoint, QRectF, QRect, QSettings, QProcess
from PySide6.QtGui import QColor, QCursor, QFont, QIcon, QPainter, QPixmap, QTextCursor, QTextCharFormat
from PySide6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QTextEdit, QPlainTextEdit, QVBoxLayout,
    QHBoxLayout, QMenu, QDialog, QFormLayout, QLineEdit, QCheckBox, QMessageBox,
    QDialogButtonBox, QSystemTrayIcon, QInputDialog, QComboBox
)

from . import __version__
from .art import draw_robot
from .core import Config, Memory, OllamaClient, build_messages, DATA_DIR, CONFIG_DIR
from .monitor import collect, ActivityTracker, Metrics
from .voice import speak, transcribe

STYLE = """
QWidget { color: #e7edf6; font-family: 'Sans Serif'; font-size: 13px; }
QDialog, QWidget#chat { background: #111b2b; }
QLabel#muted { color: #98acc2; }
QLabel#heading { color: #f3f8ff; font-size: 20px; font-weight: 700; }
QLabel#telemetry { background: #19283a; color: #a9e9e8; padding: 10px; border-radius: 10px; }
QTextEdit, QPlainTextEdit, QLineEdit, QComboBox { background: #0b1523; border: 1px solid #2d4258;
 border-radius: 10px; padding: 8px; selection-background-color: #367d92; }
QPushButton { background: #23374c; border: 1px solid #36516a; border-radius: 8px;
 padding: 8px 12px; font-weight: 600; }
QPushButton:hover { background: #304d64; }
QPushButton#primary { background: #7de4dc; color: #102c36; border-color: #7de4dc; }
QPushButton:disabled { color: #658097; background: #182637; }
QMenu { background: #1a293c; border: 1px solid #33485f; padding: 5px; }
QMenu::item { padding: 7px 22px; }
QMenu::item:selected { background: #36566d; }
QCheckBox { spacing: 8px; }
"""


def robot_icon() -> QIcon:
    pix = QPixmap(128,128)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    draw_robot(p,128,128,0,"happy")
    p.end()
    return QIcon(pix)


class Pet(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.c = controller
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(184,220)
        self.setWindowTitle("Orbit desktop pet")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.apply_flags()
        self.drag = None
        self.start_pos = None
        self.platform = QApplication.platformName().lower()
        self.last_interaction = time.monotonic()
        self.next_wander = time.monotonic()+12
        self.target = None
        self.clock = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(50)
        self.place()

    def apply_flags(self):
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.c.config.always_on_top:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)

    def place(self, restore=True):
        if "wayland" in self.platform:
            return
        screens = QApplication.screens()
        screen = QApplication.primaryScreen()
        saved = self.c.layout.value("pet/position") if restore else None
        if isinstance(saved, QPoint):
            # Restore only if the whole pet still fits on a connected monitor.
            rect = QRect(saved, self.size())
            if any(s.availableGeometry().contains(rect) for s in screens):
                self.move(saved)
                return
        if screen:
            area = screen.availableGeometry()
            self.move(max(area.left(), area.right()-self.width()-32),
                      max(area.top(), area.bottom()-self.height()-32))

    def save_position(self):
        if "wayland" not in self.platform:
            self.c.layout.setValue("pet/position", self.pos())
            self.c.layout.sync()

    def reset_position(self):
        self.place(restore=False)
        self.save_position()

    def showEvent(self, event):
        super().showEvent(event)
        # The Qt hint is primary. EWMH is an optional best-effort fallback
        # for window managers that ignore the Qt hint on X11/XWayland.
        QTimer.singleShot(250, self.sync_x11_above)

    def sync_x11_above(self):
        if self.platform != "xcb" or not self.isVisible():
            return
        wmctrl = shutil.which("wmctrl")
        if wmctrl:
            action = "add,above" if self.c.config.always_on_top else "remove,above"
            QProcess.startDetached(wmctrl, ["-ir", hex(int(self.winId())), "-b", action])

    def tick(self):
        if not self.isVisible():
            return
        now = time.monotonic()
        if (self.c.config.wander and "wayland" not in self.platform and self.drag is None
                and not self.c.chat.isVisible() and not self.c.chat_busy):
            screen = self.screen() or QApplication.primaryScreen()
            area = screen.availableGeometry()
            if now >= self.next_wander and self.target is None:
                self.target = QPoint(random.randint(area.left(), max(area.left(),area.right()-self.width())),
                                     max(area.top(),area.bottom()-self.height()-32))
                self.next_wander = now + random.randint(20,45)
            if self.target is not None:
                dx,dy = self.target.x()-self.x(),self.target.y()-self.y()
                if abs(dx)+abs(dy)<8:
                    self.target=None
                else:
                    self.move(self.x()+max(-6,min(6,dx)),self.y()+max(-4,min(4,dy)))
        else:
            self.target = None
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        mood = self.c.mood
        if mood == "idle" and time.monotonic()-self.last_interaction>180:
            mood="sleep"
        draw_robot(p,self.width(),self.height()-32,time.monotonic()-self.clock,mood)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(15,27,43,235))
        p.drawRoundedRect(QRectF(12, self.height()-33,self.width()-24,28),14,14)
        p.setPen(QColor("#8ae5df") if mood!="alert" else QColor("#ffc18b"))
        p.setFont(QFont("Sans Serif",9,QFont.Weight.DemiBold))
        label = {"idle":"Ready", "happy":"Happy", "thinking":"Thinking…", "talk":"Talking…",
                 "sleep":"Resting", "alert":"Check chat", "listening":"Listening…"}.get(mood,"Ready")
        fm=p.fontMetrics()
        p.drawText(QRectF(16,self.height()-33,self.width()-32,28),Qt.AlignmentFlag.AlignCenter,
                   fm.elidedText(f"{self.c.config.name} · {label}",Qt.TextElideMode.ElideRight,self.width()-36))
        p.end()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.drag = event.globalPosition().toPoint()-self.pos()
            self.start_pos=event.globalPosition().toPoint()
            self.last_interaction=time.monotonic()
            if "wayland" in self.platform and self.windowHandle():
                self.windowHandle().startSystemMove()
            event.accept()

    def mouseMoveEvent(self,event):
        if self.drag is not None and event.buttons() & Qt.MouseButton.LeftButton and "wayland" not in self.platform:
            self.move(event.globalPosition().toPoint()-self.drag)
            event.accept()

    def mouseReleaseEvent(self,event):
        if self.drag is not None:
            if (event.globalPosition().toPoint()-self.start_pos).manhattanLength()<7:
                self.c.pet_robot()
            self.drag=None
            self.start_pos=None
            self.save_position()
            event.accept()

    def mouseDoubleClickEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.c.show_chat()

    def contextMenuEvent(self,event):
        self.c.menu().exec(event.globalPos())

    def closeEvent(self,event):
        event.ignore()
        self.c.quit()


class Composer(QPlainTextEdit):
    def __init__(self, submit):
        super().__init__()
        self.submit=submit
        self.setPlaceholderText("Ask Orbit anything…")
        self.setFixedHeight(83)

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter) and not event.modifiers() & Qt.KeyboardModifier.ShiftModifier:
            self.submit()
        else:
            super().keyPressEvent(event)


class Chat(QWidget):
    def __init__(self,c):
        super().__init__()
        self.c=c
        self.setObjectName("chat")
        self.setWindowTitle(f"{c.config.name} — Local companion")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, c.config.chat_always_on_top)
        self.resize(490,620)
        self.setMinimumSize(390,440)
        self.setStyleSheet(STYLE)
        outer=QVBoxLayout(self)
        outer.setContentsMargins(18,18,18,18)
        outer.setSpacing(10)
        header=QHBoxLayout()
        avatar=QLabel()
        avatar.setPixmap(robot_icon().pixmap(64,64))
        header.addWidget(avatar)
        title_stack=QVBoxLayout()
        self.title=QLabel(c.config.name)
        self.title.setObjectName("heading")
        self.subtitle=QLabel("Local Ollama · private memory")
        self.subtitle.setObjectName("muted")
        title_stack.addWidget(self.title)
        title_stack.addWidget(self.subtitle)
        header.addLayout(title_stack,1)
        settings=QPushButton("Settings")
        settings.clicked.connect(c.settings)
        header.addWidget(settings)
        outer.addLayout(header)
        self.telemetry=QLabel("Waiting for system telemetry…")
        self.telemetry.setObjectName("telemetry")
        self.telemetry.setWordWrap(True)
        self.telemetry.setTextFormat(Qt.TextFormat.PlainText)
        outer.addWidget(self.telemetry)
        self.log=QTextEdit()
        self.log.setReadOnly(True)
        self.log.setAcceptRichText(False)
        self.log.document().setMaximumBlockCount(500)
        outer.addWidget(self.log,1)
        self.status=QLabel(f"Model · {c.config.model}")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        outer.addWidget(self.status)
        self.input=Composer(c.send)
        outer.addWidget(self.input)
        bar=QHBoxLayout()
        self.mic=QPushButton("Mic · 6 sec")
        self.mic.clicked.connect(c.record)
        bar.addWidget(self.mic)
        notes=QPushButton("Memory")
        notes.clicked.connect(c.memory_dialog)
        bar.addWidget(notes)
        bar.addStretch(1)
        self.send_button=QPushButton("Send")
        self.send_button.setObjectName("primary")
        self.send_button.clicked.connect(c.send)
        bar.addWidget(self.send_button)
        outer.addLayout(bar)
        self.load_history()

    def append(self,role,body):
        cur=self.log.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.End)
        head=QTextCharFormat()
        head.setFontWeight(int(QFont.Weight.Bold))
        head.setForeground(QColor("#8ce5dc" if role!="You" else "#9ab7e9"))
        normal=QTextCharFormat()
        normal.setForeground(QColor("#e5edf5"))
        if not self.log.document().isEmpty():
            cur.insertText("\n\n",normal)
        cur.insertText(role+"\n",head)
        cur.insertText(str(body),normal)
        self.log.setTextCursor(cur)
        self.log.ensureCursorVisible()

    def load_history(self):
        self.log.clear()
        for message in self.c.memory.history(80):
            self.append("You" if message["role"]=="user" else self.c.config.name,message["content"])
        if self.log.document().isEmpty():
            self.append(self.c.config.name,"Hey! I'm your local companion. Ask me a question, check your GPU, or save something for me to remember.")

    def closeEvent(self,event):
        self.hide()
        event.ignore()


class Settings(QDialog):
    def __init__(self,c):
        super().__init__(c.chat)
        self.c=c
        self.setWindowTitle("Orbit settings")
        self.setStyleSheet(STYLE)
        self.resize(520,400)
        layout=QVBoxLayout(self)
        form=QFormLayout()
        self.name=QLineEdit(c.config.name)
        self.endpoint=QLineEdit(c.config.endpoint)
        self.model=QComboBox()
        self.model.setEditable(True)
        self.model.addItem(c.config.model)
        self.model.setCurrentText(c.config.model)
        self.find=QPushButton("Find installed models")
        self.find.clicked.connect(self.discover)
        row=QHBoxLayout()
        row.addWidget(self.model,1)
        row.addWidget(self.find)
        form.addRow("Pet name",self.name)
        form.addRow("Local Ollama URL",self.endpoint)
        form.addRow("Model",row)
        self.checks={}
        for field,label in [
            ("always_on_top","Keep pet above other windows"),
            ("chat_always_on_top","Keep chat above other windows"),("wander","Wander on X11 desktop"),
            ("monitor","Monitor CPU, RAM and NVIDIA GPU"),("notifications","Notify when GPU settles after activity"),
            ("speak","Read replies aloud (offline)")]:
            box=QCheckBox(label)
            box.setChecked(getattr(c.config,field))
            self.checks[field]=box
            form.addRow(box)
        self.piper=QLineEdit(c.config.piper_model)
        self.piper.setPlaceholderText("Optional local .onnx file")
        self.whisper=QLineEdit(c.config.voice_model)
        form.addRow("Piper voice model",self.piper)
        form.addRow("Whisper model / path",self.whisper)
        layout.addLayout(form)
        self.status=QLabel("Ollama requests stay on loopback. Voice is optional.")
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def discover(self):
        endpoint=self.endpoint.text()
        self.find.setEnabled(False)
        self.status.setText("Looking for installed models…")
        self.c.worker("models",lambda: OllamaClient(endpoint).models())

    def models_result(self,result,error):
        self.find.setEnabled(True)
        if error:
            self.status.setText(error)
            return
        current=self.model.currentText()
        self.model.clear()
        self.model.addItems(result)
        self.model.setCurrentText(current if current in result or not result else result[0])
        self.status.setText(f"Found {len(result)} installed models." if result else "No models installed.")

    def save(self):
        try:
            config=replace(self.c.config,name=self.name.text(),endpoint=self.endpoint.text(),
                           model=self.model.currentText(),piper_model=self.piper.text().strip(),
                           voice_model=self.whisper.text().strip() or "base.en",
                           **{key: box.isChecked() for key,box in self.checks.items()})
            config.save()
            self.c.apply_config(config)
        except Exception as exc:
            self.status.setText(str(exc))
            return
        self.accept()


class Controller:
    def __init__(self, app, config, memory, layout_path=CONFIG_DIR / "layout.ini"):
        self.app=app
        self.layout=QSettings(str(layout_path),QSettings.Format.IniFormat)
        self.config=config
        self.memory=memory
        self.mood="idle"
        self.mood_version=0
        self.chat_busy=False
        self.speech_busy=False
        self.record_busy=False
        self.metrics_busy=False
        self.settings_window=None
        self.metrics=None
        self.activity=ActivityTracker()
        self.results=queue.Queue()
        self.stop=threading.Event()
        self.icon=robot_icon()
        self.chat=Chat(self)
        self.pet=Pet(self)
        self.pet.setWindowIcon(self.icon)
        self.chat.setWindowIcon(self.icon)
        self.tray=None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray=QSystemTrayIcon(self.icon,self.pet)
            self.tray.setToolTip(self.config.name+" · Local AI companion")
            self.tray_menu=self.menu()
            self.tray.setContextMenu(self.tray_menu)
            self.tray.activated.connect(self.tray_click)
            self.tray.show()
        self.poll=QTimer()
        self.poll.timeout.connect(self.drain)
        self.poll.start(100)
        self.monitor_timer=QTimer()
        self.monitor_timer.timeout.connect(self.refresh_metrics)
        self.monitor_timer.start(5000)
        self.refresh_metrics()

    def menu(self):
        menu=QMenu(self.pet if hasattr(self,"pet") else self.chat)
        menu.setStyleSheet(STYLE)
        for title, callback in [("Open chat",self.show_chat),("Pet Orbit",self.pet_robot),
                                 ("System status",self.system_status),("Save / view memory",self.memory_dialog),
                                 ("Settings",self.settings),("Reset pet position",self.pet.reset_position),
                                 ("Show / hide pet",self.toggle_pet)]:
            if title=="Show / hide pet" and self.tray is None:
                continue
            menu.addAction(title,callback)
        menu.addSeparator()
        menu.addAction("Quit Orbit",self.quit)
        return menu

    def tray_click(self,reason):
        if reason==QSystemTrayIcon.ActivationReason.Trigger:
            self.show_chat()

    def toggle_pet(self):
        self.pet.setVisible(not self.pet.isVisible())

    def show_chat(self):
        self.chat.show()
        self.chat.raise_()
        self.chat.activateWindow()
        self.chat.input.setFocus()
        self.pet.last_interaction=time.monotonic()

    def set_mood(self,mood,reset_ms=0):
        self.mood=mood
        self.mood_version+=1
        version=self.mood_version
        if reset_ms:
            QTimer.singleShot(reset_ms,lambda: self.set_mood("idle") if version==self.mood_version else None)

    def pet_robot(self):
        self.pet.last_interaction=time.monotonic()
        if not (self.chat_busy or self.record_busy or self.speech_busy):
            self.set_mood("happy",2200)

    def worker(self,kind,callback):
        def run():
            try:
                self.results.put((kind,callback(),None))
            except Exception as exc:
                self.results.put((kind,None,str(exc)[:1000]))
        threading.Thread(target=run,daemon=True,name="orbit-"+kind).start()

    def send(self):
        if self.chat_busy or self.record_busy:
            return
        text=self.chat.input.toPlainText().strip()
        if not text:
            return
        if len(text)>4000:
            self.chat.status.setText("Please shorten your message to 4,000 characters.")
            return
        self.chat.input.clear()
        self.memory.add("user",text)
        self.chat.append("You",text)
        self.chat_busy=True
        self.chat.send_button.setEnabled(False)
        self.chat.mic.setEnabled(False)
        self.set_mood("thinking")
        self.chat.status.setText(f"Thinking with {self.config.model}…")
        config=replace(self.config)
        messages=build_messages(config,self.memory.history(config.context_messages),
                                self.memory.notes(),self.metrics.summary() if self.metrics else "Unavailable")
        self.worker("chat",lambda: OllamaClient(config.endpoint).chat(config.model,messages))

    def record(self):
        if self.chat_busy or self.record_busy or self.speech_busy:
            return
        self.record_busy=True
        self.chat.mic.setEnabled(False)
        self.chat.send_button.setEnabled(False)
        self.chat.status.setText("Recording for 6 seconds, then transcribing locally…")
        self.set_mood("listening")
        model=self.config.voice_model
        self.worker("record",lambda: transcribe(model,6,self.stop))

    def refresh_metrics(self):
        if not self.config.monitor:
            self.metrics=None
            self.chat.telemetry.setText("System monitoring is disabled.")
            return
        if not self.metrics_busy:
            self.metrics_busy=True
            self.worker("metrics",collect)

    def system_status(self):
        self.show_chat()
        self.chat.append("System",self.metrics.summary() if self.metrics else "Telemetry unavailable. Enable monitoring in Settings.")
        self.refresh_metrics()

    def notify(self,title,message):
        if self.tray and self.config.notifications and QSystemTrayIcon.supportsMessages():
            self.tray.showMessage(title,message,self.icon,5000)
        else:
            self.chat.status.setText(message)

    def drain(self):
        while True:
            try:
                kind,result,error=self.results.get_nowait()
            except queue.Empty:
                break
            if kind=="metrics":
                self.metrics_busy=False
                if not self.config.monitor:
                    continue
                if error:
                    self.chat.telemetry.setText("Telemetry unavailable: "+error[:150])
                else:
                    self.metrics=result
                    self.chat.telemetry.setText(result.summary())
                    if self.activity.update(result) and self.config.notifications:
                        self.notify(self.config.name,"GPU activity has settled. Check your running job if needed.")
                continue
            if kind=="models":
                if self.settings_window is not None and self.settings_window.isVisible():
                    self.settings_window.models_result(result,error)
                continue
            if kind=="chat":
                self.chat_busy=False
                self.chat.send_button.setEnabled(True)
                self.chat.mic.setEnabled(True)
                if error:
                    self.chat.append("Orbit",error+"\nTry Settings → Find installed models.")
                    self.chat.status.setText("Model unavailable")
                    self.set_mood("alert",4000)
                else:
                    self.memory.add("assistant",result)
                    self.chat.append(self.config.name,result)
                    self.chat.status.setText(f"Model · {self.config.model}")
                    self.set_mood("happy",2500)
                    if self.config.speak and not self.speech_busy:
                        self.speech_busy=True
                        self.chat.mic.setEnabled(False)
                        self.set_mood("talk")
                        model=self.config.piper_model
                        self.worker("speech",lambda text=result,path=model: speak(text,path))
            elif kind=="speech":
                self.speech_busy=False
                self.chat.mic.setEnabled(not self.chat_busy)
                if error:
                    self.chat.status.setText("Speech: "+error)
                if not self.chat_busy and not self.record_busy:
                    self.set_mood("idle")
            elif kind=="record":
                self.record_busy=False
                self.chat.mic.setEnabled(True)
                self.chat.send_button.setEnabled(True)
                self.set_mood("idle")
                if error:
                    self.chat.status.setText("Microphone: "+error)
                elif result:
                    self.chat.input.setPlainText(result)
                    self.chat.status.setText("Review the transcript and press Send.")
                else:
                    self.chat.status.setText("No speech detected.")

    def settings(self):
        if self.settings_window is not None and self.settings_window.isVisible():
            self.settings_window.raise_()
            return
        dialog=Settings(self)
        self.settings_window=dialog
        dialog.exec()
        self.settings_window=None
        dialog.deleteLater()

    def apply_config(self,config):
        old=self.config
        self.config=config
        self.chat.title.setText(config.name)
        self.chat.setWindowTitle(f"{config.name} — Local companion")
        self.chat.status.setText(f"Model · {config.model}")
        if self.tray:
            self.tray.setToolTip(config.name+" · Local AI companion")
        if old.always_on_top!=config.always_on_top:
            visible=self.pet.isVisible()
            self.pet.apply_flags()
            self.pet.setVisible(visible)
        if old.chat_always_on_top!=config.chat_always_on_top:
            visible=self.chat.isVisible()
            self.chat.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint,config.chat_always_on_top)
            self.chat.setVisible(visible)
        if old.monitor!=config.monitor:
            self.activity=ActivityTracker()
        self.refresh_metrics()

    def memory_dialog(self):
        if self.chat_busy or self.record_busy:
            self.chat.status.setText("Wait until the current request finishes.")
            return
        dialog=QDialog(self.chat)
        dialog.setWindowTitle("Local memory")
        dialog.setStyleSheet(STYLE)
        dialog.resize(420,350)
        layout=QVBoxLayout(dialog)
        label=QLabel("Saved notes are included in local AI prompts. Chat history is also stored on this device.")
        label.setWordWrap(True)
        layout.addWidget(label)
        notes=QPlainTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText("\n".join("• "+n for n in self.memory.notes()) or "No saved notes yet.")
        layout.addWidget(notes)
        add=QPushButton("Add a memory")
        def add_note():
            note,ok=QInputDialog.getText(dialog,"Remember","What should Orbit remember?")
            if ok and note.strip():
                self.memory.remember(note)
                notes.setPlainText("\n".join("• "+n for n in self.memory.notes()))
        add.clicked.connect(add_note)
        layout.addWidget(add)
        clear=QPushButton("Delete all notes and chat history")
        def clear_all():
            if QMessageBox.question(dialog,"Delete memory?","Delete all saved notes and chat messages?")==QMessageBox.StandardButton.Yes:
                self.memory.clear()
                self.chat.load_history()
                notes.setPlainText("No saved notes yet.")
        clear.clicked.connect(clear_all)
        layout.addWidget(clear)
        close=QPushButton("Done")
        close.clicked.connect(dialog.accept)
        layout.addWidget(close)
        dialog.exec()

    def quit(self):
        if self.stop.is_set():
            return
        self.stop.set()
        self.pet.save_position()
        self.poll.stop()
        self.monitor_timer.stop()
        self.pet.timer.stop()
        if self.tray:
            self.tray.hide()
        self.memory.close()
        self.app.quit()


def main(argv=None):
    parser=argparse.ArgumentParser(description="Orbit — local desktop AI pet")
    parser.add_argument("--chat",action="store_true",help="Open chat on startup")
    parser.add_argument("--version",action="version",version=f"Orbit {__version__}")
    args=parser.parse_args(argv)
    app=QApplication(sys.argv[:1])
    app.setApplicationName("Orbit")
    app.setQuitOnLastWindowClosed(False)
    DATA_DIR.mkdir(parents=True,exist_ok=True,mode=0o700)
    lock= open(DATA_DIR / "instance.lock","a")
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        QMessageBox.information(None,"Orbit","Orbit is already running. Use its pet or tray icon.")
        lock.close()
        return 1
    try:
        config=Config.load()
        memory=Memory()
    except Exception as exc:
        QMessageBox.critical(None,"Could not start Orbit",str(exc))
        lock.close()
        return 1
    controller=Controller(app,config,memory)
    controller.pet.show()
    if args.chat:
        controller.show_chat()
    try:
        return app.exec()
    finally:
        lock.close()


if __name__=="__main__":
    raise SystemExit(main())
