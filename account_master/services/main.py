from datetime import date
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from ..models import (
    Borrower,
    LoanAccount,
    Exposure,
    DelinquencyStatus,
    CollectionActivityLog,
    RemedialStrategy,
    StrategyAction,
)
from .ecl_service import update_ecl_provision
from .escalation_service import sync_escalation_on_snapshot
from .classification import (
    derive_aging_bucket,
    derive_classification,
    derive_status,
)


def upsert_borrower(*, borrower_id: str, defaults: dict) -> tuple[Borrower, bool]:
    """
    Create or update a Borrower.
    """
    borrower_type = defaults.get("borrower_type", "PERSON")
    full_name = defaults.get("full_name")
    primary_address = defaults.get("primary_address")
    mobile = defaults.get("mobile")
    borrower_group = defaults.get("borrower_group")

    obj, created = Borrower.objects.update_or_create(
        borrower_id=borrower_id,
        defaults={
            "borrower_type": borrower_type,
            "full_name": full_name,
            "primary_address": primary_address,
            "mobile": mobile,
            "borrower_group": borrower_group,
        },
    )
    return obj, created


def upsert_loan_account(*, loan_id: str, defaults: dict) -> tuple[LoanAccount, bool]:
    """
    Create or update a LoanAccount.
    """
    borrower = defaults.get("borrower")
    booking_date = defaults.get("booking_date")
    maturity_date = defaults.get("maturity_date")
    original_principal = defaults.get("original_principal")
    interest_rate = defaults.get("interest_rate")
    loan_type = defaults.get("loan_type")
    account_officer_id = defaults.get("account_officer_id")
    status = defaults.get("status", "PERFORMING")
    loan_security = defaults.get("loan_security", "UNSECURED")
    transaction_type = defaults.get("transaction_type")
    source_status = defaults.get("source_status")
    source_status_code = defaults.get("source_status_code")

    payload = {
        "borrower": borrower,
        "booking_date": booking_date,
        "maturity_date": maturity_date,
        "original_principal": original_principal,
        "interest_rate": interest_rate,
        "loan_type": loan_type,
        "loan_security": loan_security,
        "account_officer_id": account_officer_id,
        "status": status,
        "transaction_type": transaction_type,
    }
    # Provenance is written only by callers that know it (the iAccs importer).
    # A CSV or manual write that omits it must not blank a recorded label.
    if source_status is not None:
        payload["source_status"] = source_status
    if source_status_code is not None:
        payload["source_status_code"] = source_status_code

    obj, created = LoanAccount.objects.update_or_create(
        loan_id=loan_id,
        defaults=payload,
    )
    return obj, created


def upsert_exposure(
    *, account: LoanAccount, as_of_date: date, defaults: dict
) -> tuple[Exposure, bool]:
    """
    Create or update an Exposure record.
    Auto-creates DelinquencyStatus from Exposure data.
    """
    principal_outstanding = defaults.get("principal_outstanding", Decimal("0.00"))
    accrued_interest = defaults.get("accrued_interest", Decimal("0.00"))
    accrued_penalty = defaults.get("accrued_penalty", Decimal("0.00"))
    days_past_due = defaults.get("days_past_due", 0)
    snapshot_type = defaults.get("snapshot_type", "EVENT")
    source = defaults.get("source", "CSV")

    obj, created = Exposure.objects.update_or_create(
        account=account,
        as_of_date=as_of_date,
        defaults={
            "principal_outstanding": principal_outstanding,
            "accrued_interest": accrued_interest,
            "accrued_penalty": accrued_penalty,
            "days_past_due": days_past_due,
            "snapshot_type": snapshot_type,
            "source": source,
        },
    )

    _auto_create_delinquency_status(account, as_of_date, days_past_due, source=source)

    return obj, created


def _auto_create_delinquency_status(
    account: LoanAccount, as_of_date: date, days_past_due: int, source: str = "CSV"
) -> None:
    """
    Auto-create or update DelinquencyStatus from Exposure data.
    Derives classification and aging_bucket based on rules.
    """
    aging_bucket = derive_aging_bucket(days_past_due)
    classification = derive_classification(days_past_due)
    npl_flag = classification in ["SS", "D", "L"]

    defaults = {
        "days_past_due": days_past_due,
        "aging_bucket": aging_bucket,
        "classification": classification,
        "npl_flag": npl_flag,
        "snapshot_type": "EVENT",
        "source": source,
    }

    DelinquencyStatus.objects.update_or_create(
        account=account,
        as_of_date=as_of_date,
        defaults=defaults,
    )

    derived_status = _update_loan_account_status(account, classification)
    sync_escalation_on_snapshot(account, derived_status)


