import json
from pathlib import Path
import socket
import sys
import time
from evdev import UInput, ecodes as e
from PyQt6.QtCore import QObject, QThread, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

CHAR_TO_KEY = {
    "a": e.KEY_A, "b": e.KEY_B, "c": e.KEY_C, "d": e.KEY_D, "e": e.KEY_E,
    "f": e.KEY_F, "g": e.KEY_G, "h": e.KEY_H, "ı": e.KEY_RIGHTBRACE, "i": e.KEY_I,
    "j": e.KEY_J, "k": e.KEY_K, "l": e.KEY_L, "m": e.KEY_M, "n": e.KEY_N,
    "o": e.KEY_O, "p": e.KEY_P, "q": e.KEY_Q, "r": e.KEY_R, "s": e.KEY_S,
    "t": e.KEY_T, "u": e.KEY_U, "v": e.KEY_V, "w": e.KEY_W, "x": e.KEY_X,
    "y": e.KEY_Y, "z": e.KEY_Z,
    "ç": e.KEY_DOT, "ğ": e.KEY_LEFTBRACE, "ö": e.KEY_COMMA, "ş": e.KEY_SEMICOLON,
    "ü": e.KEY_RIGHTBRACE,
    "1": e.KEY_1, "2": e.KEY_2, "3": e.KEY_3, "4": e.KEY_4, "5": e.KEY_5,
    "6": e.KEY_6, "7": e.KEY_7, "8": e.KEY_8, "9": e.KEY_9, "0": e.KEY_0,
    " ": e.KEY_SPACE,
    "\n": e.KEY_ENTER,
    "-": e.KEY_MINUS,
    "=": e.KEY_EQUAL,
    "[": e.KEY_LEFTBRACE,
    "]": e.KEY_RIGHTBRACE,
    ";": e.KEY_SEMICOLON,
    "'": e.KEY_APOSTROPHE,
    "`": e.KEY_GRAVE,
    "\\": e.KEY_BACKSLASH,
    ".": e.KEY_DOT,
    "/": e.KEY_SLASH,
}

SHIFT_CHAR_TO_KEY = {
    ",": e.KEY_SLASH,
    "Ç": e.KEY_DOT, "Ğ": e.KEY_LEFTBRACE, "İ": e.KEY_APOSTROPHE,
    "Ö": e.KEY_COMMA, "Ş": e.KEY_SEMICOLON, "Ü": e.KEY_RIGHTBRACE,
    "!": e.KEY_1, "@": e.KEY_2, "#": e.KEY_3, "$": e.KEY_4, "%": e.KEY_5,
    "^": e.KEY_6, "&": e.KEY_7, "*": e.KEY_8, "(": e.KEY_9, ")": e.KEY_0,
    "_": e.KEY_MINUS, "+": e.KEY_EQUAL, "{": e.KEY_LEFTBRACE, "}": e.KEY_RIGHTBRACE,
    ":": e.KEY_SEMICOLON, '"': e.KEY_APOSTROPHE, "~": e.KEY_GRAVE, "|": e.KEY_BACKSLASH,
    "<": e.KEY_COMMA, ">": e.KEY_DOT, "?": e.KEY_SLASH,
}

SPECIAL_KEYS = {
    "DELETE": e.KEY_DELETE,
    "BACKSPACE": e.KEY_BACKSPACE,
    "ENTER": e.KEY_ENTER,
    "SPACE": e.KEY_SPACE,
    "F1": e.KEY_F1, "F2": e.KEY_F2, "F3": e.KEY_F3, "F4": e.KEY_F4,
    "F5": e.KEY_F5, "F6": e.KEY_F6, "F7": e.KEY_F7, "F8": e.KEY_F8,
    "F9": e.KEY_F9, "F10": e.KEY_F10, "F11": e.KEY_F11, "F12": e.KEY_F12,
}


def resource_path(relative_path: str) -> str:
    base_path = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return str(Path(base_path) / relative_path)


def load_app_icon() -> QIcon:
    icon_file = Path(resource_path("assets/icon.png"))
    if icon_file.is_file():
        return QIcon(str(icon_file))
    return QIcon()


