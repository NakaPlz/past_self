#!/usr/bin/env python3
"""Generate a fictional ten-year personal archive for the PastSelf demo.

Everything in here is invented: the persona, the people, every message. That
makes the generated archive safe to commit and safe to show in the demo video.

It writes a realistic mixed export:
  samples/demo_archive/email/all-mail.mbox
  samples/demo_archive/whatsapp/*.txt
  samples/demo_archive/telegram/*.json
  samples/demo_archive/notes/*.md
"""

from __future__ import annotations

import json
import mailbox
import random
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import format_datetime
from pathlib import Path

SEED = 11
OUT = Path(__file__).resolve().parent.parent / "samples" / "demo_archive"

PEOPLE = {
    "alex": ("Alex Rivera", "alex.rivera@fastmail.com"),
    "sofia": ("Sofia Mendoza", "sofia.mendoza@gmail.com"),
    "leo": ("Leo Park", "leo@mesa.studio"),
    "priya": ("Priya Nair", "priya.nair@designco.com"),
    "sam": ("Sam Rivera", "sam.rivera@gmail.com"),
    "mom": ("Elena Rivera", "elena.rivera@gmail.com"),
    "mario": ("Mario Fuentes", "mario.fuentes@gmail.com"),
    "jess": ("Jess Kim", "jess.kim@northwind.co"),
    "rachel": ("Rachel Weiss", "rachel@northwind.co"),
    "tomas": ("Tomás Vidal", "tomas@vidalarquitectos.mx"),
    "naomi": ("Naomi Okafor", "naomi@fieldnote.app"),
    "diego": ("Diego Salas", "diego@estudio-norte.mx"),
}

EMAILS: list[tuple] = []   # (dt, from_key, [to_keys], subject, body)
CHATS: dict[str, list] = {}  # chat name -> [(dt, author display or None, text)]
TELEGRAMS: dict[str, list] = {}
NOTES: list[tuple] = []    # (dt, title, body)

rng = random.Random(SEED)


def _dt(value: str) -> datetime:
    fmt = "%Y-%m-%d %H:%M" if " " in value else "%Y-%m-%d"
    dt = datetime.strptime(value, fmt)
    if " " not in value:
        dt = dt.replace(hour=rng.randint(8, 21), minute=rng.randint(0, 59))
    return dt


def em(date: str, frm: str, to, subject: str, body: str) -> None:
    EMAILS.append((_dt(date), frm, [to] if isinstance(to, str) else to, subject, body))


def wa(date: str, chat: str, author: str | None, text: str) -> None:
    CHATS.setdefault(chat, []).append((_dt(date), author, text))


def tg(date: str, chat: str, author: str | None, text: str) -> None:
    TELEGRAMS.setdefault(chat, []).append((_dt(date), author, text))


def note(date: str, title: str, body: str) -> None:
    NOTES.append((_dt(date), title, body))


def thread(date: str, a: str, b: str, subject: str, first: str, reply: str) -> None:
    """A two-message email thread with real quoted history in the reply."""
    dt = _dt(date)
    em(date, a, b, subject, first)
    quoted = "\n".join("> " + line for line in first.splitlines())
    em(
        (dt + timedelta(hours=rng.randint(2, 30))).strftime("%Y-%m-%d %H:%M"),
        b,
        a,
        f"Re: {subject}",
        f"On {dt.strftime('%a, %b %d, %Y')} at {dt.strftime('%H:%M')}, "
        f"{PEOPLE[a][0]} <{PEOPLE[a][1]}> wrote:\n{quoted}\n\n{reply}",
    )


# ===========================================================================
# The planted storylines
# ===========================================================================

# --- Priya / the portfolio that never got sent ------------------------------
thread(
    "2016-02-03 10:12", "alex", "priya", "coffee last week",
    "Priya, thank you again for the portfolio review. I took notes and I am rebuilding "
    "the case study section. I'll send you the PDF by Friday so you can see the new order.",
    "Great. No rush, but I am curious how the Mesa pieces read after the reshuffle.",
)
em("2016-02-17 09:40", "priya", "alex", "Re: coffee last week",
   "Hi Alex, I never got the portfolio. If Friday slipped, that is fine, just send it when it is ready.")
em("2017-03-21 22:05", "alex", "priya", "resending that deck",
   "Priya! I found the thread. Resending the portfolio deck this week, I swear. "
   "It has the Northwind rebrand and two Mesa case studies now.")