def upsert_delinquency_status(
    *, account: LoanAccount, as_of_date: date, defaults: dict
) -> tuple[DelinquencyStatus, bool]:
    """
    Create or update a DelinquencyStatus record.
    Auto-derives aging_bucket from days_past_due.
    Auto-updates LoanAccount.status based on classification.
    """
    days_past_due = defaults.get("days_past_due", 0)
    aging_bucket = defaults.get("aging_bucket")
    classification = defaults.get("classification", "C")
    npl_flag = defaults.get("npl_flag", False)
    npl_date = defaults.get("npl_date")
    snapshot_type = defaults.get("snapshot_type", "EVENT")
    source = defaults.get("source", "CSV")

    if aging_bucket is None or aging_bucket == "":
        aging_bucket = derive_aging_bucket(days_past_due)

    obj, created = DelinquencyStatus.objects.update_or_create(
        account=account,
        as_of_date=as_of_date,
        defaults={
            "days_past_due": days_past_due,
            "aging_bucket": aging_bucket,
            "classification": classification,
            "npl_flag": npl_flag,
            "npl_date": npl_date,
            "snapshot_type": snapshot_type,
            "source": source,
        },
    )

    derived_status = _update_loan_account_status(account, classification)
    sync_escalation_on_snapshot(account, derived_status)

    return obj, created


def _update_loan_account_status(account: LoanAccount, classification: str) -> str:
    """
    Update LoanAccount.status based on delinquency classification.

    Uses the shared ``derive_status`` rule (sentinel balances override the
    classification mapping); returns the derived status.
    """
    latest_exposure = account.exposures.order_by("-as_of_date").first()
    outstanding_balance = (
        latest_exposure.principal_outstanding if latest_exposure else None
    )

    new_status = derive_status(
        classification, outstanding_balance, is_ropa=account.is_ropa
    )

    if account.status != new_status:
        account.status = new_status
        account.save(update_fields=["status", "updated_at"])

    return new_status


def _validate_evidence_action(account, action):
    """Validate an evidence link: same account and an ACTIVE strategy.

    An evidence activity may only cite an action whose strategy belongs to
    the same account and is ACTIVE. Returns the resolved ``StrategyAction``.
    """
    if action is None:
        return None
    if isinstance(action, int):
        action = StrategyAction.objects.get(pk=action)
    if action.strategy.account_id != account.pk:
        raise ValidationError(
            "An evidence activity may only link an action of the same account."
        )
    if action.strategy.strategy_status != RemedialStrategy.StrategyStatus.ACTIVE:
        raise ValidationError(
            "An evidence activity may only link an action of an ACTIVE strategy."
        )
    return action


def create_collection_activity(
    *,
    account: LoanAccount,
    activity_date: date,
    activity_type: str,
    remarks: str,
    **kwargs,
) -> CollectionActivityLog:
    """
    Create a new CollectionActivityLog entry, validating any evidence link.
    """
    action = kwargs.get("action")
    if action is not None:
        kwargs["action"] = _validate_evidence_action(account, action)
    return CollectionActivityLog.objects.create(
        account=account,
        activity_date=activity_date,
        activity_type=activity_type,
        remarks=remarks,
        **kwargs,
    )


def create_remedial_strategy(
    *, account: LoanAccount, strategy_type: str, strategy_start_date: date, **kwargs
) -> RemedialStrategy:
    """
    Create a new RemedialStrategy.
    """
    return RemedialStrategy.objects.create(
        account=account,
        strategy_type=strategy_type,
        strategy_start_date=strategy_start_date,
        **kwargs,
    )


@transaction.atomic
def take_snapshot(
    *,
    account: LoanAccount,
    as_of_date: date,
    exposure_data: dict,
    delinquency_data: dict,
) -> None:
    """
    Atomically create or update Exposure and DelinquencyStatus records for a given account and date.
    """
    exposure, _ = upsert_exposure(
        account=account, as_of_date=as_of_date, defaults=exposure_data
    )
    delinquency, _ = upsert_delinquency_status(
        account=account, as_of_date=as_of_date, defaults=delinquency_data
    )

    update_ecl_provision(exposure, delinquency)
