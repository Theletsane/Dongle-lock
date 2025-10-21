# Connect.py
import time
import threading
from PyQt5.QtWidgets import (
    QWidget, QPushButton, QTextEdit, QLabel, QVBoxLayout, QHBoxLayout,
    QGraphicsOpacityEffect, QApplication, QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QRect, QTimer, pyqtSignal
from PyQt5.QtGui import QClipboard, QPainter, QColor, QTransform, QFont

# --------------------- Snackbar ---------------------
class Snackbar(QLabel):
    """Snackbar notification that fades in/out."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("""
            QLabel {
                background-color: rgba(50, 50, 50, 180);
                color: white;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: bold;
            }
        """)
        self.setAlignment(Qt.AlignCenter)
        self.setVisible(False)
        self.effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self.effect)
        self.anim = QPropertyAnimation(self.effect, b"opacity", self)
        self.anim.setDuration(400)
        self.anim.setEasingCurve(QEasingCurve.InOutQuad)

    def show_message(self, text):
        self.setText(text)
        self.setVisible(True)
        self.raise_()
        self.anim.stop()
        self.anim.setStartValue(0)
        self.anim.setEndValue(1)
        self.anim.start()
        QTimer.singleShot(1500, self.fade_out)

    def fade_out(self):
        self.anim.stop()
        self.anim.setStartValue(1)
        self.anim.setEndValue(0)
        self.anim.start()

# --------------------- Paper Tab ---------------------
class PaperTab(QLabel):
    """Paper tab above the button, expands on hover, tilted."""
    def __init__(self, parent, button, textbox, snackbar):
        super().__init__(parent)
        self.button = button
        self.textbox = textbox
        self.snackbar = snackbar
        self.stick_offset = 5
        self.default_height = int(button.height() * 0.6)
        self.expanded_height = int(button.height() * 0.85)
        self.anim = None
        self.hover_lift = max(8, int(button.height() * 0.12))

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(18)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 120))
        self.shadow = shadow
        self.setGraphicsEffect(self.shadow)
        self.shadow.setEnabled(False)

        self.setStyleSheet("""
            background-color: #87A19E;
            border: 1px solid #FAFAF0;
            border-radius: 3px;
        """)
        self.setFixedHeight(self.default_height)
        self.hide()
        self.setCursor(Qt.PointingHandCursor)

    def enterEvent(self, event):
        self.shadow.setEnabled(True)
        self.animate_height(self.expanded_height, lift=True)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.shadow.setEnabled(False)
        self.animate_height(self.default_height)
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        text_content = self.textbox.toPlainText().strip()
        if text_content:
            QApplication.clipboard().setText(text_content)
            self.snackbar.show_message("Code in clipboard")
        super().mousePressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        # Apply tilt
        transform = QTransform()
        transform.shear(0.05, 0)
        painter.setTransform(transform)
        painter.fillRect(self.rect(), QColor("#87A19E"))
        painter.setPen(Qt.NoPen)
        painter.drawRect(self.rect())
        
        # Draw "COPY" label
        painter.resetTransform()
        painter.setPen(QColor("#FAFAF0"))
        font = QFont()
        font.setBold(True)
        font.setPointSize(10)
        painter.setFont(font)
        text_rect = self.rect().adjusted(0, 4, 0, 0)
        painter.drawText(text_rect, Qt.AlignHCenter | Qt.AlignTop, "COPY")

    def animate_height(self, target_height, lift=False):
        anim = QPropertyAnimation(self, b"geometry")
        anim.setDuration(250)
        anim.setEasingCurve(QEasingCurve.InOutCubic)

        current_rect = self.geometry()
        btn_pos = self.button.mapTo(self.parent(), self.button.rect().topLeft())
        btn_w = self.button.width()
        tab_w = int(btn_w * 0.8)
        tab_x = btn_pos.x() + int(btn_w * 0.1)
        lift_offset = self.hover_lift if lift else 0
        tab_y = btn_pos.y() - target_height - self.stick_offset - lift_offset

        anim.setStartValue(current_rect)
        anim.setEndValue(QRect(tab_x, tab_y, tab_w, target_height))
        anim.start()
        self.anim = anim

    def update_position(self):
        btn_pos = self.button.mapTo(self.parent(), self.button.rect().topLeft())
        btn_w = self.button.width()
        tab_w = int(btn_w * 0.8)
        tab_x = btn_pos.x() + int(btn_w * 0.1)
        tab_y = btn_pos.y() - self.height() - self.stick_offset
        self.setGeometry(tab_x, tab_y, tab_w, self.height())

# --------------------- SlideBox ---------------------
class SlideBox(QWidget):
    def __init__(self, label, snackbar, uart_instance=None, code_num=1, parent_page=None):
        super().__init__()
        self.visible = False
        self.uart = uart_instance
        self.parent_page = parent_page
        
        self.label = label
        self.code = None
        self.code_num = code_num
        self.button = QPushButton(label)
        self.button.setFixedSize(200, 50)
        self.button.setStyleSheet("""
            QPushButton {
                background-color: #0F2021;
                color: white;
                font-size: 16px;
                border-radius: 8px;
            }
            QPushButton:hover {
                background-color: #243037;
            }
        """)

        self.textbox = QTextEdit()
        self.textbox.setStyleSheet("""
            QTextEdit {
                background-color: #87A19E;
                font-size: 14px;
                border-radius: 5px;
                color: white;
            }
        """)
        self.textbox.setPlaceholderText("Enter code... 50 chars max")
        self.textbox.setFixedHeight(50)
        self.textbox.setFixedWidth(0)
        self.textbox.hide()

        self.paper_tab = PaperTab(self, self.button, self.textbox, snackbar)

        container = QWidget()
        container.setFixedHeight(60)
        hbox_container = QHBoxLayout(container)
        hbox_container.setContentsMargins(0, 0, 0, 0)
        hbox_container.setSpacing(20)
        hbox_container.addWidget(self.button, alignment=Qt.AlignCenter)
        hbox_container.addWidget(self.textbox, alignment=Qt.AlignLeft)

        main_layout = QVBoxLayout(self)
        main_layout.addWidget(container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.button.clicked.connect(self.toggle_textbox)

    def resizeEvent(self, event):
        self.paper_tab.update_position()
        super().resizeEvent(event)

    def toggle_textbox(self):
        # Check connection before allowing interaction (unless in offline mode)
        if self.parent_page and not self.parent_page.is_connected and not self.parent_page.allow_offline_mode:
            self.parent_page.show_connection_lost()
            return

        self.textbox.show()
        anim = QPropertyAnimation(self.textbox, b"maximumWidth")
        anim.setDuration(500)
        anim.setEasingCurve(QEasingCurve.InOutCubic)
        
        if self.code:
            # Code exists - allow editing
            if not self.visible:
                self.paper_tab.hide()
                anim.setStartValue(0)
                anim.setEndValue(300)
                self.button.setText(f"Edit Code {self.code_num}")
            else:
                # Closing textbox
                anim.setStartValue(300)
                anim.setEndValue(0)
                self.textbox.setFocus()
                
                def after_close():
                    new_code = self.textbox.toPlainText().strip()
                    if new_code:
                        if new_code != self.code:
                            # Code changed
                        
                            if self.uart and self.parent_page.is_connected:
                                try:
                                    print(f"Updating code {self.code_num} to STM32...")
                                    line = self.uart.write_code(new_code, str(self.code_num))
                                    if line and line =="Saved code!":
                                        print(f"STM32 response: {line}")
                                        self.code = new_code
                                        self.paper_tab.snackbar.show_message( "Saved code")
                                    else:
                                        print(f"STM32 unexpected response: {line}")
                                        self.paper_tab.snackbar.show_message( "Error updating code!")
                                except (PermissionError, OSError) as e:
                                    print(f"UART write error: {e}")
                                    self.paper_tab.snackbar.show_message("Error: Dongle disconnected!")
                                    if self.parent_page:
                                        self.parent_page.connection_lost_signal.emit()
                                except Exception as e:
                                    print(f"Unexpected error: {e}")
                                    self.paper_tab.snackbar.show_message(f"Error: {str(e)[:30]}")
                        
                        # Show paper and copy
                        self.paper_tab.setFixedHeight(self.paper_tab.default_height)
                        self.paper_tab.update_position()
                        self.paper_tab.show()
                        QApplication.clipboard().setText(new_code)
                        self.paper_tab.snackbar.show_message("Code in clipboard")
                    else:
                        self.code = None
                        self.paper_tab.hide()
                    
                    self.button.setText(f"Get Code {self.code_num}")
                        
                anim.finished.connect(after_close)
        else:
            # No code yet - request from STM or allow entry
            if self.uart and self.parent_page.is_connected:
                print(f"Requesting code {self.code_num} from STM32...")
                try:
                    request = "GET_CODE " + str(self.code_num)
                    self.uart.ser.write((request + "\r\n").encode())
                    code_received = self.uart.ser.readline().decode().strip()
                    print(f"Received code {self.code_num}: {code_received}")
                except (PermissionError, OSError) as e:
                    print(f"UART read error: {e}")
                    self.paper_tab.snackbar.show_message("Error: Dongle disconnected!")
                    if self.parent_page:
                        self.parent_page.connection_lost_signal.emit()
                    code_received = "EMPTY__"
                except Exception as e:
                    print(f"UART read error: {e}")
                    self.paper_tab.snackbar.show_message(f"Error reading code!")
                    code_received = "EMPTY__"
                    
                if code_received and code_received != "EMPTY__":
                    # Code found - copy and show paper
                    self.code = code_received
                    self.textbox.setText(code_received)
                    self.paper_tab.setFixedHeight(self.paper_tab.default_height)
                    self.paper_tab.update_position()
                    self.paper_tab.show()
                    QApplication.clipboard().setText(code_received)
                    self.paper_tab.snackbar.show_message("Code in clipboard")
                    return
            
            # Code empty or no connection - show textbox for entry
            if not self.visible:
                self.paper_tab.hide()
                anim.setStartValue(0)
                anim.setEndValue(300)
                self.button.setText(f"Enter Code {self.code_num}")
            else:
                # Closing textbox after entry
                anim.setStartValue(300)
                anim.setEndValue(0)
                
                def after_close():
                    new_code = self.textbox.toPlainText().strip()
                    if new_code:
                        self.code = new_code
                        if self.uart and self.parent_page.is_connected:
                            try:
                                print(f"Sending code {self.code_num} to STM32...")
                                line = self.uart.write_code(new_code, str(self.code_num))
                                if line and line =="Saved code!":
                                    print(f"STM32 response: {line}")
                                    self.code = new_code
                                    self.paper_tab.snackbar.show_message( "Saved code ")
                                else:
                                    print(f"STM32 unexpected response: {line}")
                                    self.paper_tab.snackbar.show_message( "Error updating code!")
                            except (PermissionError, OSError) as e:
                                print(f"UART write error: {e}")
                                self.paper_tab.snackbar.show_message("Error: Dongle disconnected!")
                                if self.parent_page:
                                    self.parent_page.connection_lost_signal.emit()
                            except Exception as e:
                                print(f"Unexpected error: {e}")
                                self.paper_tab.snackbar.show_message(f"Error: {str(e)[:30]}")
                        
                        # Show paper and copy
                        self.paper_tab.setFixedHeight(self.paper_tab.default_height)
                        self.paper_tab.update_position()
                        self.paper_tab.show()
                        QApplication.clipboard().setText(new_code)
                        self.paper_tab.snackbar.show_message("Code in clipboard")
                    else:
                        self.paper_tab.hide()
                    
                    self.button.setText(f"Get Code {self.code_num}")
                        
                anim.finished.connect(after_close)

        anim.start()
        self.anim = anim
        self.visible = not self.visible

    def load_code_from_stm(self, code):
        """Load pre-existing code from STM32 and show paper."""
        if code and code.strip():
            self.code = code.strip()
            self.textbox.setText(code.strip())
            self.paper_tab.setFixedHeight(self.paper_tab.default_height)
            self.paper_tab.update_position()
            self.paper_tab.show()
            print(f"Loaded code {self.code_num}: {code.strip()}")

# --------------------- Connect Page ---------------------
class ConnectPage(QWidget):
    connection_lost_signal = pyqtSignal()
    
    def __init__(self, uart_protocol_instance=None, start_connected=True, allow_offline=False):
        super().__init__()
        self.setWindowTitle("Dongle Lock - Main Interface")
        self.setFixedSize(1000, 850)
        self.setStyleSheet("background-color: #E4EEF0;")
        
        self.uart = uart_protocol_instance
        self.ser = None
        if self.uart:
            self.ser = self.uart.get_ser_connection()
        
        self.home_page = None
        self.disconnect_page = None
        self.reconnect_widget = None
        self.is_connected = start_connected
        self.allow_offline_mode = allow_offline
        self.monitor_thread = None
        self.stop_monitoring = False
        self._skip_quick_disconnect = False

        # Connection status label at top center
        self.status_label = QLabel("● Connected", self)
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("""
            QLabel {
                background-color: #70C6C5;
                color: white;
                font-size: 18px;
                font-weight: bold;
                border-radius: 8px;
                padding: 8px 20px;
            }
        """)
        self.status_label.adjustSize()
        self.status_label.move((self.width() - self.status_label.width()) // 2, 15)

        self.snackbar = Snackbar(self)
        self.snackbar.setFixedWidth(250)
        self.snackbar.move((self.width() - 250)//2, self.height() - 100)

        # Create SlideBoxes
        self.box1 = SlideBox("Get Code 1", self.snackbar, self.uart, 1, self)
        self.box2 = SlideBox("Get Code 2", self.snackbar, self.uart, 2, self)
        self.box3 = SlideBox("Get Code 3", self.snackbar, self.uart, 3, self)
        
        # Load preloaded codes
        self.load_preloaded_codes()

        vbox = QVBoxLayout()
        vbox.addStretch()
        vbox.addWidget(self.box1)
        vbox.addWidget(self.box2)
        vbox.addWidget(self.box3)
        vbox.addStretch()
        vbox.setSpacing(40)
        vbox.setAlignment(Qt.AlignCenter)
        self.setLayout(vbox)

        # Disconnect button (top-left)
        self.disconnect_btn = QPushButton("Disconnect", self)
        self.disconnect_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF6B6B;
                color: white;
                font-size: 14px;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover { background-color: #FF4C4C; }
        """)
        self.disconnect_btn.adjustSize()
        margin = 10
        self.disconnect_btn.move(margin, margin)
        self.disconnect_btn.clicked.connect(self.go_to_homepage)

        # Disconnect and Exit button (top-right)
        self.exit_btn = QPushButton("Disconnect and Exit", self)
        self.exit_btn.setStyleSheet("""
            QPushButton {
                background-color: #FF6B6B;
                color: white;
                font-size: 14px;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QPushButton:hover { background-color: #FF4C4C; }
        """)
        self.exit_btn.adjustSize()
        self.exit_btn.move(self.width() - self.exit_btn.width() - margin, margin)
        self.exit_btn.clicked.connect(self.open_disconnect_page)

        # Connect signal
        self.connection_lost_signal.connect(self.on_connection_lost)

        # Start monitoring thread
        self.start_connection_monitor()
        
        # If starting in offline mode, update UI
        if not start_connected or allow_offline:
            self.is_connected = False
            QTimer.singleShot(100, self.apply_offline_ui)
    
    def apply_offline_ui(self):
        """Apply offline mode UI changes."""
        if self.allow_offline_mode:
            self.status_label.setText("● Offline Mode")
            self.status_label.setStyleSheet("""
                QLabel {
                    background-color: #FF8C42;
                    color: white;
                    font-size: 18px;
                    font-weight: bold;
                    border-radius: 8px;
                    padding: 8px 20px;
                }
            """)
            self.status_label.adjustSize()
            self.status_label.move((self.width() - self.status_label.width()) // 2, 15)
            
            # Keep buttons enabled in offline mode
            self.disconnect_btn.setText("Reconnect")
            self.disconnect_btn.setStyleSheet("""
                QPushButton {
                    background-color: #70C6C5;
                    color: white;
                    font-size: 14px;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:hover { background-color: #5AB5B4; }
            """)
            print("Going to home")
            self.disconnect_btn.clicked.connect(self.go_to_homepage)
            
            self.snackbar.show_message("Offline mode: Codes won't sync with STM")
        else:
            # Disconnected but not offline
            self.on_connection_lost()

    def start_connection_monitor(self):
        """Start a background thread to monitor UART connection."""
        self.stop_monitoring = False
        self.monitor_thread = threading.Thread(target=self.monitor_connection, daemon=True)
        self.monitor_thread.start()

    def monitor_connection(self):
        """Background thread that checks if UART is still alive."""
        while not self.stop_monitoring:
            try:
                if self.uart and self.uart.ser:
                    if not self.uart.ser.is_open:
                        print("Connection lost: Serial port closed")
                        self.connection_lost_signal.emit()
                        break
                    
                    try:
                        self.uart.ser.in_waiting
                    except (OSError, PermissionError, Exception) as e:
                        print(f"Connection lost: Device unplugged or inaccessible - {e}")
                        self.connection_lost_signal.emit()
                        break
                else:
                    print("Connection lost: UART instance unavailable")
                    self.connection_lost_signal.emit()
                    break
                threading.Event().wait(0.5)
            except Exception as e:
                print(f"Monitor error: {e}")
                self.connection_lost_signal.emit()
                break

    def on_connection_lost(self):
        """Handle connection loss (runs in main thread)."""
        if self.is_connected:
            self.is_connected = False
            self.status_label.setText("● Disconnected")
            self.status_label.setStyleSheet("""
                QLabel {
                    background-color: #FF6B6B;
                    color: white;
                    font-size: 18px;
                    font-weight: bold;
                    border-radius: 8px;
                    padding: 8px 20px;
                }
            """)
            self.status_label.adjustSize()
            self.status_label.move((self.width() - self.status_label.width()) // 2, 15)
            self.snackbar.show_message("Connection lost!")
            
            # Disable all buttons
            self.box1.button.setEnabled(False)
            self.box2.button.setEnabled(False)
            self.box3.button.setEnabled(False)
            
            disabled_style = """
                QPushButton {
                    background-color: #6B6B6B;
                    color: #AAAAAA;
                    font-size: 16px;
                    border-radius: 8px;
                }
            """
            self.box1.button.setStyleSheet(disabled_style)
            self.box2.button.setStyleSheet(disabled_style)
            self.box3.button.setStyleSheet(disabled_style)
            
            # Change Disconnect button to Reconnect
            self.disconnect_btn.setText("Reconnect")
            self.disconnect_btn.setStyleSheet("""
                QPushButton {
                    background-color: #70C6C5;
                    color: white;
                    font-size: 14px;
                    border-radius: 6px;
                    padding: 6px 12px;
                }
                QPushButton:hover { background-color: #5AB5B4; }
            """)


    def show_connection_lost(self):
        """Show snackbar and trigger reconnect."""
        self.snackbar.show_message("Dongle disconnected!")
        QTimer.singleShot(1500, self.go_to_homepage)

    def load_preloaded_codes(self):
        """Load pre-existing codes from STM32."""
        '''if self.uart:
            print("Fetching pre-loaded codes from STM32...")
            try:
                preloaded_codes = self.uart.get_preLoaded_codes()
                
                if len(preloaded_codes) > 0 and preloaded_codes[0]:
                    self.box1.load_code_from_stm(preloaded_codes[0])
                if len(preloaded_codes) > 1 and preloaded_codes[1]:
                    self.box2.load_code_from_stm(preloaded_codes[1])
                if len(preloaded_codes) > 2 and preloaded_codes[2]:
                    self.box3.load_code_from_stm(preloaded_codes[2])
            except (PermissionError, OSError) as e:
                print(f"Error loading codes: {e}")
                self.snackbar.show_message("Error: Could not load codes!")
                self.connection_lost_signal.emit()
            except Exception as e:
                print(f"Unexpected error loading codes: {e}")
                self.snackbar.show_message("Error loading codes!")
        else:
            print("UART Protocol instance not provided.")'''

    def go_to_homepage(self):
        """Return to HomePage to restart application."""
        print("Returning to HomePage...")
        self.stop_monitoring = True
        self._skip_quick_disconnect = True
        
        # Close UART connection if open
        
        
        # Show snackbar notification
        self.snackbar.show_message("Returning to start...")
        
        # Navigate to HomePage
        QTimer.singleShot(10, self._navigate_to_homepage)
    
    def _navigate_to_homepage(self):
        """Navigate to homepage."""
        self._skip_quick_disconnect = True
        if self.home_page:
            self.home_page.show()
            self.home_page.raise_()
            self.home_page.activateWindow()
        else:
            from HomePage import HomePage
            home = HomePage(self.uart)
            self.home_page = home  # assign before showing
            self.home_page.show()
            self.home_page.raise_()
            self.home_page.activateWindow()
        self.close()

    def open_disconnect_page(self):
        """Send DISCONNECT to STM32 and open DisconnectPage"""
        self.stop_monitoring = True
        self._skip_quick_disconnect = True
        closed = False
        if self.uart:
            try:
                closed = self.uart.close_connection()
            except Exception as exc:
                print(f"Error closing connection: {exc}")
        if closed:
            print("Connection closed successfully.")
        else:
            print("Connection already closed or unavailable.")

        from Disconnect import DisconnectPage
        self.disconnect_page = DisconnectPage()
        self.disconnect_page.connect_page = self
        self.disconnect_page.show()
        self.close()

    def closeEvent(self, event):
        """Handle window close event - show QuickDisconnect."""
        self.stop_monitoring = True
        
        skip_quick = self._skip_quick_disconnect
        self._skip_quick_disconnect = False
        
        # Close UART connection gracefully
        if self.uart and self.uart.ser and self.uart.ser.is_open:
            try:
                print("Sending DISCONNECT to STM32...")
                self.uart.ser.write(b"DISCONNECT\r\n")
                self.uart.ser.flush()
                import time
                time.sleep(0.2)
                self.uart.ser.close()
                print("Disconnected successfully.")
            except Exception as e:
                print(f"Error disconnecting: {e}")
        
        if skip_quick:
            print("Window closed - returning without QuickDisconnect overlay.")
            event.accept()
            super().closeEvent(event)
            return
        print("Window closed - showing QuickDisconnect...")
        
        # Show QuickDisconnect widget
        try:
            from QuickDisconnect import show_quick_disconnect_widget
            show_quick_disconnect_widget()
        except Exception as exc:
            print(f"Failed to show QuickDisconnect: {exc}")
            event.accept()
            QApplication.instance().quit()
            return
        
        event.accept()
        super().closeEvent(event)

# Standalone run
if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    window = ConnectPage()
    window.show()
    sys.exit(app.exec_())
