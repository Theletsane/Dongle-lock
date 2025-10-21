# HomePage.py
import sys
import serial
import time

from PyQt5.QtWidgets import (
    QApplication, QWidget, QPushButton, QLabel, QGraphicsOpacityEffect,
    QGraphicsColorizeEffect, QGraphicsView, QGraphicsScene,
    QGraphicsRectItem, QVBoxLayout
)
from PyQt5.QtCore import (
    QPropertyAnimation, QEasingCurve, QPoint, QTimer, pyqtProperty,
    QObject, QPointF, Qt
)
from PyQt5.QtGui import QColor, QBrush, QPen, QFont, QPainter
import serial.tools.list_ports
from PyQt5.QtWidgets import (
    QWidget, QPushButton, QLabel, QGraphicsOpacityEffect,
    QGraphicsView, QGraphicsScene, QGraphicsRectItem, 
    QVBoxLayout, QHBoxLayout, QScrollArea, QFrame
)
from PyQt5.QtCore import (
    QPropertyAnimation, QEasingCurve, QPoint, QTimer, 
    pyqtProperty, QObject, QPointF, Qt
)
from PyQt5.QtGui import QColor, QBrush, QPen, QFont, QPainter
#-------------------------- Aminations----------------------------------
# ------------------------- Button Animators -------------------------
class ColorAnimator(QObject):
    def __init__(self, button):
        super().__init__()
        self._color = QColor("#87A19E")
        self.button = button

    def getColor(self):
        return self._color

    def setColor(self, color):
        self._color = color
        self.button.setStyleSheet(f"""
            QPushButton {{
                background-color: {color.name()};
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 20px;
                padding: 10px 20px;
            }}
        """)

    color = pyqtProperty(QColor, fget=getColor, fset=setColor)

# ------------------------- USB Animators -------------------------
class AnimatedUSB(QObject):
    def __init__(self, graphics_item):
        super().__init__()
        self.graphics_item = graphics_item
        self._pos_x = graphics_item.x()
        
    def get_pos_x(self):
        return self._pos_x
    
    def set_pos_x(self, x):
        self._pos_x = x
        self.graphics_item.setX(x)
    
    pos_x = pyqtProperty(float, get_pos_x, set_pos_x)


class AnimatedItem(QObject):
    def __init__(self, graphics_item):
        super().__init__()
        self.graphics_item = graphics_item
        self._pos = graphics_item.pos()
        
    def get_pos(self):
        return self._pos
    
    def set_pos(self, pos):
        self._pos = pos
        self.graphics_item.setPos(pos)
    
    pos = pyqtProperty(QPointF, get_pos, set_pos)

class AnimatedPosX(QObject):
    def __init__(self, graphics_item):
        super().__init__()
        self.graphics_item = graphics_item
        self._pos_x = graphics_item.x()
        self._pos_y = graphics_item.y()
        
    def get_pos_x(self):
        return self._pos_x
    
    def set_pos_x(self, x):
        self._pos_x = x
        self.graphics_item.setPos(x, self._pos_y)
    
    pos_x = pyqtProperty(float, get_pos_x, set_pos_x)

