import sys
from PyQt5.QtWidgets import QApplication
from views.login_window import LoginWindow
from database import engine
from models import Base

if __name__ == "__main__":
    Base.metadata.create_all(engine)
    app = QApplication(sys.argv)
    win = LoginWindow()
    win.show()
    sys.exit(app.exec_())
