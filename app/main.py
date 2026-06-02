import sys
import os
import sounddevice as sd
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QComboBox, QPushButton, QPlainTextEdit, QSystemTrayIcon,
    QMenu, QLineEdit,
)
from PyQt6.QtCore import QThread
from PyQt6.QtGui import QIcon, QAction, QIntValidator

from app.audio_worker import AudioWorker, find_blackhole_device
from app.config import (
    BLOCK_SIZE, MAX_BUFFER_SIZE, BACK_OFFSET, BLACKHOLE_DEVICE_NAME,
)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MusicMute")
        self.resize(500, 400)

        self.is_service_active = False

        # Create worker first (init_ui references it for device detection)
        self.worker_thread = QThread()
        self.worker = AudioWorker()
        self.worker.moveToThread(self.worker_thread)
        self.worker_thread.started.connect(self.worker.load_model)

        # Connect signals
        self.worker.log_signal.connect(self.log_to_console)
        self.worker.timing_signal.connect(self.update_timing)
        self.worker.model_loaded.connect(self.on_model_loaded)

        self.init_ui()
        self.setup_tray()

        # Start worker thread after UI is ready
        self.worker_thread.start()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # Input device info
        bh_idx, bh_name = find_blackhole_device()
        if bh_idx is not None:
            layout.addWidget(QLabel(f"<b>Input Device:</b> {bh_name}"))
            self.worker.input_device_idx = bh_idx
        else:
            layout.addWidget(QLabel(
                f"<b>Input Device:</b> <span style='color:red;'>"
                f"'{BLACKHOLE_DEVICE_NAME}' not found — "
                f"install with: brew install blackhole-2ch</span>"
            ))

        # Output device selection
        layout.addWidget(QLabel("Output Device:"))
        self.output_dropdown = QComboBox()
        self.populate_devices()
        layout.addWidget(self.output_dropdown)

        # Config parameters
        params_layout = QHBoxLayout()
        self.edit_block = self._create_input_field("Block Size", str(BLOCK_SIZE), params_layout)
        self.edit_buf = self._create_input_field("Max Buffer", str(MAX_BUFFER_SIZE), params_layout)
        self.edit_back = self._create_input_field("Back Offset", str(BACK_OFFSET), params_layout)
        layout.addLayout(params_layout)

        # Timing display
        self.lbl_processing = QLabel("Processing: -- ms")
        self.lbl_block = QLabel("Block time: -- ms")
        self.lbl_rtf = QLabel("RT factor: --")
        layout.addWidget(self.lbl_processing)
        layout.addWidget(self.lbl_block)
        layout.addWidget(self.lbl_rtf)

        # Start/Stop button
        self.btn_toggle = QPushButton("Start Service")
        self.btn_toggle.setEnabled(False)
        self.btn_toggle.clicked.connect(self.toggle_service)
        self.btn_toggle.setStyleSheet(
            "background-color: #808080; color: white; font-weight: bold; padding: 10px;"
        )
        layout.addWidget(self.btn_toggle)

        # Log toggle
        self.btn_logs = QPushButton("Show/Hide Logs")
        self.btn_logs.clicked.connect(self.toggle_logs)
        layout.addWidget(self.btn_logs)

        # Log console
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setVisible(False)
        layout.addWidget(self.console)

    def _create_input_field(self, label_text, default_val, parent_layout):
        """Create a labeled integer input field."""
        v_layout = QVBoxLayout()
        v_layout.addWidget(QLabel(label_text))
        line_edit = QLineEdit()
        line_edit.setText(default_val)
        line_edit.setValidator(QIntValidator(0, 1000000))
        v_layout.addWidget(line_edit)
        parent_layout.addLayout(v_layout)
        return line_edit

    def populate_devices(self):
        """List available audio output devices."""
        devices = sd.query_devices()
        for i, d in enumerate(devices):
            if d['max_output_channels'] > 0:
                self.output_dropdown.addItem(f"{d['name']} ({d['hostapi']})", i)

    def toggle_service(self):
        """Start or stop the audio processing service."""
        if not self.is_service_active:
            # Sync config to worker
            self.worker.block_size = int(self.edit_block.text())
            self.worker.max_buffer_size = int(self.edit_buf.text())
            self.worker.back = int(self.edit_back.text())
            self.worker.output_device_idx = self.output_dropdown.currentData()
            self.worker.start_stream()

            if self.worker.is_running:
                self.btn_toggle.setText("Stop Service")
                self.btn_toggle.setStyleSheet(
                    "background-color: #e74c3c; color: white; font-weight: bold; padding: 10px;"
                )
                self.is_service_active = True
        else:
            self.worker.stop_stream()
            self.btn_toggle.setText("Start Service")
            self.btn_toggle.setStyleSheet(
                "background-color: #2ecc71; color: white; font-weight: bold; padding: 10px;"
            )
            self.is_service_active = False

    def toggle_logs(self):
        self.console.setVisible(not self.console.isVisible())

    def log_to_console(self, text):
        self.console.appendPlainText(text)

    # ----- Tray -----
    def setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = self.resource_path('assets/tray_icon.png')
        icon = QIcon(icon_path)
        icon.setIsMask(True)  # Template image for dark/light mode
        self.tray_icon.setIcon(icon)

        tray_menu = QMenu()
        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self.showNormal)
        quit_action = QAction("Exit", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        self.tray_icon.activated.connect(self.on_tray_icon_activated)

    def on_model_loaded(self):
        self.btn_toggle.setEnabled(True)
        self.btn_toggle.setStyleSheet(
            "background-color: #2ecc71; color: white; font-weight: bold; padding: 10px;"
        )

    def update_timing(self, processing_ms, block_ms):
        self.lbl_processing.setText(f"Processing: {processing_ms:.1f} ms")
        self.lbl_block.setText(f"Block time: {block_ms:.1f} ms")
        rtf = processing_ms / block_ms if block_ms > 0 else 0
        self.lbl_rtf.setText(f"RT factor: {rtf:.2f}")

    def resource_path(self, relative_path):
        """Get absolute path, works for dev and for PyInstaller."""
        try:
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)

    def on_tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            if self.isVisible():
                self.hide()
            else:
                self.showNormal()

    def closeEvent(self, event):
        """Minimize to tray instead of closing."""
        if self.tray_icon.isVisible():
            self.hide()
            event.ignore()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # Keep running in tray
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