class TextBorderAnimator(QObject):
    def __init__(self, button):
        super().__init__()
        self._color = QColor("#87A19E")
        self.button = button

    def getColor(self):
        return self._color

    def setColor(self, color):
        self._color = color
        self.button.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {color.name()};
                border: 3px solid {color.name()};
                border-radius: 14px;
                font-size: 24px;
                font-weight: bold;
                padding: 10px 20px;
            }}
        """)

    color = pyqtProperty(QColor, fget=getColor, fset=setColor)


class PanelColorAnimator(QObject):
    def __init__(self, panel):
        super().__init__()
        self._color = QColor("#AFDDCE")
        self.panel = panel

    def getColor(self):
        return self._color

    def setColor(self, color):
        self._color = color
        self.panel.setStyleSheet(f"background-color: {color.name()}; border-radius: 15px;")

    color = pyqtProperty(QColor, fget=getColor, fset=setColor)


class UART_Protocol:
    # -----------------------------
    # CONFIGURE SERIAL PORT
    # -----------------------------
    SERIAL_PORT = 'COM6'  # Change this to your PC's COM port
    BAUD_RATE = 115200
    TIMEOUT = 1  # seconds

    def __init__(self, port=SERIAL_PORT, baudrate=BAUD_RATE, timeout=TIMEOUT):
        self.ser = None
        self.status = False
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        try:
            self.ser = serial.Serial(port, baudrate, timeout=timeout)
            print(f"Connected to {port} at {baudrate} baud")
            self.status = True
        except serial.SerialException as e:
            print(f"Failed to open {port}: {e}")
            # Don't exit! Just leave self.ser as None
            self.ser = None
        except Exception as e:
            print(f"Unexpected error opening port: {e}")
            self.ser = None


    def get_ser_connection(self):
        return self.ser
    
    def get_port_name(self):
        if not self.ser:
            return None
        ports = serial.tools.list_ports.comports()
        if not ports:
            print("No serial ports found.")
        else:
            print("Available serial ports:")
            for port in ports:
                if port.device == self.ser.port:
                    return port.description
        return None

    def write_code(self, code_string, pos):
        print(f"Sending code to STM32: {code_string}")
        if self.ser and self.ser.is_open:
            try:
                self.ser.write(("Code " + code_string + " " + pos + "\r\n").encode())
                time.sleep(0.5)
                line = self.ser.readline().decode().strip()
                print(f"STM32: {line}")

                if line == "Saved code!":
                    print("Code sent successfully.")
                    return line
            except (PermissionError, OSError) as e:
                print(f"Error writing code: {e}")
                raise
        else:
            print("Serial connection is not open.")
            raise Exception("Serial connection not available")

    '''
    def get_preLoaded_codes(self):
        loaded_strings = []
        print("Requesting pre-loaded codes from STM32...")
        if self.ser and self.ser.is_open:
            try:
                print("Sending GET_STRINGS to STM32...")
                self.ser.write(b"GET_STRINGS\r\n")
                time.sleep(1)
                while self.ser.in_waiting > 0:
                    print("Reading line from STM32...")
                    line = self.ser.readline().decode().strip()
                    if line == "END_OF_STRINGS":
                        print("Received all pre-loaded codes.")
                        break
                    print(f"STM32: {line}")
                    loaded_strings.append(line)
            except (PermissionError, OSError) as e:
                print(f"Error reading codes: {e}")
                raise
        print("Pre-loaded codes received:", loaded_strings)
        return loaded_strings'''

    def connect_to_stm(self):
        
        if not self.ser or not self.ser.is_open:
            print("Serial port not available")
            self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
            
        
        try:
            print("Sending message CONNECT to STM32...")
            self.ser.write(b"CONNECT\r\n")
            time.sleep(1)
            line = self.ser.readline().decode().strip()
            print(f"STM32: {line}")
            if line == "CONNECTED":
                print("Connection established with STM32!")
                self.status = True
                return True
            else:
                return False
        except (PermissionError, OSError) as e:
            print(f"Error connecting: {e}")
            return False
        except Exception as e:
            print(f"Unexpected error: {e}")
            return False

    def close_connection(self):
        if not self.ser or not self.ser.is_open:
            print("Serial connection already closed")
            return True
        
        try:
            print("Sending message Disconnect to STM32...")
            self.ser.write(b"DISCONNECT\r\n")
            time.sleep(1)
            line = self.ser.readline().decode().strip()
            print(f"STM32: {line}")
            if line == "GoodBye":
                print("Disconnected from STM32!")
                if self.ser and self.ser.is_open:
                    self.ser.close()
                print("Serial connection closed.")
                self.status = False
                return True
            else:
                return False
        except (PermissionError, OSError) as e:
            print(f"Error during disconnect: {e}")
            # Force close anyway
            if self.ser and self.ser.is_open:
                self.ser.close()
            return True
        except Exception as e:
            print(f"Unexpected error: {e}")
            return False

    



# ------------------------- Connection Failed Widget -------------------------
class ConnectionFailedWidget(QWidget):
    def __init__(self, parent=None, return_callback=None, uart_protocol=None):
        super().__init__(parent)
        self.return_callback = return_callback
        self.uart_protocol = uart_protocol
        self.showing_ports = False
        self.init_ui()
        
    def init_ui(self):
        self.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Title
        self.title_label = QLabel("Device Not Found!")
        self.title_label.setAlignment(Qt.AlignCenter)
        self.title_label.setStyleSheet("color: #ff6b6b; font-size: 28px; font-weight: bold;")
        layout.addWidget(self.title_label)

        # Instruction
        self.instruction_label = QLabel("Please connect your STM board to the PC")
        self.instruction_label.setAlignment(Qt.AlignCenter)
        self.instruction_label.setStyleSheet("color: #4A706F; font-size: 16px;")
        layout.addWidget(self.instruction_label)

        # Animation Container - CENTERED
        animation_widget = QWidget()
        animation_layout = QHBoxLayout(animation_widget)
        animation_layout.setContentsMargins(0, 0, 0, 0)
        
        self.scene = QGraphicsScene()
        self.scene.setSceneRect(0, 0, 300, 120)
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setStyleSheet("border:none; background:transparent;")
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setFixedSize(300, 150)
        
        animation_layout.addStretch()
        animation_layout.addWidget(self.view)
        animation_layout.addStretch()
        
        layout.addWidget(animation_widget)
        self.setup_usb_animation()

        # Show Ports Button
        self.show_ports_btn = QPushButton("🔍 Show Available Ports")
        self.show_ports_btn.setStyleSheet("""
            QPushButton {
                background-color: #4A706F;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #5A8F8E;
            }
            QPushButton:pressed {
                background-color: #3A605F;
            }
        """)
        self.show_ports_btn.clicked.connect(self.toggle_ports_display)
        layout.addWidget(self.show_ports_btn, alignment=Qt.AlignCenter)

        # Ports Display Area (initially hidden)
        self.ports_container = QFrame()
        self.ports_container.setStyleSheet("""
            QFrame {
                background-color: #F0F4F8;
                border: 2px solid #4A706F;
                border-radius: 10px;
                padding: 10px;
            }
        """)
        self.ports_container.hide()
        
        ports_layout = QVBoxLayout(self.ports_container)
        ports_layout.setSpacing(5)
        
        ports_title = QLabel("📡 Available Serial Ports:")
        ports_title.setStyleSheet("color: #2C5F5D; font-size: 14px; font-weight: bold;")
        ports_layout.addWidget(ports_title)
        
        self.ports_scroll = QScrollArea()
        self.ports_scroll.setWidgetResizable(True)
        self.ports_scroll.setMaximumHeight(150)
        self.ports_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
        """)
        
        self.ports_content = QWidget()
        self.ports_content_layout = QVBoxLayout(self.ports_content)
        self.ports_content_layout.setSpacing(8)
        self.ports_scroll.setWidget(self.ports_content)
        
        ports_layout.addWidget(self.ports_scroll)
        layout.addWidget(self.ports_container)

        # Countdown
        self.countdown_label = QLabel("Returning in 15 seconds...")
        self.countdown_label.setAlignment(Qt.AlignCenter)
        self.countdown_label.setStyleSheet("color: #8892b0; font-size: 14px;")
        layout.addWidget(self.countdown_label)

        # Hint
        self.hint_label = QLabel("💡 Check USB cable connection and try again")
        self.hint_label.setAlignment(Qt.AlignCenter)
        self.hint_label.setStyleSheet("color: #70C6C5; font-size: 13px; font-style: italic;")
        layout.addWidget(self.hint_label)

        layout.addStretch()

        # Opacity effect for fade in/out
        self.opacity_effect = QGraphicsOpacityEffect()
        self.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0)

        # Countdown timer
        self.countdown_seconds = 15
        self.countdown_timer = QTimer()
        self.countdown_timer.timeout.connect(self.update_countdown)

    def setup_usb_animation(self):
        # Port
        self.port = QGraphicsRectItem(220, 45, 60, 30)
        self.port.setBrush(QBrush(QColor(45, 55, 72)))
        self.scene.addItem(self.port)
        port_slot = QGraphicsRectItem(228, 52, 44, 16)
        port_slot.setBrush(QBrush(Qt.black))
        self.scene.addItem(port_slot)

        # Cable
        self.cable_item = QGraphicsRectItem(0, 57, 70, 6)
        self.cable_item.setBrush(QBrush(QColor(100, 100, 100)))
        self.scene.addItem(self.cable_item)
        self.cable = AnimatedPosX(self.cable_item)

        # Connector
        self.connector_item = QGraphicsRectItem(0, 0, 40, 20)
        self.connector_item.setBrush(QBrush(QColor(200, 200, 200)))
        self.connector_item.setPen(QPen(QColor(150, 150, 150), 2))
        self.connector_item.setPos(20, 50)
        self.scene.addItem(self.connector_item)
        self.connector = AnimatedUSB(self.connector_item)

        # USB Symbol
        self.usb_symbol_item = self.scene.addText("⚡")
        self.usb_symbol_item.setFont(QFont("Arial", 12, QFont.Bold))
        self.usb_symbol_item.setDefaultTextColor(QColor(80, 80, 80))
        self.usb_symbol_item.setPos(28, 48)
        self.usb_symbol = AnimatedItem(self.usb_symbol_item)

        # Arrow
        arrow = self.scene.addText("→")
        arrow.setPos(140, 40)
        arrow.setDefaultTextColor(QColor(255, 107, 107))
        arrow.setFont(QFont("Arial", 40, QFont.Bold))

    def toggle_ports_display(self):
        if self.showing_ports:
            self.ports_container.hide()
            self.show_ports_btn.setText("🔍 Show Available Ports")
            self.showing_ports = False
        else:
            self.display_available_ports()
            self.ports_container.show()
            self.show_ports_btn.setText("🔼 Hide Ports")
            self.showing_ports = True

    def display_available_ports(self):
        # Clear previous content
        while self.ports_content_layout.count():
            child = self.ports_content_layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

        # Get available ports
        ports = serial.tools.list_ports.comports()
        
        if not ports:
            no_ports_label = QLabel("❌ No serial ports detected")
            no_ports_label.setStyleSheet("color: #ff6b6b; font-size: 13px; padding: 5px;")
            self.ports_content_layout.addWidget(no_ports_label)
        else:
            for i, port in enumerate(ports):
                port_frame = QFrame()
                port_frame.setStyleSheet("""
                    QFrame {
                        background-color: white;
                        border: 1px solid #D0D0D0;
                        border-radius: 6px;
                        padding: 8px;
                    }
                """)
                
                port_layout = QVBoxLayout(port_frame)
                port_layout.setSpacing(2)
                port_layout.setContentsMargins(5, 5, 5, 5)
                
                # Port name
                port_name = QLabel(f"🔌 <b>{port.device}</b>")
                port_name.setStyleSheet("color: #2C5F5D; font-size: 13px;")
                port_layout.addWidget(port_name)
                
                # Port description
                port_desc = QLabel(f"   {port.description}")
                port_desc.setStyleSheet("color: #5A8F8E; font-size: 11px;")
                port_desc.setWordWrap(True)
                port_layout.addWidget(port_desc)
                
                # Hardware ID (if available)
                if port.hwid and port.hwid != 'n/a':
                    port_hwid = QLabel(f"   ID: {port.hwid}")
                    port_hwid.setStyleSheet("color: #8892b0; font-size: 10px;")
                    port_hwid.setWordWrap(True)
                    port_layout.addWidget(port_hwid)
                
                self.ports_content_layout.addWidget(port_frame)
        
        self.ports_content_layout.addStretch()

        # Show configured port info if available
        if self.uart_protocol:
            config_label = QLabel(f"⚙️ Configured port: <b>{self.uart_protocol.SERIAL_PORT}</b> @ {self.uart_protocol.BAUD_RATE} baud")
            config_label.setStyleSheet("color: #FF8C42; font-size: 12px; margin-top: 10px;")
            config_label.setWordWrap(True)
            self.ports_content_layout.addWidget(config_label)

    def show_animation(self):
        fade_in = QPropertyAnimation(self.opacity_effect, b"opacity")
        fade_in.setDuration(500)
        fade_in.setStartValue(0)
        fade_in.setEndValue(1)
        fade_in.start()
        self.fade_in_anim = fade_in

        QTimer.singleShot(300, self.start_usb_loop)
        self.countdown_timer.start(1000)

    def start_usb_loop(self):
        self.animations = []

        conn_anim = QPropertyAnimation(self.connector, b"pos_x")
        conn_anim.setDuration(2000)
        conn_anim.setStartValue(20)
        conn_anim.setEndValue(180)
        conn_anim.setEasingCurve(QEasingCurve.InOutQuad)
        conn_anim.setLoopCount(-1)
        conn_anim.start()
        self.animations.append(conn_anim)

        cable_anim = QPropertyAnimation(self.cable, b"pos_x")
        cable_anim.setDuration(2000)
        cable_anim.setStartValue(-50)
        cable_anim.setEndValue(110)
        cable_anim.setEasingCurve(QEasingCurve.InOutQuad)
        cable_anim.setLoopCount(-1)
        cable_anim.start()
        self.animations.append(cable_anim)

        symbol_anim = QPropertyAnimation(self.usb_symbol, b"pos")
        symbol_anim.setDuration(2000)
        symbol_anim.setStartValue(QPointF(28, 48))
        symbol_anim.setEndValue(QPointF(188, 48))
        symbol_anim.setEasingCurve(QEasingCurve.InOutQuad)
        symbol_anim.setLoopCount(-1)
        symbol_anim.start()
        self.animations.append(symbol_anim)

    def update_countdown(self):
        self.countdown_seconds -= 1
        if self.countdown_seconds > 0:
            self.countdown_label.setText(f"Returning in {self.countdown_seconds} seconds...")
        else:
            self.countdown_label.setText("Returning now...")
            self.countdown_timer.stop()
            QTimer.singleShot(500, self.hide_and_return)

    def hide_and_return(self):
        fade_out = QPropertyAnimation(self.opacity_effect, b"opacity")
        fade_out.setDuration(500)
        fade_out.setStartValue(1)
        fade_out.setEndValue(0)
        fade_out.finished.connect(self.on_fade_out_complete)
        fade_out.start()
        self.fade_out_anim = fade_out

    def on_fade_out_complete(self):
        self.hide()
        if self.return_callback:
            self.return_callback()

