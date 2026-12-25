# Your Client Files Live on One Server. What Happens If It Dies?

In a law firm or an accounting office, the files aren't "data." They're contracts, case papers, tax filings, client correspondence, work that can be worth more than every machine in the office. And yet in many small and mid-sized practices in Egypt, all of it sits in one place: a single server in a back room, or one machine holding "the shared folder."

The question isn't whether you have a server. The question is: **if that server stops on a Tuesday morning, what exactly happens in the first hour?** This page isn't about technology. It's about knowing the answer before you need it.

## First: where your files actually are

Before any talk of protection, find out where the files live. In many practices it isn't one place, and that's the first problem:

- **The office server**, or one main machine everyone shares.
- **Staff laptops and desktops** — working copies, drafts, files downloaded and edited outside the shared folder.
- **Email** — client attachments live in the mailbox, not in the file folder.
- **A cloud drive** someone set up because they needed to work from home.
- **USB drives and external disks** in desk drawers.
- **WhatsApp** — yes, part of your client file now travels over WhatsApp.

Do that inventory once, yourself. You'll find that "the server is backed up" covers a slice of the picture, and the rest is exposed.

## The failures that actually happen

No drama needed. These are ordinary and they repeat:

**A disk wears out.** It starts logging errors, then it stops, sometimes with no warning. This is the most common cause of lost files in small offices.

**A machine dies.** Motherboard, power supply, a fan that stopped in July and cooked the box. Hardware fails. That's not an exception.

**Ransomware.** A file won't open, and there's a note demanding payment. It doesn't care whether the office has four people or forty.

**Someone deletes the wrong thing.** A folder gets moved, a file gets overwritten, and you find out a week later.

**Power and connectivity.** A cut mid-write, or a remote server you can't reach.

**Fire and theft.** Rare, but they happen — and if the only copy sat in the same room, it went with it.

There's no number in that list, because there's no known source that measures it for Egyptian practices. What you do know from your own work: every one of those has happened at least once in an office you know.

## "We have a backup" is not one thing

This is the main idea on this page. "We do backups" can mean six very different things, and some of them protect nothing:

**A copy on the same server.** If the server dies or the disk fails, the copy dies with it. That isn't a backup, it's another folder.

**A copy on another machine in the same office.** Better, but fire, theft or a power event takes both together.

**A copy on an external disk that stays plugged in.** Ransomware encrypts what it can reach, so it reaches the disk too.

**A copy that "runs" but has never been restored.** The most common failure of all. It copies every night, the size grows, the dashboard is green. The day you need it, the archive is empty or won't open.

**Cloud only, no local copy.** Protects against hardware failure. Useless for a week if the internet is down.

**A complete, tested copy in two places, one of them disconnected.** That's the one we'd call a backup.

## What a restore test actually looks like

You don't need a report. You need one experiment:

1. Pick a real client file that was edited last week.
2. Ask whoever runs the system to restore it somewhere else, without touching the original.
3. Sit with them and open it. Confirm it opens and contains what you expect — not an empty file, not a stale version.
4. Ask how long it took, and how long a full restore would take if everything were gone.

Step 3 is the one that tells the truth. Anyone can say the backups are running. Someone who opens a file in front of you has a backup.

## The minimum for a small practice

This is not a project. It's a short list that covers most of the risk:

- **A copy somewhere else** — cloud or an off-site machine, not the same room.
- **One copy that's disconnected** — taken and unplugged, so encryption can't reach it.
- **A known schedule** — what gets copied, when, how often.
- **One named person** responsible, and a second who can restore.
- **A restore test** at a stated interval, with a log: date, file, result.
- **Email included** — the client attachments in the mailbox don't come back from a server backup.
- **Passwords in a vault** — if the person who ran the system leaves, the office isn't locked out.

## Questions to ask whoever runs your system

Not to trap them. So you know where you stand:

- Where exactly is the copy? Same building or not?
- When was the last restore tested, and what did you restore?
- If the office burned tonight, how much work would be lost at worst?
- Who holds the admin passwords, and are they in the practice's name or theirs?
- If we part ways, what do I get handed over?

Those answers alone separate a practice that's covered from one that's hoping.

## FAQ

**We're a small practice, four or five people. Isn't this overkill?**
No. The minimum above scales down to five people as easily as it scales up to fifty. Size changes the details, not the principle.

**Isn't cloud storage enough?**
It covers hardware failure. It doesn't cover a file deleted and synced away, or the cloud account itself being locked. That's why the list says two copies, one of them disconnected.

**Isn't ransomware an IT problem, not ours?**
Encryption reaches files through a staff machine or an email attachment. Protecting the files includes protecting the path in, so it isn't a separate topic.

**Will any of this stop the office working?**
No. Most of it is set up once and then runs, with a review at intervals.

If you want to know exactly where you stand — where the files are, what the copy covers, and where the gap is — the [short infrastructure review](/managed-infrastructure/) puts it in writing, with no obligation.

*Written by Nawar IT Solutions, Damanhour, Beheira, Egypt. We work on Linux and Windows infrastructure, hosting and support contracts.*