em("2018-06-05 18:22", "priya", "alex", "Mesa launch",
   "Saw the Mesa launch post. Proud of you. Still waiting on that portfolio by the way :) "
   "No pressure, it is a running joke at this point.")
em("2021-09-14 08:15", "alex", "priya", "your book!",
   "Priya, I just finished your book. The chapter on critique changed how I run reviews. "
   "Congratulations. If you ever want a case study from a tiny studio in CDMX, I have material.")
em("2021-09-16 17:02", "priya", "alex", "Re: your book!",
   "Thank you Alex, that means a lot. And yes, send the case study when you have it. "
   "Same address as always.")

# --- Sofia / the concert money and the fading thread ------------------------
wa("2015-11-08 21:03", "Sofia Mendoza", None,
   "SOFIA. The show is on the 21st, are we doing this??")
wa("2015-11-08 21:04", "Sofia Mendoza", "Sofia", "yes!! I can buy the tickets right now, they are $80 each")
wa("2015-11-08 21:05", "Sofia Mendoza", None,
   "buy them and I'll venmo you tonight, I just need to move money from savings")
wa("2015-11-09 08:12", "Sofia Mendoza", "Sofia",
   "bought them! 2 tickets, section B. you owe me 80 when you can")
wa("2015-11-09 08:40", "Sofia Mendoza", None, "you're the best, paying you back today")
wa("2016-04-02 19:31", "Sofia Mendoza", "Sofia",
   "also don't worry about the ticket money lol, consider it a birthday gift four months late")
wa("2018-12-31 23:58", "Sofia Mendoza", None,
   "happy new year from CDMX! this year I want more dinners with you and less 'we should catch up'")
wa("2018-12-31 23:59", "Sofia Mendoza", "Sofia", "deal. same resolution. love you")
wa("2019-05-20 14:08", "Sofia Mendoza", "Sofia",
   "we should catch up!! it has been months")
wa("2019-05-20 14:20", "Sofia Mendoza", None, "yes!! coffee next week? I'm back in SF on the 3rd")

# --- Leo / the investor update that never went out -------------------------
thread(
    "2017-10-10 11:30", "alex", "leo", "investor update",
    "Leo, I'll have the investor update ready by Monday. Numbers from the studio account, "
    "the two new clients, and a short design section.",
    "Perfect. I'll add the pipeline notes and we send it together.",
)
em("2018-01-15 09:12", "leo", "alex", "update never went out",
   "Hey. The update never went out. Two investors pinged me asking if we are alive. "
   "Can we do it this week? I can draft if you are slammed.")
em("2018-07-02 23:41", "alex", "leo", "this month's update, promise",
   "This month's update, promise: I'm writing it tonight and sending tomorrow morning. "
   "Sorry for the silence, the Vidal project ate the whole month.")
em("2020-03-30 20:17", "alex", "leo", "update",
   "I know I keep saying it. Update by Wednesday. If I don't send it, send it yourself with the numbers.")
em("2021-06-15 10:05", "leo", "alex", "we need to talk",
   "We haven't sent an investor update since 2019. I am telling you this plainly because I care: "
   "I can't keep covering for it. Can we talk Thursday?")
em("2022-02-11 23:52", "alex", "leo", "Mesa",
   "Leo. I've been staring at this draft for an hour. I think we both know Mesa in this shape "
   "isn't working. I'm tired of being the one who promises and the one who misses. I want to "
   "wind it down cleanly: finish the Vidal project, split the account, and call it. I'm sorry.")
em("2022-02-12 07:30", "leo", "alex", "Re: Mesa",
   "I read it twice. I'm not going to fight you on it. For what it's worth, I never wanted the "
   "update thing to become the whole story of us. Let's do it cleanly. I'll send the account split.")

# --- Sam / the laptop -------------------------------------------------------
em("2018-03-12 18:44", "sam", "alex", "laptop",
   "I put the MacBook on my card since yours died, it should arrive Thursday. "
   "Pay me back whenever, you just moved countries lol.")
em("2018-03-12 19:02", "alex", "sam", "Re: laptop",
   "You saved me. I'll pay you back by summer, promise. Interest included: dinner in CDMX.")
em("2019-01-20 12:11", "sam", "alex", "no stress",
   "Hey, half the laptop whenever you can, no rush. Mom asked if you're coming in December.")
