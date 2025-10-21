# 🔐 Dongle Lock - Secure Access Code Storage System

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![STM32](https://img.shields.io/badge/STM32-F446-green.svg)](https://www.st.com/en/microcontrollers-microprocessors/stm32f446.html)
[![PyQt5](https://img.shields.io/badge/PyQt5-5.15-orange.svg)](https://pypi.org/project/PyQt5/)

A hardware-based secure access code storage device using an STM32 microcontroller as a physical "dongle" with a professional PC GUI interface.

![Dongle Lock System](docs/Overall_System_Description.png)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Hardware Requirements](#-hardware-requirements)
- [Software Requirements](#-software-requirements)
- [Installation](#-installation)
- [Hardware Setup](#-hardware-setup)
- [Usage Guide](#-usage-guide)
- [Protocol Specification](#-protocol-specification)
- [Troubleshooting](#-troubleshooting)
- [Project Structure](#-project-structure)
- [Development](#-development)
- [Contributing](#-contributing)
- [License](#-license)

---

## 📖 Overview

Dongle Lock is an embedded systems project developed for **EEE3095S Embedded Systems II** at the University of Cape Town. It demonstrates the integration of PC-based GUI development with microcontroller firmware programming, creating a practical solution for storing and retrieving sensitive access codes on a physical hardware device.

The system provides **air-gap security** - codes are stored on a physical device that must be connected to access them, providing protection against remote network attacks.

### Key Capabilities

- 🔒 **Secure Storage**: Store up to 3 access codes on STM32 hardware
- 📋 **One-Click Copy**: Automatic clipboard integration for quick access
- 🎨 **Visual Feedback**: LED patterns and LCD display show system status
- ⚡ **Fast Response**: <500ms operation time for all commands
- 🔌 **Connection Monitoring**: Real-time detection of physical disconnection
- 🎯 **Offline Mode**: GUI functional without hardware for testing
- 🔄 **Edit Support**: Update existing codes without re-entering
- 🎭 **Smooth Animations**: Professional UI with 60 FPS animations

---

## ✨ Features

### PC GUI Application (PyQt5)

- **Animated Welcome Screen**: Eye-catching startup sequence with color transitions
- **Connection Management**: Automatic COM port detection and connection handling
- **Three Code Slots**: Independent storage for different access codes
- **Paper Tab UI**: Hover-to-reveal quick copy feature with tilt effect
- **Snackbar Notifications**: Non-intrusive feedback for all operations
- **Connection Monitor**: Background thread detects USB disconnection in <1 second
- **Graceful Error Handling**: Connection failures handled elegantly with retry options
- **Offline Mode**: "Skip" option allows GUI testing without hardware

### STM32 Embedded Firmware

- **UART Communication**: 115200 baud, interrupt-driven reception
- **Code Storage**: RAM-based array for three 50-character codes
- **LED Status Patterns**: Five distinct animations (waiting, connected, found, not found, error)
- **LCD Display**: 16×2 character display shows connection status and saved codes
- **Button Input**: Four debounced buttons with EXTI interrupts (optional)
- **ADC Reading**: Dual potentiometer continuous conversion (optional)
- **Non-blocking Design**: LED patterns and operations don't block UART

---

## 🏗️ System Architecture

```
┌─────────────────────────────┐       UART Serial        ┌────────────────────────────┐
│   PC Application (PyQt5)    │◄──────115200 baud───────►│  STM32F446 Microcontroller │
│                             │        8N1, No Flow      │                            │
│  ┌────────────────────────┐ │                          │ ┌────────────────────────┐ │
│  │   HomePage.py          │ │                          │ │   main.c               │ │
│  │ • UART_Protocol class  │ │                          │ │ • UART interrupt RX    │ │
│  │ • Connection animations│ │                          │ │ • Command parser       │ │
│  │ • Error handling       │ │                          │ │ • Code storage array   │ │
│  └────────────────────────┘ │                          │ └────────────────────────┘ │
│                             │                          │                            │
│  ┌────────────────────────┐ │                          │ ┌────────────────────────┐ │
│  │   Connect.py           │ │    Commands:             │ │ Peripherals:           │ │
│  │ • SlideBox widgets     │ │    • CONNECT             │ │ • 16×2 LCD (PC14-15,   │ │
│  │ • Paper tab hover      │ │    • GET_CODE <n>        │ │   PB8-9, PA12, PA15)   │ │
│  │ • Monitor thread       │ │    • Code <str> <n>      │ │ • 8 LEDs (PB0-7)       │ │
│  │ • Clipboard ops        │ │    • DISCONNECT          │ │ • 4 Buttons (PA0-3)    │ │
│  └────────────────────────┘ │                          │ │ • 2 ADCs (PA5-6)       │ │
│                             │    Responses:            │ └────────────────────────┘ │
│  ┌────────────────────────┐ │    • CONNECTED           │                            │
│  │   Disconnect.py        │ │    • <code_string>       │ ┌────────────────────────┐ │
│  │ • Countdown timer      │ │    • EMPTY__             │ │ LED State Machine:     │ │
│  │ • Border animations    │ │    • Saved code!         │ │ • WAITING (alternate)  │ │
│  │ • Graceful exit        │ │    • GoodBye             │ │ • CONNECTED (pulse)    │ │
│  └────────────────────────┘ │    • BTNn (events)       │ │ • FOUND (steady)       │ │
│                             │                          │ │ • NOT_FOUND (sweep)    │ │
│  ┌────────────────────────┐ │                          │ │ • ERROR (flash)        │ │
│  │   QuickDisconnect.py   │ │                          │ └────────────────────────┘ │
│  │ • Goodbye overlay      │ │                          │                            │
│  └────────────────────────┘ │                          │                            │
└─────────────────────────────┘                          └────────────────────────────┘

         User Clipboard ◄──── Automatic Copy ─────┐
                                                   │
                                      ┌────────────▼──────────┐
                                      │  Workflow:            │
                                      │  1. Connect dongle    │
                                      │  2. Request code      │
                                      │  3. Auto-copy to clip │
                                      │  4. Paste anywhere    │
                                      └───────────────────────┘
```

### Communication Protocol

Custom **ASCII-based, line-oriented protocol**:

| Command | Direction | Parameters | Response | Description |
|---------|-----------|------------|----------|-------------|
| `CONNECT` | PC → STM | None | `CONNECTED` | Establish connection session |
| `GET_CODE` | PC → STM | `<1-3>` | `<code>` or `EMPTY__` | Retrieve code from slot |
| `Code` | PC → STM | `<code> <1-3>` | `Saved code!` | Store code in slot |
| `DISCONNECT` | PC → STM | None | `GoodBye` | Close connection gracefully |
| `GET_STRINGS` | PC → STM | None | All codes + `END_OF_STRINGS` | Bulk retrieval |
| `UP` | PC → STM | None | `YES` | Health check / ping |
| `WR` | PC → STM | `<line1>;<line2>` | `DID` | Write custom LCD text |
| `BTNn` | STM → PC | None | (Unsolicited) | Button press notification |

**Message Format**: All commands terminated with `\r\n` (CRLF), max 50 characters

---

## 🛠️ Hardware Requirements

### Required Components

| Component | Specification | Purpose |
|-----------|---------------|---------|
| **STM32 Board** | STM32F446 or STM32F051 | Main microcontroller |
| **USB Cable (Type 1)** | USB-A to USB-B | Power and programming via J2 connector |
| **USB Cable (Type 2)** | USB-A to Micro-USB *or* USB-A to USB-B | UART communication via STM32USB2UART |
| **STM32USB2UART Board** | With 2×05 male connectors | USB-to-serial adapter |
| **16×2 LCD Display** | HD44780 compatible | Status and message display |
| **8× LEDs** | Any color, standard 5mm | Visual status indication |
| **8× Current-limiting Resistors** | 220Ω-470Ω | LED protection |
| **Breadboard** | Standard size | Circuit assembly |
| **Jumper Wires** | Male-to-male, male-to-female | Connections |

### Optional Components

| Component | Specification | Purpose |
|-----------|---------------|---------|
| **4× Push Buttons** | Momentary SPST | User input (interrupt-driven) |
| **4× Pull-up Resistors** | 10kΩ | Button debouncing |
| **2× Potentiometers** | 10kΩ, linear | Analog input demonstration |

### Tools Required

- **Soldering Iron + Solder**: For attaching headers to STM32USB2UART board
- **2×05 Female Headers**: To connect STM32USB2UART to development board
- **Multimeter** (optional): For debugging connections

---

## 💻 Software Requirements

### PC Software

| Software | Version | Purpose | Download Link |
|----------|---------|---------|---------------|
| **Python** | 3.8+ | Run PC application | [python.org](https://www.python.org/downloads/) |
| **PyQt5** | 5.15+ | GUI framework | `pip install PyQt5` |
| **PySerial** | 3.5+ | Serial communication | `pip install pyserial` |
| **PuTTY/TeraTerm** | Latest | Serial terminal (testing) | [PuTTY](https://www.putty.org/) / [TeraTerm](https://ttssh2.osdn.jp/) |

### Embedded Development Tools

| Software | Version | Purpose | Download Link |
|----------|---------|---------|---------------|
| **STM32CubeIDE** | 1.10+ | Firmware development | [STMicroelectronics](https://www.st.com/en/development-tools/stm32cubeide.html) |
| **STM32CubeProgrammer** | Latest | Flash programming | [STMicroelectronics](https://www.st.com/en/development-tools/stm32cubeprog.html) |

### Supported Operating Systems

- ✅ **Windows 10/11** (Tested - COM ports)
- ✅ **macOS 10.15+** (Should work - /dev/tty.usbserial*)
- ✅ **Linux (Ubuntu 20.04+)** (Should work - /dev/ttyUSB*)

---

## 📦 Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/Theletsane/Dongle-lock.git
cd dongle-lock
```

### Step 2: PC Application Setup

```bash
# Navigate to PC application directory
cd pc_app

# Create virtual environment (recommended)
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "import PyQt5, serial; print('Dependencies OK')"
```

### Step 3: Configure COM Port

**Windows:**
1. Open Device Manager (`Win + X` → Device Manager)
2. Expand "Ports (COM & LPT)"
3. Find "USB Serial Port (COMx)" - note the COM number
4. Edit `pc_app/HomePage.py` line ~45:
   ```python
   SERIAL_PORT = 'COM6'  # Change COM6 to your port number
   ```

**Linux:**
```bash
# List serial ports
ls /dev/ttyUSB* /dev/ttyACM*

# Edit HomePage.py
SERIAL_PORT = '/dev/ttyUSB0'  # Or your device path
```

**macOS:**
```bash
# List serial ports
ls /dev/tty.usbserial*

# Edit HomePage.py
SERIAL_PORT = '/dev/tty.usbserial-XXXXX'  # Use your device
```

---

## 🔌 Hardware Setup

### Step 1: Solder STM32USB2UART Board

1. **Prepare the board**: Locate the 2×05 pin positions on STM32USB2UART board
2. **Position headers**: Insert 2×05 **female headers** from the bottom
3. **Solder**: Heat each pin and apply solder (ensure good connection on all 10 pins)
4. **Inspect**: Verify no solder bridges between adjacent pins
5. **Test continuity**: Use multimeter to check each pin connection



### Step 2: Connect STM32USB2UART to Development Board

1. **Locate connector**: Find the 2×05 male connector next to J2 USB-B on STM32F4 board
2. **Align pins**: Match pin 1 (marked with dot/arrow) on both boards
3. **Press firmly**: Insert STM32USB2UART onto development board
4. **Verify orientation**: Micro-USB port should face outward for easy access

![Board Connection](docs/board_connection.png)

### Step 3: LCD Wiring

Connect 16×2 LCD to STM32F446 as follows:

| LCD Pin | Function | STM32 Pin | Notes |
|---------|----------|-----------|-------|
| 1 (VSS) | Ground | GND | Common ground |
| 2 (VDD) | +5V | 5V | Power supply |
| 3 (V0) | Contrast | 10kΩ pot center | Adjust for visibility |
| 4 (RS) | Register Select | PC14 | Data/command select |
| 5 (RW) | Read/Write | GND | Always write mode |
| 6 (E) | Enable | PC15 | Clock signal |
| 7-10 | D0-D3 | Not connected | 4-bit mode |
| 11 (D4) | Data 4 | PB8 | Data line |
| 12 (D5) | Data 5 | PB9 | Data line |
| 13 (D6) | Data 6 | PA12 | Data line |
| 14 (D7) | Data 7 | PA15 | Data line |
| 15 (A) | Backlight + | 5V (via 220Ω) | LED current limit |
| 16 (K) | Backlight - | GND | Backlight ground |

**Circuit Diagram**: See `docs/circuit_diagram.png` for complete schematic

### Step 4: LED Wiring

Connect 8 LEDs to GPIOB pins 0-7:

```
STM32 PB0 ──┬─ 220Ω ─ LED0 (Anode) ┬─ GND
STM32 PB1 ──┼─ 220Ω ─ LED1 (Anode) ┤
STM32 PB2 ──┼─ 220Ω ─ LED2 (Anode) ┤
STM32 PB3 ──┼─ 220Ω ─ LED3 (Anode) ┤
STM32 PB4 ──┼─ 220Ω ─ LED4 (Anode) ┤
STM32 PB5 ──┼─ 220Ω ─ LED5 (Anode) ┤
STM32 PB6 ──┼─ 220Ω ─ LED6 (Anode) ┤
STM32 PB7 ──┴─ 220Ω ─ LED7 (Anode) ┴─ GND
```

### Step 5: Optional - Buttons and Potentiometers

**Buttons** (PA0-PA3 with internal pull-ups):
```
PA0 ──┬─── Button 0 ──┬─ GND
PA1 ──┼─── Button 1 ──┤
PA2 ──┼─── Button 2 ──┤
PA3 ──┴─── Button 3 ──┴─ GND
```

**Potentiometers** (PA5-PA6 as analog inputs):
```
+3.3V ── Pot0 (10kΩ) ── Center tap to PA5 ── GND
+3.3V ── Pot1 (10kΩ) ── Center tap to PA6 ── GND
```

### Step 6: USB Connections

1. **Programming/Power**: Connect USB-A to USB-B cable from PC to J2 connector on STM32 board
2. **UART Communication**: Connect USB-A to Micro-USB cable from PC to STM32USB2UART board

**Note**: Both USB cables must be connected during operation (one for power, one for serial)

---

## 🔨 Firmware Compilation and Flashing

### Method 1: Using STM32CubeIDE (Recommended)

1. **Open STM32CubeIDE**
2. **Import project**:
   - File → Import → General → Existing Projects into Workspace
   - Browse to `dongle-lock/stm32_firmware`
   - Check "Copy projects into workspace" (optional)
   - Click Finish
3. **Verify configuration**:
   - Right-click project → Properties → C/C++ Build → Settings
   - Ensure "STM32F446RETx" is selected
4. **Build**:
   - Project → Build All (or Ctrl+B)
   - Wait for "Build Finished" in console
5. **Flash**:
   - Connect STM32 board via USB-B cable
   - Click Run → Debug (F11) or Run → Run (Ctrl+F11)
   - Firmware will upload and start automatically

### Method 2: Using STM32CubeProgrammer

1. **Build ELF file** in STM32CubeIDE (Project → Build)
2. **Locate ELF file**: `stm32_firmware/Debug/stm32_firmware.elf`
3. **Open STM32CubeProgrammer**
4. **Connect**:
   - Select connection method: "ST-LINK"
   - Click "Connect" (green button)
5. **Flash**:
   - Click "Open file" tab
   - Browse to `.elf` file
   - Click "Download" button
   - Wait for "File download complete"
6. **Disconnect** and power-cycle board

### Method 3: Command Line (Advanced)

```bash
# Using STM32_Programmer_CLI
cd stm32_firmware/Debug
STM32_Programmer_CLI -c port=SWD -w stm32_firmware.elf -v -rst
```

### Verify Flash Success

1. **Check LCD**: Should display "Dongle Lock" on power-up
2. **Check LEDs**: Should show alternating pattern (waiting state)
3. **Serial terminal test**:
   ```bash
   # Open PuTTY/TeraTerm at 115200 baud
   # Type: CONNECT
   # Should respond: CONNECTED
   ```

---

## 🎮 Usage Guide

### First-Time Startup

1. **Hardware preparation**:
   - Ensure STM32 firmware flashed
   - Both USB cables connected
   - LCD displays "Dongle Lock" / "Waiting for PC..."
   - LEDs show alternating pattern

2. **Launch PC application**:
   ```bash
   cd pc_app
   python HomePage.py
   ```

3. **Connect to dongle**:
   - Application displays animated welcome screen
   - "Welcome" button fades in and changes to "Connect"
   - Panel drops from top: "Connect Dongle"
   - Click "Connect" button
   - Wait 1-2 seconds for connection

4. **Connection success**:
   - Screen transitions to ConnectPage
   - Green status indicator: "● Connected"
   - STM32 LCD shows "Connected"
   - LEDs execute quick pulse animation
   - Three buttons appear: "Get Code 1/2/3"

### Storing a New Code

1. **Click "Get Code N"** button (N = 1, 2, or 3)
2. **Textbox expands** with smooth animation (300px width)
3. **Enter your code** in the text field (max 50 characters)
4. **Click button again** to close and save
5. **Observe confirmations**:
   - Snackbar notification: "Saved code"
   - Code copied to clipboard automatically
   - Paper tab appears above button for quick re-copy
   - STM32 LCD displays "Code Saved" / [your code]
   - LEDs show steady center pattern

### Retrieving an Existing Code

1. **Click "Get Code N"** button for slot with saved code
2. **Code retrieved instantly** from STM32 (< 300ms)
3. **Automatic clipboard copy**: Code ready to paste
4. **Visual feedback**:
   - Snackbar: "Code in clipboard"
   - Paper tab visible immediately for re-copy
   - STM32 LEDs show "found" pattern

### Using the Paper Tab

1. **Hover mouse** over button with existing code
2. **Paper tab expands** with tilt effect and shadow
3. **Click paper tab** to re-copy code to clipboard
4. **Snackbar confirms**: "Code in clipboard"
5. **Move mouse away**: Paper tab retracts

### Editing an Existing Code

1. **Click button** for slot with existing code
2. **Textbox expands** with current code pre-filled
3. **Button text changes** to "Edit Code N"
4. **Modify the text** as desired
5. **Click button again** to save changes
6. **New code synced** to STM32 and clipboard updated

### Disconnecting

**Option 1: Disconnect and Reconnect**
- Click "Disconnect" button (top-left)
- Returns to HomePage for fresh connection
- Codes remain in STM32 memory

**Option 2: Disconnect and Exit**
- Click "Disconnect and Exit" button (top-right)
- DisconnectPage appears with countdown (10 seconds)
- Options:
  - Wait for countdown → Application exits
  - Click "Reconnect" → Return to HomePage
- QuickDisconnect overlay shows "GoodBye" briefly

### Handling Disconnection

**If USB unplugged during operation**:
1. Status indicator turns red: "● Disconnected"
2. All buttons disabled (greyed out)
3. Snackbar: "Connection lost!"
4. "Disconnect" button changes to "Reconnect"
5. Click "Reconnect" to return to connection screen

### Offline Mode

**If dongle not available**:
1. Connection fails after timeout
2. ConnectionFailedWidget appears with:
   - Animated USB plug graphic
   - "Show Available Ports" button
   - 15-second countdown
3. Click "Skip" button to enter offline mode:
   - GUI fully functional for testing
   - Code storage only in GUI memory (not synced)
   - Orange status: "● Offline Mode"

---

## 📡 Protocol Specification

### Physical Layer

```
Baud Rate:    115200 bps
Data Bits:    8
Parity:       None
Stop Bits:    1
Flow Control: None
Format:       8N1
Timeout:      1000ms (PC-side)
```

### Message Format

**Structure**: `COMMAND [PARAM1] [PARAM2] ...\r\n`

**Rules**:
- Case-sensitive commands
- Space-delimited parameters
- CRLF termination (`\r\n`)
- Maximum message length: 50 bytes
- ASCII encoding

### Command Details

#### 1. CONNECT
**Purpose**: Establish connection session

```
PC  → STM: CONNECT\r\n
STM → PC:  CONNECTED\r\n
```

**STM Actions**:
- Update LCD: "Connected"
- Set LED state: CONNECTED (pulse animation)
- Set `waiting_of_connection = false`

**Timing**: ~180ms average

---

#### 2. GET_CODE
**Purpose**: Retrieve code from specified slot

```
# Code exists
PC  → STM: GET_CODE 1\r\n
STM → PC:  MyPassword123\r\n

# Code empty
PC  → STM: GET_CODE 2\r\n
STM → PC:  EMPTY__\r\n

# Invalid position
PC  → STM: GET_CODE 5\r\n
STM → PC:  EMPTY__\r\n
```

**Parameters**: `<n>` = Position (1, 2, or 3)

**STM Actions**:
- Parse position from command
- Validate: 1 ≤ n ≤ 3
- Check if `loaded_strings[n-1][0] != '\0'`
- If exists: Send code, LED state = FOUND_CODE
- If empty: Send "EMPTY__", LED state = NOT_FOUND

**Timing**: ~125ms average (exists), ~112ms (empty)

---

#### 3. Code (Storage)
**Purpose**: Store or update code in specified slot

```
# Success
PC  → STM: Code SecretPass456 1\r\n
STM → PC:  Saved code!\r\n

# Invalid position
PC  → STM: Code MyCode 0\r\n
STM → PC:  ERROR: Invalid position\r\n

# Invalid format
PC  → STM: Code OnlyOneParam\r\n
STM → PC:  ERROR: Invalid format\r\n
```

**Parameters**:
- `<code_string>`: Code to store (max 49 chars, no spaces)
- `<n>`: Position (1, 2, or 3)

**STM Actions**:
- Parse: `sscanf(Msg + 5, "%49s %d", code, &pos)`
- Validate position: 1 ≤ n ≤ 3
- Store: `strncpy(loaded_strings[n-1], code, 49)`
- Null-terminate: `loaded_strings[n-1][49] = '\0'`
- Update LCD: "Code Saved" / [code]
- LED state = FOUND_CODE

**Security**: `%49s` prevents buffer overflow

**Timing**: ~235ms average

---

#### 4. DISCONNECT
**Purpose**: Close connection gracefully

```
PC  → STM: DISCONNECT\r\n
STM → PC:  GoodBye\r\n
```

**STM Actions**:
- Update LCD: "Disconnected"
- Send "GoodBye" response
- Delay 5 seconds (display message)
- Reset: `waiting_of_connection = true`
- LED state = WAITING
- Update LCD: "Waiting for PC..."

**Note**: Codes remain in memory

**Timing**: ~158ms average

---

#### 5. GET_STRINGS (Bulk Retrieval)
**Purpose**: Retrieve all codes in single operation

```
PC  → STM: GET_STRINGS\r\n
STM → PC:  AdminPass123\r\n
STM → PC:  \r\n
STM → PC:  GuestCode789\r\n
STM → PC:  END_OF_STRINGS\r\n
```

**Note**: Empty slots send blank line, terminated with marker

---

#### 6. UP (Health Check)
**Purpose**: Verify STM32 responsiveness

```
PC  → STM: UP\r\n
STM → PC:  YES\r\n
```

**Note**: Simple keepalive, no state changes

---

#### 7. WR (LCD Write)
**Purpose**: Write custom text to LCD

```
PC  → STM: WR Hello World;Testing LCD\r\n
STM → PC:  DID\r\n
```

**Parameters**: Two lines separated by `;`, max 16 chars each

---

#### 8. BTNn (Button Event)
**Purpose**: Notify PC of button press

```
# Unsolicited event from STM32
STM → PC: BTN0\r\n
STM → PC: BTN2\r\n
```

**Note**: Asynchronous, no PC response expected

---

### Complete Example Session

```
=== Connection ===
PC:  CONNECT\r\n
STM: CONNECTED\r\n
     [LCD: "Connected", LEDs: Pulse]

=== Store Codes ===
PC:  Code AdminPass123 1\r\n
STM: Saved code!\r\n
     [LCD: "Code Saved" / "AdminPass123"]

PC:  Code UserSecret456 2\r\n
STM: Saved code!\r\n

=== Retrieve Code ===
PC:  GET_CODE 1\r\n
STM: AdminPass123\r\n
     [LEDs: Steady center]

=== Check Empty ===
PC:  GET_CODE 3\r\n
STM: EMPTY__\r\n
     [LEDs: Sweeping]

=== Disconnect ===
PC:  DISCONNECT\r\n
STM: GoodBye\r\n
     [LCD: "Disconnected", 5s delay]
     [LCD: "Waiting for PC..."]
```

---

## 🐛 Troubleshooting

### Connection Issues

#### Problem: "Device Not Found" error

**Possible Causes & Solutions**:

1. **Wrong COM port configured**
   ```bash
   # Windows: Check Device Manager
   devmgmt.msc
   # Look under "Ports (COM & LPT)"
   
   # Linux: Check serial devices
   ls -l /dev/ttyUSB* /dev/ttyACM*
   
   # Update HomePage.py with correct port
   SERIAL_PORT = 'COM6'  # Or your port
   ```

2. **STM32USB2UART not connected**
   - Verify both USB cables connected
   - Check STM32USB2UART seated properly on board
   - Micro-USB cable connected to STM32USB2UART

3. **Driver issues (Windows)**
   ```bash
   # Install CH340/CH341 drivers if needed
   # Download from: http://www.wch-ic.com/downloads/CH341SER_ZIP.html
   ```

4. **Permission issues (Linux)**
   ```bash
   # Add user to dialout group
   sudo usermod -a -G dialout $USER
   # Logout and login again