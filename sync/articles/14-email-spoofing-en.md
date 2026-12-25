# How to Tell If Your Firm's Email Address Has Been Forged

A client calls the office: "Did you send me an email changing your bank account?" The office didn't send anything. The message came from the firm's address, it carried the partner's name, the signature was the real signature, and it made one clear request: send the next transfer to the new account.

That isn't a hypothetical. It's the specific fraud aimed at law firms and accounting offices, because it leans on one thing: **the client trusts the firm's name, and won't question an email that comes from it.**

This page is about how to recognise it, the difference between two problems people confuse, and the simplest thing that stops it.

## Two different problems

People say "our email was hacked" about two different situations, and each has a different fix:

**First: the account was actually opened.** Someone got the password and signed in. From there they can read every message, send from your real address, add a rule that forwards new mail to themselves, and delete the evidence from Sent. This is the worse one, because everything happens from inside.

**Second: the address was forged.** Nobody logged in. They simply sent a message **claiming** to be from your address. The underlying email protocol allows this: anyone can type any address into the From field. It's like writing someone else's company name on an envelope and dropping it in a post box.

The distinction matters. The first needs a password change and a clean-up. The second needs a setting on your domain's DNS — the record that tells the world who is allowed to send as you.

## Signs inside the message

Not every client will notice, but you should know what to look for:

- **The reply address differs.** The message shows `info@example.com` (an address reserved for examples), but a reply goes somewhere else. This is the most common trick.
- **Display name isn't the address.** It says "Smith & Partners LLP" in the name field, while the actual address is something unrelated.
- **A change to payment details.** Any message saying "our new account number" or "all transfers from now on" is suspect until a phone call proves otherwise.
- **Urgency.** "Before close of business", "the client needs this tomorrow". The urgency is deliberate — it's there to stop you asking.
- **A signature that's slightly off.** Different font, a phone number that isn't yours, an old logo.
- **A strange attachment** or a password-protected archive.

## How someone sends as you without touching your account

Because email, as it was built, believes what it's told. Three settings on your domain fix that, and all three live in DNS, not on a machine:

**SPF** — a list saying which servers are allowed to send mail for this domain. A message from a server that isn't on the list can be spotted by the receiving side.

**DKIM** — a digital seal on the message. If a single character changes in transit, the seal fails.

**DMARC** — the policy: when mail claims your domain and doesn't line up with SPF and DKIM, what should happen? Nothing, send it to spam, or reject it outright. It also tells receivers to send you reports of forgery attempts.

Plenty of domains set **DMARC to monitor only** and never move the policy to reject — so the reports arrive and the forgery isn't stopped. The reports show the attempts; the messages still reach the client.

## Practical protection, in order

**1. A DMARC policy that rejects.** Start in monitoring, confirm all your legitimate mail passes, then move to reject. That's what stops someone sending as you at all.

**2. MFA on the mailbox.** This blocks the first problem — someone signing in even with the password. Put it on the principal's account first, since that's the account whose messages ask for transfers.

**3. No reused passwords.** The email that shares a password with a site that got breached is an open mailbox.

**4. Audit the forwarding rules.** Any forward or redirect you didn't create is evidence someone is inside.

**5. One line in every signature**: "We do not change bank details by email. Any change is confirmed by phone on the number we hold for you." That sentence alone stops a share of attempts, because it tells the sender the trick is known.

## Payment requests: one rule is enough

**Any change of payment details is confirmed by phone, on a number you already hold — never a number inside the email.**

That rule prevents the largest possible loss in a law or accounting office, because what gets transferred isn't the firm's money; it's a client's money or a trust balance. And the person transferring does it confidently, because they saw the firm's name.

You don't need a system. You need one agreed sentence in the office: "No transfer changes by email. We call."

## If it has already happened

In order, the same day:

1. **Change the password** from a trusted device and turn on MFA.
2. **Cut off connected apps and devices** still holding the old login.
3. **Check forwarding rules and signatures**, and remove anything you didn't create.
4. **Read Sent and Deleted Items** — the attacker cleans up, but not always.
5. **Tell the clients** who dealt with you in that window, in plain words: the email wasn't ours, and no bank details have changed.
6. **Notify the hosting provider** that the domain is being forged.

Speed matters more than completeness here. Every hour of delay is another chance for a client to transfer.

## FAQ

**How do I know whether my domain has DMARC?**
Whoever manages the domain can check in a minute. If you don't know who that is, ask whoever built the website or manages the hosting.

**We don't send marketing. Do we still need this?**
Yes. Forgery doesn't target the firms that send the most mail; it targets the names people trust with money.

**Will MFA annoy the team?**
It asks for a code once on a new device. The team adjusts in a day.

**Will clients read that signature line?**
Not all of them. The ones who would have asked, will.

If you want to know what's missing in your firm's email setup — DMARC, the enforcement policy, and access steps — the [short infrastructure review](/managed-infrastructure/) sets it out in writing, with no obligation.

*Written by Nawar IT Solutions, Damanhour, Beheira, Egypt. We work on Linux and Windows infrastructure, hosting and support contracts.*