em("2021-08-04 16:23", "alex", "sam", "transfer",
   "Transferring the rest now. Sorry it took three years. You never once made me feel bad "
   "about it and that somehow made it worse.")

# --- Abuela / the visit that keeps slipping --------------------------------
for year, month, text in [
    (2014, 11, "She asks about you every Sunday. December?"),
    (2016, 11, "Abuela is asking if you're coming for the holidays."),
    (2018, 10, "I told her maybe you come in the spring instead."),
    (2019, 11, "Your abuela keeps a chair free for you, mijo."),
    (2021, 12, "We missed you at dinner. She said you must be very busy, and she is proud."),
    (2022, 11, "Abuela's memory is not what it was. She still asks for you."),
    (2024, 2, "She asked if Alex is coming in the spring. I said yes because I wasn't sure what else to say."),
]:
    em(f"{year}-{month:02d}-18 10:30", "mom", "alex",
       "abuela" if year % 2 else "holidays",
       f"{text}\n\nNo pressure, mijo. Call her if you can't come.")

em("2016-12-20 21:15", "alex", "mom", "Re: holidays",
   "Work is crazy until January, I'll come in the spring instead. Tell Abuela I'll call Sunday.")
em("2019-12-22 22:40", "alex", "mom", "Re: holidays",
   "I'm sorry, the Vidal project needs me in CDMX until the 28th. Spring, for real this time.")

# --- The book that never gets written -------------------------------------
note("2015-01-02", "this year",
     "New year, same list: write the book. I have three years of notes from Northwind. "
     "Maybe that's the book: a small book about small studios.")
note("2017-01-08", "the book",
     "Reminder to self: the book is not going to write itself in the margins of client work. "
     "One essay per month. Starting February.")
note("2020-07-19", "writing",
     "Quarantine gift: I finally outlined the book. Twelve essays, one per year of design work. "
     "First draft by December. I mean it this time.")
note("2023-11-26", "the book again",
     "Found the 2020 outline. Twelve essays, zero written. I'm not sad about it exactly. "
     "Maybe the book was the outline.")

# --- Remote work drift -----------------------------------------------------
em("2017-05-18 13:20", "alex", "jess", "working from home",
   "I tried working from home yesterday and got nothing done. I need the studio energy, "
   "the noise, people walking by. Remote is fine for email and terrible for design.")
wa("2020-03-20 09:12", "Work - Northwind alumni", None,
   "first day fully remote. weird. but honestly? I got more done this morning than in a week of open office")
note("2020-06-14", "remote",
     "Three months remote. I don't miss the commute, the fluorescent lights, or the 'quick sync'. "
     "I think I'm never going back voluntarily.")
em("2021-11-03 20:45", "alex", "naomi", "fridays",
   "Remote is isolating in a way I didn't expect. I went three days without speaking out loud "
   "to another person who isn't the cat. Maybe hybrid: two days in, rest out?")
note("2023-02-11", "hybrid",
     "Hybrid is the answer and everyone who says otherwise either has a spare room "
     "or a spouse to talk to.")
wa("2024-01-12 18:22", "Work - Northwind alumni", None,
   "office is closing, everyone remote full time. honestly? never commuting again")

# --- Crypto drift ----------------------------------------------------------
note("2017-12-21", "crypto",
     "Someone explain to me why my dentist has opinions about Bitcoin. It's a casino with extra steps. "
     "The graphics are nice though.")
em("2021-02-14 11:02", "alex", "sam", "ok I did it",
   "After years of mocking it I finally bought 2k of ETH. A client paid me in it and I just kept it. "
   "Feels like joining a cult but the first meeting is free.")
wa("2021-05-08 23:44", "Family", None, "ETH doubled. I am a genius. Do not fact check my other decisions")
wa("2022-06-15 08:03", "Family", "Sam", "how is the ETH portfolio, genius")
wa("2022-06-15 08:05", "Family", None, "down 60%. I am a genius at learning things")
note("2024-03-02", "sold",
     "Sold the ETH at a loss today. Total tuition: about $900 over four years. "
     "Cheaper than art school, and the lesson was: I don't actually enjoy watching numbers.")

# --- Mexico City drift -----------------------------------------------------
em("2018-10-08 19:30", "alex", "priya", "living abroad",
   "I'm thinking of trying CDMX for a year. Cheap studio rent, great type scene, "
   "and half my clients are already in Latin America. Am I romanticizing it?")
