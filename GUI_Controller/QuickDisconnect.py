# QuickDisconnect.py
import sys
import time
from PyQt5.QtWidgets import QWidget, QLabel, QApplication, QGraphicsOpacityEffect
from PyQt5.QtCore import QTimer, QPropertyAnimation, Qt
from PyQt5.QtGui import QColor

_quick_window = None

class QuickDisconnectPage(QWidget):
    """Shows 'GoodBye' panel for 0.5 seconds, then exits."""
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Disconnected")
        self.resize(600, 400)
        self.setStyleSheet("background-color: #0F2021;")  # dark background

        # Panel
        self.panel = QLabel("GoodBye", self)
        self.panel.setAlignment(Qt.AlignCenter)
        self.panel.setStyleSheet("color: #70C6C5; font-size: 36px; font-weight: bold;")
        self.panel.resize(400, 200)
        self.panel.move((self.width() - self.panel.width()) // 2,
                        (self.height() - self.panel.height()) // 2)

        # Fade effect
        self.opacity_effect = QGraphicsOpacityEffect()
        self.panel.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0)

        # Animate fade in
        self.fade_in_anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_in_anim.setDuration(200)
        self.fade_in_anim.setStartValue(0)
        self.fade_in_anim.setEndValue(1)
        self.fade_in_anim.start()

        # Close after 0.5s
        QTimer.singleShot(500, self.close_application)

    def close_application(self):
        QApplication.instance().quit()


def show_quick_disconnect_widget():
    """
    Display the quick disconnect window without terminating the event loop.
    """
    global _quick_window
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    if _quick_window is None or not _quick_window.isVisible():
        _quick_window = QuickDisconnectPage()
    _quick_window.show()
    _quick_window.raise_()
    return _quick_window


def disconnect_then_exit(uart_instance=None):
    """
    Disconnect STM32 (if uart_instance provided), show Goodbye page, then exit.
    """
    if uart_instance and uart_instance.ser and uart_instance.ser.is_open:
        try:
            print("Sending DISCONNECT to STM32...")
            uart_instance.ser.write(b"DISCONNECT\r\n")
            uart_instance.ser.flush()
            time.sleep(0.2)
            uart_instance.ser.close()
            print("Disconnected successfully.")
        except Exception as e:
            print(f"Failed to disconnect: {e}")

    # Ensure QApplication exists
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    page = show_quick_disconnect_widget()

    # Run the event loop in a **non-blocking way** to make sure the window shows
    QTimer.singleShot(600, app.quit)  # extra 0.1s to ensure panel is visible
    app.exec_()


# ------------------------- Standalone test -------------------------
if __name__ == "__main__":
    disconnect_then_exit()
