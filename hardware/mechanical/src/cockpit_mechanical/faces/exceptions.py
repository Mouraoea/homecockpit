"""Face-related exceptions."""


class FaceHeightBudgetExceeded(Exception):
    """Panel heights sum above the face span; build should stop after warning."""
