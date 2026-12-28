# Your Monitoring Says Everything Is Fine. Here Is How to Check It

slug: monitoring-that-works
lang: en
description: Five tests that show whether server monitoring is actually watching your business or just drawing green lines on a screen.
date: 2026-12-28
service_href: /managed-it-support/
service_label: See managed IT support
keywords: server monitoring, alert fatigue, uptime checks, incident response

---

Every managed server contract includes monitoring. Almost none of them define what "monitoring" means, and that gap is where most of the disappointment lives. A dashboard full of green tiles is not evidence that anyone would notice a problem at two in the morning.

Here are five tests you can run this week. None of them needs a purchase, and each one tells you something a screenshot cannot.

## One: turn something off on purpose

Pick a service nobody will miss for ten minutes, stop it, and time how long until a human says something. Not until a ticket is created by software, but until a person tells you they saw it. If the answer is "nobody noticed", the monitoring is decorative.

Do this during business hours first. Then do it once outside them, because the second test is the one that matters. A system that only reacts while somebody is at a desk is a system that protects you for forty hours a week.

## Two: ask what the alert actually checks

"CPU above ninety percent for five minutes" is a weak alert. It fires on a backup window and it stays quiet when the disk is full but the processor is idle. Ask for the list of conditions that would page somebody, and check that the list includes the things that stop a business rather than the things that are easy to measure.

The short version: a disk filling up, a certificate expiring, a backup not finishing, a database refusing connections, and a website returning errors. If the list is mostly about percentages, it was written by a tool rather than by somebody who has been woken up by a real outage.

## Three: check the alert reaches a human at three in the morning

An alert that goes to an inbox nobody opens overnight is a log entry with extra steps. Find out where the message lands, who is on call, and what happens if the first person does not answer in ten minutes. A written escalation path with two names beats a sophisticated notification tree that ends at a shared mailbox.

## Four: look at last month's history, not the current screen

Ask for the last thirty days of alerts: how many fired, how many were real, and how many were closed as noise. A healthy system fires rarely and most of what fires is real. If the number is in the hundreds and almost all were dismissed, the team has been trained to ignore the system, which is worse than having no alerts at all because it creates false confidence.

## Five: make them show you a recovery, not a report

Monitoring detects. Recovery is a different skill. Ask when the last time was that a real failure was handled end to end, what the timeline was, and who wrote it down. An organisation that can produce one honest incident write-up from the last quarter understands its own systems. One that cannot is hoping.

## What good looks like in practice

A workable arrangement is boring: a short list of conditions that page a person, a written escalation order, a monthly look at what fired, and one honest review after anything that lasted longer than an hour. None of that is expensive. All of it requires somebody to decide, once, what "broken" means for this business specifically, and to write it down where the person on call can find it.

If you are buying monitoring as part of a contract, ask for those four things in writing before you sign. If you already have monitoring and cannot answer the five tests above, the contract is not the problem. The definition is.

One last practical note: review the alert list whenever the infrastructure changes. Systems drift, a server gets retired, a certificate moves to a different provider, and the alert that used to protect you quietly stops applying to anything. A ten-minute review twice a year prevents most of the surprise.
