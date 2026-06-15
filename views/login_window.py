from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from controllers.auth_controller import authenticate_user

class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("MyStudyTime - Вход")
        self.setFixedSize(400, 300)
        self.center()
        layout = QVBoxLayout()
        self.email = QLineEdit()
        self.email.setPlaceholderText("Email")
        self.pwd = QLineEdit()
        self.pwd.setPlaceholderText("Пароль")
        self.pwd.setEchoMode(QLineEdit.Password)
        self.role = QComboBox()
        self.role.addItems(["студент", "преподаватель", "родитель"])
        btn_login = QPushButton("Войти")
        btn_login.clicked.connect(self.handle_login)
        btn_reg = QPushButton("Регистрация")
        btn_reg.clicked.connect(self.open_register)
        layout.addWidget(self.email)
        layout.addWidget(self.pwd)
        layout.addWidget(self.role)
        layout.addWidget(btn_login)
        layout.addWidget(btn_reg)
        self.setLayout(layout)

    def center(self):
        qr = self.frameGeometry()
        cp = QApplication.primaryScreen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def handle_login(self):
        email = self.email.text().strip()
        pwd = self.pwd.text()
        role_map = {"студент": "student", "преподаватель": "teacher", "родитель": "parent"}
        role = role_map[self.role.currentText()]
        user = authenticate_user(email, pwd, role)
        if user:
            from views.main_window import MainWindow
            self.main = MainWindow(user)
            self.main.show()
            self.close()
        else:
            QMessageBox.warning(self, "Ошибка", "Неверные данные")

    def open_register(self):
        from views.register_window import RegisterWindow
        self.reg = RegisterWindow()
        self.reg.show()
        self.close()