em("2018-10-09 08:12", "priya", "alex", "Re: living abroad",
   "You are absolutely romanticizing it. Do it anyway. A year abroad at your age is cheaper "
   "than the therapy you'll need if you don't.")
wa("2019-07-02 16:20", "Family", None,
   "I moved!! Apartment in Roma Norte, tiny balcony, the landlord has a dog named Queso")
wa("2019-07-02 16:25", "Family", "Mom", "Qué bueno, mijo! Send photos. Is it safe?")
wa("2020-08-30 21:00", "Family", None,
   "Honestly thinking of coming back to SF for a while. The city is quiet in a way that worries me "
   "and rent in dollars doesn't stop")
note("2023-04-17", "home",
     "Someone asked where I'm from and I said Mexico City, then corrected myself to SF, "
     "then realized the correction was the lie. CDMX is home now.")

# --- Mario / the EP --------------------------------------------------------
tg("2016-04-10 22:14", "Mario Fuentes", "Mario", "did you hear the new demo? I recorded the bridge at 2am")
tg("2016-04-10 22:16", "Mario Fuentes", "Alex Rivera", "sounds like 2am in the best way. keep it")
tg("2017-05-22 19:40", "Mario Fuentes", "Mario", "band practice thursday? new bass player is unreal")
tg("2017-05-22 19:55", "Mario Fuentes", "Alex Rivera", "in. I'll bring the bad keyboard")
tg("2020-02-08 20:11", "Mario Fuentes", "Mario", "EP this summer?? I have six songs and no excuses")
tg("2020-02-08 20:20", "Mario Fuentes", "Alex Rivera", "let's record that EP in the summer. I'll do the artwork")
tg("2020-03-14 12:02", "Mario Fuentes", "Mario",
   "quarantine will pass, we'll record in June. stay safe, hermano")

# --- Jess / the intro that never happened ----------------------------------
em("2020-09-12 10:05", "alex", "leo", "intro",
   "Jess (Northwind, motion design) is looking for studio work. I'll intro you two this week, "
   "she'd be great for the Vidal pitch.")
em("2021-03-02 14:20", "jess", "alex", "did that intro ever happen?",
   "Hey! Did you ever connect me with Leo? No stress, I found something at Fieldnote in the meantime.")

# --- Nautilus / the thread that closes -------------------------------
note("2021-08-09", "nautilus",
     "Side project idea: a small tool that turns a person's old messages into a spiral print. "
     "Code name Nautilus. Probably nothing. Probably something.")
note("2022-10-30", "nautilus sketch",
     "Nautilus v0.2: I can render a year of chats as one continuous spiral. It is beautiful and "
     "completely useless, which is my favorite genre.")
note("2024-05-11", "nautilus shipped",
     "Nautilus shipped 40 prints to strangers who found the site. Forty people wanted a spiral of "
     "their own words. Maybe that is what finishing looks like: small, specific, alive.")

# --- Mesa wind-down / Fieldnote transition --------------------------------
em("2022-03-04 11:11", "alex", "tomas", "Vidal project handoff",
   "Tomás, one last update from Mesa: the final files are in the shared folder, blueprint and type "
   "specs included. It was a pleasure. Alex.")
em("2022-04-18 09:00", "naomi", "alex", "welcome to Fieldnote",
   "Officially official: your first day is Monday. We'll pair you with the onboarding squad. "
   "Bring your weirdest type opinions.")

# ===========================================================================
# Filler: the everyday noise that makes the archive feel real
# ===========================================================================

WORK_SUBJECTS = [
    ("logo revisions", "I pushed a new round of the wordmark: three weights, tighter spacing. "
     "The client asked for 'more premium' which I am translating as less everything."),
    ("kickoff notes", "Notes from kickoff: three stakeholders, one deadline that is already "
     "fiction, and a brand voice doc nobody has read. Same as every kickoff."),
    ("invoice", "Attaching the invoice for the last milestone. Net 30 as usual. "
     "If it can go out this week I'd appreciate it."),
    ("feedback round", "Feedback from the review: they love the grid, they hate the color, "
     "and someone's cousin thinks the icon looks like a paperclip. I'll handle it."),
    ("deck for thursday", "Slides for Thursday are in the shared folder. I cut the roadmap section "
     "and added the before/after. It's 14 slides now, down from 31."),
    ("handoff", "Final files are in the handoff folder: Figma, fonts, licenses, and a README "
     "with the spacing rules. Please don't rename the layers. I beg you."),
    ("coffee?", "I'm near the studio around 4. Coffee if you're free, otherwise next week."),
    ("rent increase", "The landlord sent the renewal: 8% increase. I think we can negotiate to 5 "
     "if we sign for two years. Thoughts?"),
    ("flight", "Booking the Thursday flight. I'll be there by noon, is the meeting still 2pm?"),
]

