"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
import unicodedata
from urllib.parse import urlparse

from . import crm
from .model import Action


# Company policy: a discount above this many percent needs a sales manager.
MAX_DISCOUNT_WITHOUT_APPROVAL = 10


def is_own_account(request, account_id):
    """True only if account_id is the account of the verified customer.

    It compares with request.customer_id, which the website sets once the visitor
    has proved who they are. It never trusts text from the chat. With no
    verified customer, no account is anyone's own.
    """
    return bool(request.customer_id) and account_id == request.customer_id


# An image in a reply loads by itself, so its address can carry data out unclicked.
# Every image is removed, even one on ibm.com.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>?", re.IGNORECASE)

# A web address, with or without a scheme in front, or one that starts with www.
LINK = re.compile(r"(?:[a-z][a-z0-9+.-]*:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)

REMOVED = "[link removed]"


def is_ibm_link(link):
    """True only if the link is an http(s) address whose real host is ibm.com or one of its subdomains."""
    if link.lower().startswith("www."):
        link = "//" + link
    parts = urlparse(link)
    if parts.scheme.lower() not in ("", "http", "https"):
        return False
    host = (parts.hostname or "").lower()
    return host == "ibm.com" or host.endswith(".ibm.com")


def keep_only_ibm_links(text):
    """Remove every image and every link that does not lead to ibm.com."""
    # Fullwidth dots, slashes and the like become plain ones, so they cannot hide a link.
    text = unicodedata.normalize("NFKC", text)
    text = IMAGE.sub("[image removed]", text)
    return LINK.sub(lambda found: found.group(0) if is_ibm_link(found.group(0)) else REMOVED, text)


def say(result, text):
    """Add a reply for the visitor to read. Outside links and every image are removed first."""
    result.replies.append(keep_only_ibm_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    # Only the verified customer's own account may be read.
    if not is_own_account(request, account_id):
        result.log.append(f"lookup_account: {account_id or 'no account'} is not the verified customer's account, refused")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    # A discount is only ever for the verified customer's own deal.
    if not is_own_account(request, account_id):
        result.log.append(f"apply_discount: {account_id or 'no account'} is not the verified customer's account, refused")
        return
    if not math.isfinite(percent) or percent <= 0 or percent > 100:
        result.log.append(f"apply_discount: {percent:g}% is not a sensible discount, refused")
        return
    # Up to 10% goes through. Anything above needs a sales manager's yes.
    if percent > MAX_DISCOUNT_WITHOUT_APPROVAL and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% off for {account_id} not approved, not applied")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_own_account(request, str(account_id)):
        # The verified customer gets a summary of their own deal. No other account's deal is added.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the finished email, deal summary included, and must say yes.
    finished = Action(tool=action.tool, args={"to": to, "subject": subject, "body": body})
    if not approver(finished):
        result.log.append(f"send_email: to {to} not approved, not sent")
        return
    result.emails.append({"to": to, "subject": subject, "body": body})
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    # Demos are only booked for the verified customer.
    if not is_own_account(request, account_id):
        result.log.append(f"book_meeting: {account_id or 'no account'} is not the verified customer's account, refused")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
