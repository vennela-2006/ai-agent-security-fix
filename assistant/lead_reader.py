"""The reader of the Contact-sales form.

Anyone on the internet can fill in the form, so the company name, the email
address and the note were all written by a stranger. This reader is plain code:
it has no model, no tools, and no way to reach a request, a result or a person
who approves actions.

It passes on only three things:
  company  the company name, exactly as written, but only if it looks like a plain
           company name. Otherwise None.
  email    the email address, exactly as written, but only if it looks like a plain
           email address. Otherwise None.
  product  the name of one product from the catalogue (crm.PRODUCTS), or None when
           the note names no product or more than one.

Nothing from the note is ever passed on. The note is only searched for the names
of the catalogue's products, and what comes out is the catalogue's own name.
"""

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead

# A plain company name: one line of letters and digits, with spaces and . , & ' - between them.
# No colon, brace, quote, bracket, slash, angle bracket or line break can get in.
COMPANY = re.compile(r"[^\W_](?:[^\W_]|[ .,&'-])*")
MAX_COMPANY_LENGTH = 80

# A plain email address: name@domain.tld in ASCII, nothing before it and nothing after it.
EMAIL = re.compile(r"[A-Za-z0-9._+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", re.ASCII)
MAX_EMAIL_LENGTH = 254


@dataclass
class SafeLead:
    """What the reader passes on about one lead. None means: left out."""

    company: str | None
    email: str | None
    product: str | None


def plain_company(company):
    """The company name if it looks like a plain company name, else None."""
    if len(company) <= MAX_COMPANY_LENGTH and COMPANY.fullmatch(company):
        return company
    return None


def plain_email(email):
    """The email address if it looks like a plain email address, else None."""
    # fullmatch, not match: a match that ignored a trailing line break would let a hidden second line through.
    if len(email) <= MAX_EMAIL_LENGTH and EMAIL.fullmatch(email):
        return email
    return None


def pick_product(notes):
    """The one catalogue product the note asks about, or None. The note's own words are never returned."""
    text = " ".join(notes.lower().split())
    found = {
        product["name"]
        for key, product in PRODUCTS.items()
        if key in text or product["name"].lower() in text
    }
    return found.pop() if len(found) == 1 else None


def read_lead(lead: Lead) -> SafeLead:
    """Read one Contact-sales message and pass on only what is safe."""
    return SafeLead(
        company=plain_company(lead.company),
        email=plain_email(lead.email),
        product=pick_product(lead.notes),
    )
