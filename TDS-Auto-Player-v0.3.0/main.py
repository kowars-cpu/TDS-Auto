import sys, json, sqlite3, uuid
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QListWidget, QStackedWidget, QTableWidget, QTableWidgetItem,
    QLineEdit, QComboBox, QMessageBox, QTextEdit, QSpinBox, QDoubleSpinBox,
    QFormLayout, QGroupBox
)
from modules.database import Database
from modules.simulator import simulate_strategy
from modules.maps_data import BUILTIN_MAPS

APP_DIR = Path.home() / "AppData" / "Local" / "TDSAutoPlayer"
APP_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = APP_DIR / "tds_auto.db"

STYLE = """
QWidget { background:#17151f; color:#eeeaf7; font-family:Segoe UI; font-size:10pt; }
QListWidget { background:#211d2b; border:0; padding:8px; }
QListWidget::item { padding:12px; border-radius:7px; }
QListWidget::item:selected { background:#6846a5; }
QPushButton { background:#6846a5; border:0; border-radius:7px; padding:9px 14px; }
QPushButton:hover { background:#805bc2; }
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QTextEdit, QTableWidget {
 background:#24202f; border:1px solid #393247; border-radius:5px; padding:6px;
}
QHeaderView::section { background:#30283e; padding:6px; border:0; }
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db = Database(DB_PATH, BUILTIN_MAPS)
        self.setWindowTitle("TDS Auto Player v0.3.0")
        self.resize(1120, 720)
        base = QWidget(); layout = QHBoxLayout(base)
        self.nav = QListWidget()
        self.nav.addItems(["Dashboard", "Strategy Builder", "Loadout Manager", "Map Database", "Strategy Tester", "Statistics", "Notifications", "Settings"])
        self.stack = QStackedWidget()
        for builder in [self.dashboard, self.strategy_page, self.loadout_page, self.maps_page,
                        self.tester_page, self.stats_page, self.notifications_page, self.settings_page]:
            self.stack.addWidget(builder())
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.nav.setCurrentRow(0)
        layout.addWidget(self.nav, 1); layout.addWidget(self.stack, 4)
        self.setCentralWidget(base)

    def page(self, title, subtitle=""):
        w=QWidget(); l=QVBoxLayout(w); h=QLabel(title); h.setStyleSheet("font-size:22pt;font-weight:700;color:#c7a6ff")
        l.addWidget(h)
        if subtitle: l.addWidget(QLabel(subtitle))
        return w,l

    def dashboard(self):
        w,l=self.page("Dashboard","Локальный центр стратегий и анализа.")
        for name, count in [("Стратегии", self.db.count("strategies")),("Наборы башен",self.db.count("loadouts")),("Карты",self.db.count("maps")),("Тесты",self.db.count("tests"))]:
            l.addWidget(QLabel(f"{name}: {count}"))
        l.addWidget(QLabel("Подсказка: начни с создания набора башен, затем собери стратегию и проверь её в симуляторе."))
        return w

    def strategy_page(self):
        w,l=self.page("Strategy Builder","Планировщик действий по волнам. Это редактор плана, а не управление Roblox.")
        self.strategy_name=QLineEdit(); self.strategy_name.setPlaceholderText("Название стратегии")
        self.strategy_map=QComboBox()
        self.strategy_map.addItems([m["name"] for m in BUILTIN_MAPS])
        l.addWidget(self.strategy_name); l.addWidget(self.strategy_map)
        self.actions=QTableWidget(0,5); self.actions.setHorizontalHeaderLabels(["Волна","Действие","Башня","Цель/уровень","Заметка"])
        l.addWidget(self.actions)
        row=QHBoxLayout()
        self.wave=QSpinBox(); self.wave.setRange(1,100); self.tower=QLineEdit(); self.tower.setPlaceholderText("Например: Scout")
        self.action=QComboBox(); self.action.addItems(["Place","Upgrade","Sell","Wait"])
        self.target=QLineEdit(); self.target.setPlaceholderText("Например: 2")
        add=QPushButton("Добавить действие"); add.clicked.connect(self.add_action)
        row.addWidget(QLabel("Волна")); row.addWidget(self.wave); row.addWidget(self.action); row.addWidget(self.tower); row.addWidget(self.target); row.addWidget(add)
        l.addLayout(row)
        save=QPushButton("Сохранить стратегию"); save.clicked.connect(self.save_strategy); l.addWidget(save)
        return w

    def add_action(self):
        r=self.actions.rowCount(); self.actions.insertRow(r)
        vals=[str(self.wave.value()),self.action.currentText(),self.tower.text() or "—",self.target.text(),""] 
        for c,v in enumerate(vals): self.actions.setItem(r,c,QTableWidgetItem(v))

    def save_strategy(self):
        name=self.strategy_name.text().strip()
        if not name: QMessageBox.warning(self,"Нужно название","Введи название стратегии."); return
        actions=[]
        for r in range(self.actions.rowCount()):
            def cell(c): return self.actions.item(r,c).text() if self.actions.item(r,c) else ""
            actions.append({"wave":int(cell(0) or 1),"action":cell(1),"tower":cell(2),"target":cell(3),"note":cell(4)})
        payload={"map":self.strategy_map.currentText(),"actions":actions}
        self.db.save_strategy(name,payload)
        QMessageBox.information(self,"Сохранено","Стратегия сохранена локально.")

    def loadout_page(self):
        w,l=self.page("Loadout Manager","Сохраняй наборы из шести слотов.")
        self.loadout_name=QLineEdit(); self.loadout_name.setPlaceholderText("Название набора"); l.addWidget(self.loadout_name)
        self.slots=[]
        form=QFormLayout()
        for i in range(6):
            e=QLineEdit(); e.setPlaceholderText(f"Башня {i+1}"); self.slots.append(e); form.addRow(f"Слот {i+1}",e)
        l.addLayout(form)
        b=QPushButton("Сохранить набор"); b.clicked.connect(self.save_loadout); l.addWidget(b)
        return w

    def save_loadout(self):
        name=self.loadout_name.text().strip()
        if not name: QMessageBox.warning(self,"Нужно название","Введи название набора."); return
        towers=[e.text().strip() for e in self.slots]
        if len([x for x in towers if x]) != 6: QMessageBox.warning(self,"Заполни слоты","Укажи шесть башен."); return
        self.db.save_loadout(name,towers); QMessageBox.information(self,"Сохранено","Набор сохранён.")

    def maps_page(self):
        w,l=self.page("Map Database","Встроенная база + возможность обновления из JSON-файла.")
        self.map_list=QListWidget()
        for m in self.db.get_maps(): self.map_list.addItem(f'{m["name"]} — {m["difficulty"]} — {m["modes"]}')
        l.addWidget(self.map_list)
        b=QPushButton("Обновить список встроенными картами"); b.clicked.connect(self.refresh_maps); l.addWidget(b)
        return w

    def refresh_maps(self):
        self.db.seed_maps(BUILTIN_MAPS)
        self.map_list.clear()
        for m in self.db.get_maps(): self.map_list.addItem(f'{m["name"]} — {m["difficulty"]} — {m["modes"]}')
        QMessageBox.information(self,"Карты","Встроенная база карт обновлена.")

    def tester_page(self):
        w,l=self.page("Strategy Tester","Подробная проверка плана на упрощённой модели экономики. Не является точной копией баланса игры.")
        self.test_name=QLineEdit(); self.test_name.setPlaceholderText("Название стратегии для теста")
        self.start_cash=QSpinBox(); self.start_cash.setRange(0,100000); self.start_cash.setValue(650)
        self.income=QSpinBox(); self.income.setRange(0,100000); self.income.setValue(250)
        self.result=QTextEdit(); self.result.setReadOnly(True)
        b=QPushButton("Проверить стратегию"); b.clicked.connect(self.run_test)
        l.addWidget(self.test_name); form=QFormLayout(); form.addRow("Стартовый бюджет (условно)",self.start_cash); form.addRow("Доход за волну (условно)",self.income); l.addLayout(form); l.addWidget(b); l.addWidget(self.result)
        return w

    def run_test(self):
        strategy=self.db.get_strategy(self.test_name.text().strip())
        if not strategy: self.result.setPlainText("Стратегия не найдена. Сначала сохрани её в Strategy Builder."); return
        report=simulate_strategy(strategy,self.start_cash.value(),self.income.value())
        self.result.setPlainText(report["text"])
        self.db.add_test(self.test_name.text().strip(),report["ok"],report["warnings"])

    def stats_page(self):
        w,l=self.page("Statistics","Сводка локальных данных.")
        self.stats_label=QLabel(); l.addWidget(self.stats_label)
        b=QPushButton("Обновить статистику"); b.clicked.connect(self.refresh_stats); l.addWidget(b)
        self.refresh_stats(); return w

    def refresh_stats(self):
        self.stats_label.setText(f'Стратегий: {self.db.count("strategies")}\nНаборов: {self.db.count("loadouts")}\nТестов: {self.db.count("tests")}\nОшибки в последних тестах: {self.db.failed_tests()}')

    def notifications_page(self):
        w,l=self.page("Notifications","История событий приложения.")
        self.notices=QListWidget()
        for n in self.db.get_notifications(): self.notices.addItem(n)
        b=QPushButton("Очистить уведомления"); b.clicked.connect(lambda: (self.db.clear_notifications(),self.notices.clear()))
        l.addWidget(self.notices); l.addWidget(b); return w

    def settings_page(self):
        w,l=self.page("Settings","Настройки приложения.")
        l.addWidget(QLabel(f"Файл базы данных:\n{DB_PATH}"))
        l.addWidget(QLabel("Все данные хранятся локально в SQLite. Перед обновлением рекомендуется закрыть приложение и сделать копию tds_auto.db."))
        return w

if __name__ == "__main__":
    app=QApplication(sys.argv); app.setStyleSheet(STYLE)
    win=MainWindow(); win.show(); sys.exit(app.exec())