def create_virtual_input() -> UInput:
    keys = [
        e.BTN_LEFT, e.BTN_RIGHT, e.BTN_MIDDLE,
        e.KEY_LEFTSHIFT, e.KEY_ENTER, e.KEY_SPACE, e.KEY_BACKSPACE,
    ]
    keys.extend(CHAR_TO_KEY.values())
    keys.extend(SHIFT_CHAR_TO_KEY.values())
    keys.extend(SPECIAL_KEYS.values())
    return UInput(
        {
            e.EV_REL: [e.REL_X, e.REL_Y, e.REL_WHEEL],
            e.EV_KEY: sorted(set(keys)),
        },
        name="KuvixRemote Host",
    )


def uinput_move(ui: UInput, dx: int, dy: int) -> None:
    if dx != 0:
        ui.write(e.EV_REL, e.REL_X, dx)
    if dy != 0:
        ui.write(e.EV_REL, e.REL_Y, dy)
    if dx != 0 or dy != 0:
        ui.syn()


def uinput_click(ui: UInput, button: str) -> None:
    btn_map = {
        "left": e.BTN_LEFT,
        "right": e.BTN_RIGHT,
        "middle": e.BTN_MIDDLE,
    }
    code = btn_map.get(button, e.BTN_LEFT)
    ui.write(e.EV_KEY, code, 1)
    ui.syn()
    ui.write(e.EV_KEY, code, 0)
    ui.syn()


def uinput_button_state(ui: UInput, button: str, is_down: bool) -> None:
    btn_map = {
        "left": e.BTN_LEFT,
        "right": e.BTN_RIGHT,
        "middle": e.BTN_MIDDLE,
    }
    code = btn_map.get(button, e.BTN_LEFT)
    ui.write(e.EV_KEY, code, 1 if is_down else 0)
    ui.syn()


def uinput_scroll(ui: UInput, dy: int) -> None:
    if dy != 0:
        ui.write(e.EV_REL, e.REL_WHEEL, dy)
        ui.syn()


def uinput_backspace(ui: UInput) -> None:
    ui.write(e.EV_KEY, e.KEY_BACKSPACE, 1)
    ui.syn()
    ui.write(e.EV_KEY, e.KEY_BACKSPACE, 0)
    ui.syn()


def uinput_special_key(ui: UInput, key_name: str) -> None:
    code = SPECIAL_KEYS.get(key_name.upper())
    if code is not None:
        ui.write(e.EV_KEY, code, 1)
        ui.syn()
        ui.write(e.EV_KEY, code, 0)
        ui.syn()


def uinput_type_text(ui: UInput, text: str) -> None:
    for ch in text:
        if ch in SHIFT_CHAR_TO_KEY:
            keycode = SHIFT_CHAR_TO_KEY[ch]
            ui.write(e.EV_KEY, e.KEY_LEFTSHIFT, 1)
            ui.write(e.EV_KEY, keycode, 1)
            ui.syn()
            ui.write(e.EV_KEY, keycode, 0)
            ui.write(e.EV_KEY, e.KEY_LEFTSHIFT, 0)
            ui.syn()
        elif ch.isupper():
            keycode = CHAR_TO_KEY.get(ch.lower())
            if keycode is not None:
                ui.write(e.EV_KEY, e.KEY_LEFTSHIFT, 1)
                ui.write(e.EV_KEY, keycode, 1)
                ui.syn()
                ui.write(e.EV_KEY, keycode, 0)
                ui.write(e.EV_KEY, e.KEY_LEFTSHIFT, 0)
                ui.syn()
        else:
            keycode = CHAR_TO_KEY.get(ch) or CHAR_TO_KEY.get(ch.lower())
            if keycode is not None:
                ui.write(e.EV_KEY, keycode, 1)
                ui.syn()
                ui.write(e.EV_KEY, keycode, 0)
                ui.syn()


