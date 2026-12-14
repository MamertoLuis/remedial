"""Portfolio-level query helpers shared by reports and metrics.

Kept as one place so a cross-cutting portfolio rule cannot drift between the
screens that consume it.
"""

from ..constants import ROPA_STATUS_CODE


def exclude_ropa(queryset):
    """Exclude ROPA-designated accounts from a ``LoanAccount`` queryset.

    A ROPA account is a property the bank already acquired, so it is outside
    the loan collection book even though its delinquency snapshot still records
    the schedule it had. See ``specs/portfolio-metrics/spec.md``.
    """
    return queryset.exclude(source_status_code=ROPA_STATUS_CODE)
