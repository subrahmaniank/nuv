"""Custom error types for nuv."""


class NuvError(Exception):
    exit_code = 1

    def __init__(self, message: str, exit_code: int = 1):
        super().__init__(message)
        self.exit_code = exit_code


class ProjectNotFoundError(NuvError):
    pass


class VenvError(NuvError):
    pass


class PipError(NuvError):
    pass


class NetworkError(NuvError):
    pass


class ConfigError(NuvError):
    pass
