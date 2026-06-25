"""Panel-related exceptions."""


class PanelHeightBudgetExceeded(Exception):
    """Panel heights sum above the side span; build should stop after warning."""