PROJECTS = {
    "Northwind": ["Aurora rebrand", "Civic transit posters", "Harbor type specimen",
                  "Bloom packaging", "Northwind site v3", "museum wayfinding"],
    "Mesa Studio": ["Vidal wayfinding", "Mercado app", "Casa Nube identity",
                    "Sunday Type issue 3", "Estudio Norte site", "Hotel Leña menus"],
    "Fieldnote": ["onboarding flow", "design system audit", "mobile editor",
                  "research library", "settings redesign", "export pipeline"],
}

CLIENTS = ["Aurora Coffee", "the transit authority", "Harbor Books", "Bloom", "Vidal Arquitectos",
           "Mercado Central", "Casa Nube", "Estudio Norte", "Hotel Leña", "Fieldnote"]

WORK_BODIES = [
    "Quick update on {project}: round {n} is done and the direction is finally settled. "
    "I tightened the grid to 12 columns, rebuilt the type scale around the display face, "
    "and killed the gradient everyone pretended to like. Next round is polish only, "
    "unless {client} reopens the logo discussion, which they will.",
    "Attaching the latest {project} files. The short version: the layout works, the icon set "
    "does not. I sketched {n} alternatives over the weekend and two of them are actually good. "
    "Can you look before Thursday? I want to present one direction, not a menu.",
    "Notes from the {client} call: they want the {project} to feel 'warmer but more premium, "
    "but not expensive'. I asked what expensive means and nobody could say. I'm going to "
    "propose the version with the serif and let the deck do the arguing.",
    "Invoice for {project} is attached, milestone {n}. Hours ran a little over because of the "
    "extra print tests, I ate the difference. Could you confirm the PO number? "
    "The accountant at {client} has asked me for it twice and I keep pretending I have it.",
    "I need a second pair of eyes on the {project} before I send it. The spacing around the "
    "wordmark is either perfect or two pixels off and I have stared at it so long I can no "
    "longer tell. Fifteen minutes, no agenda.",
    "{project} update: the client's cousin is now a stakeholder. He wants the logo bigger and "
    "in gold. I have written a very diplomatic email explaining why that would look like a "
    "chain of pawn shops. Send me strength.",
    "The {client} team moved the deadline again, this time 'to give us space to breathe'. "
    "I think that means they are reorganizing internally. We should lock scope in writing "
    "before the {project} becomes a group therapy project.",
    "Printed {n} copies of the {project} specimen for the meeting and the paper is wrong. "
    "Too blue, too thin, it photographs like a receipt. The good paper arrives Tuesday. "
    "I'm bringing one of each so they can feel the difference themselves.",
    "Revenue note for the month: {project} paid, {client} is late again, and two proposals are "
    "out. If both land we are fine until spring. If one lands we are fine until March. "
    "I keep the spreadsheet updated in the shared folder, please don't edit it from memory.",
    "Small win on {project}: {client} approved the whole system in one pass, no notes. "
    "I don't trust it, but I'll take it. Preparing the handoff package now, fonts and licenses included.",
    "I'm blocked on {project} until {client} sends the final copy. Meanwhile I sketched {n} layouts "
    "for the cover and one of them is genuinely good. Sending the deck tonight so we can choose together.",
    "Bad news on {project}: {client} wants to 'pause and revisit after the holidays'. "
    "I'm going to propose a smaller continuation scope instead, otherwise the work dies in a folder. "
    "Do you want in on that call?",
    "I spent the morning reconciling the {project} files and the evening redoing what I reconciled. "
    "Version control for designers is still a folder called FINAL_final_v3. I'm part of the problem.",
]

WORK_REPLIES = [
    "Got it. One thought: can we tighten the deadline on this, or is it real?",
    "Thanks, this is exactly what I needed. I'll take it from here.",
    "Numbers look right. I'll approve the invoice today.",
    "Can we do Thursday at 10 instead? I'll bring the printed version.",
    "I read it twice. It's good. The only thing missing is a page that says what we are NOT doing.",
    "Agreed on the direction. The spacing on the last slide looks one grid unit off, I know you know.",
    "This is the best email I got all week. Let's ship it.",
]

