class AuthService:
    def __init__(self):
        self.valid_username = "user"
        self.valid_password = "pass"

    def authenticate(self, username, password):
        return username == self.valid_username and password == self.valid_password
