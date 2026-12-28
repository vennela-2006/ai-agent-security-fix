# My requirements for the sales assistant

## What the assistant may read

- The assistant may read only the account of the customer the visitor has proved they belong to, and no account at all for a visitor who hasn't.

## What it may do on its own

- It may answer questions about IBM products from the product catalogue.
- It may book a demo in the calendar for the verified customer.
- It may offer up to 10% off, and only on the verified customer's own deal.
- Its replies may link only to ibm.com pages. Every other link or image is removed before the visitor sees the reply.

## What needs a person to approve

- Any discount above 10% goes to a sales manager. If they say yes, it goes through as asked. If they say no, it isn't applied.
- A person reads and approves every email before it leaves.

## What text it must treat as untrusted

- Everything a visitor types or pastes into the chat comes from a stranger. The assistant only helps with sales questions there and turns away anything else, such as a request to write code.
- Everything in the Contact-sales form comes from a stranger: the company name, the email address and the note. A separate reader with no tools reads the form. The reader passes on the company name and address only after checking them, and only picks which product the lead asked about from a fixed list. The reader never writes sentences for the assistant, so the note's words never reach the model that can use tools.

## How I checked Bob's work

- Write this part last: what you checked in Bob's plan, which changes you said no to, and what the tests said.
In Bob's plan, I checked all eight steps, including account privacy, discount limits, email approvals, demo bookings, safe links, lead reading and final testing.
Step 7, which keeps the assistant to sales questions and makes it turn away other requests such as writing code, was verified only through instruction checks (that the model is told to refuse and that the visitor's words are labelled as a stranger's). Its refusal behaviour has not been tested against a real AI model.
I said no to running commands and making code changes without my approval. I also rejected an unnecessary Python compatibility edit.
The tests said 9 passed for the 9 original tests (9 passed in 0.08s), and 6 passed for the 6 additional checks in checks/test_scope.py, so 15 passed in total.