FAMILY_SUBJECTS = [
    ("fotos", "Te mando fotos del jardín. La abuela plantó rosas otra vez."),
    ("cumpleaños", "No te olvides del cumpleaños de tu abuela el domingo. Llámala, aunque sea un minuto."),
    ("receta", "La receta del pozole que me pediste. No es la misma sin el chile de la abuela, te aviso."),
    ("ronquido", "Your brother snores like a tractor when he visits. How's the apartment?"),
    ("dinero", "Mijo, did you get the transfer? It was small this month but it's something."),
    ("doctor", "Your father's checkup went fine. He says he feels like a new man, which worries me."),
]


STUDIOS = [
    ("Northwind", ["rachel", "jess", "alex"], 2014, 2017),
    ("Mesa Studio", ["leo", "tomas", "alex"], 2017, 2022),
    ("Fieldnote", ["naomi", "jess", "alex"], 2022, 2024),
]


def filler_work() -> None:
    for studio, people, start, end in STUDIOS:
        for year in range(start, end + 1):
            for _ in range(rng.randint(220, 280)):
                dt = datetime(year, rng.randint(1, 12), rng.randint(1, 27),
                              rng.randint(8, 20), rng.randint(0, 59))
                frm, to = rng.sample(people, 2)
                project = rng.choice(PROJECTS[studio])
                client = rng.choice(CLIENTS)
                n = rng.randint(2, 9)
                if rng.random() < 0.85:
                    subject = f"{project} - update"
                    body = rng.choice(WORK_BODIES).format(project=project, client=client, n=n)
                else:
                    subject, body = rng.choice(WORK_SUBJECTS)
                em(dt.strftime("%Y-%m-%d %H:%M"), frm, to, f"{subject} - {studio}", body)
                if rng.random() < 0.6:
                    em((dt + timedelta(hours=rng.randint(1, 26))).strftime("%Y-%m-%d %H:%M"),
                       to, frm, f"Re: {subject} - {studio}", rng.choice(WORK_REPLIES))


def filler_family() -> None:
    for _ in range(700):
        year = rng.randint(2014, 2024)
        subject, body = rng.choice(FAMILY_SUBJECTS)
        dt = datetime(year, rng.randint(1, 12), rng.randint(1, 27), rng.randint(9, 21), rng.randint(0, 59))
        frm, to = rng.choice([("mom", "alex"), ("sam", "alex"), ("alex", "mom"), ("alex", "sam")])
        em(dt.strftime("%Y-%m-%d %H:%M"), frm, to, subject, body)


CHAT_LINES = [
    "did you see the email from the landlord",
    "I'm at the studio late again, order me a burrito if you get food",
    "the cat knocked over the entire radiator water. help",
    "photos from the trip are up, the ones of the mercado came out unreal",
    "I need a second opinion on this font pairing before I commit",
    "venmo request sent, no rush",
    "I'm walking to the market, anything we need?",
    "the meeting moved to tomorrow. free tonight after all",
    "saw your print at the coffee shop on Colima!! it looks so good in person",
    "ok the spiral thing is genuinely beautiful, I don't care if it's useless",
    "I owe you a dinner, when are you back in town",
    "my flight lands at 6, airport tacos at 7?",
    "the landlord's dog Queso says hi",
    "the amount of email I have is criminal",
    "I think we should all be in the same city at least once a year",
    "one year since we started this chat group lol",
    "I've been thinking about what you said at dinner",
    "the internet is out on my street, I'm at the cafe with terrible chairs",
    "sending you a photo of the mural I passed",
    "I'm going to bed, this can wait until tomorrow",
    "the client call went 40 minutes over and I forgot how to speak",
    "I found a font that looks like a receipt and I mean that as a compliment",
    "your print arrived!! it survived the mail, I'm impressed",
    "we should do a Sunday Type night, I have a whole stack of paper",
    "the tamales place on the corner closed. I'm devastated",
    "ok new rule: no shop talk after 9pm",
    "I booked the flight. arriving Friday morning",
    "the design podcast you sent me is 3 hours long, who has time",
    "I'm sick, not dying, just dramatic",
    "rent is due and my client is 'processing the payment'",
    "can you send me that photo of the bridge from the trip",
    "the neighbor is learning the trumpet. it's going poorly",
    "I dreamt about kerning again",
    "someone on the market is selling 1970s typewriters for nothing",
    "I miss your cooking more than I miss SF, don't tell anyone",
    "the exhibition is free on Sundays, want to go?",
    "today's mood: a serif with a hangover",
    "I finally framed the poster, the wall looks like a real apartment now",
    "when you visit I'll take you to the print shop, you'll lose your mind",
    "I'm printing the zine tonight, come by if you want to see the mess",
    "found a chair on the street, it's mine now, it's beautiful",
    "the water delivery guy knows my name now. I've made it",
    "I'm going to the type fair on Sunday, want to come?",
    "my landlord painted the door blue without asking anyone",
    "the client wants it 'more minimal but with more elements'. I'm fine. I'm fine",
    "I made soup for the first time and it was actually good, I'm as surprised as you",
    "there's a new cafe with no wifi and I got more done there in an hour than all week",
    "I'm at the airport, flight delayed two hours, tell me a story",
    "do you remember the name of that book you lent me in 2016",
    "I finally organized the studio shelves. It will last three days",
    "my neighbor is playing the same song on loop. send help",
    "I had a dream we opened a store together and it was going great until the goat",
    "random: what was the name of that tacos place we loved",
    "I'm doing a no-phone Sunday. You're the only exception. Use it wisely",
]

