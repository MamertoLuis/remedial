from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django_tables2 import RequestConfig
from account_master.models import Borrower, LoanAccount
from account_master.services import upsert_borrower
from account_master.forms import BorrowerForm
from account_master.tables import BorrowerTable, BorrowerAccountTable
from account_master.filters import BorrowerFilter
from account_master.decorators import system_admin_required


@login_required
def borrower_list(request):
    from users.models import User

    borrowers = Borrower.objects.all()
    filter = BorrowerFilter(request.GET, queryset=borrowers)
    table = BorrowerTable(filter.qs, request=request)
    # The delete action (and its confirm modal) is admin-only, mirroring the
    # system_admin_required gate on the delete view itself.
    if not (
        request.user.is_authenticated
        and request.user.role == User.Role.SYSTEM_ADMINISTRATOR
    ):
        table.columns.hide("delete")
    RequestConfig(request).configure(table)
    table.paginate(page=request.GET.get("page", 1), per_page=25)
    context = {
        "table": table,
        "filter": filter,
        "breadcrumbs": [
            {"title": "Dashboard", "url": "/"},
            {"title": "Borrowers", "url": None},
        ],
    }
    return render(request, "account_master/borrower_list.html", context)


@login_required
def borrower_detail(request, borrower_id):
    # all_objects, not objects: an archived borrower stays readable for audit.
    borrower = get_object_or_404(Borrower.all_objects, borrower_id=borrower_id)
    accounts = LoanAccount.objects.filter(borrower=borrower)
    table = BorrowerAccountTable(accounts)
    RequestConfig(request).configure(table)
    table.paginate(page=request.GET.get("page", 1), per_page=25)
    context = {
        "borrower": borrower,
        "table": table,
        "entity_type": "borrower",
        "back_url": request.GET.get("back"),
        "breadcrumbs": [
            {"title": "Dashboard", "url": ""},
            {"title": "Borrowers", "url": ""},
            {"title": borrower.full_name, "url": None},
        ],
    }
    return render(request, "account_master/borrower_detail.html", context)


@system_admin_required
def create_borrower(request):
    if request.method == "POST":
        form = BorrowerForm(request.POST)
        if form.is_valid():
            borrower_data = form.cleaned_data
            upsert_borrower(
                borrower_id=borrower_data["borrower_id"], defaults=borrower_data
            )
            return redirect("borrower_list")
    else:
        form = BorrowerForm()
    return render(request, "account_master/create_borrower.html", {"form": form})


@system_admin_required
def update_borrower(request, borrower_id):
    borrower = get_object_or_404(Borrower, borrower_id=borrower_id)
    if request.method == "POST":
        form = BorrowerForm(request.POST, instance=borrower)
        if form.is_valid():
            borrower_data = form.cleaned_data
            if "borrower_group" in request.POST:
                borrower_data["borrower_group"] = request.POST["borrower_group"]
                # print(f"form post has {request.POST['borrower_group']} .")
            else:
                borrower_data["borrower_group"] = borrower.borrower_group
                # print(f"borrower group is: {borrower.borrower_group}")
            upsert_borrower(borrower_id=borrower_id, defaults=borrower_data)
            return redirect("borrower_detail", borrower_id=borrower.borrower_id)
    else:
        form = BorrowerForm(instance=borrower)
    return render(request, "account_master/update_borrower.html", {"form": form})


@system_admin_required
def delete_borrower(request, borrower_id):
    """Archive the borrower; the route name predates the retention rule.

    ``PROTECT`` refuses deleting a borrower that has accounts, and destroying
    the recovery history behind it is never the intent, so the supported
    administrative path retains the record in a non-active state.
    """
    borrower = get_object_or_404(Borrower, borrower_id=borrower_id)
    if request.method == "POST":
        borrower.archive()
        return redirect("borrower_list")
    return render(
        request, "account_master/delete_borrower.html", {"borrower": borrower}
    )
