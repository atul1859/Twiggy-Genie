class CommerceError(Exception):
    """A rule was broken. `code` is stable for clients, `message` is safe to show."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