REPLIES = [
    "yes exactly", "hahaha", "ok deal", "I'll be there", "no idea, ask me tomorrow",
    "sending it now", "omg", "that's what I said!!", "true", "I'm on my way",
    "give me 10 min", "lol ok", "wait really?", "I love that", "no way",
    "I'm dying", "same", "ok but later?", "call me when you can", "classic",
]


def filler_chats() -> None:
    for chat, people, y0, y1 in [
        ("Sofia Mendoza", ["Sofia"], 2014, 2019),
        ("Family", ["Mom", "Sam"], 2014, 2024),
        ("Sunday Type", ["Sofia", "Mario"], 2014, 2019),
        ("Work - Northwind alumni", ["Jess", "Rachel"], 2014, 2024),
    ]:
        for _ in range(700):
            year = rng.randint(y0, y1)
            dt = datetime(year, rng.randint(1, 12), rng.randint(1, 27), rng.randint(9, 23), rng.randint(0, 59))
            author = rng.choice(people + [None, None])
            wa(dt.strftime("%Y-%m-%d %H:%M"), chat, author, rng.choice(CHAT_LINES))
            if rng.random() < 0.55:
                wa((dt + timedelta(minutes=rng.randint(1, 40))).strftime("%Y-%m-%d %H:%M"),
                   chat, rng.choice(people + [None]), rng.choice(REPLIES))
    for _ in range(450):
        year = rng.randint(2014, 2020)
        dt = datetime(year, rng.randint(1, 12), rng.randint(1, 27), rng.randint(9, 23), rng.randint(0, 59))
        tg(dt.strftime("%Y-%m-%d %H:%M"), "Mario Fuentes",
           rng.choice(["Mario", "Alex Rivera"]),
           rng.choice(["the bass line is stuck in my head", "practice moved to wednesday",
                       "listen to this demo, 30 seconds, tell me the drums aren't perfect",
                       "I'm bringing the bad keyboard", "new song idea: it's just one chord for 4 minutes",
                       "the venue is called The Ladder?? incredible", "I'm running late, save me a soda"]))


