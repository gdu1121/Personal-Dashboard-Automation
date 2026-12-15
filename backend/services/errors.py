class IntegrationError(Exception):
    def __init__(self, service, message, status_code=502):
        super().__init__(message)
        self.service = service
        self.status_code = status_code
