"""Generate actual GUI screenshots and an original app icon."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from pathlib import Path
import tempfile
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtCore import Qt
from orbit_pet.app import Controller
from orbit_pet.art import draw_robot
from orbit_pet.core import Config, Memory
from orbit_pet.monitor import Metrics, GPU

root=Path(__file__).resolve().parents[1]
assets=root/"assets"
assets.mkdir(exist_ok=True)
app=QApplication([])
icon=QPixmap(256,256)
icon.fill(Qt.GlobalColor.transparent)
p=QPainter(icon)
draw_robot(p,256,256,0,"happy")
p.end()
icon.save(str(assets/"orbit-icon.png"))
with tempfile.TemporaryDirectory() as temp:
    c=Controller(app,Config(monitor=False),Memory(Path(temp)/"db"))
    c.pet.show()
    c.show_chat()
    c.chat.telemetry.setText(Metrics(12,35,11.2,32,(GPU("RTX 5060 Ti",18,43,4096,16384),)).summary())
    c.chat.append("You","How's my GPU doing?")
    c.chat.append("Orbit","Your GPU is at 18% utilization and 43°C in this sample. You have 12 GiB of reported VRAM free. Ready when you are!")
    app.processEvents()
    c.pet.grab().save(str(assets/"pet-preview.png"))
    c.chat.grab().save(str(assets/"chat-preview.png"))
    c.quit()
