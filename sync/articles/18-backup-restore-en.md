# The backup nobody ever restored

backup restore test, backup fails, restore verification, backup management

---

There is a sentence that comes up in almost every emergency call: "Don't worry, we have a backup every night."

The question that follows is the one that matters: "When did you last restore a file from it?"

The silence after that question is usually longer than the outage.

![The backup nobody ever restored](/assets/articles/18-backup-restore-1-en.webp)

## The problem is rarely that there is no backup

Most companies I deal with do have backups. The job runs, the log says Success, the disk fills up quietly. What has happened is that the backup turned into **something that runs** instead of **something we proved works**.

You only find out which one you have on the day you need it.

![Five ways a backup breaks](/assets/articles/18-backup-restore-2-en.webp)

## Five ways a backup fails when it counts

**One: the copy sits on the same server.** A backup on the same machine disappears with the machine. If the host dies or the disk fails, you lose both in the same second.

**Two: there is no copy outside the network.** A backup on the same network is reachable by anything that reaches the server. It belongs somewhere else, under a different account, with a different key.

**Three: it captures what is easy, not what matters.** Often the server image exists, while the database runs on a separate service, the uploads sit in object storage, and the application configuration lives somewhere else again. You have backed up a part, and the part you need is elsewhere.

**Four: nobody ever tested a restore.** An untested backup is a compressed file, not a plan. The test does not need a day: one file, one folder, one database, restored somewhere that is not the production server. If it comes back, the backup works. If it does not, you learned that at a cheap moment instead of an expensive one.

**Five: nobody owns it.** The provider thinks the client checks, the client thinks the provider checks. During an incident it turns out nobody does. Ownership needs a name and a phone number written down, not an assumption.

## A ten-minute restore test

You do not need a project plan. You need four steps.

1. **Pick something small and important** - one client file, one table, one folder of images.
2. **Restore it somewhere else**, not onto the original server. That is what proves the copy is independent.
3. **Open it and check it is intact** - not just that the size looks right. A file that comes back truncated or encrypted is not a backup.
4. **Write the result down** - the date, what was restored, who did it, how long it took. That line is the answer the next person will ask for.

Repeat it periodically. A restore that worked last month proves nothing about this month.

## One thing to do today

Open the server panel and find out when the last backup ran and exactly where it is stored. If the answer is "on the same server" or "I'm not sure", that is the most useful thing you will fix this week.

A backup is not an insurance policy you buy and forget. It is something you test, record and repair when it fails.

![Restore one file today](/assets/articles/18-backup-restore-3-en.webp)

---

**NAWAR IT SOLUTIONS** runs infrastructure and servers for companies: monitoring, security patching, backup management with verification, and recovery when it is needed, under a monthly agreement with a written scope.

More: https://nawar-it.github.io
WhatsApp: +20 106 566 6064
