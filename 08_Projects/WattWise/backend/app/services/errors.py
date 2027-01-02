"""Failures a service reports. core/errors.py turns them into HTTP responses."""


class NotFound(Exception):
    """The requested record does not exist."""


class Unavailable(Exception):
    """A dependency, such as the model, cannot be used right now."""


class RegistrationError(Exception):
    """A training run cannot be registered."""