def get_local_ips() -> list[str]:
    ips: list[str] = []
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127.") and ip not in ips:
                ips.append(ip)
    except OSError:
        pass

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            primary_ip = s.getsockname()[0]
            if not primary_ip.startswith("127.") and primary_ip not in ips:
                ips.insert(0, primary_ip)
    except OSError:
        pass

    return ips or ["127.0.0.1"]


class UdpServerWorker(QObject):
    status_changed = pyqtSignal(str, bool)
    log_event = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, host: str, port: int):
        super().__init__()
        self.host = host
        self.port = port
        self._running = True
        self._sock: socket.socket | None = None
        self._ui: UInput | None = None
        self._last_client: tuple[str, int] | None = None
        self._last_seen = 0.0

    def stop(self) -> None:
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass

    def run(self) -> None:
        try:
            self._ui = create_virtual_input()
        except Exception as exc:
            self.error_occurred.emit(f"uinput açılamadı (/dev/uinput yetkisi?): {exc}")
            self.status_changed.emit("Durum: Bağlı değil (uinput hatası)", False)
            return

        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.settimeout(0.5)
            sock.bind((self.host, self.port))
            self._sock = sock
        except OSError as exc:
            self.error_occurred.emit(f"Port açılamadı: {exc}")
            self.status_changed.emit("Durum: Bağlı değil (Port hatası)", False)
            self._cleanup_ui()
            return

        self.status_changed.emit(f"Durum: Dinleniyor (Port {self.port}) • İstemci bekleniyor", False)
        self.log_event.emit(f"UDP {self.host}:{self.port} üzerinde dinleme başladı.")

        while self._running:
            try:
                raw, addr = sock.recvfrom(4096)
            except TimeoutError:
                if self._last_client and (time.monotonic() - self._last_seen) > 15.0:
                    self._last_client = None
                    self.status_changed.emit(
                        f"Durum: Bağlı değil (Port {self.port} dinleniyor)", False
                    )
                continue
            except OSError:
                break

            try:
                payload = json.loads(raw.decode("utf-8"))
                msg_type = payload.get("type", "")
                self._last_client = addr
                self._last_seen = time.monotonic()

                if msg_type == "ping":
                    pong = json.dumps({"type": "pong"}).encode("utf-8")
                    sock.sendto(pong, addr)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]}:{addr[1]})", True)
                    self.log_event.emit(f"PING <- {addr[0]}:{addr[1]} | PONG gönderildi")
                elif msg_type == "move":
                    dx = int(payload.get("dx", 0))
                    dy = int(payload.get("dy", 0))
                    if self._ui is not None:
                        uinput_move(self._ui, dx, dy)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"MOVE dx={dx}, dy={dy}")
                elif msg_type == "click":
                    btn_name = payload.get("button", "left")
                    if self._ui is not None:
                        uinput_click(self._ui, btn_name)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"CLICK button={btn_name}")
                elif msg_type == "mouse_down":
                    btn_name = payload.get("button", "left")
                    if self._ui is not None:
                        uinput_button_state(self._ui, btn_name, True)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"MOUSE_DOWN button={btn_name}")
                elif msg_type == "mouse_up":
                    btn_name = payload.get("button", "left")
                    if self._ui is not None:
                        uinput_button_state(self._ui, btn_name, False)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"MOUSE_UP button={btn_name}")
                elif msg_type == "scroll":
                    dy = int(payload.get("dy", 0))
                    if self._ui is not None:
                        uinput_scroll(self._ui, dy)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"SCROLL dy={dy}")
                elif msg_type == "backspace":
                    if self._ui is not None:
                        uinput_backspace(self._ui)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit("BACKSPACE")
                elif msg_type == "special_key":
                    key_name = str(payload.get("key", ""))
                    if key_name and self._ui is not None:
                        uinput_special_key(self._ui, key_name)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"KEY {key_name}")
                elif msg_type == "text":
                    text_val = str(payload.get("value", ""))
                    if text_val and self._ui is not None:
                        uinput_type_text(self._ui, text_val)
                    self.status_changed.emit(f"Durum: Bağlı ({addr[0]})", True)
                    self.log_event.emit(f"TEXT len={len(text_val)}")
                else:
                    self.log_event.emit(f"Bilinmeyen paket: {payload}")
            except Exception as exc:
                self.error_occurred.emit(f"Paket işleme hatası: {exc}")

        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
        self._cleanup_ui()
        self.status_changed.emit("Durum: Bağlı değil (Durduruldu)", False)
        self.log_event.emit("UDP dinleyici durduruldu.")

    def _cleanup_ui(self) -> None:
        if self._ui is not None:
            try:
                self._ui.close()
            except Exception:
                pass
            self._ui = None


