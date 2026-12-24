#!/usr/bin/env python3
"""diskclean GUI - PySide6 front end for diskclean.py (GPL-3.0)."""
import sys

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QApplication, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QProgressBar, QPushButton, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

import diskclean as dc

MAX_FILES = 500  # cap the Downloads list so the UI stays responsive


class ScanWorker(QThread):
    """Measures every target in a background thread."""
    done = Signal(object)

    def run(self):
        results = {}
        for key, t in dc.TARGETS.items():
            if t.file_mode:
                files = sorted(dc.scan_files(dc.HOME / "Downloads"),
                               key=lambda x: x[1], reverse=True)
                total = sum(s for _, s, _ in files)
                results[key] = (total, [(p, s) for p, s, _ in files[:MAX_FILES]])
            elif t.command:
                size = (dc.dir_size(t.estimate_path)
                        if t.estimate_path and t.estimate_path.exists() else 0)
                results[key] = (size, [])
            else:
                total = sum(dc.dir_size(p) for p in t.paths if p.exists())
                results[key] = (total, [])
        self.done.emit(results)


class CleanWorker(QThread):
    """Runs the chosen cleanups in the background."""
    done = Signal(list)

    def __init__(self, jobs):
        super().__init__()
        self.jobs = jobs  # list of (Target, selected_files_or_None)

    def run(self):
        log = []
        for t, files in self.jobs:
            try:
                if t.file_mode:
                    for f in files:
                        dc.trash_file(dc.Path(f))
                    log.append(f"{t.name}: moved {len(files)} file(s) to Trash")
                else:
                    dc.clean(t, use_pkexec=True)
                    log.append(f"{t.name}: done")
            except Exception as e:  # keep going if one target fails
                log.append(f"{t.name}: error - {e}")
        self.done.emit(log)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"diskclean - {dc.distro_name()}")
        self.resize(820, 560)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Item", "Size"])
        self.tree.setColumnWidth(0, 540)

        self.scan_btn = QPushButton("Scan")
        self.clean_btn = QPushButton("Clean selected")
        self.clean_btn.setEnabled(False)
        self.status = QLabel("Press Scan to measure your disk.")
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()

        top = QHBoxLayout()
        top.addWidget(self.scan_btn)
        top.addWidget(self.clean_btn)
        top.addStretch()

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(self.tree)
        layout.addWidget(self.progress)
        layout.addWidget(self.status)

        container = QWidget()
        container.setLayout(layout)
        self.setCentralWidget(container)

        self.scan_btn.clicked.connect(self.start_scan)
        self.clean_btn.clicked.connect(self.confirm_clean)
        self.tree.itemChanged.connect(self.update_clean_button)

    # ----- scanning -----
    def set_busy(self, busy: bool):
        self.scan_btn.setEnabled(not busy)
        self.clean_btn.setEnabled(False if busy else self.clean_btn.isEnabled())
        self.progress.setVisible(busy)

    def start_scan(self):
        self.set_busy(True)
        self.status.setText("Scanning...")
        self.worker = ScanWorker()
        self.worker.done.connect(self.populate)
        self.worker.start()

    def populate(self, results):
        self.tree.blockSignals(True)
        self.tree.clear()
        for key, (size, files) in results.items():
            t = dc.TARGETS[key]
            label = t.name + (" (needs admin)" if t.root else "")
            top = QTreeWidgetItem([label, dc.human(size)])
            top.setData(0, Qt.UserRole, key)
            top.setToolTip(0, t.description)
            top.setFlags(top.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsAutoTristate)
            top.setCheckState(0, Qt.Unchecked)
            for path, fsize in files:
                child = QTreeWidgetItem([str(path), dc.human(fsize)])
                child.setFlags(child.flags() | Qt.ItemIsUserCheckable)
                child.setCheckState(0, Qt.Unchecked)
                child.setData(0, Qt.UserRole, str(path))
                top.addChild(child)
            self.tree.addTopLevelItem(top)
        self.tree.blockSignals(False)
        self.tree.expandAll()
        self.set_busy(False)
        self.status.setText("Tick what you want to remove, then press Clean selected.")

    # ----- selection -----
    def gather_jobs(self):
        jobs = []
        for i in range(self.tree.topLevelItemCount()):
            top = self.tree.topLevelItem(i)
            t = dc.TARGETS[top.data(0, Qt.UserRole)]
            if t.file_mode:
                files = [top.child(j).data(0, Qt.UserRole)
                         for j in range(top.childCount())
                         if top.child(j).checkState(0) == Qt.Checked]
                if files:
                    jobs.append((t, files))
            elif top.checkState(0) == Qt.Checked:
                jobs.append((t, None))
        return jobs

    def update_clean_button(self, *_):
        self.clean_btn.setEnabled(bool(self.gather_jobs()))

    def confirm_clean(self):
        jobs = self.gather_jobs()
        if not jobs:
            return
        names = "\n".join(
            f"- {t.name}" + (f" ({len(files)} file(s))" if files is not None else "")
            for t, files in jobs
        )
        needs_root = any(t.root for t, _ in jobs)
        msg = f"This will clean:\n\n{names}\n\nFiles in Downloads are moved to Trash."
        if needs_root:
            msg += "\n\nSome items need admin rights; you will be asked for your password."
        if QMessageBox.question(self, "Confirm cleanup", msg) != QMessageBox.Yes:
            return
        self.set_busy(True)
        self.status.setText("Cleaning...")
        self.cleaner = CleanWorker(jobs)
        self.cleaner.done.connect(self.finish_clean)
        self.cleaner.start()

    def finish_clean(self, log):
        QMessageBox.information(self, "Done", "\n".join(log))
        self.start_scan()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
