import os

# The Pi also has Qt 5 installed; the icon library must use the same Qt as the app.
os.environ["QT_API"] = "pyqt6"
