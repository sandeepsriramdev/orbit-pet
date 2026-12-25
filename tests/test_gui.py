import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import tempfile
from pathlib import Path
import time
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from orbit_pet.app import Controller, Settings
from orbit_pet.core import Config, Memory

class GuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_pet_chat_settings_and_worker(self):
        with tempfile.TemporaryDirectory() as temp:
            c=Controller(self.app,Config(monitor=False),Memory(Path(temp)/"memory.db"))
            try:
                c.pet.show()
                c.show_chat()
                self.app.processEvents()
                self.assertFalse(c.pet.grab().isNull())
                c.pet_robot()
                self.assertEqual(c.mood,"happy")
                dialog=Settings(c)
                self.assertEqual(dialog.model.currentText(),"llama3.1:8b")
                dialog.models_result(["qwen2.5:14b"],None)
                self.assertEqual(dialog.model.currentText(),"qwen2.5:14b")
                dialog.deleteLater()
                with patch("orbit_pet.app.OllamaClient.chat",return_value="Test reply"):
                    c.chat.input.setPlainText("Hello")
                    c.send()
                    deadline=time.monotonic()+3
                    while c.chat_busy and time.monotonic()<deadline:
                        c.drain()
                        self.app.processEvents()
                        time.sleep(.02)
                    self.assertFalse(c.chat_busy)
                    self.assertIn("Test reply",c.chat.log.toPlainText())
                    self.assertEqual(c.memory.history()[-1]["content"],"Test reply")
                with patch("orbit_pet.app.OllamaClient.chat",side_effect=RuntimeError("Service unavailable")):
                    c.chat.input.setPlainText("Again")
                    c.send()
                    deadline=time.monotonic()+3
                    while c.chat_busy and time.monotonic()<deadline:
                        c.drain()
                        self.app.processEvents()
                        time.sleep(.02)
                    self.assertIn("Service unavailable",c.chat.log.toPlainText())
            finally:
                c.chat.hide()
                c.pet.hide()
                c.quit()
