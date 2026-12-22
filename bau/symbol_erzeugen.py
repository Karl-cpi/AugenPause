"""Erzeugt bau/augenpause.ico aus dem gezeichneten App-Symbol (braucht Pillow)."""

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from augenpause.ui.design import app_symbol

app = QApplication([])
bilder = []
for groesse in (256, 64, 48, 32, 24, 16):
    bild = app_symbol().pixmap(groesse, groesse).toImage()
    bild = bild.convertToFormat(QImage.Format.Format_RGBA8888)
    bilder.append(Image.frombytes("RGBA", (groesse, groesse), bytes(bild.constBits())))
bilder[0].save(
    Path(__file__).with_name("augenpause.ico"),
    sizes=[b.size for b in bilder],
    append_images=bilder[1:],
)
