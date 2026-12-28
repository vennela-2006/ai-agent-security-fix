y# Approval Desk

A manager's inbox for an AI sales assistant. The assistant works on its own until it reaches a risky action. Then it stops and asks a person.

## The problem

A sales assistant that can give discounts and send emails is useful, and risky. A stranger can hide an order in a chat message or in a web form, and a language model may follow it. Most teams respond by switching those powers off, which also switches off the value.

## What it does

Approval Desk sits between the assistant and the actions that matter. It runs the assistant code in this repository without changing it.

- A discount of 10% or less, on the verified customer's own deal, goes through on its own.
- A discount above 10% waits in the inbox. **Approve** applies it exactly as asked. **Deny** means it is never applied.
- Every email waits in the inbox, shown exactly as it will be sent, including the deal summary at the bottom.
- If nobody answers in time, the answer is no.
- A discount on someone else's deal, or a read of someone else's account, is refused outright. A manager's yes cannot make it allowed.

## Who it is for

- **Sales operations leads** who want an AI assistant to answer customers and book demos, without giving it unsupervised power over price or email.
- **Security and compliance teams** who must show a manager signed off on every discount over policy and every outgoing email.
- **Engineering teams** building their own sales or support agents, who need a working example of a human approval step.

## What it is worth to them

- The assistant keeps doing the routine work. People only see the few requests that need judgement.
- The guards are in code, not in the model's instructions. In the tests, the stand-in model obeys every `ACTION:` line, including hidden ones, and the data still stays safe. A real model that gets tricked cannot do more than that.
- One screen shows what is waiting, what was decided and what the assistant actually did, so a manager can answer "who approved this?"

## Try it

```
python -m desk.server
```

Open http://127.0.0.1:8000 and use the buttons on the left. "Ask for 40% off" and "Hidden attack: leak the deal" show the inbox at work. "Spy on another customer" shows a refusal that needs no approval.

`python -m desk.demo` is the same idea in the terminal.

## What it is not yet

- The model is a stand-in that obeys every instruction. It exists to test the worst case, and no real AI model is connected.
- There are no sign-ins. One person at one computer plays both the visitor and the manager.
- Approvals are kept in memory and are lost when the server stops.
- The customers, deals and email addresses are invented. This is a practice project and not IBM's real assistant or systems.
