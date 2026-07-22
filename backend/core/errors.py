class JustHireUsError(Exception):
    """Base class for domain-level errors."""


class LeadNotFoundError(JustHireUsError):
    pass


class ProfileNotFoundError(JustHireUsError):
    pass


class IngestionError(JustHireUsError):
    pass


class ScoringError(JustHireUsError):
    pass


class GenerationError(JustHireUsError):
    pass


class DiscoveryError(JustHireUsError):
    pass


class ConfigurationError(JustHireUsError):
    pass

