"""Application-specific errors."""


class ResumeOptimizerError(Exception):
    """Base error for the resume optimizer."""


class FileValidationError(ResumeOptimizerError):
    """Raised when an uploaded resume file is invalid."""


class ExtractionError(ResumeOptimizerError):
    """Raised when resume text cannot be extracted."""


class ConfigurationError(ResumeOptimizerError):
    """Raised when required configuration is missing."""


class AIResponseError(ResumeOptimizerError):
    """Raised when the OpenAI response is missing, refused, or invalid."""


class FactualAccuracyError(ResumeOptimizerError):
    """Raised when optimized content cannot be reconciled with the original resume."""