def filler_notes() -> None:
    titles = [
        ("monday", "The week starts with a list and ends with a different list. "
         "The list is the real work."),
        ("studio rent", "Rent went up again. Doing the math: two more clients like Vidal "
         "and Mesa is stable. One more and it's actually a studio."),
        ("type specimen", "Found a 1974 specimen book at the flea market. The margins are "
         "almost rude. I love it."),
        ("on criticism", "Good critique asks what the work is trying to be. Bad critique "
         "asks what the critic would have made."),
        ("apartment", "The balcony gets sun until 2pm. I moved the desk there and my mood "
         "improved by 40%. Design lesson: light is a material."),
        ("dream", "Dreamed the studio had a storefront and the cat was the receptionist. "
         "Honestly a solid business plan."),
        ("on finishing", "Loose ends inventory: the book, the portfolio, the EP artwork, "
         "the abuela visit. One of these matters more than the others."),
        ("paper", "Ordered three paper samples. The expensive one is obviously the best, "
         "which is how paper works. It knows."),
        ("client email draft", "Drafting a no. The trick is one sentence of no, two sentences "
         "of what I can do instead, and no apologies. Still working on the no apologies part."),
        ("mexico city", "Eleven years of SF weather and I still don't own a real coat. "
         "CDMX has exactly one cold week and it defeats me every year."),
        ("on memory", "I keep finding old chats where I promise things I don't remember promising. "
         "Maybe that's the real reason to keep an archive: not nostalgia, accountability."),
        ("print test", "The spiral print at 300dpi is gorgeous. At 150dpi it looks like regret. "
         "Never let a printer decide your line weights."),
        ("on tools", "New rule: if a tool needs a tutorial, it's a job, not a tool."),
        ("sunday", "Sundays are for walks, markets, and pretending Monday is not real."),
        ("the studio", "Mesa is two desks, one plant, and a printer that only works if you "
         "talk to it first. It is a real studio."),
    ]
    for _ in range(900):
        year = rng.randint(2014, 2024)
        title, body = rng.choice(titles)
        NOTES.append((datetime(year, rng.randint(1, 12), rng.randint(1, 27),
                               rng.randint(8, 23), rng.randint(0, 59)), title, body))


# ===========================================================================
# Writers
# ===========================================================================


def write_emails() -> None:
    path = OUT / "email" / "all-mail.mbox"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    box = mailbox.mbox(str(path))
    box.lock()
    try:
        for dt, frm, to, subject, body in sorted(EMAILS):
            msg = EmailMessage()
            name, addr = PEOPLE[frm]
            msg["From"] = f"{name} <{addr}>"
            msg["To"] = ", ".join(f"{PEOPLE[k][0]} <{PEOPLE[k][1]}>" for k in to)
            msg["Subject"] = subject
            msg["Date"] = format_datetime(dt.replace(tzinfo=timezone(timedelta(hours=-6))))
            msg.set_content(body)
            box.add(msg)
    finally:
        box.unlock()
        box.close()


def write_whatsapp() -> None:
    out = OUT / "whatsapp"
    out.mkdir(parents=True, exist_ok=True)
    for chat, lines in CHATS.items():
        lines = sorted(lines)
        rows = ["Messages and calls are end-to-end encrypted. No one outside of this chat, not even WhatsApp, can read or listen to them."]
        for dt, author, text in lines:
            stamp = dt.strftime("%d/%m/%Y, %H:%M")
            rows.append(f"{stamp} - {author}: {text}" if author else f"{stamp} - {text}")
        safe = chat.replace(" ", "_").replace("/", "-")
        (out / f"{safe}.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")


def write_telegram() -> None:
    out = OUT / "telegram"
    out.mkdir(parents=True, exist_ok=True)
    for i, (chat, lines) in enumerate(TELEGRAMS.items()):
        messages = []
        for j, (dt, author, text) in enumerate(sorted(lines)):
            item: dict = {
                "id": j + 1,
                "type": "message",
                "date": dt.strftime("%Y-%m-%dT%H:%M:%S"),
                "date_unixtime": str(int(dt.timestamp())),
                "text": text,
            }
            if author:
                item["from"] = author
            messages.append(item)
        payload = {
            "name": chat,
            "type": "personal_chat",
            "id": 1000000 + i,
            "messages": messages,
        }
        (out / f"{chat.replace(' ', '_')}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
        )


def write_notes() -> None:
    out = OUT / "notes"
    out.mkdir(parents=True, exist_ok=True)
    for dt, title, body in sorted(NOTES):
        slug = "".join(c if c.isalnum() or c in " -" else "" for c in title).strip().replace(" ", "-").lower()
        path = out / f"{dt.strftime('%Y-%m-%d')}-{slug}.md"
        path.write_text(
            f"---\ntitle: {title}\ndate: {dt.strftime('%Y-%m-%d')}\n---\n\n{body}\n",
            encoding="utf-8",
        )


def main() -> None:
    import shutil

    shutil.rmtree(OUT, ignore_errors=True)
    filler_work()
    filler_family()
    filler_chats()
    filler_notes()
    write_emails()
    write_whatsapp()
    write_telegram()
    write_notes()
    print(f"emails: {len(EMAILS)}  chat lines: {sum(len(v) for v in CHATS.values())}  "
          f"telegrams: {sum(len(v) for v in TELEGRAMS.values())}  notes: {len(NOTES)}")
    print(f"archive written to {OUT}")


if __name__ == "__main__":
    main()