class RemoteHostWindow(QMainWindow):
    def __init__(self, app_icon: QIcon | None = None):
        super().__init__()
        self.setWindowTitle("KuvixRemote Host")
        self.resize(460, 250)
        if app_icon and not app_icon.isNull():
            self.setWindowIcon(app_icon)

        self._thread: QThread | None = None
        self._worker: UdpServerWorker | None = None

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        local_ips = ", ".join(get_local_ips())
        lbl_ips = QLabel(f"Yerel IP Adreslerin: {local_ips}")
        lbl_ips.setStyleSheet("font-weight: bold; color: #2563EB;")
        layout.addWidget(lbl_ips)

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Port:"))
        self.spin_port = QSpinBox()
        self.spin_port.setRange(1024, 65535)
        self.spin_port.setValue(45454)
        top_row.addWidget(self.spin_port)

        self.btn_toggle = QPushButton("Dinlemeyi Durdur")
        self.btn_toggle.clicked.connect(self.toggle_server)
        top_row.addWidget(self.btn_toggle)
        layout.addLayout(top_row)

        status_row = QHBoxLayout()
        self.lbl_status = QLabel("Durum: Bağlı değil")
        self.lbl_status.setStyleSheet("color: #DC2626; font-weight: bold;")
        status_row.addWidget(self.lbl_status)

        self.btn_reset_status = QPushButton("Bağlantıyı Sıfırla")
        self.btn_reset_status.clicked.connect(self.reset_client_status)
        status_row.addWidget(self.btn_reset_status)
        layout.addLayout(status_row)

        self.txt_last_event = QLineEdit()
        self.txt_last_event.setReadOnly(True)
        self.txt_last_event.setPlaceholderText("Son olay burada görünür...")
        layout.addWidget(self.txt_last_event)

        self.start_server()

    def toggle_server(self) -> None:
        if self._thread is not None and self._thread.isRunning():
            self.stop_server()
        else:
            self.start_server()

    def start_server(self) -> None:
        self.stop_server()
        port = int(self.spin_port.value())

        thread = QThread(self)
        worker = UdpServerWorker("0.0.0.0", port)
        worker.moveToThread(thread)

        thread.started.connect(worker.run)
        worker.status_changed.connect(self.on_status_changed)
        worker.log_event.connect(self.on_log_event)
        worker.error_occurred.connect(self.on_error)
        thread.finished.connect(worker.deleteLater)

        self._thread = thread
        self._worker = worker
        self.btn_toggle.setText("Dinlemeyi Durdur")
        thread.start()

    def stop_server(self) -> None:
        if self._worker is not None:
            self._worker.stop()
        if self._thread is not None:
            self._thread.quit()
            self._thread.wait(2000)
            self._thread = None
            self._worker = None
        self.btn_toggle.setText("Dinlemeyi Başlat")

    def reset_client_status(self) -> None:
        self.on_status_changed("Durum: Bağlı değil (Sıfırlandı)", False)

    def on_status_changed(self, text: str, connected: bool) -> None:
        self.lbl_status.setText(text)
        color = "#16A34A" if connected else "#DC2626"
        self.lbl_status.setStyleSheet(f"color: {color}; font-weight: bold;")

    def on_log_event(self, text: str) -> None:
        self.txt_last_event.setText(text)

    def on_error(self, text: str) -> None:
        self.txt_last_event.setText(text)

    def closeEvent(self, event) -> None:
        self.stop_server()
        super().closeEvent(event)


def main() -> None:
    app = QApplication(sys.argv)
    app_icon = load_app_icon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)
    win = RemoteHostWindow(app_icon)
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()