# ------------------------- Home Page -------------------------
class HomePage(QWidget):
    def __init__(self,uart_protocol=None):
        super().__init__()
        self.setWindowTitle("Dongle Lock - Welcome")
        self.resize(1000, 850)
        self.setStyleSheet("background-color: white;")
        
        if uart_protocol and uart_protocol.ser and uart_protocol.ser.is_open:
            print("Using existing UART_Protocol instance")
            self.UART_Protocol_instance = uart_protocol
            self.ser = self.UART_Protocol_instance.get_ser_connection()
        else:
            print("Creating new UART_Protocol instance")
            self.UART_Protocol_instance = UART_Protocol()
            self.ser = self.UART_Protocol_instance.get_ser_connection()
        self.button = QPushButton("Welcome", self)
        self.button.setEnabled(False)
        self.button.setStyleSheet("""
            QPushButton {
                background-color: #E4EEF0;
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 25px;
                padding: 10px 20px;
            }
        """)

        self.opacity_effect = QGraphicsOpacityEffect()
        self.button.setGraphicsEffect(self.opacity_effect)
        self.opacity_effect.setOpacity(0)

        self.color_animator = ColorAnimator(self.button)
        self.glow_effect = QGraphicsColorizeEffect()
        self.glow_effect.setColor(QColor(128,0,128))
        self.glow_effect.setStrength(0)

        self.update_button()

        self.failed_widget = None
        self.panel = None
        self.connect_page = None
        self._skip_button = None

        QTimer.singleShot(100, self.start_fade_in)

    def resizeEvent(self, event):
        self.update_button()
        super().resizeEvent(event)

    def update_button(self):
        w, h = self.width(), self.height()
        btn_w, btn_h = int(w*0.3), int(h*0.2)
        self.button.resize(btn_w, btn_h)
        self.button.move((w-btn_w)//2, int(h*0.25))

    def start_fade_in(self):
        anim = QPropertyAnimation(self.opacity_effect, b"opacity")
        anim.setDuration(1700)
        anim.setStartValue(0)
        anim.setEndValue(1)
        anim.finished.connect(self.start_color_fade)
        anim.start()
        self.fade_animation = anim

    def start_color_fade(self):
        anim = QPropertyAnimation(self.color_animator, b"color")
        anim.setDuration(4000)
        anim.setKeyValueAt(0.0, QColor("#640F64"))
        anim.setKeyValueAt(0.25, QColor("#4C1661"))
        anim.setKeyValueAt(0.5, QColor("#1D3D67"))
        anim.setKeyValueAt(0.75, QColor("#14605F"))
        anim.setKeyValueAt(1.0, QColor("#0D4240"))
        anim.finished.connect(self.drop_button)
        anim.start()
        self.color_animation = anim

    def drop_button(self):
        w,h = self.width(), self.height()
        btn_w, btn_h = self.button.width(), self.button.height()
        target_x = (w-btn_w)//2
        target_y = int(h*0.8) - btn_h//2

        anim = QPropertyAnimation(self.button, b"pos")
        anim.setDuration(1500)
        anim.setEndValue(QPoint(target_x, target_y))
        anim.finished.connect(self.on_button_dropped)
        anim.start()
        self.drop_animation = anim

    def on_button_dropped(self):
        self.button.setText("Connect")
        self.button.setEnabled(True)
        w = self.width()
        h = self.height()
        btn_w = int(w * 0.3)
        btn_h = int(h * 0.1)
        self.button.resize(btn_w, btn_h)
        
        self.button.clicked.connect(self.on_connect_clicked)
        
        self.button.setGraphicsEffect(self.glow_effect)
        glow_anim = QPropertyAnimation(self.glow_effect, b"strength")
        glow_anim.setDuration(2500)
        glow_anim.setStartValue(0)
        glow_anim.setEndValue(1)
        glow_anim.start()
        self.glow_animation = glow_anim

        self.text_border_animator = TextBorderAnimator(self.button)
        border_anim = QPropertyAnimation(self.text_border_animator, b"color")
        border_anim.setDuration(8000)
        border_anim.setKeyValueAt(0.0, QColor("#87A19E"))
        border_anim.setKeyValueAt(0.25, QColor("#496767"))
        border_anim.setKeyValueAt(0.5, QColor("#0F3538"))
        border_anim.setKeyValueAt(0.75, QColor("#0F2021"))
        border_anim.setKeyValueAt(1.0, QColor("#87A19E"))
        border_anim.setLoopCount(-1)
        border_anim.start()
        self.text_border_animation = border_anim

        self.show_dropping_panel()

    def show_dropping_panel(self):
        w,h = self.width(), self.height()
        panel_w, panel_h = int(w*0.6), int(h*0.2)
        start_x = (w-panel_w)//2
        start_y = int(h*0.25)

        self.panel = QWidget(self)
        self.panel.resize(panel_w, panel_h)
        self.panel.setStyleSheet("background-color: #70C6C5; border-radius: 15px;")

        self.panel_label = QLabel("Connect Dongle", self.panel)
        self.panel_label.setStyleSheet("""
            color: white;
            font-size: 24px;
            font-weight: bold;
            background: transparent;
        """)
        self.panel_label.adjustSize()
        self.panel_label.move((panel_w - self.panel_label.width())//2,
                              (panel_h - self.panel_label.height())//2)

        self.panel.move(start_x, -panel_h)
        self.panel.show()

        anim = QPropertyAnimation(self.panel, b"pos")
        anim.setDuration(1800)
        anim.setStartValue(QPoint(start_x, -panel_h))
        anim.setEndValue(QPoint(start_x, start_y))
        anim.finished.connect(self.start_panel_color_loop)
        anim.start()
        self.panel_drop_animation = anim

    def start_panel_color_loop(self):
        self.panel_color_animator = PanelColorAnimator(self.panel)
        anim = QPropertyAnimation(self.panel_color_animator, b"color")
        anim.setDuration(7000)
        anim.setKeyValueAt(0.0, QColor("#87A19E"))
        anim.setKeyValueAt(0.25, QColor("#7497C4"))
        anim.setKeyValueAt(0.5, QColor("#70C6C5"))
        anim.setKeyValueAt(0.75, QColor("#4A706F"))
        anim.setKeyValueAt(1.0, QColor("#0F2021"))
        anim.start()
        self.panel_color_animation = anim

    def on_connect_clicked(self):
        # TODO: Add actual serial connection logic here
        #self.ser = UART_Protocol().ser
        try:
            connection_success = self.UART_Protocol_instance.connect_to_stm()
        except Exception as e:
            print(f"Connection attempt failed with exception: {e}")
            connection_success = False
        
        if connection_success:

            self.show_connected_state()
        else:
            self.show_connection_failed()

    def show_connected_state(self, start_connected=True, allow_offline=False):
        """Transition to ConnectPage (main interface)"""

        from Connect import ConnectPage
        self.connect_page = ConnectPage(
            self.UART_Protocol_instance,
            start_connected=start_connected,
            allow_offline=allow_offline
        )
        #self.connect_page.home_page = self  # Pass reference for back navigation
        self.connect_page.show()
        self.hide()

    def show_connection_failed(self):
        if self.panel:
            self.panel.hide()
        self.button.hide()
        
        if self.failed_widget:
            self.failed_widget.deleteLater()
        
        w, h = self.width(), self.height()
        panel_w, panel_h = int(w * 0.85), int(h * 0.8)
        x = (w - panel_w) // 2
        y = (h - panel_h) // 2
        
        self.failed_widget = ConnectionFailedWidget(
            parent=self, 
            return_callback=self.return_to_connect
        )
        self.failed_widget.setGeometry(x, y, panel_w, panel_h)
        self.failed_widget.setStyleSheet("""
            background-color: #F5F5F5;
            border: 4px solid #ff6b6b;
            border-radius: 27px;
            padding: 30px;
        """)
        self.failed_widget.show()
        self.failed_widget.show_animation()

        # Inject skip button if needed
        if self._skip_button is None:
            self._skip_button = QPushButton("Skip")
            self._skip_button.setCursor(Qt.PointingHandCursor)
            self._skip_button.setStyleSheet("""
                QPushButton {
                    background-color: #0F2021;
                    color: white;
                    border: none;
                    border-radius: 10px;
                    font-size: 16px;
                    padding: 10px 30px;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #1E3A3C;
                }
                QPushButton:pressed {
                    background-color: #142628;
                }
            """)
            self._skip_button.clicked.connect(self.skip_connection)

        layout = self.failed_widget.layout()
        if layout and self._skip_button.parent() is not self.failed_widget:
            self._skip_button.setParent(self.failed_widget)
            insert_index = layout.indexOf(self.failed_widget.countdown_label)
            if insert_index < 0:
                insert_index = layout.count() - 2
            layout.insertWidget(insert_index, self._skip_button, alignment=Qt.AlignCenter)
        self._skip_button.show()

    def return_to_connect(self):
        self.button.show()
        if self.panel:
            self.panel.show()
            
        if self.failed_widget:
            self.failed_widget.deleteLater()
            self.failed_widget = None
        if self._skip_button:
            self._skip_button.deleteLater()
            self._skip_button = None

    def skip_connection(self):
        """Open the main interface even when the STM is unavailable."""
        if self.failed_widget:
            self.failed_widget.countdown_timer.stop()
            self.failed_widget.deleteLater()
            self.failed_widget = None
        if self._skip_button:
            self._skip_button.deleteLater()
            self._skip_button = None
        self.show_connected_state(start_connected=False, allow_offline=True)

    def closeEvent(self, event):
        try:
            if self.UART_Protocol_instance and getattr(self.UART_Protocol_instance, "ser", None):
                ser = self.UART_Protocol_instance.ser
                if ser and ser.is_open:
                    ser.close()
        except Exception as exc:
            print(f"Error closing UART connection: {exc}")

        try:
            from QuickDisconnect import show_quick_disconnect_widget
            show_quick_disconnect_widget()
        except Exception as exc:
            print(f"Failed to show quick disconnect widget: {exc}")
        event.accept()
        super().closeEvent(event)





if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = HomePage()
    window.show()
    sys.exit(app.exec_())
