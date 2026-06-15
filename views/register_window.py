from PyQt5.QtWidgets import *
from PyQt5.QtCore import Qt
from controllers.auth_controller import register_user

class RegisterWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Регистрация")
        self.setFixedSize(400, 450)
        self.center()
        layout = QVBoxLayout()
        self.fullname = QLineEdit()
        self.fullname.setPlaceholderText("ФИО")
        self.email = QLineEdit()
        self.email.setPlaceholderText("Email")
        self.username = QLineEdit()
        self.username.setPlaceholderText("Логин")
        self.pwd = QLineEdit()
        self.pwd.setPlaceholderText("Пароль (мин. 8)")
        self.pwd.setEchoMode(QLineEdit.Password)
        self.confirm = QLineEdit()
        self.confirm.setPlaceholderText("Подтверждение пароля")
        self.confirm.setEchoMode(QLineEdit.Password)
        self.role = QComboBox()
        self.role.addItems(["студент", "преподаватель", "родитель"])
        self.biorhythm = QComboBox()
        self.biorhythm.addItems(["утренний", "вечерний", "промежуточный"])
        btn_reg = QPushButton("Зарегистрироваться")
        btn_reg.clicked.connect(self.handle_register)
        btn_back = QPushButton("Назад")
        btn_back.clicked.connect(self.back)
        for w in (self.fullname, self.email, self.username, self.pwd, self.confirm, self.role, self.biorhythm):
            layout.addWidget(w)
        layout.addWidget(btn_reg)
        layout.addWidget(btn_back)
        self.setLayout(layout)

    def center(self):
        qr = self.frameGeometry()
        cp = QApplication.primaryScreen().availableGeometry().center()
        qr.moveCenter(cp)
        self.move(qr.topLeft())

    def handle_register(self):
        if not all([self.fullname.text(), self.email.text(), self.username.text(), self.pwd.text(), self.confirm.text()]):
            QMessageBox.warning(self, "Ошибка", "Заполните все поля")
            return
        if self.pwd.text() != self.confirm.text():
            QMessageBox.warning(self, "Ошибка", "Пароли не совпадают")
            return
        if len(self.pwd.text()) < 8:
            QMessageBox.warning(self, "Ошибка", "Пароль не менее 8 символов")
            return
        role_map = {"студент": "student", "преподаватель": "teacher", "родитель": "parent"}
        biorhythm_map = {"утренний": "morning", "вечерний": "evening", "промежуточный": "intermediate"}
        try:
            register_user(
                username=self.username.text(),
                email=self.email.text(),
                password=self.pwd.text(),
                full_name=self.fullname.text(),
                role=role_map[self.role.currentText()],
                biorhythm=biorhythm_map[self.biorhythm.currentText()]
            )
            QMessageBox.information(self, "Успех", "Регистрация прошла успешно")
            self.back()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def back(self):
        from views.login_window import LoginWindow
        self.login = LoginWindow()
        self.login.show()
        self.close()
