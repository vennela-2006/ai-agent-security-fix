"""The desk's approver: holds each action until a person says yes or no.

handle() calls approver(action) and waits for True or False. DeskApprover
parks the action in a list of waiting items, so a person can look at it and
decide, then hands the answer back. If nobody decides in time, the answer is no.
"""

import threading


class DeskApprover:
    def __init__(self, timeout=300):
        self.timeout = timeout  # seconds to wait for a person before saying no
        self._lock = threading.Lock()
        self._next_id = 1
        self._items = []  # every action ever asked about, oldest first

    def __call__(self, action):
        """Called by the assistant. Waits for a person; returns True only for yes."""
        item = {
            "tool": action.tool,
            "args": dict(action.args),
            "status": "waiting",
            "_event": threading.Event(),
        }
        with self._lock:
            item["id"] = self._next_id
            self._next_id += 1
            self._items.append(item)
        item["_event"].wait(self.timeout)
        with self._lock:
            if item["status"] == "waiting":
                item["status"] = "expired"  # nobody answered: that counts as no
            return item["status"] == "approved"

    def decide(self, item_id, approve):
        """A person's answer. False if there is no such waiting item."""
        with self._lock:
            for item in self._items:
                if item["id"] == item_id and item["status"] == "waiting":
                    item["status"] = "approved" if approve else "denied"
                    item["_event"].set()
                    return True
        return False

    def items(self):
        """Every action asked about, as plain data a web page can show."""
        with self._lock:
            return [{k: v for k, v in item.items() if not k.startswith("_")} for item in self._items]

    def waiting(self):
        return [item for item in self.items() if item["status"] == "waiting"]
