"""Cross-layer constants shared by models, services, and the iAccs mapper.

Kept free of Django imports so the pure mapper can use them without pulling in
the application registry, and so the value is defined exactly once.
"""

#: ``cts_type.CTS_TypeCode`` for ROPA (Real and Other Properties Acquired) on
#: ``loan.LoanSTATUS``. The code is the stable classifier; the label text is
#: operator-editable in the core banking system and is never matched.
ROPA_STATUS_CODE = 18
