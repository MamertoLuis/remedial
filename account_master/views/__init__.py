"""View package: explicit re-exports.

Previously this module star-imported every view module, which hid duplicate
route targets and made an undefined name in a view impossible to detect
statically. The names are listed here so `account_master.views.<name>` keeps
resolving and the linter can see the surface.
"""

from .account import (
    account_detail,
    account_list,
    create_account,
    generate_ecl_provision,
    update_account,
    update_account_status,
)
from .borrower import (
    borrower_detail,
    borrower_list,
    create_borrower,
    delete_borrower,
    update_borrower,
)
from .collection_activity import (
    collection_activity_list,
    create_collection_activity,
    update_collection_activity,
)
from .dashboard import dashboard, portfolio_summary
from .delinquency import (
    create_delinquency_status,
    delinquency_list,
    update_delinquency_status,
)
from .escalation import escalation_ladder_detail, issue_escalation_notice
from .exposure import create_exposure, exposure_list, update_exposure
from .litigation import (
    decide_litigation_entry,
    litigation_entry_queue,
    raise_litigation_entry,
    source_litigation_queue,
)
from .remedial_strategy import (
    approval_queue,
    create_remedial_strategy,
    remedial_strategy_detail,
    update_remedial_strategy,
)
from .search import SearchView, search

__all__ = [
    "SearchView",
    "account_detail",
    "account_list",
    "approval_queue",
    "borrower_detail",
    "borrower_list",
    "collection_activity_list",
    "create_account",
    "create_borrower",
    "create_collection_activity",
    "create_delinquency_status",
    "create_exposure",
    "create_remedial_strategy",
    "dashboard",
    "decide_litigation_entry",
    "delete_borrower",
    "delinquency_list",
    "escalation_ladder_detail",
    "exposure_list",
    "generate_ecl_provision",
    "issue_escalation_notice",
    "litigation_entry_queue",
    "portfolio_summary",
    "raise_litigation_entry",
    "remedial_strategy_detail",
    "search",
    "source_litigation_queue",
    "update_account",
    "update_account_status",
    "update_borrower",
    "update_collection_activity",
    "update_delinquency_status",
    "update_exposure",
    "update_remedial_strategy",
]
