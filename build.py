#!/usr/bin/env python3
"""Builds the Project Hoto site (hoto.lol) into ./docs. Run: python3 build.py

To add a blog post: write the body HTML in content/posts/<slug>.html,
then add an entry to POSTS below (newest first).
To add an episode: put the audio in podcasts/ and add an entry to EPISODES.
"""
import datetime
import hashlib
import os
import html
import math
import pathlib
import re
import difflib
import shutil

ROOT = pathlib.Path(__file__).parent
OUT = ROOT / "docs"  # GitHub Pages serves main:/docs

SITE = "hoto.lol"
# Versioned stylesheet link. Cloudflare tells browsers to keep site.css for 4 hours,
# while pages are kept for 10 minutes. Putting a hash of the CSS in the link means a
# new page always loads the matching styles, and an unchanged stylesheet stays cached.
import sys
sys.path.insert(0, str(ROOT))
import social_location as SL  # the social location interview (no script)
import where_you_stand as WS  # the "Where do you stand?" questionnaire (no script)
assert SL.css_block() in (ROOT / "site.css").read_text(encoding="utf-8"), \
    "site.css interview rules are out of date: run python3 social_location.py, then build again"
assert WS.css_block() in (ROOT / "site.css").read_text(encoding="utf-8"), \
    "site.css questionnaire rules are out of date: run python3 where_you_stand.py, then build again"
CSS_VERSION = hashlib.sha256((ROOT / "site.css").read_bytes()).hexdigest()[:10]
CSS_LINK = f'<link rel="stylesheet" href="/site.css?v={CSS_VERSION}">'

POSTS = [
    {
        "slug": "the-study-the-casino-interrupted",
        "title": "The study the casino interrupted",
        "date": "2026-12-25",
        "summary": "Researchers were three years into tracking the mental health of 1,420 children in North Carolina when a tribe began paying casino profits to every member. What changed in the children, what did not, and what the study cannot show.",
    },
    {
        "slug": "the-grandmothers-on-the-bench",
        "title": "The grandmothers on the bench",
        "date": "2026-12-23",
        "summary": "Zimbabwe had fewer than twenty psychiatrists. One of them trained grandmothers to deliver talk therapy on clinic benches, and a 2016 trial tested whether it worked.",
    },
    {
        "slug": "the-town-that-opened-its-doors",
        "title": "The town that opened its doors",
        "date": "2026-12-23",
        "summary": "For about seven hundred years, families in Geel, Belgium, have taken people with mental illness into their homes. How it works, what the evidence shows, and why fewer families do it now.",
    },
    {
        "slug": "sane-in-insane-places",
        "title": "Sane in insane places",
        "date": "2026-12-23",
        "summary": "In 1973 David Rosenhan reported that healthy volunteers had been admitted to psychiatric hospitals. Decades later a journalist went through his files and found that the record did not match the paper.",
    },
    {
        "slug": "the-village-that-forgot-what-time-it-was",
        "title": "The village that forgot what time it was",
        "date": "2026-12-23",
        "summary": "In 1931 researchers moved into an Austrian village where the mill had closed and most families were out of work. What they recorded about time, money and children's Christmas wishes.",
    },
    {
        "slug": "the-disease-of-wanting-to-be-free",
        "title": "The disease of wanting to be free",
        "date": "2026-12-23",
        "summary": "In 1851 a Southern physician told his colleagues that enslaved people who ran away were suffering from a disease. He named it and prescribed a treatment.",
    },
    {
        "slug": "the-blue-horse-of-trieste",
        "title": "The blue horse of Trieste",
        "date": "2026-12-23",
        "summary": "How Trieste closed its psychiatric hospital in the 1970s, what the city built in its place, and the cuts proposed in 2021.",
    },
    {
        "slug": "the-man-in-the-nixon-mask",
        "title": "The man in the Nixon mask",
        "date": "2026-12-23",
        "summary": "In 1972 a psychiatrist in a mask told his profession's convention that he was gay. What the speech changed in the diagnostic manual, and what it did not.",
    },
    {
        "slug": "we-are-naturally-activists",
        "title": "We are naturally activists",
        "date": "2026-11-26",
        "summary": "An angry case for accountability and action: the 1968 intercom study, toddlers who help without being asked, breakfast at St. Augustine's, and why I want to be the one who gets up.",
    },
    {
        "slug": "a-liveable-future-is-possible-for-philly",
        "title": "A liveable future is possible for Philly",
        "date": "2026-11-17",
        "summary": "A sourced, hopeful look at what makes Philadelphia hard to live in (poverty, rent, heat, gun violence, transit) and the real programs and neighbors already building a more liveable city.",
    },
    {
        "slug": "we-made-it-okay-to-talk",
        "title": "We made it okay to talk. Getting help is still too hard.",
        "date": "2026-11-10",
        "summary": "A student on the gap between talking about mental health and finding care: 137 million people in shortage areas, providers with full caseloads, and four small things to try this week.",
    },
    {
        "slug": "the-queue-is-the-policy",
        "title": "The queue is the policy: who pays the hidden time tax?",
        "date": "2026-11-10",
        "summary": "A student's argument that waiting quietly decides who can use a system: Social Security phone wait times, who can afford to hold, my own disability insurance paperwork, and one redesign.",
    },
    {
        "slug": "what-the-panthers-and-king-both-saw-about-poverty",
        "title": "What the Black Panthers and Dr. King both saw about poverty",
        "date": "2026-11-10",
        "summary": "Why I think the Black Panther Party and Martin Luther King Jr. belong in one story: free breakfast, a guaranteed income, and why the FBI went after both.",
    },
    {
        "slug": "why-i-think-everyone-should-try-therapy",
        "title": "Why I think everyone should try therapy",
        "date": "2026-11-07",
        "summary": "Why I think everyone should try therapy at least once, and what surprised me in school.",
    },
    {
        "slug": "why-so-many-of-us-feel-lonely",
        "title": "Why so many of us feel lonely",
        "date": "2026-11-06",
        "summary": "What the Surgeon General's report on loneliness found, and what couples therapy says about needing people.",
    },
    {
        "slug": "what-fights-are-really-asking",
        "title": "What fights are really asking",
        "date": "2026-11-06",
        "summary": "What Emotionally Focused Therapy taught me about fights: why many fights are a protest, the negative cycle, and what's under the anger.",
    },
    {
        "slug": "who-was-your-secure-base",
        "title": "Who was your secure base? What attachment theory taught me",
        "date": "2026-11-06",
        "summary": "What attachment theory says about love: Bowlby's report, Ainsworth's Strange Situation, the love quiz, earned security, and the feminist critique.",
    },
    {
        "slug": "why-mental-health-matters",
        "title": "Why mental health matters",
        "date": "2026-11-06",
        "summary": "Half of mental health conditions start by age 14, and many people wait years for help.",
    },
    {
        "slug": "learning-to-apologize-and-move-on",
        "title": "Learning how to apologize, and how to move on",
        "date": "2026-11-06",
        "summary": "What couples research and restorative justice taught me about apologizing, guilt versus shame, and letting myself move on.",
    },
    {
        "slug": "why-we-blame-the-person-instead-of-the-situation",
        "title": "Why we blame the person instead of the situation",
        "date": "2026-11-06",
        "summary": "Why we judge others harder than ourselves: the Castro essays, the Good Samaritan study, and how culture shapes blame.",
    },
    {
        "slug": "how-competition-wears-down-the-people-at-the-bottom",
        "title": "How competition wears down the people at the bottom",
        "date": "2026-11-06",
        "summary": "Survival of the fittest, Adam Smith's sympathy, the Matthew effect, the Whitehall study, and mutual aid.",
    },
    {
        "slug": "why-therapists-learn-cultural-humility",
        "title": "Why therapists learn cultural humility",
        "date": "2026-11-06",
        "summary": "Some history first: the Tuskegee study, cultural competence, and two doctors in Oakland who offered the word humility.",
    },
    {
        "slug": "socialism-starts-with-culture-philadelphia",
        "title": "Socialism starts with culture: Philadelphia",
        "date": "2026-11-06",
        "summary": "Why I think neighbors practice sharing before a country votes for it, Gramsci's war of position, and what Philly has shared since 1731.",
    },
    {
        "slug": "who-raises-a-kid",
        "title": "Who raises a kid? Bronfenbrenner's circles",
        "date": "2026-11-05",
        "summary": "Urie Bronfenbrenner's map of everything that raises a kid, and what it changed about how I think about blame.",
    },
    {
        "slug": "the-person-is-not-the-problem",
        "title": "The person is not the problem: what narrative therapy taught me",
        "date": "2026-11-05",
        "summary": "Michael White and David Epston's narrative therapy, and how it changed the way I talk about homelessness.",
    },
    {
        "slug": "the-identified-patient",
        "title": "The identified patient: what one struggling kid can be carrying",
        "date": "2026-11-05",
        "summary": "The family therapy idea of the identified patient, and where I see it outside the therapy room.",
    },
    {
        "slug": "who-gets-to-be-the-thinker",
        "title": "Who gets to be called a thinker? Gramsci and Collins",
        "date": "2026-11-05",
        "summary": "Gramsci on who gets the title of thinker, and Patricia Hill Collins on knowledge built outside universities.",
    },
    {
        "slug": "intergenerational-trauma-vietnamese-americans",
        "title": "My parents never had a word for it: intergenerational trauma",
        "date": "2026-11-05",
        "summary": "Intergenerational trauma as a Vietnamese American: the rules of my house, and why they made sense.",
    },
    {
        "slug": "somewhere-to-put-it",
        "title": "Somewhere to put it: what society owes kids with nowhere to go",
        "date": "2026-11-03",
        "summary": "Why so many kids have nowhere to put their anger: who public space is for, how Bronx kids invented hip hop as their own outlet, and what we choose to pay for.",
    },
    {
        "slug": "the-story-my-family-handed-me",
        "title": "The story my family handed me",
        "date": "2026-11-03",
        "summary": "My story in scenes: growing up Vietnamese American in Pennsylvania, moving to San Diego, a role-play in therapy school, and what's helping me.",
    },
    {
        "slug": "do-you-know-the-number-988",
        "title": "Do you know the number for a mental health emergency?",
        "date": "2026-11-03",
        "summary": "988, the free and confidential crisis line most people still haven't heard of.",
    },
    {
        "slug": "where-power-and-identity-cross",
        "title": "Where power and identity cross: intersectionality through Foucault",
        "date": "2026-11-02",
        "summary": "A student reads Kimberl\u00e9 Crenshaw's intersectionality next to Michel Foucault's ideas about power, knowledge and categories. Foucault never used the word. Putting them together is my own reading.",
    },
    {
        "slug": "who-gets-measured-and-who-does-the-measuring",
        "title": "Who gets measured, and who does the measuring",
        "date": "2026-10-28",
        "summary": "A reading of two school debates, behavior scores and AI glasses at exams, through Michel Foucault's idea of the examination. My own reading, not his voice.",
    },
    {
        "slug": "the-rules-nobody-said-out-loud",
        "title": "The rules nobody said out loud",
        "date": "2026-10-27",
        "summary": "A student on the unspoken rules families run on: a quick test to find yours, why they made sense once, where I caught myself running mine, and three ways to spot your own.",
    },
    {
        "slug": "what-therapy-ethics-codes-miss-about-culture",
        "title": "What therapy ethics codes get right and miss about culture",
        "date": "2026-10-27",
        "summary": "A student's read of the AAMFT and CAMFT codes of ethics through a multicultural lens: where they ask for respect and awareness, and where they stop short on power, privilege and systems.",
    },
    {
        "slug": "is-there-a-perfect-income",
        "title": "Is there a perfect income? Why happiness seems to level off",
        "date": "2026-10-27",
        "summary": "A student reads the research on money and happiness: the famous $75,000 plateau, the studies that challenged it, and why more income matters less the more you have.",
    },
    {
        "slug": "love-that-showed-up-as-food",
        "title": "Love that showed up as food: growing up in a quiet Vietnamese American home",
        "date": "2026-10-27",
        "summary": "A student's story about a home where love came through cooking and fixing things instead of words, where that came from, and what I'm still working on as a future therapist.",
    },
    {
        "slug": "privilege-is-everything-you-never-had-to-think-about",
        "title": 'Privilege is everything you never had to think about',
        "date": "2026-10-27",
        "summary": "A blunt student take on privilege: the list of things that were easy that you never noticed were easy, and how to start seeing your own.",
    },
    {
        "slug": "one-roll-of-toilet-paper",
        "title": "One roll of toilet paper: what a week of scarcity taught me",
        "date": "2026-10-27",
        "summary": "A student's honest look at a class assignment where one roll had to last a week: how scarcity takes up headspace, why my frugality is a choice, and what it means for the clients I want to help.",
    },
    {
        "slug": "the-i-am-poem-who-we-say-we-are",
        "title": 'The "I Am" poem and who we say we are',
        "date": "2026-10-27",
        "summary": "A student on writing an \"I Am\" poem for a capstone class: where people start, why heritage lines carry so much, and why reading it out loud was the hard part.",
    },
    {
        "slug": "we-didnt-all-start-at-the-same-line",
        "title": "Social privilege: we didn't all start at the same line",
        "date": "2026-10-27",
        "summary": "A student's honest take on social privilege: a privilege-walk video, the statement that caught me off guard, why effort isn't the whole story, and a short exercise to find your own line.",
    },
    {
        "slug": "social-location-where-you-stand",
        "title": 'Social location: where you stand decides what you see',
        "date": "2026-10-27",
        "summary": "A blunt student take on social location: the stack of race, class, family and culture that decides what you notice, what you miss, and what you call normal.",
    },
    {
        "slug": "what-a-freudian-slip-can-and-cannot-tell-us",
        "title": 'What a Freudian slip can and cannot tell us',
        "date": "2026-10-27",
        "summary": "A student's look at Freud, slips of the tongue, and the unconscious: what Freud claimed, what researchers found since, and where schemas and attachment theory fit.",
    },
    {
        "slug": "what-arendt-meant-by-the-banality-of-evil",
        "title": 'What Arendt meant by the banality of evil',
        "date": "2026-10-27",
        "summary": "Hannah Arendt watched Adolf Eichmann's trial and coined a phrase people still misread. What she claimed, what critics say, and why thinking matters.",
    },
    {
        "slug": "philly-protests-and-rallies-this-week",
        "title": 'Philadelphia protests and rallies, late October to early November',
        "date": "2026-10-27",
        "summary": "A sourced, plain list of public protests, rallies, and vigils in Philadelphia through November 7, with what is uncertain.",
    },
    {
        "slug": "what-we-teach-men-about-pain",
        "title": 'What we teach men about pain: stigma, silence, and the help that misses them',
        "date": "2026-10-27",
        "summary": "Why help so often fails to reach men: what the CDC and NIMH numbers show, what may be missed, and the rules many of us inherit.",
    },
    {
        "slug": "fearless-speech-for-regular-people",
        "title": 'Fearless speech for regular people: parrhesia meets boundary scripts',
        "date": "2026-10-28",
        "summary": "Foucault's idea of parrhesia, what it is not, and four short boundary sentences for work and family.",
    },
    {
        "slug": "you-are-not-the-problem-but-the-label-might-be",
        "title": 'When a label becomes the problem: power/knowledge meets diagnosis',
        "date": "2026-10-27",
        "summary": 'Foucault on power, knowledge and norms: labels can help people, and it is still fair to ask who decided where the line goes.',
    },
    {
        "slug": "the-watcher-in-your-pocket",
        "title": 'The watcher in your pocket: the panopticon meets social media',
        "date": "2026-10-26",
        "summary": 'How a prison design from 1786 explains why we edit ourselves online, and one small thing to try this week.',
    },
    {
        "slug": "when-watching-students-becomes-the-lesson",
        "title": "When watching students becomes the lesson",
        "date": "2026-10-24",
        "summary": "Schools collect more data on students than ever. They should have to show it helps, explain it, and let people push back when it is wrong.",
    },
    {
        "slug": "a-school-should-be-a-harbor",
        "title": "A school should be a harbor",
        "date": "2026-10-24",
        "summary": "Eight small, testable ways to make a school feel safe: private help, a calm start, a quiet room, meals without shame, and rules that listen.",
    },
    {
        "slug": "a-most-agreeable-war",
        "title": "A most agreeable war",
        "date": "2026-10-23",
        "summary": "An essay in the manner of an old drawing-room novel: on the pride of the men who start wars and the prejudice of the people asked to cheer them on.",
    },
    {
        "slug": "what-im-learning-about-third-parties",
        "title": "What I'm learning about third parties",
        "date": "2026-10-23",
        "summary": "Most Americans say they want a third major party and almost none vote for one. A sourced explainer on why third parties lose, what they win anyway, and the reforms already changing the rules.",
    },
    {
        "slug": "a-rest-from-happiness",
        "title": "A rest from happiness",
        "date": "2026-10-23",
        "summary": "Being happy is good. Being expected to be happy all the time is work, and work needs breaks. On giving yourself permission to just be okay.",
    },
    {
        "slug": "how-great-thinkers-are-made",
        "title": "How great thinkers are made",
        "date": "2026-10-23",
        "summary": "Six habits that build a sharper mind, from reading the originals to arguing with people who disagree.",
    },
]

EPISODES = [
    {
        "slug": "is-toxic-happiness-making-us-miserable",
        "title": "Is Toxic Happiness Making Us Miserable?",
        "date": "2026-10-24",
        "length": "7 min",
        "summary": "Is the pressure to always be happy making us miserable? An audio episode.",
        "audio": "/podcasts/is-toxic-happiness-making-us-miserable.m4a",
        "overview": [],
    },
    {
        "slug": "a-study-on-happiness",
        "title": "A Study on Happiness",
        "date": "2026-10-23",
        "length": "9 min",
        "summary": "What happiness really is, why change matters, and why learning every side of politics can help us know ourselves.",
        "audio": "/podcasts/why-modern-happiness-is-broken.m4a",
        "overview": [
            "Hi, and welcome to a study on happiness. I believe happiness is worth studying as carefully as we study anything else, because it shapes every part of how we live.",
            "We often think happiness means feeling joyful all the time. But real happiness is quieter than that. It's contentment. It's being at peace with your own life, even when that life is hard. Every generation in history has faced turmoil, loss, and struggle. The people who found happiness didn't escape those things. They learned to carry them.",
            "I believe God built change into the world. Change can feel frightening, but it's also how we grow. Maybe change is part of a larger design, one meant to protect us and move us toward something better.",
            "If happiness can be studied, then so can the society around us. I'll be honest. I don't know where I stand on politics yet. But I know I don't want to be apolitical. I believe every ideology has its strengths and its blind spots. And if more of us took the time to really understand them, I think we'd gain something powerful: self-awareness, and a clearer sense of who we are.",
            "That's what this country is supposed to be about. Freedom. The freedom to be whoever we want to be. So I want to ask hard questions, like whether the Constitution should be updated to reflect who we are today. Over the past century, America has become far more diverse. Maybe our founding rules should grow with the people they serve.",
            "So let's ask the big questions together. What makes a life feel full? And how can we build a country where more people get to feel that way?",
        ],
    },
]

# ---------------------------------------------------------------------------
# Editorial framing. Kept separate from POSTS and EPISODES so adding a post or
# an episode stays a one-place edit. Every essay is led by the question it asks.
#   question: the hard question the essay works on (shown above the title)
#   theme:    which shelf it sits on in the question index
#   kind:     Essay, Opinion, Sourced explainer, or Video script (opinion is always labeled)
#   sit:      one question for the reader to sit with at the end
#   related:  slug of one essay to read next
#   voices:   thinkers the essay itself names (never add names it doesn't use)
#   corrections: optional list of ("YYYY-MM-DD", "what changed"), shown at the top
# ---------------------------------------------------------------------------
THEMES = ["Politics and civic life", "Schools", "Mind and how to live", "Mental health"]

FRAMING = {
    "the-study-the-casino-interrupted": {
        "question": "What changes in a child when a family's income rises, and what does not?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "Which of a child's troubles would you expect money to reach, and which not?",
        "related": "the-village-that-forgot-what-time-it-was",
        "voices": [],
    },
    "the-grandmothers-on-the-bench": {
        "question": "What if part of the answer to the therapist shortage is already sitting in the neighborhood?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "Who has been a grandmother on the bench in your life?",
        "related": "the-town-that-opened-its-doors",
        "voices": [],
        "corrections": [
            ("2026-12-25", "An earlier version merged two referral steps into one sentence. After the third session, patients whose scores worsened or who reported suicidal thoughts were assessed by a psychiatrist. After six sessions, patients who had not improved or who reported suicidal thoughts were referred to a supervisor. The paragraph now says so, and the six-month percentages are described as averages across clinics."),
        ],
    },
    "the-town-that-opened-its-doors": {
        "question": "What would it take for people with mental illness to belong somewhere other than an institution?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "Could your block make room for one more person at the table?",
        "related": "the-blue-horse-of-trieste",
        "voices": [],
        "corrections": [
            ("2026-12-25", "An earlier version dated all three daily cost figures to 2014. The source gives the family care figure as current when it was written and the two comparison figures as 2014 figures. Further placement criteria from the same source were added."),
        ],
    },
    "sane-in-insane-places": {
        "question": "What do we do when a study we were taught turns out to be wrong?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "Which idea do you believe because it fits what you already think?",
        "related": "the-man-in-the-nixon-mask",
        "voices": [],
    },
    "the-village-that-forgot-what-time-it-was": {
        "question": "What does work give us besides a paycheck?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "Where else could people find structure, company and purpose?",
        "related": "the-grandmothers-on-the-bench",
        "voices": [],
        "corrections": [
            ("2026-12-25", "An earlier version said the mill shut down in 1929. The study records a closure in stages, from July 1929 until the looms stopped in February 1930."),
        ],
    },
    "the-disease-of-wanting-to-be-free": {
        "question": "Is this person sick, or is the situation?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "When have you been called the problem for reacting to something real?",
        "related": "the-identified-patient",
        "voices": [],
    },
    "the-blue-horse-of-trieste": {
        "question": "When you close an institution, what do you owe the people who lived in it?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "What would a place to belong look like in your city?",
        "related": "the-town-that-opened-its-doors",
        "voices": [],
    },
    "the-man-in-the-nixon-mask": {
        "question": "Who decides what counts as a mental illness?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "Which of today's certainties might look wrong in fifty years?",
        "related": "the-disease-of-wanting-to-be-free",
        "voices": [],
        "corrections": [
            ("2026-12-25", "An earlier version said that by the association's own classification the speaker was mentally ill. The manual classified homosexuality as a disorder. It did not diagnose him. The sentence now says that."),
        ],
    },
    "we-are-naturally-activists": {
        "question": "If we all see what's wrong, why does almost nobody get up?",
        "theme": "Politics and civic life",
        "kind": "Opinion",
        "note": "My own argument, organized with AI help from published sources and my own interview answers, then reviewed by me.",
        "sit": "What is one thing you could promise a group of people this month, and then keep?",
        "related": "what-the-panthers-and-king-both-saw-about-poverty",
        "voices": ["John Darley", "Bibb Latan\u00e9", "Peter Kropotkin", "Karl Marx", "Paulo Freire", "Frederick Douglass", "Grace Lee Boggs"],
    },
    "a-liveable-future-is-possible-for-philly": {
        "question": "What would it take for Philadelphia to be a city where working people can afford to stay, breathe and get around?",
        "theme": "Politics and civic life",
        "kind": "Sourced explainer",
        "note": "My own argument, organized with AI help and checked against published sources.",
        "sit": "Which of these things already exists on your block, and which one would you want to help build?",
        "related": "socialism-starts-with-culture-philadelphia",
        "voices": [],
    },
    "we-made-it-okay-to-talk": {
        "question": "What happens after someone finally asks for help?",
        "theme": "Mental health",
        "kind": "Essay",
        "note": "Organized with AI help and checked against published government sources.",
        "sit": "When you or someone close to you tried to find help, what got in the way?",
        "related": "why-i-think-everyone-should-try-therapy",
        "voices": [],
    },
    "the-queue-is-the-policy": {
        "question": "Who gets screened out when the only way in is a long wait?",
        "theme": "Politics and civic life",
        "kind": "Essay",
        "note": "My own argument and experience, organized with AI help and checked against published sources.",
        "sit": "What wait, form or phone line has worn you down, and who could afford to skip it?",
        "related": "privilege-is-everything-you-never-had-to-think-about",
        "voices": ["Annie Lowrey"],
    },
    "what-the-panthers-and-king-both-saw-about-poverty": {
        "question": "What did the Black Panthers and Dr. King have in common?",
        "theme": "Politics and civic life",
        "kind": "Sourced explainer",
        "note": "Drafted with AI help from published sources, then reviewed by me.",
        "sit": "What need on your block could neighbors meet together?",
        "related": "socialism-starts-with-culture-philadelphia",
        "voices": ["Martin Luther King Jr.", "Huey P. Newton", "Bobby Seale", "Fred Hampton", "Alondra Nelson"],
        "corrections": [
            ("2026-11-13", "I wrote that the FBI feared a messiah who could unify Black Americans. The FBI's words were about unifying the Black nationalist movement, and it named King as a possible one if he gave up nonviolence. I fixed the sentence."),
        ],
    },
    "somewhere-to-put-it": {
        "question": "Where is a kid supposed to put the anger?",
        "theme": "Mental health",
        "kind": "Essay",
        "note": "Drafted with AI help from my voice memo and published sources, then reviewed by me.",
        "sit": "When you were a teenager and had nowhere to be, where did you go, and who was there?",
        "related": "what-we-teach-men-about-pain",
        "voices": ["Henri Lefebvre", "Robert Merton", "Elijah Anderson", "Avery Gordon", "\u00c9mile Durkheim"],
    },
    "where-power-and-identity-cross": {
        "question": "Who decides which boxes a person gets sorted into?",
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "note": "Drafted with AI help from published sources and my earlier posts, then reviewed by me.",
        "sit": "Which parts of your life cross in a way no form has ever asked about?",
        "related": "social-location-where-you-stand",
        "voices": ["Kimberl\u00e9 Crenshaw", "Michel Foucault", "Nancy Fraser"],
    },
    "is-there-a-perfect-income": {
        "question": "Is there an amount of money after which more stops making us happier?",
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "sit": "If you have a number in your head, what would it actually protect you from?",
        "related": "one-roll-of-toilet-paper",
        "voices": ["Daniel Kahneman", "Angus Deaton", "Matthew Killingsworth", "Barbara Mellers", "Andrew Jebb", "Erzo Luttmer"],
    },
    "what-a-freudian-slip-can-and-cannot-tell-us": {
        "question": "When a word slips out, does it mean anything?",
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "sit": "Think of a time a word slipped out. Were you tired or rushing, or was something else on your mind?",
        "related": "what-arendt-meant-by-the-banality-of-evil",
        "voices": ["Sigmund Freud", "John Bowlby", "Mary Ainsworth"],
    },
    "what-arendt-meant-by-the-banality-of-evil": {
        "question": "How do ordinary people take part in terrible things without deciding anything?",
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "sit": "When did you last repeat a phrase from your workplace or school without checking what it meant?",
        "related": "the-watcher-in-your-pocket",
        "voices": ["Hannah Arendt", "Bettina Stangneth"],
    },
    "philly-protests-and-rallies-this-week": {
        "question": "What does taking part in public life look like in my city this week?",
        "theme": "Politics and civic life",
        "kind": "Sourced explainer",
        "note": "A list, not an endorsement; not affiliated with any group listed.",
        "sit": "What is one way you take part in your community, and what would it take to try another?",
        "related": "what-im-learning-about-third-parties",
        "voices": [],
        "corrections": [
            ("2026-11-13", "Every event on this list has now passed, and so has Election Day. I'm keeping the page up as a record of what was planned in late October 2026."),
            ("2026-11-13", "I changed the Inquirer date to October 17, 2026, the date in the article's link, and took out the words at City Hall because I couldn't confirm where that rally was."),
        ],
    },
    "what-we-teach-men-about-pain": {
        "question": "Why does help so often fail to reach men?",
        "theme": "Mental health",
        "kind": "Sourced explainer",
        "sit": "What did you learn, growing up, about what to do with a hard feeling?",
        "related": "you-are-not-the-problem-but-the-label-might-be",
        "voices": [],
    },
    "the-watcher-in-your-pocket": {
        "question": 'Do you act differently when you think someone might be watching?',
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "sit": 'Which of your habits would change if nobody could see them?',
        "related": "when-watching-students-becomes-the-lesson",
        "voices": ['Michel Foucault', 'Jeremy Bentham'],
    },
    "you-are-not-the-problem-but-the-label-might-be": {
        "question": 'Who decides what counts as normal?',
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "sit": 'Which labels do you carry, and what do they leave out?',
        "related": "when-watching-students-becomes-the-lesson",
        "voices": ['Michel Foucault'],
    },
    "fearless-speech-for-regular-people": {
        "question": 'What does it cost you to say the true thing, and is it worth it?',
        "theme": "Mind and how to live",
        "kind": "Sourced explainer",
        "sit": 'What is one sentence you have been rehearsing, and what would it cost to say it?',
        "related": "when-watching-students-becomes-the-lesson",
        "voices": ['Michel Foucault'],
    },
    "when-watching-students-becomes-the-lesson": {
        "question": "What do students learn when someone is always watching?",
        "theme": "Schools",
        "kind": "Essay",
        "sit": "Who should get to decide what counts as a warning sign in a student's life?",
        "related": "a-school-should-be-a-harbor",
        "voices": ["Michel Foucault"],
    },
    "a-school-should-be-a-harbor": {
        "question": "What should school feel like?",
        "theme": "Schools",
        "kind": "Essay",
        "sit": "Think of a school you went to. What small thing made you feel wanted, or unwanted, and did anyone in charge know?",
        "related": "when-watching-students-becomes-the-lesson",
        "voices": [],
    },
    "a-most-agreeable-war": {
        "question": "Who starts wars, and who pays for them?",
        "theme": "Politics and civic life",
        "kind": "Essay",
        "sit": "When did you last change your mind about people you had judged from far away, and what changed it?",
        "related": "when-watching-students-becomes-the-lesson",
        "voices": ["Jane Austen"],
    },
    "what-im-learning-about-third-parties": {
        "question": "Why do Americans want a third party but almost never vote for one?",
        "theme": "Politics and civic life",
        "kind": "Sourced explainer",
        "sit": "If your vote could never be wasted, who would you vote for?",
        "related": "fearless-speech-for-regular-people",
        "voices": ["Maurice Duverger", "Richard Hofstadter"],
        "corrections": [
            ("2026-11-13", "Updated after the November 3, 2026 election. Dan Osborn lost to Pete Ricketts in early unofficial results, Jeff Merkley and Ned Lamont both won, Alaska voted on repealing ranked-choice voting again, and nineteen states now ban it."),
            ("2026-11-13", "I also fixed my fusion voting history. It wasn't banned everywhere in the 1890s. It was common in the 1800s, and Republican lawmakers started rolling it back after the Populists used it. New Hampshire allows full fusion too, and Oregon allows a partial version."),
        ],
    },
    "a-rest-from-happiness": {
        "question": "Is the pressure to be happy making us less happy?",
        "theme": "Mind and how to live",
        "kind": "Essay",
        "sit": "Where in your week are you performing a feeling you don't have, and who is it for?",
        "related": "how-great-thinkers-are-made",
        "voices": ["Arlie Hochschild"],
    },
    "how-great-thinkers-are-made": {
        "question": "How does anyone learn to think well?",
        "theme": "Mind and how to live",
        "kind": "Essay",
        "sit": "What is the one problem you could spend twenty years thinking about?",
        "related": "a-rest-from-happiness",
        "voices": ["Aristotle", "Hobbes", "Madison", "Arendt", "Rawls"],
    },
    "why-i-think-everyone-should-try-therapy": {
        "question": "What keeps people from trying therapy?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "What's one thing that has kept you from trying therapy?",
        "related": "what-we-teach-men-about-pain",
        "voices": ["John Norcross", "Kenneth Howard"],
    },
    "why-so-many-of-us-feel-lonely": {
        "question": "Why do so many of us feel lonely?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "Who's someone you could reach out to today?",
        "related": "what-we-teach-men-about-pain",
        "voices": ["Vivek Murthy", "Sue Johnson", "John Bowlby", "James Coan"],
    },
    "what-fights-are-really-asking": {
        "question": "When someone you love yells about the dishes, what are they really asking?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "What do you think your last argument was really asking?",
        "related": "the-rules-nobody-said-out-loud",
        "voices": ["Sue Johnson", "Les Greenberg"],
    },
    "who-was-your-secure-base": {
        "question": "Who was a secure base for you?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "Who was a secure base for you?",
        "related": "what-a-freudian-slip-can-and-cannot-tell-us",
        "voices": ["John Bowlby", "Mary Ainsworth", "Cindy Hazan", "Phillip Shaver", "Michael Rutter"],
    },
    "why-mental-health-matters": {
        "question": "Why do so many of us wait years to get help?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "What's one thing you wish someone had told you about mental health when you were 14?",
        "related": "what-we-teach-men-about-pain",
        "voices": ["Ronald Kessler", "Philip Wang"],
    },
    "learning-to-apologize-and-move-on": {
        "question": "What did your family teach you about saying sorry?",
        "theme": "Mind and how to live",
        "kind": "Video script",
        "sit": "What did your family teach you about saying sorry?",
        "related": "the-rules-nobody-said-out-loud",
        "voices": ["John Gottman", "Ed Tronick", "Bren\u00e9 Brown", "Howard Zehr"],
    },
    "why-we-blame-the-person-instead-of-the-situation": {
        "question": "Why do we call other people jerks and ourselves just having a bad day?",
        "theme": "Mind and how to live",
        "kind": "Video script",
        "sit": "When's a time someone gave you the benefit of the doubt?",
        "related": "you-are-not-the-problem-but-the-label-might-be",
        "voices": ["Lee Ross", "John Darley", "Daniel Batson", "Joan Miller"],
    },
    "how-competition-wears-down-the-people-at-the-bottom": {
        "question": "If competition makes us better, why does it wear down the people at the bottom?",
        "theme": "Politics and civic life",
        "kind": "Video script",
        "sit": "Where in your life do you feel like you're always competing?",
        "related": "we-didnt-all-start-at-the-same-line",
        "voices": ["Herbert Spencer", "Adam Smith", "Robert Merton", "Michael Marmot", "Peter Kropotkin"],
        "corrections": [
            ("2026-11-13", "I wrote that the heart disease gap in the Whitehall study stayed above three times even after counting smoking, blood pressure, and cholesterol. That was wrong. The gap was about three and a half times before those factors, and they explained less than half of it."),
        ],
    },
    "why-therapists-learn-cultural-humility": {
        "question": "Can you ever finish learning about someone else's culture?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "What's something you had to unlearn about another culture?",
        "related": "what-therapy-ethics-codes-miss-about-culture",
        "voices": ["Melanie Tervalon", "Jann Murray-Garc\u00eda", "Terry Cross"],
    },
    "socialism-starts-with-culture-philadelphia": {
        "question": "Can a culture get more socialist before its politics do?",
        "theme": "Politics and civic life",
        "kind": "Video script",
        "sit": "What does your block already share?",
        "related": "what-im-learning-about-third-parties",
        "voices": ["Antonio Gramsci"],
    },
    "who-raises-a-kid": {
        "question": "When a kid struggles, who should we look at?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "Which circle are you part of?",
        "related": "a-school-should-be-a-harbor",
        "voices": ["Urie Bronfenbrenner"],
    },
    "the-person-is-not-the-problem": {
        "question": "What changes when we separate a person from their problem?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "Which words do you use for people that make a hard moment sound like who they are?",
        "related": "you-are-not-the-problem-but-the-label-might-be",
        "voices": ["Michael White", "David Epston"],
    },
    "the-identified-patient": {
        "question": "What is the person we call the problem carrying for everyone else?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "Who gets called the problem in your family, school or city, and what might they be carrying?",
        "related": "you-are-not-the-problem-but-the-label-might-be",
        "voices": ["Don D. Jackson", "Virginia Satir"],
    },
    "who-gets-to-be-the-thinker": {
        "question": "Who gets to be called a thinker?",
        "theme": "Politics and civic life",
        "kind": "Video script",
        "sit": "Whose work in your community deserves more credit?",
        "related": "where-power-and-identity-cross",
        "voices": ["Antonio Gramsci", "Patricia Hill Collins"],
    },
    "intergenerational-trauma-vietnamese-americans": {
        "question": "What gets passed down when a family never had a word for it?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "What rule did your family live by?",
        "related": "love-that-showed-up-as-food",
        "voices": [],
    },
    "the-story-my-family-handed-me": {
        "question": "What would you name the story your family handed you?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "What would you name the story your family handed you?",
        "related": "love-that-showed-up-as-food",
        "voices": ["Michael White"],
    },
    "do-you-know-the-number-988": {
        "question": "What do you call when your mind is the emergency?",
        "theme": "Mental health",
        "kind": "Video script",
        "sit": "Who is one person you could tell about 988 this week?",
        "related": "what-we-teach-men-about-pain",
        "voices": [],
    },
}

# The question each episode works on, by episode slug (optional).
EPISODE_QUESTIONS = {
    "a-study-on-happiness": "What makes a life feel full?",
}

RULES = [
    ("I try to label my opinions.", "When a piece is my view, it says so. Opinion pieces are marked on the index."),
    ("I try to link my sources.", "Facts link to where they come from. Uncertain parts are marked as uncertain."),
    ("I try to make room for disagreement.", "The strongest fair objection belongs inside the essay, not outside it."),
    ("I fix mistakes when I catch them.", "If something turns out wrong, I correct it at the top of the post, with the date and what changed."),
]

# Where I start from: ideals borrowed from Heart of the Ozarks (hoto.org), a community
# nonprofit in Springfield, Missouri. Project Hoto is not affiliated with them.
IDEALS = [
    ("Neighbors look after neighbors.", "Storms, layoffs, hunger and family crises hit whole towns at once. I start from the belief that we owe each other help when they do."),
    ("Help now, and a way forward.", "Good help meets the urgent need today and leaves people more able to run their own lives tomorrow. I try to judge policies by both."),
    ("Watch for who falls through the cracks.", "Every rule and program misses someone. I try to name who, and why."),
    ("Everyone has something to give.", "Nobody is only a receiver. A good system leaves room for people to give back, in time, skill or care."),
    ("Start local.", "Big questions land on real streets. Neighbors, local businesses, libraries, faith groups and volunteers are often the first to show up, and I want to learn from them."),
]

IDEALS_CREDIT = ('These ideals borrow from <a href="https://hoto.org/" rel="noopener">Heart of the Ozarks</a>, a community nonprofit '
                 "in Springfield, Missouri, that pairs emergency help with tools for the long run. hoto.lol is not affiliated with them.")

# My background: taken only from Nick's own resume (shared 2026-11-09). Plain and humble, no hour counts or titles stacked up.
BACKGROUND = """<h2 id="background">My background</h2>
<p>Here's a little about where I've been, so you know where my opinions come from.</p>
<ul>
<li>I studied psychology at San Diego State University, with a minor in Counseling and Social Change. Now I'm working toward a master's in Marriage and Family Therapy at Alliant International University.</li>
<li>For almost two years, I worked one on one with kids and their families as a behavior interventionist at Easterseals Southern California.</li>
<li>At San Diego State, I was a teaching assistant at the Children's Center, a research assistant in a lab that studies stress and bonding, and a student representative on the psychology department's DEI committee.</li>
<li>One summer, I volunteered at a women's resource center in Malvern, Pennsylvania. I kept a list of local resources and helped connect people with shelters.</li>
<li>In 2026, I joined the Kaiser Permanente Mental Health Scholars Academy for supervised training.</li>
</ul>
<p>None of this makes me an expert. It's where I learned most of what I write about, and I'm still learning.</p>
"""


# Nick's TikTok profile. A plain link only: no embed, no script, nothing loads from TikTok.
TIKTOK_URL = "https://www.tiktok.com/@hotolosophy.com"
TIKTOK_LINK = f'<a href="{TIKTOK_URL}" rel="noopener">TikTok</a>'

# One short menu everywhere (loop round 29). The wordmark is the way home; everything else is in the footer.
NAV = [("/blog/archive/", "Archive"), ("/questions/", "Questions"), ("/zine/", "Zine"), ("/how-i-argue/", "About")]
MENU = NAV

UNOFFICIAL = ("<strong>Independent and unofficial.</strong> hoto.lol is a personal project. It is not affiliated with, "
              "endorsed by, or paid for by any politician, campaign, party, or political committee. "
              "Essays are opinion. Sourced claims are linked where they appear.")

# The site's stand, said plainly on every page (Nick, 2026-11-11: a dissident blog, no single politician).
BANNER = "For people sharing what they have."
STAND_FOOT = "hoto.lol is a dissident blog. Unpaid commentary. No donations, no sponsors, and no politician to follow. I speak only for myself, not for any group I belong to or link to."
# Nick's stance (2026-11-11 wording), shown inside the author card at the end of each post.
STAND_LINES = ("<p class=\"author-stand\">I side with workers, renters and neighbors, and I write from there. "
               "I don't follow any one politician. I'm against antisemitism, and against AIPAC's money in our elections. "
               "I could be wrong, so read the other side's best case too.</p>")

TEACHERS = "Most of these ideas aren't mine. I'm passing on what I learned from my professors at San Diego State."


# Related reading: picked offline with the open model sentence-transformers/all-MiniLM-L6-v2 (title, summary and
# first 250 words of each essay, cosine similarity), then filtered to matches scoring 0.30 or more. No code runs for visitors.
RELATED = {
    "what-the-panthers-and-king-both-saw-about-poverty": [
        "social-location-where-you-stand",
        "we-didnt-all-start-at-the-same-line",
        "one-roll-of-toilet-paper"
    ],
    "where-power-and-identity-cross": [
        "social-location-where-you-stand",
        "you-are-not-the-problem-but-the-label-might-be",
        "we-didnt-all-start-at-the-same-line"
    ],
    "the-rules-nobody-said-out-loud": [
        "love-that-showed-up-as-food",
        "we-didnt-all-start-at-the-same-line",
        "what-we-teach-men-about-pain"
    ],
    "what-therapy-ethics-codes-miss-about-culture": [
        "what-we-teach-men-about-pain",
        "what-a-freudian-slip-can-and-cannot-tell-us",
        "we-didnt-all-start-at-the-same-line"
    ],
    "is-there-a-perfect-income": [
        "a-rest-from-happiness",
        "we-didnt-all-start-at-the-same-line",
        "what-we-teach-men-about-pain"
    ],
    "love-that-showed-up-as-food": [
        "the-rules-nobody-said-out-loud",
        "social-location-where-you-stand",
        "we-didnt-all-start-at-the-same-line"
    ],
    "privilege-is-everything-you-never-had-to-think-about": [
        "we-didnt-all-start-at-the-same-line",
        "when-watching-students-becomes-the-lesson",
        "one-roll-of-toilet-paper"
    ],
    "one-roll-of-toilet-paper": [
        "we-didnt-all-start-at-the-same-line",
        "a-school-should-be-a-harbor",
        "privilege-is-everything-you-never-had-to-think-about"
    ],
    "the-i-am-poem-who-we-say-we-are": [
        "social-location-where-you-stand",
        "how-great-thinkers-are-made"
    ],
    "we-didnt-all-start-at-the-same-line": [
        "privilege-is-everything-you-never-had-to-think-about",
        "social-location-where-you-stand",
        "is-there-a-perfect-income"
    ],
    "social-location-where-you-stand": [
        "we-didnt-all-start-at-the-same-line",
        "the-i-am-poem-who-we-say-we-are"
    ],
    "what-a-freudian-slip-can-and-cannot-tell-us": [
        "the-rules-nobody-said-out-loud",
        "what-we-teach-men-about-pain",
        "how-great-thinkers-are-made"
    ],
    "what-arendt-meant-by-the-banality-of-evil": [
        "how-great-thinkers-are-made",
        "what-a-freudian-slip-can-and-cannot-tell-us"
    ],
    "what-we-teach-men-about-pain": [
        "the-rules-nobody-said-out-loud",
        "we-didnt-all-start-at-the-same-line",
        "what-therapy-ethics-codes-miss-about-culture"
    ],
    "fearless-speech-for-regular-people": [
        "you-are-not-the-problem-but-the-label-might-be",
        "what-a-freudian-slip-can-and-cannot-tell-us",
        "the-rules-nobody-said-out-loud"
    ],
    "you-are-not-the-problem-but-the-label-might-be": [
        "how-great-thinkers-are-made",
        "fearless-speech-for-regular-people",
        "what-a-freudian-slip-can-and-cannot-tell-us"
    ],
    "the-watcher-in-your-pocket": [
        "when-watching-students-becomes-the-lesson",
        "how-great-thinkers-are-made"
    ],
    "when-watching-students-becomes-the-lesson": [
        "a-school-should-be-a-harbor",
        "the-watcher-in-your-pocket",
        "privilege-is-everything-you-never-had-to-think-about"
    ],
    "a-school-should-be-a-harbor": [
        "when-watching-students-becomes-the-lesson",
        "the-rules-nobody-said-out-loud",
        "one-roll-of-toilet-paper"
    ],
    "a-most-agreeable-war": [
        "how-great-thinkers-are-made"
    ],
    "a-rest-from-happiness": [
        "is-there-a-perfect-income",
        "what-we-teach-men-about-pain"
    ],
    "how-great-thinkers-are-made": [
        "you-are-not-the-problem-but-the-label-might-be",
        "what-arendt-meant-by-the-banality-of-evil",
        "what-a-freudian-slip-can-and-cannot-tell-us"
    ]
}


def esc(s):
    return html.escape(s, quote=True)


def q(text):
    """Escape a question."""
    return esc(text)


def sc(text):
    """Class for labels longer than two words: they read as sentence case; shorter ones stay uppercase."""
    return " sc" if len(text.split()) > 2 else ""


def kind_badge(kind):
    """Type label coded by shape as well as words: Opinion is filled, Sourced explainer is boxed, Essay has a square bullet."""
    cls = {"Opinion": "opinion", "Sourced explainer": "sourced"}.get(kind, "essay")
    label = {"Video script": "From my videos"}.get(kind, kind)
    return f'<span class="kind kind-{cls}">{esc(label)}</span>'


# Nick's own hand-drawn face logo, used in the header next to the name. Made from his ink drawing
# (black ink on a white disk so it reads on light and dark). Decorative: the link already has a name.
LOGO = '<img class="logo" src="/logo.png" width="36" height="36" alt="">'

def site_header(path):
    """The shared desktop and phone header, used by page() and by the standalone civic guide."""
    def cur(href):
        return ' aria-current="page"' if path.startswith(href) else ""

    links = "".join(f'<a href="{href}"{cur(href)}>{label}</a>' for href, label in NAV)
    menu_links = "".join(f'<a href="{href}"{cur(href)}>{label}</a>' for href, label in MENU)
    return (f'<header class="top">\n'
            f'<a class="wordmark" href="/">{LOGO}<span class="wm-text"><span class="wm-name">hoto<span>.lol</span></span><small class="stamp">a dissident blog</small></span></a>\n'
            f'<nav class="main nav-wide" aria-label="Main">{links}</nav>\n'
            f'<details class="menu"><summary>Menu</summary><nav class="nav-menu" aria-label="Main">{menu_links}</nav></details>\n'
            f'</header>')


SITE_URL = "https://hoto.lol"
# Pages search engines may list. The civic guide and voting demo are standalone pages with their
# own "noindex" tag and are never listed; the 404 page is noindex too.
NOINDEX_PATHS = {"/404", "/press-kit/"}


def canonical(path):
    """The one full address search engines should use. The home page and /blog/ are the same page."""
    return SITE_URL + ("/blog/" if path == "/" else path)


SHARE_IMAGE = "/share.png"  # made by scripts/make_share_image.py, 1200 x 630
SHARE_ALT = "hoto.lol, next to a hand-drawn ink logo, in burgundy on beige"
SHARE_DIR = ROOT / "share"  # per-article images, made by scripts/make_article_images.py


def article_image(path):
    """The article's own 1200 x 630 link preview image and its alt text, when one has been made."""
    m = re.fullmatch(r"/blog/([a-z0-9-]+)/", path)
    if m and (SHARE_DIR / f"{m.group(1)}.png").exists() and any(p["slug"] == m.group(1) for p in listed()):
        return f"/share/{m.group(1)}.png", f'The title "{post(m.group(1))["title"]}" in burgundy on beige, with the hoto.lol wordmark'
    return SHARE_IMAGE, SHARE_ALT


def share_tags(path, title, description, published=None):
    """Link preview tags (Open Graph and social cards) for pages search engines may list.
    They only describe the page; nothing here loads from another site."""
    og_title = SITE if title is None else title
    image, image_alt = article_image(path)
    tags = [
        ("property", "og:site_name", SITE),
        ("property", "og:type", "article" if published else "website"),
        ("property", "og:title", og_title),
        ("property", "og:description", description),
        ("property", "og:url", canonical(path)),
        ("property", "og:image", SITE_URL + image),
        ("property", "og:image:width", "1200"),
        ("property", "og:image:height", "630"),
        ("property", "og:image:alt", image_alt),
        ("property", "og:locale", "en_US"),
    ]
    if published:
        tags += [("property", "article:published_time", published)]
    tags.append(("name", "twitter:card", "summary_large_image"))
    return "".join(f'<meta {k}="{v}" content="{esc(c)}">\n' for k, v, c in tags)


def _foot_group(label, links):
    items = "".join(f'<li><a{" class=" + chr(34) + c + chr(34) if c else ""} href="{h}"{" rel=" + chr(34) + "noopener" + chr(34) if h.startswith("http") else ""}>{t}</a></li>'
                    for h, t, c in links)
    return f'<nav class="foot-group" aria-label="{label}"><p class="foot-h">{label}</p><ul>{items}</ul></nav>'


def foot_nav():
    """Back-cover footer link groups (round 10 of the build loop)."""
    return ('<div class="foot-groups">'
            + _foot_group("Reading", [("/start-here/", "Start here", ""), ("/rabbit-holes/", "Reading collections", ""),
                                      ("/reading-list/", "Reading list", ""), ("/sources/", "Sources", ""), *([("/weekly-reading/", "Weekly reading", "")] if weekly_released() else []), ("/reading-circle/", "Reading circle", ""),
                                      ("/podcasts/", "Podcast", "")])
            + _foot_group("Resources", [("/civic/", "Civic guide", ""), ("/philly/", "Philadelphia organizing guide", ""),
                                        ("/social-location/", "Map your social location", ""),
                                        ("/where-do-you-stand/", "Where do you stand?", "")])
            + _foot_group("Subjects", [(subject_path(t), esc(t), "") for t in FRONT_ORDER])
            + _foot_group("Publication", [("/how-i-argue/", "About", ""), ("/privacy/", "Privacy", ""),
                                          ("/updates/", "Updates", ""), ("/feed.xml", "RSS", ""), (TIKTOK_URL, "TikTok", "")])
            + '</div>')


def page(path, title, description, body, script="", published=None):
    hidden = path in NOINDEX_PATHS
    robots = "noindex, nofollow" if hidden else "index, follow"
    canon = "" if hidden else f'<link rel="canonical" href="{canonical(path)}">\n' + share_tags(path, title, description, published)
    full_title = SITE if title is None else f"{title} · {SITE}"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="{robots}">
{canon}<link rel="alternate" type="application/rss+xml" title="{SITE}" href="/feed.xml">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="google-adsense-account" content="ca-pub-2462240112532447">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b0b0b" media="(prefers-color-scheme: dark)">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
{CSS_LINK}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<aside class="crisis" aria-label="Crisis help">In crisis? Call or text <a href="tel:988">988</a> (U.S.) or call <a href="tel:911">911</a> for an emergency.</aside>
{site_header(path)}
<aside class="stand-banner" aria-label="Where this blog stands">{BANNER}</aside>
<main id="main" tabindex="-1">
{body}
</main>
<footer>
{foot_nav()}
<div class="foot-top">
<p class="foot-mark">Thanks for reading.</p>
<p class="foot-follow">Follow along on {TIKTOK_LINK} or the <a href="/feed.xml">RSS feed</a>.</p>
</div>
<div class="foot-fine">
<p>{STAND_FOOT}</p>
<p>Everything here is education and opinion. It is not therapy, diagnosis, or treatment, and it is not a substitute for a licensed professional.</p>
<p>This site currently shows no ads. <a href="/privacy/">Privacy</a>.</p>
</div>
</footer>
{script}
</body>
</html>
"""


POST_BODIES = []  # essay bodies as written into pages; they are the author's text and are exempt from the em dash check


def write(rel, text):
    f = OUT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def nice(d):
    y, m, dd = d.split("-")
    return f"{MONTHS[int(m) - 1]} {int(dd)}, {y}"


def balance_sections(html):
    """Some post files carry a closing </section> with no opening tag, and leave the
    sources section open. Drop unmatched closers and close anything left open, so the
    page nests cleanly. The post text itself is never changed."""
    out, depth, pos = [], 0, 0
    for m in re.finditer(r"<(/?)section\b[^>]*>", html):
        out.append(html[pos:m.start()])
        if m.group(1):
            if depth:
                depth -= 1
                out.append(m.group(0))
        else:
            depth += 1
            out.append(m.group(0))
        pos = m.end()
    out.append(html[pos:])
    return "".join(out).rstrip() + "\n" + "</section>\n" * depth


# Story slots ("[YOUR STORY: ...]") mark a place where Nick's own story goes. They stay in the
# post file until he fills them, but never show on the live page.
STORY_SLOT = re.compile(r"<p>\s*\[YOUR STORY:[^\]]*\]\s*</p>\s*", re.I)


def body_of(slug):
    text = (ROOT / "content" / "posts" / f"{slug}.html").read_text(encoding="utf-8")
    return balance_sections(STORY_SLOT.sub("", text))


def minutes(slug):
    """Reading time for the essay text, not counting the sources list."""
    text = re.split(r"<h2[^>]*>(?:Sources|Check it yourself|Peer-reviewed research|Reporting, history and primary sources)</h2>",
                    body_of(slug).split('id="sources"')[0])[0]
    words = len(re.sub(r"<[^>]+>", " ", html.unescape(text)).split())
    return max(1, math.ceil(words / 230))


def post(slug):
    return next(p for p in POSTS if p["slug"] == slug)


def frame(slug):
    """Framing for a post. Posts added without framing still build."""
    return {"question": None, "theme": THEMES[-1], "kind": "Essay", "sit": None, "related": None, "voices": [],
            "note": "", "corrections": [], **FRAMING.get(slug, {})}


def latest_row(p):
    f = frame(p["slug"])
    return (f'<li class="row"><div class="row-meta">{kind_badge(f["kind"])}<span>{esc(f["theme"])}</span>'
            f'<time datetime="{p["date"]}">{nice(p["date"])}</time><span>{minutes(p["slug"])} min read</span></div>'
            f'<h3 class="row-title"><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h3>'
            f'<p class="row-sum">{esc(p["summary"])}</p></li>')


def subject_path(theme):
    return f"/topics/{slugify(theme)}/"


def archive_entry(p):
    f = frame(p["slug"])
    return (f'<li class="ax {THEME_CLASS[f["theme"]]}"><span class="ax-tab">{esc(f["theme"])}</span>'
            f'<a class="ax-title" href="/blog/{p["slug"]}/">{esc(p["title"])}</a>'
            f'<span class="ax-meta">{kind_badge(f["kind"])}<time datetime="{p["date"]}">{nice(p["date"])}</time></span></li>')


def archive_page():
    """The back catalog: every listed post once, newest first, grouped by year, with a jump link per year."""
    by_year = {}
    for p in sorted(listed(), key=lambda p: p["date"], reverse=True):
        by_year.setdefault(p["date"][:4], []).append(p)
    years = "".join(f'<section class="ax-year" aria-labelledby="y{y}"><h2 id="y{y}" class="ax-y">{y}'
                    f' <span class="ax-count">{len(ps)} post{"s" if len(ps) != 1 else ""}</span></h2>'
                    f'<ul class="ax-list">{"".join(archive_entry(p) for p in ps)}</ul></section>'
                    for y, ps in by_year.items())
    jump_years = ('<nav class="ax-jump" aria-label="Jump to a year"><span class="ax-jump-h">Years</span>'
                  + "".join(f'<a href="#y{y}">{y}</a>' for y in by_year) + '</nav>') if by_year else ""
    subjects = ('<nav class="ax-jump ax-subjects" aria-label="Browse by subject"><span class="ax-jump-h">Subjects</span>'
                + "".join(f'<a class="{THEME_CLASS[t]}" href="{subject_path(t)}">{esc(t)}</a>' for t in THEMES) + '</nav>')
    return simple(None, "Archive", f"All {len(listed())} posts, newest first.",
                  f'<div class="ax">{jump_years}{subjects}{years}</div>')


# A series: posts meant to be read in order. Each part shows "Part X of Y" and Next / Previous,
# and the series has its own page. Order follows the video episodes; edit "parts" to change it.
SERIES = {
    "slug": "therapy-school",
    "title": "Things therapy school taught me about society",
    "lede": "Scripts from my video series, in order. Each one is something I learned in my marriage and family therapy program.",
    "parts": [
        "the-identified-patient",
        "the-person-is-not-the-problem",
        "who-raises-a-kid",
        "why-therapists-learn-cultural-humility",
        "why-so-many-of-us-feel-lonely",
        "how-competition-wears-down-the-people-at-the-bottom",
        "why-we-blame-the-person-instead-of-the-situation",
        "what-fights-are-really-asking",
        "who-was-your-secure-base",
    ],
}
SERIES_PATH = f"/series/{SERIES['slug']}/"


def series_page():
    rows = "".join(f'<li class="arow"><span class="part-no">Part {i}</span><a href="/blog/{s}/">{esc(post(s)["title"])}</a>'
                   f'<span class="row-meta">{minutes(s)} min read</span></li>'
                   for i, s in enumerate(SERIES["parts"], 1))
    return simple("Series", esc(SERIES["title"]), f'{esc(SERIES["lede"])} {len(SERIES["parts"])} parts.',
                  f'<nav class="btn-grid series-start" aria-label="Start the series"><a class="btn btn-main" href="/blog/{SERIES["parts"][0]}/">Start with Part 1</a>'
                  f'<a class="btn" href="/blog/{SERIES["parts"][-1]}/">Newest part</a></nav>'
                  f'<ol class="alist series-list">{rows}</ol>' + subject_links())


def series_bits(slug):
    """For a post in the series: the "Part X of Y" line for the header and the Next / Previous nav."""
    parts = SERIES["parts"]
    if slug not in parts:
        return "", ""
    i = parts.index(slug)
    line = (f'<p class="series-line">Part {i + 1} of {len(parts)} in '
            f'<a href="{SERIES_PATH}">{esc(SERIES["title"])}</a></p>')
    links = []
    if i > 0:
        links.append(f'<a class="series-prev" href="/blog/{parts[i - 1]}/"><span class="label">Previous, part {i}</span>'
                     f'<span class="series-t">{esc(post(parts[i - 1])["title"])}</span></a>')
    if i + 1 < len(parts):
        links.append(f'<a class="series-next" href="/blog/{parts[i + 1]}/"><span class="label">Next, part {i + 2}</span>'
                     f'<span class="series-t">{esc(post(parts[i + 1])["title"])}</span></a>')
    nav = f'<nav class="series-nav" aria-label="More in this series">{"".join(links)}</nav>'
    return line, nav


def subject_links(current=None):
    links = "".join(f'<li><a href="{subject_path(t)}">{esc(t)}</a></li>' for t in THEMES if t != current)
    head = "Other subjects" if current else "Browse by subject"
    return (f'<nav class="subjects" aria-labelledby="subj-h"><h2 id="subj-h">{head}</h2><ul>{links}</ul>'
            f'<p><a href="/blog/archive/">See every post in the archive</a></p></nav>')


def subject_story(p, lead=False):
    f = frame(p["slug"])
    cls = "sz-lead" if lead else "sz-card"
    return (f'<article class="{cls}"><p class="sz-kind">{esc(f["kind"])}</p>'
            f'<h2 class="sz-title"><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h2>'
            f'<p class="sz-sum">{esc(p["summary"])}</p>'
            f'<p class="sz-meta"><time datetime="{p["date"]}">{nice(p["date"])}</time> · {minutes(p["slug"])} min read</p></article>')


def subject_page(theme):
    """Each subject as its own mini-zine: a big masthead in the subject color, the newest story as the lead,
    then every other listed story on that subject once, in a cut-and-paste grid."""
    items = sorted((p for p in listed() if frame(p["slug"])["theme"] == theme), key=lambda p: p["date"], reverse=True)
    n = len(items)
    if items:
        rest = "".join(f"<li>{subject_story(p)}</li>" for p in items[1:])
        stories = subject_story(items[0], lead=True) + (f'<ul class="sz-grid">{rest}</ul>' if rest else "")
    else:
        stories = '<p class="sz-empty">Nothing here yet. <a href="/blog/archive/">See every post in the archive</a>.</p>'
    return f"""<div class="page sz {THEME_CLASS[theme]}">
<header class="sz-head"><h1>{esc(theme)}</h1>
<p class="sz-count">{n} post{'s' if n != 1 else ''}, newest first.</p></header>
<div class="page-body">
{stories}
{subject_links(theme)}
</div>
</div>
"""


LATEST_ON_HOME = 8

# Posts drafted or organized with AI (their own note says so) stay at their links but come off the
# front page, archive, subject pages and feed, until Nick rewrites them in his own words.
AI_DRAFTED = {"we-are-naturally-activists", "a-liveable-future-is-possible-for-philly", "we-made-it-okay-to-talk",
              "the-queue-is-the-policy", "what-the-panthers-and-king-both-saw-about-poverty", "somewhere-to-put-it",
              "where-power-and-identity-cross"}


def listed():
    return [p for p in POSTS if p["slug"] not in AI_DRAFTED and frame(p["slug"])["kind"] != "Video script"]


def headline(p, cls="hl"):
    f = frame(p["slug"])
    return (f'<article class="{cls}"><p class="hl-kicker">{esc(f["theme"])}</p>'
            f'<h3><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h3>'
            f'<p class="hl-sum">{esc(p["summary"])}</p>'
            f'<p class="hl-meta"><time datetime="{p["date"]}">{nice(p["date"])}</time> · {minutes(p["slug"])} min read</p></article>')


# Front page order: mental health leads, politics sits in its own section at the bottom.
FRONT_ORDER = ["Mental health", "Mind and how to live", "Schools", "Politics and civic life"]
THEME_CLASS = {"Mental health": "t-mh", "Mind and how to live": "t-mind", "Schools": "t-school",
               "Politics and civic life": "t-pol"}


def card(p, cls="card", h="h3"):
    """A whole-card link: the title link stretches over the card, so anywhere on it clicks through."""
    f = frame(p["slug"])
    return (f'<article class="{cls} {THEME_CLASS[f["theme"]]}"><p class="card-kicker">{esc(f["theme"])}</p>'
            f'<{h}><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></{h}>'
            f'<p class="card-sum">{esc(p["summary"])}</p>'
            f'<p class="card-meta"><time datetime="{p["date"]}">{nice(p["date"])}</time> · {minutes(p["slug"])} min read</p></article>')


# Front-page featured grid: one big lead story plus four smaller ones. Swap slugs here to rotate them;
# the first must be a Mental health post. build.py refuses to build if a slug is not a listed post.
FEATURED = ["love-that-showed-up-as-food", "fearless-speech-for-regular-people", "a-school-should-be-a-harbor",
            "the-grandmothers-on-the-bench", "the-watcher-in-your-pocket"]


def featured_posts(posts):
    by_slug = {p["slug"]: p for p in posts}
    missing = [s for s in FEATURED if s not in by_slug]
    if missing or len(FEATURED) != 5 or len(set(FEATURED)) != 5:
        raise SystemExit(f"FEATURED needs 5 different listed post slugs; not listed: {missing}")
    if frame(FEATURED[0])["theme"] != "Mental health":
        raise SystemExit("FEATURED[0] must be a Mental health post")
    return [by_slug[s] for s in FEATURED]


def feature(p, lead=False):
    f = frame(p["slug"])
    h = "h2" if lead else "h3"
    sum_ = f'<p class="ft-sum">{esc(p["summary"])}</p>'
    return (f'<article class="ft {"ft-lead " if lead else ""}{THEME_CLASS[f["theme"]]}">'
            f'<p class="ft-kicker">{esc(f["theme"])}</p>'
            f'<{h} class="ft-title"><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></{h}>{sum_}'
            f'<p class="ft-meta"><time datetime="{p["date"]}">{nice(p["date"])}</time> · {minutes(p["slug"])} min read</p></article>')


# Video shelf on the front page. To link a card straight to its TikTok, paste the video's address here,
# keyed by the script's slug. To give a card a still from the video, save a 9:16 JPEG as
# video-covers/<slug>.jpg (Nick's own video only). Cards without either still work: a designed cover
# and a link to the script.
VIDEOS_ON_HOME = 6
VIDEO_LINKS = {}
COVERS = ROOT / "video-covers"


def video_cover(p):
    slug = p["slug"]
    f = frame(slug)
    tid = f"vid-{slug}"
    still = (COVERS / f"{slug}.jpg").exists()
    art = (f'<img class="vc-img" src="/video-covers/{slug}.jpg" alt="" width="360" height="640" loading="lazy">' if still else "")
    tiktok = VIDEO_LINKS.get(slug)
    links = f'<a class="vc-link" href="/blog/{slug}/" aria-describedby="{tid}">Read the script</a>'
    if tiktok:
        links += (f'<a class="vc-link vc-out" href="{esc(tiktok)}" rel="noopener" aria-describedby="{tid}">'
                  f'Watch on TikTok<span class="sr-only"> (opens TikTok)</span></a>')
    return (f'<li class="vc {THEME_CLASS[f["theme"]]}{" vc-has-img" if still else ""}">'
            f'<div class="vc-cover">{art}<span class="vc-play" aria-hidden="true"></span>'
            f'<p class="vc-kicker">{esc(f["theme"])}</p>'
            f'<h3 class="vc-title" id="{tid}">{esc(p["title"])}</h3></div>'
            f'<p class="vc-links">{links}</p></li>')


def front_page():
    """House style (loop round 23): an editorial feed. Lead and four features, six recent pieces,
    the newest zine issue, four subject shelves of three, videos, then a plain Explore directory.
    No post appears twice."""
    posts = sorted(listed(), key=lambda p: p["date"], reverse=True)
    feats = featured_posts(posts)
    videos = sorted([p for p in POSTS if frame(p["slug"])["kind"] == "Video script" and p["slug"] not in AI_DRAFTED],
                    key=lambda p: p["date"], reverse=True)
    rest = [p for p in posts if p not in feats]
    recent = rest[:6]
    rest = rest[6:]
    shelves = ""
    for t in FRONT_ORDER:
        items = [p for p in rest if frame(p["slug"])["theme"] == t and p["slug"] not in NO_PROMO][:3]
        sid = slugify(t)
        n = sum(frame(p["slug"])["theme"] == t for p in posts)
        inner = (f'<div class="cards">{"".join(card(p) for p in items)}</div>' if items else "")
        shelves += (f'<section class="shelf {THEME_CLASS[t]}" aria-labelledby="shelf-{sid}">'
                    f'<div class="shelf-head"><h2 id="shelf-{sid}">{esc(t)}</h2>'
                    f'<a class="shelf-all" href="{subject_path(t)}">All {n}<span class="sr-only"> in {esc(t)}</span></a></div>'
                    f'{inner}</section>\n')
    vids = "".join(video_cover(p) for p in videos[:VIDEOS_ON_HOME])
    # The release strip (loop round 52): the newest released zine issue or weekly reading, in two or
    # three lines above the features. The features themselves never rotate.
    z = zine_issues()[-1]
    wr = weekly_released()
    import datetime as _dt
    def _stale(d):
        return (_dt.date.fromisoformat(TODAY) - _dt.date.fromisoformat(d)).days >= 7
    if wr:
        w = wr[-1]
        n = note_parts(w)
        head = n[0] if n else (w["q"] if w["slug"] in {p["slug"] for p in feats} else post(w["slug"])["title"])
        href = weekly_path(w) + ("#source-note" if n else "")
        tail = "Read the source note" if n else "Selected from the archive"
        kind = "Latest selection" if _stale(w["date"]) else "Weekly reading"
        latest = (f'<section class="home-now" aria-labelledby="now-h">'
                  f'<p class="now-k">{kind} · <time datetime="{w["date"]}">{nice(w["date"])}</time></p>'
                  f'<h2 id="now-h"><a href="{href}">{esc(head)}</a></h2>'
                  f'<p class="now-l">{tail} <a href="/weekly-reading/">Previous selections</a></p></section>')
    else:
        kind = "Latest issue" if _stale(z["date"]) else "Zine issue"
        latest = (f'<section class="home-now" aria-labelledby="now-h">'
                  f'<p class="now-k">{kind} {z["no"]} · <time datetime="{z["date"]}">{nice(z["date"])}</time></p>'
                  f'<h2 id="now-h"><a href="{zine_path(z)}">{esc(z["title"])}</a></h2>'
                  f'<p class="now-l"><a href="{zine_read_path(z)}">Read or print the full issue</a> <a href="/zine/">All issues</a></p></section>')
    return f"""<div class="frame home">
<div class="home-hero">
<h1 class="sr-only">hoto.lol</h1>
<p class="home-intro">Mental health, culture and power. <a href="/start-here/">Start here</a></p>
{latest}
<div class="ft-grid">{feature(feats[0], lead=True)}<div class="ft-side">{"".join(feature(p) for p in feats[1:])}</div></div>
</div>
<section class="recent" aria-labelledby="recent-h">
<div class="shelf-head"><h2 id="recent-h">Recent writing</h2><a class="shelf-all" href="/blog/archive/">All {len(posts)} posts</a></div>
<div class="cards">{"".join(card(p) for p in recent)}</div>
</section>
{shelves}
<section class="videos" aria-labelledby="videos-h">
<div class="shelf-head"><h2 id="videos-h">Videos</h2><a class="shelf-all" href="{TIKTOK_URL}" rel="noopener">Follow on TikTok</a></div>
<p class="videos-sub">Each one opens the script with its sources. The videos themselves are on TikTok.</p>
<ul class="vcs">{vids}</ul>
</section>
</div>
"""


def slugify(text):
    t = re.sub(r"<[^>]+>", "", html.unescape(text)).lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t or "part"


def with_outline(body):
    """Give each h2 an id and return (body, outline items). The source files stay untouched."""
    items, seen = [], set(re.findall(r'id="([^"]+)"', body))

    def tag(m):
        attrs, inner = m.group(1), m.group(2)
        if "id=" in attrs:
            hid = re.search(r'id="([^"]+)"', attrs).group(1)
        else:
            hid = base = slugify(inner)
            n = 2
            while hid in seen:
                hid, n = f"{base}-{n}", n + 1
            attrs = f'{attrs} id="{hid}"'
        seen.add(hid)
        items.append((hid, html.unescape(re.sub(r"<[^>]+>", "", inner)).strip()))
        return f"<h2{attrs}>{inner}</h2>"

    return re.sub(r"<h2([^>]*)>(.*?)</h2>", tag, body, flags=re.S), items


def narration(p):
    """Player for an essay's AI voice file.

    Nick's own ElevenLabs voice clone wins when audio/<slug>.mp3 exists; otherwise the Kokoro
    file audio/<slug>.opus made by scripts/make_audio.py. No player when neither exists."""
    slug = p["slug"]
    if (OUT / "audio" / f"{slug}.mp3").is_file():
        src, kind = f"/audio/{slug}.mp3", "audio/mpeg"
        label = "Listen · AI clone of my own voice (ElevenLabs)"
    elif (OUT / "audio" / f"{slug}.opus").is_file():
        src, kind = f"/audio/{slug}.opus", "audio/ogg; codecs=opus"
        label = "Listen · AI-generated voice (Kokoro)"
    else:
        return ""
    return (f'<section class="narration" aria-label="Listen to this essay">'
            f'<p class="label sc">{label}</p>'
            f'<div class="player"><audio controls preload="none" aria-label="Listen to: {esc(p["title"])}">'
            f'<source src="{src}" type="{kind}">'
            f'Your browser cannot play this audio. The full text is below.</audio></div></section>')


# A short "written by" card at the end of every post, like the author box on Substack or
# LinkedIn articles. The words come from the home page intro Nick approved.
AUTHOR_CARD = ('<aside class="author-card" aria-labelledby="author-h">'
               ''
               '<div><p class="label" id="author-h">About the writer</p>'
               '<p class="author-bio">I\'m a Vietnamese American grad student training to be a marriage and family therapist. '
               'I write about the things in our society that frustrate me, why they might be that way, and what could help.</p>'
               + STAND_LINES +
               '<p class="author-more"><a href="/how-i-argue/">More about me</a> <span aria-hidden="true">·</span> <a href="/start-here/">Start here</a></p></div></aside>')


def echoes_title(title, question):
    """True when the framing question nearly repeats the post title (for example
    "Why so many of us feel lonely" and "Why do so many of us feel lonely?")."""
    words = lambda s: re.sub(r"[^a-z ]", "", s.lower()).split()
    return difflib.SequenceMatcher(None, words(title), words(question)).ratio() >= 0.8


def older_newer(slug):
    """Older / Newer post links at the end of a post, by date. Series parts already get
    Previous / Next in series order, so they skip this."""
    if slug in SERIES["parts"]:
        return ""
    order = sorted(POSTS, key=lambda p: p["date"])  # stable, so same-day posts keep their POSTS order
    i = next(n for n, p in enumerate(order) if p["slug"] == slug)
    links = []
    if i > 0:
        o = order[i - 1]
        links.append(f'<a class="series-prev" href="/blog/{o["slug"]}/"><span class="label">← Older post</span>'
                     f'<span class="series-t">{esc(o["title"])}</span></a>')
    if i + 1 < len(order):
        n = order[i + 1]
        links.append(f'<a class="series-next" href="/blog/{n["slug"]}/"><span class="label">Newer post →</span>'
                     f'<span class="series-t">{esc(n["title"])}</span></a>')
    return f'<nav class="series-nav post-nav" aria-label="Older and newer posts">{"".join(links)}</nav>'


def collection_of(slug):
    """The first rabbit-hole collection a post belongs to: (name, anchor, position, total, next slug or None)."""
    shown = {p["slug"] for p in listed()}
    for name, _line, slugs in RABBIT_HOLES:
        if slug in slugs:
            i = slugs.index(slug)
            nxt = next((x for x in slugs[i + 1:] if x in shown), None)
            return name, f"/rabbit-holes/#rh-{slugify(name)}", i + 1, len(slugs), nxt
    return None


# Listed and in the archive, but not offered in homepage shelves or Read next (round 58): dated event
# listings whose events have passed. This is not unlisting; listed() is unchanged.
NO_PROMO = {"philly-protests-and-rallies-this-week"}


def corrections_html(slug):
    """An article's dated corrections, shown on its page and in any zine reading edition that carries it."""
    c = frame(slug)["corrections"]
    if not c:
        return ""
    items = "".join(f'<li><time datetime="{d}">{nice(d)}</time>: {esc(t)}</li>' for d, t in c)
    return f'<div class="corrections"><p class="label">Corrections</p><ul>{items}</ul></div>'


def keep_reading(slug):
    """Under each post: one prominent "Read next", then up to two related pieces (loop round 26).
    Read next is the next piece in the post's reading collection when there is one, otherwise the
    hand-picked or matched related post, otherwise the subject page. Never the current post, never twice.
    The "N of M" line is the piece's place in an editorial order; nothing about the reader is tracked."""
    f = frame(slug)
    shown = {p["slug"] for p in listed()}
    same = [p["slug"] for p in sorted(listed(), key=lambda p: p["date"], reverse=True) if frame(p["slug"])["theme"] == f["theme"]]
    model = RELATED.get(slug, [])
    col = collection_of(slug) if slug in shown else None
    order = ([col[4]] if col and col[4] else []) + ([f["related"]] if f["related"] else []) + model + same
    picks, from_model = [], False
    for s in order:
        if s != slug and s in shown and s not in picks and s not in NO_PROMO:
            picks.append(s)
            from_model = from_model or (s in model and s != f["related"] and not (col and s == col[4]))
        if len(picks) == 3:
            break

    def entry(s, cls="kp"):
        r, rf = post(s), frame(s)
        return (f'<p class="kp-kicker">{esc(rf["theme"])}</p>'
                f'<a class="kp-title" href="/blog/{s}/">{esc(r["title"])}</a>'
                f'<p class="kp-meta"><time datetime="{r["date"]}">{nice(r["date"])}</time> · {minutes(s)} min read</p>')

    col_line = (f'<p class="kn-col">This article is {col[2]} of {col[3]} in the reading collection '
                f'<a href="{col[1]}">{esc(col[0])}</a>.</p>' if col else "")
    if picks:
        lead = f'<div class="kn {THEME_CLASS[frame(picks[0])["theme"]]}"><p class="keep-h">Read next</p>{entry(picks[0])}{col_line}</div>'
    else:
        lead = (f'<div class="kn"><p class="keep-h">Read next</p>'
                f'<a class="kp-title" href="{subject_path(f["theme"])}">Browse subject: {esc(f["theme"])}</a>{col_line}</div>')
    rest = "".join(f'<li class="kp {THEME_CLASS[frame(s)["theme"]]}">{entry(s)}</li>' for s in picks[1:])
    more = f'<p class="kr-h">Related reading</p><ul class="keep-list">{rest}</ul>' if rest else ""
    note = ('<p class="aside-note">Some picks matched by an open AI model that compares the essays\' text, not by a person.</p>'
            if from_model else "")
    asked = [(q, SCALES[slugs.index(slug)]) for q, slugs in QUESTIONS if slug in slugs]
    q_line = "".join(f'<p class="kn-col kn-q">One of three readings of the question '
                     f'<a href="/questions/#q-{slugify(q)}">{esc(q)}</a></p>' for q, sc in asked)
    follow = '<p class="kr-follow"><a href="/updates/">Follow new articles and zine issues</a></p>'
    sn = "".join(f'<p class="kn-col kn-sn">Source note on a document this article cites: '
                 f'<a href="{weekly_path(w)}#source-note">{esc(note_parts(w)[0])}</a></p>'
                 for w in weekly_released() if w["slug"] == slug and note_parts(w))
    return f'<nav class="keep" aria-label="Read next">{lead}{q_line}{sn}{more}{note}{follow}</nav>'


def essay_page(p):
    f = frame(p["slug"])
    slug = p["slug"]
    # The framing question sits under the title, unless it only says the title again.
    question = (f'<p class="essay-q">{q(f["question"])}</p>'
                if f["question"] and not echoes_title(p["title"], f["question"]) else "")
    if not question and p.get("summary"):
        question = f'<p class="essay-q essay-sum">{esc(p["summary"])}</p>'  # the post's own summary, unchanged
    voices = (f'<p class="voices">Ideas from <b>{esc(", ".join(f["voices"]))}</b></p>' if f["voices"] else "")
    corrections = corrections_html(slug)
    after = []
    if f["sit"]:
        after.append(f'<aside class="sit-with" aria-labelledby="sit-h"><p class="label sc" id="sit-h">Sit with this</p>'
                     f'<p class="sit-q">{q(f["sit"])}</p></aside>')
    shelf = keep_reading(slug)
    if shelf:
        after.append(shelf)
    series_line, series_nav = series_bits(slug)
    if series_nav:
        after.insert(0, series_nav)
    after.append(AUTHOR_CARD)
    after.append(older_newer(slug))
    body, parts = with_outline(body_of(slug))
    POST_BODIES.append(body)
    toc_phone = toc_wide = ""
    if len(parts) >= 3:
        links = "".join(f'<li><a href="#{hid}">{html.escape(text)}</a></li>' for hid, text in parts)
        # Headings that already carry their own number ("1. A school should be a harbor") skip the
        # list's counter, so a number never shows twice.
        ol = '<ol class="own-numbers">' if any(re.match(r"\d+[.)]\s", t) for _, t in parts) else "<ol>"
        toc_phone = (f'<details class="toc-phone"><summary>In this post <span class="toc-count">· {len(parts)} sections</span>'
                     f'</summary>{ol}{links}</ol></details>')
        toc_wide = f'<nav class="toc-wide" aria-label="In this post"><p class="toc-title">In this post</p>{ol}{links}</ol></nav>'

    src_id = re.search(r'<h2[^>]*id="([^"]+)"[^>]*>' + SOURCE_HEADS + "</h2>", body)
    src_jump = f' · <a class="src-jump" href="#{src_id.group(1)}">Sources</a>' if src_id else ""
    return f"""<article class="essay {THEME_CLASS[f['theme']]}">
<header class="essay-head">
<a class="back" href="/blog/archive/">← All writing</a>
<p class="label essay-kind{sc(f["theme"])}"><a href="{subject_path(f["theme"])}">{esc(f["theme"])}</a>{kind_badge(f["kind"])}</p>
<h1>{esc(p['title'])}</h1>
{question}
<div class="byline"><p class="byline-text"><span class="essay-meta"><time datetime="{p['date']}">{nice(p['date'])}</time> · {minutes(slug)} min read{src_jump}</span></p></div>
{voices}
{corrections}
{series_line}
{toc_phone}{narration(p)}
</header>
<div class="essay-body">
<div class="prose">
{body}
</div>
{toc_wide}
</div>
<div class="after">
{"".join(after)}
</div>
</article>
"""


def episode_card(e, full=True, tape=None):
    overview = ""
    if full and e["overview"]:
        paras = "".join(f"<p>{esc(x)}</p>" for x in e["overview"])
        overview = f"<details><summary>Read the episode overview</summary>{paras}</details>"
    # Every episode is hosted on this site (podcasts/). Outside players such as Speechify are not used.
    assert e["audio"].startswith("/podcasts/") and (ROOT / e["audio"].lstrip("/")).is_file(), f"episode audio missing: {e['slug']}"
    player = f"""<div class="player"><audio controls preload="none" src="{e['audio']}" aria-label="{esc(e['title'])}"></audio></div>"""
    note = f'<p class="meta">{esc(e["note"])}</p>' if e.get("note") else ""
    question = EPISODE_QUESTIONS.get(e["slug"])
    asks = f'<p class="label">The question</p><p class="ep-q">{q(question)}</p>' if question else ""
    sleeve = ""
    return f"""<section class="episode" id="{e['slug']}" aria-labelledby="{e['slug']}-h">
{sleeve}{asks}
<h2 id="{e['slug']}-h">{esc(e['title'])}</h2>
<p class="meta"><time datetime="{e['date']}">{nice(e['date'])}</time>{' · ' + e['length'] if e.get('length') else ''}</p>
<p>{esc(e['summary'])}</p>
{'<p class="ep-listen">Listen</p>' if tape else ''}{player}{note}
{overview}
</section>"""


def simple(kicker, h1, lede, inner):
    k = f'<p class="kicker{sc(kicker)}">{kicker}</p>' if kicker else ""
    l = f'<p class="lede">{lede}</p>' if lede else ""
    return f"""<div class="page">
<header class="page-head">{k}<h1>{h1}</h1>{l}</header>
<div class="page-body">
{inner}
</div>
</div>
"""


# Start here (round 57): an introduction for readers. Three pieces, the latest zine, ways to browse, then the
# tools. The seven-step path it replaced is in git history (before this change).
START_PICKS = [("Personal essay", "the-rules-nobody-said-out-loud"),
               ("Sourced feature", "the-town-that-opened-its-doors"),
               ("Essay on institutions", "when-watching-students-becomes-the-lesson")]


def start_body():
    shown = {p["slug"] for p in listed()}
    bad = [s for _, s in START_PICKS if s not in shown]
    if bad or len({s for _, s in START_PICKS}) != len(START_PICKS):
        raise SystemExit(f"START_PICKS needs distinct listed posts; problem: {bad}")
    picks = "".join(f'<li><p class="st-k">{esc(k)}</p><h3><a href="/blog/{s}/">{esc(post(s)["title"])}</a></h3>'
                    f'<p class="st-s">{esc(post(s)["summary"])}</p><p class="st-m">{minutes(s)} min read</p></li>'
                    for k, s in START_PICKS)
    z = zine_issues()[-1]
    def links(rows):
        return "".join(f'<li><a href="{h}">{esc(n)}</a>' + (f'<span>{esc(d)}</span>' if d else "") + '</li>' for h, n, d in rows)
    return (f'<section class="st-sec" aria-labelledby="st-picks"><h2 id="st-picks">Three pieces to begin with</h2><ul class="st-picks">{picks}</ul></section>'
            f'<section class="st-sec" aria-labelledby="st-zine"><h2 id="st-zine">The latest zine</h2>'
            f'<p class="st-k">Issue {z["no"]} · <time datetime="{z["date"]}">{nice(z["date"])}</time></p>'
            f'<h3><a href="{zine_path(z)}">{esc(z["title"])}</a></h3><p class="st-s">{esc(z["line"])}</p>'
            f'<p class="st-l"><a href="{zine_read_path(z)}">Read the full issue</a> <a href="/zine/">Browse all issues</a></p></section>'
            '<section class="st-sec" aria-labelledby="st-more"><h2 id="st-more">Explore the writing</h2><ul class="st-links">'
            + links([("/questions/", "Questions", "Three questions, each read through personal lives, relationships and institutions."),
                     ("/rabbit-holes/", "Reading collections", "Groups of related articles."),
                     ("/blog/archive/", "Archive", "Browse articles by year and subject.")])
            + '</ul></section><section class="st-sec" aria-labelledby="st-tools"><h2 id="st-tools">Read or reflect together</h2><ul class="st-links st-tools">'
            + links([("/reading-circle/", "Reading circle", ""), ("/reading-list/", "Reading list", ""),
                     ("/social-location/", "Map your social location", ""), ("/where-do-you-stand/", "Where do you stand?", ""),
                     ("/philly/", "Philadelphia organizing guide", "")])
            + '</ul></section>')


# Homepage noticeboard: six hand-made flyers, each its own composition (build loop round 16).
def noticeboard():
    """The Explore directory: six standing destinations as plain links (replaced the flyer wall)."""
    rows = [("/questions/", "Questions", "Three questions, each read at three scales."),
            ("/start-here/", "Start here", "Three pieces to begin with."),
            ("/zine/", "Zine rack", "Every issue, free to read and print."),
            ("/podcasts/", "Podcast", "Two episodes on happiness."),
            ("/philly/", "Philadelphia", "Where to get organized in the city."),
            ("/reading-circle/", "Reading circle", "Six weeks, a few friends, one book list.")]
    items = "".join(f'<li><a href="{h}">{esc(n)}</a><span>{esc(d)}</span></li>' for h, n, d in rows)
    return (f'<nav class="explore" aria-labelledby="ex-h"><h2 id="ex-h">Explore</h2>'
            f'<ul>{items}</ul></nav>')


# Reading list as an underground library (build loop round 18). Wraps each existing book entry
# (h3 + two paragraphs) in a library card with a CSS-made cover; the words themselves are untouched.
def library(html_):
    n = [0]

    def card(m):
        title, body = m.group(2), m.group(3)
        who = re.search(r"<strong>([^<]*?)(?:,| \d)", body)
        k = n[0]
        n[0] += 1
        return f'<article class="book bk-{k % 7}"><div class="bk-card">{m.group(1)}{body}</div></article>'

    out = re.sub(r'(<h3 id="[^"]+">(.*?)</h3>)\n((?:<p>.*?</p>\n?){2})', card, html_)
    out = out.replace('<div class="page">', '<div class="page lib">', 1)
    return out.replace('<header class="page-head">',
                       '<header class="page-head">', 1)


# Reading circle as a clubhouse (build loop round 19). Wraps each existing section (h2 to the next h2)
# in a sheet on the folding table; the words and links are untouched. Print styles live in site.css.
RC_SHEETS = {"start": "rc-clip", "questions": "rc-notebook", "list": "rc-books", "rules": "rc-card", "next": "rc-note"}


def clubhouse(html_):
    head, sep, rest = html_.partition('<h2 id="start">')
    body, tail_sep, tail = (sep + rest).rpartition("</div>\n</div>")
    parts = re.split(r'(?=<h2 id=")', body)
    out = ""
    for part in parts:
        m = re.match(r'<h2 id="([^"]+)">', part)
        if not m:
            out += part
            continue
        out += f'<section class="rc-sheet {RC_SHEETS.get(m.group(1), "rc-note")}">{part.rstrip()}</section>\n'
    html_ = head + out + tail_sep + tail
    html_ = html_.replace('<div class="page">', '<div class="page rc">', 1)
    return html_.replace('<header class="page-head">',
                         '<header class="page-head">', 1)


# Philly organizing list as a street newspaper (build loop round 20). Adds a section index built from the
# page's own headings and wraps each section as a column or notice; listings and links are untouched.
def street_press(html_):
    heads = re.findall(r'<h2 id="([^"]+)">(.*?)</h2>', html_)
    index = "".join(f'<li><a href="#{i}">{t}</a></li>' for i, t in heads)
    head, sep, rest = html_.partition('<h2 id="')
    body, tail_sep, tail = (sep + rest).rpartition("</div>\n</div>")
    secs = ""
    for part in re.split(r'(?=<h2 id=")', body):
        m = re.match(r'<h2 id="([^"]+)">', part)
        if not m:
            secs += part
            continue
        kind = {"start": "sp-notice", "hope": "sp-note"}.get(m.group(1), "sp-col")
        secs += f'<section class="{kind}">{part.rstrip()}</section>\n'
    nav = (f'<nav class="sp-index" aria-labelledby="sp-index-h"><p class="sp-index-h" id="sp-index-h">On this page</p>'
           f'<ol>{index}</ol></nav>\n')
    html_ = head + nav + '<div class="sp-cols">' + secs + "</div>\n" + tail_sep + tail
    html_ = html_.replace('<div class="page">', '<div class="page sp">', 1)
    return html_.replace('<header class="page-head">',
                         '<header class="page-head">', 1)


# Rabbit holes: four hand-picked reading paths across subjects (build loop round 13).
# Each needs 3 to 5 different listed posts; build.py stops otherwise.
RABBIT_HOLES = [
    ("Mental health and society", "Care that happened outside the clinic, and what it says about the care we have.",
     ["the-grandmothers-on-the-bench", "the-town-that-opened-its-doors", "the-blue-horse-of-trieste",
      "sane-in-insane-places", "what-we-teach-men-about-pain"]),
    ("Power, politics and institutions", "Who gets to name what is normal, and what happens to the people they name.",
     ["the-disease-of-wanting-to-be-free", "the-man-in-the-nixon-mask", "you-are-not-the-problem-but-the-label-might-be",
      "who-gets-measured-and-who-does-the-measuring", "what-arendt-meant-by-the-banality-of-evil"]),
    ("Identity and belonging", "Where you stand, what you were handed, and who you say you are.",
     ["social-location-where-you-stand", "privilege-is-everything-you-never-had-to-think-about",
      "we-didnt-all-start-at-the-same-line", "the-i-am-poem-who-we-say-we-are", "love-that-showed-up-as-food"]),
    ("Psychology of everyday life", "The small, ordinary rules and habits running in the background of a day.",
     ["the-rules-nobody-said-out-loud", "what-a-freudian-slip-can-and-cannot-tell-us", "the-watcher-in-your-pocket",
      "a-rest-from-happiness", "is-there-a-perfect-income"]),
]
RH_CLASS = ["t-mh", "t-pol", "t-mind", "t-school"]


def rabbit_holes_page():
    shown = {p["slug"] for p in listed()}
    out = ""
    for n, (name, line, slugs) in enumerate(RABBIT_HOLES):
        bad = [x for x in slugs if x not in shown]
        if bad or not 3 <= len(slugs) <= 5 or len(set(slugs)) != len(slugs):
            raise SystemExit(f"RABBIT_HOLES '{name}' needs 3 to 5 different listed posts; problem: {bad or slugs}")
        hid = f"rh-{slugify(name)}"
        items = "".join(f'<li><a href="/blog/{x}/"><span class="rh-n" aria-hidden="true">{i + 1:02d}</span>'
                        f'<span class="rh-t">{esc(post(x)["title"])}</span></a></li>' for i, x in enumerate(slugs))
        out += (f'<section class="rh {RH_CLASS[n % 4]}" aria-labelledby="{hid}"><div class="rh-cover">'
                f'<h2 id="{hid}">{esc(name)}</h2>'
                f'<p class="rh-line">{esc(line)}</p><p class="rh-count">{len(slugs)} articles</p></div>'
                f'<ol class="rh-list">{items}</ol></section>')
    return f'<div class="rhs">{out}</div><p><a class="more" href="/blog/archive/">See every post in the archive</a></p><p><a class="more" href="/culture/">Earlier culture collections</a></p>'


# The printable zine as a periodical (build loop rounds 14 and 22). Each issue is one entry here:
# number, title, one-line theme, release date, cover style and four different listed posts.
# Add an issue by adding an entry; build.py stops on bad picks or a repeated number. Newest issue goes last.
ZINE_ISSUES = [
    {"no": "01", "title": "One from each corner", "line": "Four stories, one from each corner of the site.",
     "date": "2026-12-24", "cover": "zc-a",
     "picks": ["the-grandmothers-on-the-bench", "a-school-should-be-a-harbor",
               "what-arendt-meant-by-the-banality-of-evil", "what-im-learning-about-third-parties"]},
    {"no": "02", "title": "Who's watching?", "line": "Four stories about being watched, measured and named, and the people who looked back.",
     "date": "2026-12-24", "cover": "zc-b",
     "picks": ["the-man-in-the-nixon-mask", "when-watching-students-becomes-the-lesson",
               "the-watcher-in-your-pocket", "who-gets-measured-and-who-does-the-measuring"]},
    # The weekly edition (loop round 25): issues below are queued. An issue appears on the site,
    # in the feed and in the sitemap only in builds run on or after its date.
    {"no": "03", "title": "Care without a clinic", "line": "Four stories about care that happened in towns, streets and kitchens, and what gets lost when it stops.",
     "date": "2026-12-31", "cover": "zc-c",
     "picks": ["the-town-that-opened-its-doors", "the-blue-horse-of-trieste",
               "the-village-that-forgot-what-time-it-was", "what-we-teach-men-about-pain"]},
    {"no": "04", "title": "Who decides what's normal?", "line": "Four stories about diagnoses, labels and unwritten rules, and who gets to write them.",
     "date": "2027-01-07", "cover": "zc-d",
     "picks": ["sane-in-insane-places", "the-disease-of-wanting-to-be-free",
               "you-are-not-the-problem-but-the-label-might-be", "the-rules-nobody-said-out-loud"]},
    {"no": "05", "title": "Where you stand", "line": "Four pieces on social location, privilege and the words we use for ourselves.",
     "date": "2027-01-14", "cover": "zc-a",
     "picks": ["social-location-where-you-stand", "privilege-is-everything-you-never-had-to-think-about",
               "we-didnt-all-start-at-the-same-line", "the-i-am-poem-who-we-say-we-are"]},
    {"no": "06", "title": "Enough", "line": "Four pieces about money, scarcity, food and the pressure to be happy.",
     "date": "2027-01-21", "cover": "zc-b",
     "picks": ["is-there-a-perfect-income", "a-rest-from-happiness",
               "one-roll-of-toilet-paper", "love-that-showed-up-as-food"]},
]
# Build date for release gating. Set HOTO_TODAY=YYYY-MM-DD to build as of another day (used in tests).
TODAY = os.environ.get("HOTO_TODAY") or datetime.date.today().isoformat()


SOURCE_HEADS = r"(Sources|Check it yourself|Peer-reviewed research|Reporting, history and primary sources)"


def sources_of(slug):
    """The source entries an article already lists, copied as written (loop round 32).
    Reads the article's own sources section; list items first, otherwise the links in its closing note.
    Nothing is added, summarized or reinterpreted here."""
    body = body_of(slug)
    items = []
    for h in re.finditer(r"<h2[^>]*>" + SOURCE_HEADS + r"</h2>", body):
        sec = re.split(r"<h2", body[h.end():])[0]
        found = [x.strip() for x in re.findall(r"<li>(.*?)</li>", sec, re.S)]
        if not found:
            found = [f'<a href="{u}">{t}</a>' for u, t in re.findall(r'<a href="(https?://[^"]+)"[^>]*>(.*?)</a>', sec, re.S)]
        items += [x for x in found if x not in items]
    return [re.sub(r'\s+rel="[^"]*"', "", x) for x in items]


def sources_page():
    by_theme = {}
    for p in sorted(listed(), key=lambda p: p["title"].lower()):
        src = sources_of(p["slug"])
        if src:
            by_theme.setdefault(frame(p["slug"])["theme"], []).append((p, src))
    total = sum(len(src) for rows in by_theme.values() for _, src in rows)
    arts = sum(len(rows) for rows in by_theme.values())
    out = [f'<p class="sx-count">{total} source entries from {arts} articles, copied from each article as written. '
           'Grouped by subject, then by article title.</p>',
           '<nav class="sx-jump" aria-label="Subjects on this page"><ul>'
           + "".join(f'<li><a href="#sx-{slugify(t)}">{esc(t)}</a></li>' for t in by_theme) + "</ul></nav>"]
    shared = {}
    for rows in by_theme.values():
        for p, src in rows:
            for x in src:
                for href, text in re.findall(r'<a href="([^"]+)"[^>]*>(.*?)</a>', x, re.S):
                    shared.setdefault(href.rstrip("/"), (href, text, []))[2].append(p)
    both = sorted((v for v in shared.values() if len({p["slug"] for p in v[2]}) > 1), key=lambda v: v[0])
    if both:
        out.append('<section class="sx-sub" aria-labelledby="sx-shared"><h2 id="sx-shared">Cited by more than one article</h2>'
                   '<p class="sx-count">The same link appears in each article listed under it. Nothing more is implied.</p>')
        for href, text, ps in both:
            seen = []
            for p in ps:
                if p["slug"] not in [q["slug"] for q in seen]:
                    seen.append(p)
            out.append(f'<h3><a href="{href}">{text}</a></h3><ul class="sx-list sx-by">'
                       + "".join(f'<li><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></li>' for p in seen) + "</ul>")
        out.append("</section>")
    noted = [w for w in weekly_released() if source_note(w)]
    if noted:
        out.append('<section class="sx-sub" aria-labelledby="sx-notes"><h2 id="sx-notes">Source notes</h2>'
                   '<p class="sx-count">Short editor&rsquo;s notes on one cited document each. They appear with the weekly reading.</p>'
                   '<ul class="sx-list sx-by">'
                   + "".join(f'<li><a href="{weekly_path(w)}#source-note">'
                             f'{esc(note_parts(w)[0])}</a></li>'
                             for w in noted) + "</ul></section>")
    for t, rows in by_theme.items():
        out.append(f'<section class="sx-sub" aria-labelledby="sx-{slugify(t)}"><h2 id="sx-{slugify(t)}">{esc(t)}</h2>')
        for p, src in rows:
            out.append(f'<h3><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h3><ul class="sx-list">'
                       + "".join(f"<li>{x}</li>" for x in src) + "</ul>")
        out.append("</section>")
    return "".join(out)


# Weekly reading (loop round 34): one listed article, two sources it already cites, one of the site's questions.
# Entries are (date, article slug, (index, index) into that article's own source list, question number).
WEEKLY_READING = [
    ("2027-01-28", "sane-in-insane-places", (0, 1), 0),
    ("2027-02-04", "you-are-not-the-problem-but-the-label-might-be", (0, 3), 0),
    ("2027-02-11", "the-man-in-the-nixon-mask", (0, 1), 0),
    ("2027-02-18", "the-disease-of-wanting-to-be-free", (0, 4), 0),
    ("2027-02-25", "the-town-that-opened-its-doors", (0, 2), 1),
    ("2027-03-04", "the-grandmothers-on-the-bench", (0, 3), 1),
    ("2027-03-11", "love-that-showed-up-as-food", (0, 1), 1),
    ("2027-03-18", "the-village-that-forgot-what-time-it-was", (2, 0), 1),
    ("2027-03-25", "the-watcher-in-your-pocket", (3, 1), 2),
    ("2027-04-01", "who-gets-measured-and-who-does-the-measuring", (0, 3), 2),
    ("2027-04-08", "when-watching-students-becomes-the-lesson", (5, 7), 2),
    ("2027-04-15", "privilege-is-everything-you-never-had-to-think-about", (1, 0), 2),
]


def weekly_all():
    shown = {p["slug"] for p in listed()}
    dates, slugs = [w[0] for w in WEEKLY_READING], [w[1] for w in WEEKLY_READING]
    if dates != sorted(set(dates)) or len(set(slugs)) != len(slugs):
        raise SystemExit("WEEKLY_READING needs unique dates in order and a different article each week")
    out = []
    for n, (d, slug, (a, b), q) in enumerate(WEEKLY_READING, 1):
        src = sources_of(slug) if slug in shown else []
        if slug not in shown or a == b or max(a, b) >= len(src) or not 0 <= q < len(QUESTIONS):
            raise SystemExit(f"WEEKLY_READING {d}: needs a listed article, two different sources it cites, and a question")
        out.append({"n": n, "date": d, "slug": slug, "sources": [src[a], src[b]], "q": QUESTIONS[q][0]})
    return out


def weekly_released():
    return [w for w in weekly_all() if w["date"] <= TODAY]


def weekly_path(w):
    return f'/weekly-reading/{w["date"]}/'


def weekly_block(w, h="h2"):
    p = post(w["slug"])
    return (f'<p class="wr-q"><a href="/questions/#q-{slugify(w["q"])}">{esc(w["q"])}</a></p>'
            f'<{h} class="wr-h">From the archive</{h}>'
            f'<p class="wr-art"><a href="/blog/{w["slug"]}/">{esc(p["title"])}</a></p>'
            f'<p class="wr-link"><a href="/blog/{w["slug"]}/">Read the original article<span class="sr-only">: {esc(p["title"])}</span></a></p>'
            f'<{h} class="wr-h">Cited reading</{h}>'
            f'<ol class="wr-src">{"".join(f"<li>{x}</li>" for x in w["sources"])}</ol>'
            '<p class="wr-note">Both entries are copied from the article\'s own source list.</p>')


SOURCE_NOTE_LABEL = "Editor's note drafted with AI help."


def note_parts(w):
    """(title, about, body html) of the week's source note, or None. One file is the only source of the headline."""
    f = ROOT / "content" / "source-notes" / f'{w["date"]}.html'
    if not f.exists():
        return None
    text = f.read_text(encoding="utf-8")
    m = re.match(r"<!-- title: (.+?) -->\n<!-- about: (.+?) -->\n", text)
    if not m or "Limits of the evidence" not in text:
        raise SystemExit(f"source note {f.name}: needs title and about comments and a 'Limits of the evidence' heading")
    return m.group(1), m.group(2), text[m.end():]


def source_note(w):
    """A short reading of one cited document (loop round 53), shown on that week's reading page.
    Notes live in content/source-notes/<date>.html and are written only from documents read in full."""
    n = note_parts(w)
    if not n:
        return ""
    return (f'<section class="sn" id="source-note" aria-labelledby="sn-h"><p class="sn-k">Source note · '
            f'<time datetime="{w["date"]}">{nice(w["date"])}</time></p>'
            f'<h2 id="sn-h">{esc(n[0])}</h2><p class="sn-label">{SOURCE_NOTE_LABEL}</p>'
            f'<div class="prose">\n{n[2]}</div>{note_next(w)}</section>')


# Which other note to offer under each note (round 56): an editorial pairing, shown only once released.
NOTE_PAIRS = {"2027-01-28": "2027-02-11", "2027-02-11": "2027-01-28", "2027-02-25": "2027-03-04",
              "2027-03-04": "2027-02-25", "2027-03-18": "2027-03-04", "2027-03-25": "2027-01-28"}


def note_next(w):
    """Under a source note: the article it accompanies, one other released note, the index."""
    p = post(w["slug"])
    out = [f'<li><a href="/blog/{w["slug"]}/">{esc(p["title"])}</a><span>The article this note accompanies.</span></li>']
    o = next((x for x in weekly_released() if x["date"] == NOTE_PAIRS.get(w["date"]) and note_parts(x)), None)
    if o:
        out.append(f'<li><a href="{weekly_path(o)}#source-note">{esc(note_parts(o)[0])}</a><span>Another source note.</span></li>')
    out.append('<li><a href="/weekly-reading/">All weekly reading</a></li>')
    return f'<nav class="sn-next" aria-labelledby="sn-next-h"><h3 id="sn-next-h">Read next</h3><ul>{"".join(out)}</ul></nav>'


def weekly_head(w):
    """What a weekly release is called in lists: its source note's headline if it has one (round 54)."""
    n = note_parts(w)
    return n[0] if n else post(w["slug"])["title"]


def weekly_page(w):
    prev = [o for o in reversed(weekly_released()) if o["date"] < w["date"]]
    older = ("<h2 class=\"wr-h\">Previous selections</h2><ul class=\"wr-prev\">" + "".join(
        f'<li><a href="{weekly_path(o)}">{esc(post(o["slug"])["title"])}</a> <time datetime="{o["date"]}">{nice(o["date"])}</time></li>'
        for o in prev) + "</ul>") if prev else ""
    return simple("Weekly reading", post(w["slug"])["title"],
                  f'Weekly reading, selection {w["n"]}. One article and two of the sources it cites.',
                  f'<p class="wr-date"><time datetime="{w["date"]}">{nice(w["date"])}</time></p>'
                  + (f'<p class="wr-jump"><a href="#source-note">Source note: {esc(note_parts(w)[0])}</a></p>' if note_parts(w) else "")
                  + weekly_block(w)
                  + (source_note(w) if note_parts(w) else older + '<p class="wr-all"><a href="/weekly-reading/">All weekly reading</a></p>')).replace(
                      '<div class="page">', '<div class="page wrp">', 1)


def weekly_index():
    rel = list(reversed(weekly_released()))
    rows = "".join(
        f'<li><time datetime="{w["date"]}">{nice(w["date"])}</time>'
        f'<a class="wr-t" href="{weekly_path(w)}">{esc(post(w["slug"])["title"])}</a>'
        f'<span class="wr-qs">{esc(w["q"])}</span>'
        + (f'<a class="wr-sn" href="{weekly_path(w)}#source-note">Source note: {esc(note_parts(w)[0])}</a>' if note_parts(w) else "")
        + '</li>' for w in rel)
    return simple("Weekly reading", "Weekly reading",
                  "One article from the archive and two of the sources it cites. Twelve selections, released on Thursdays.",
                  f'<ul class="wr-index">{rows}</ul>').replace('<div class="page">', '<div class="page wrp">', 1)


def updates_entries():
    """Everything the site has published, newest first: listed articles and released zine issues.
    Dates are publication dates only; redesigns and deploys are not publications (loop round 31)."""
    rows = [(p["date"], 0, "Article", f'/blog/{p["slug"]}/', p["title"]) for p in listed()]
    rows += [(z["date"], 1, "Zine issue", zine_path(z), f'Issue {z["no"]}: {z["title"]}') for z in zine_issues()]
    rows += [(w["date"], 2, "Weekly reading", weekly_path(w) + ("#source-note" if note_parts(w) else ""), weekly_head(w)) for w in weekly_released()]
    return sorted(rows, key=lambda r: (r[0], r[1], r[3]), reverse=True)


def updates_page():
    months, out = [], []
    for d, _, kind, href, title in updates_entries():
        m = d[:7]
        if m not in months:
            if months:
                out.append("</ul></section>")
            months.append(m)
            label = datetime.date(int(m[:4]), int(m[5:]), 1).strftime("%B %Y")
            out.append(f'<section class="up-m" aria-labelledby="up-{m}"><h2 id="up-{m}">{label}</h2><ul class="up-list">')
        out.append(f'<li><span class="up-kind">{kind}</span><a class="up-title" href="{href}">{esc(title)}</a>'
                   f'<time datetime="{d}">{nice(d)}</time></li>')
    out.append("</ul></section>")
    return ('<p class="up-rss"><a href="/feed.xml">Subscribe via RSS</a>. No account or email address required.</p>'
            + "".join(out))


def zine_issues():
    shown = {p["slug"] for p in listed()}
    nos = [z["no"] for z in ZINE_ISSUES]
    if len(set(nos)) != len(nos):
        raise SystemExit(f"ZINE_ISSUES has a repeated issue number: {nos}")
    for z in ZINE_ISSUES:
        bad = [x for x in z["picks"] if x not in shown]
        if bad or len(z["picks"]) != 4 or len(set(z["picks"])) != 4 or not z["title"] or not re.fullmatch(r"\d{4}-\d\d-\d\d", z["date"]):
            raise SystemExit(f"Zine issue {z['no']} needs a title, a date and four different listed posts; problem: {bad or z}")
    sets = [frozenset(z["picks"]) for z in ZINE_ISSUES]
    dates = [z["date"] for z in ZINE_ISSUES]
    if len(set(sets)) != len(sets) or dates != sorted(dates):
        raise SystemExit("Zine issues must each be a different collection and be listed in date order")
    return [z for z in ZINE_ISSUES if z["date"] <= TODAY]


def zine_next():
    """The next queued issue, or None. Nothing is promised once the queue is empty."""
    queued = [z for z in ZINE_ISSUES if z["date"] > TODAY]
    return queued[0] if queued else None


def zine_next_line():
    n = zine_next()
    return (f'<p class="zn-next">Next issue: <time datetime="{n["date"]}">{nice(n["date"])}</time>.</p>' if n else "")


def zine_path(z):
    return f"/zine/issue-{z['no']}/"


def zine_cover(z, link=True):
    inner = (f'<span class="zc-no">Issue {z["no"]}</span><span class="zc-mast" aria-hidden="true">hoto<i>.lol</i></span>'
             f'<span class="zc-title">{esc(z["title"])}</span><span class="zc-line">{esc(z["line"])}</span>'
             f'<span class="zc-date"><time datetime="{z["date"]}">{nice(z["date"])}</time> &middot; free</span>')
    return f'<a class="zc {z["cover"]}" href="{zine_path(z)}">{inner}</a>' if link else f'<div class="zc {z["cover"]}">{inner}</div>'


def zine_catalog():
    """The rack (round 58): the newest issue with its contents, then earlier issues. Covers are not links;
    the full reading edition is the first link, the short print guide the second."""
    rel = list(reversed(zine_issues()))
    z = rel[0]
    def links(o):
        return (f'<p class="zc-read"><a href="{zine_read_path(o)}">Read the full issue<span class="sr-only">: {esc(o["title"])}</span></a> '
                f'<a href="{zine_path(o)}">Open the short print guide<span class="sr-only"> for {esc(o["title"])}</span></a></p>')
    toc = "".join(f'<li><a href="{zine_read_path(z)}#zr-{i + 1}">{esc(post(s)["title"])}</a></li>' for i, s in enumerate(z["picks"]))
    latest = (f'<section class="znc-latest" aria-labelledby="znc-latest-h"><h2 id="znc-latest-h" class="zn-in">Latest issue</h2>'
              f'<div class="znc-l">{zine_cover(z, link=False)}<div class="znc-lt">'
              f'<p class="znc-cta"><a class="cta" href="{zine_read_path(z)}">Read the full issue</a></p>'
              f'<ol class="znc-toc">{toc}</ol>'
              f'<p class="zc-read"><a href="{zine_path(z)}">Open the short print guide</a></p></div></div></section>')
    earlier = ""
    if rel[1:]:
        earlier = ('<section aria-labelledby="znc-earlier-h"><h2 id="znc-earlier-h" class="zn-in">Earlier issues</h2><ul class="zc-rack">'
                   + "".join(f'<li>{zine_cover(o, link=False)}{links(o)}</li>' for o in rel[1:]) + '</ul></section>')
    return f"""<div class="page zn znc">
<header class="znc-head">
<h1>The zine rack</h1>
<p class="zn-lede">Four articles from the archive in each issue. Read them together online or print a copy.</p>{zine_next_line()}</header>
{latest}
{earlier}
<p class="zn-back"><a class="more" href="/blog/archive/">See every post in the archive</a></p>
</div>
"""


def zine_read_path(z):
    return f"/zine/issue-{z['no']}/read/"


def _edition_body(slug):
    """An article body for the full-text edition: same words, headings one level down, no ids (four
    articles share one page, so ids from the single-article pages would repeat)."""
    b = body_of(slug)
    b = re.sub(r'\s+id="[^"]*"', "", b)
    b = re.sub(r"<(/?)h3\b", r"<\1h4", b)
    b = re.sub(r"<(/?)h2\b", r"<\1h3", b)
    return b


def zine_read_page(z):
    """Full-text reading edition (loop round 51): the issue's four articles, complete, on one page."""
    picks = [post(x) for x in z["picks"]]
    contents = "".join(f'<li><a href="#zr-{i + 1}">{esc(p["title"])}</a></li>' for i, p in enumerate(picks))
    arts = ""
    for i, p in enumerate(picks):
        url = f"{SITE_URL}/blog/{p['slug']}/"
        t = frame(p["slug"])["theme"]
        arts += (f'<article class="zr-art" id="zr-{i + 1}" aria-labelledby="zr-h{i + 1}">'
                 f'<p class="zr-meta">{esc(t)} &middot; <time datetime="{p["date"]}">{nice(p["date"])}</time></p>'
                 f'<h2 id="zr-h{i + 1}">{esc(p["title"])}</h2>'
                 f'{corrections_html(p["slug"])}<div class="prose">\n{_edition_body(p["slug"])}</div>'
                 f'<p class="zr-url">First published at <a href="/blog/{p["slug"]}/">{esc(url.removeprefix("https://"))}</a></p>'
                 f'</article>\n')
    return f"""<div class="page zr">
<header class="zr-head">
<p class="zr-issue">hoto.lol &middot; Issue {z["no"]} &middot; <time datetime="{z["date"]}">{nice(z["date"])}</time></p>
<h1>{esc(z["title"])}</h1>
<p class="zr-lede">Four articles from the archive, collected in one reading edition.</p>
<p class="zr-how">Use your browser's Print or Save as PDF option to keep an offline copy.</p>
<nav aria-labelledby="zr-toc-h"><h2 id="zr-toc-h" class="zr-toc-h">Contents</h2><ol class="zr-toc">{contents}</ol></nav>
</header>
{arts}<p class="zr-back"><a class="more" href="{zine_path(z)}">Short print guide</a> <a class="more" href="/zine/">All issues</a></p>
</div>
"""


def zine_page(z):
    picks = [post(x) for x in z["picks"]]
    themes = [frame(p["slug"])["theme"] for p in picks]
    contents = "".join(f'<li><span class="zn-pg" aria-hidden="true">p. {i + 2}</span>'
                       f'<a href="#zn-{i + 1}">{esc(p["title"])}</a></li>' for i, p in enumerate(picks))
    spreads = ""
    for i, (p, t) in enumerate(zip(picks, themes)):
        url = f"{SITE_URL}/blog/{p['slug']}/"
        spreads += (f'<section class="zn-spread {THEME_CLASS[t]}" id="zn-{i + 1}" aria-labelledby="zn-h{i + 1}">'
                    f'<p class="zn-num" aria-hidden="true">{i + 1:02d}</p>'
                    f'<p class="zn-sub">{esc(t)}</p>'
                    f'<h2 id="zn-h{i + 1}"><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></h2>'
                    f'<p class="zn-sum">{esc(p["summary"])}</p>'
                    f'<p class="zn-url">Read it all at <a href="/blog/{p["slug"]}/">{esc(url.removeprefix("https://"))}</a></p>'
                    f'<p class="zn-folio" aria-hidden="true">hoto.lol &middot; issue {z["no"]} &middot; p. {i + 2}</p></section>')
    others = [o for o in zine_issues() if o["no"] != z["no"]]
    more = "".join(f'<li><a href="{zine_path(o)}">Issue {o["no"]}: {esc(o["title"])}</a></li>' for o in reversed(others))
    return f"""<div class="page zn {z["cover"]}-page">
<section class="zn-cover" aria-labelledby="zn-title">
<p class="zn-issue">Issue {z["no"]} &middot; <time datetime="{z["date"]}">{nice(z["date"])}</time> &middot; free</p>
<h1 id="zn-title"><span class="zn-mast" aria-hidden="true">hoto<span>.lol</span></span> <span class="zn-kick">{esc(z["title"])}</span></h1>
<p class="zn-lede">{esc(z["line"])}</p>
<p class="zn-full"><a class="cta" href="{zine_read_path(z)}">Read the full issue</a></p>
<h2 class="zn-in">In this issue</h2>
<ol class="zn-toc">{contents}</ol>
<p class="zn-how">To print this short guide, use your browser's Print or Save as PDF option.</p>
</section>
{spreads}
<nav class="zn-more" aria-labelledby="zn-more-h"><h2 id="zn-more-h" class="zn-in">More issues</h2><ul>{more}<li><a href="/zine/">The whole zine rack</a></li></ul></nav>
</div>
"""


# The culture desk: three hand-picked collections of existing posts (build loop round 15).
# Each collection is (name, one-line intro, lead slug, up to three more slugs). Every slug must be a listed post,
# and no post may appear twice on the page; build.py stops otherwise.
CULTURE_PICKS = [
    ("Identity and belonging", "Where you stand, what you were handed, and the names you choose for yourself.",
     "social-location-where-you-stand",
     ["privilege-is-everything-you-never-had-to-think-about", "we-didnt-all-start-at-the-same-line",
      "the-i-am-poem-who-we-say-we-are"]),
    ("Social norms and everyday life", "The rules nobody wrote down, and the small habits that keep them running.",
     "the-rules-nobody-said-out-loud",
     ["one-roll-of-toilet-paper", "love-that-showed-up-as-food", "the-watcher-in-your-pocket"]),
    ("Institutions and counterculture", "When the people in charge named what was normal, and the people who pushed back.",
     "the-man-in-the-nixon-mask",
     ["the-disease-of-wanting-to-be-free", "the-blue-horse-of-trieste", "who-gets-measured-and-who-does-the-measuring"]),
]


# Questions (loop round 28): one question, read at three scales, each answered by an existing post.
# The picks are editorial judgments and want the owner's review. Titles and summaries are the posts' own.
SCALES = ["In one life", "Between people", "In institutions"]
QUESTIONS = [
    ("Who decides what is normal?",
     ["you-are-not-the-problem-but-the-label-might-be", "the-rules-nobody-said-out-loud", "sane-in-insane-places"]),
    ("Where does belonging come from?",
     ["the-i-am-poem-who-we-say-we-are", "love-that-showed-up-as-food", "the-town-that-opened-its-doors"]),
    ("How does power enter everyday life?",
     ["privilege-is-everything-you-never-had-to-think-about", "the-watcher-in-your-pocket", "who-gets-measured-and-who-does-the-measuring"]),
]


def questions_page():
    shown = {p["slug"] for p in listed()}
    out = ""
    for q, slugs in QUESTIONS:
        bad = [x for x in slugs if x not in shown]
        if bad or len(slugs) != len(SCALES) or len(set(slugs)) != len(slugs):
            raise SystemExit(f"QUESTIONS: {q!r} needs {len(SCALES)} different listed posts; problem: {bad or slugs}")
        qid = f"q-{slugify(q)}"
        cols = ""
        for scale, x in zip(SCALES, slugs):
            p = post(x)
            cols += (f'<li class="qs"><p class="qs-scale">{esc(scale)}</p>'
                     f'<h3><a href="/blog/{x}/">{esc(p["title"])}</a></h3>'
                     f'<p class="qs-sum">{esc(p["summary"])}</p>'
                     f'<p class="qs-meta">{esc(frame(x)["theme"])} · {minutes(x)} min read</p></li>')
        out += f'<section class="qn" aria-labelledby="{qid}"><h2 id="{qid}">{esc(q)}</h2><ol class="qn-cols">{cols}</ol></section>'
    more = "".join(f'<li><a href="/rabbit-holes/#rh-{slugify(name)}">{esc(name)}</a></li>' for name, _l, _s in RABBIT_HOLES)
    out += (f'<nav class="qn-more" aria-labelledby="qn-more-h"><h2 id="qn-more-h">Reading collections</h2>'
            f'<p>Longer paths through the same ground, five articles each.</p><ul>{more}</ul></nav>')
    return out


def culture_page():
    shown = {p["slug"] for p in listed()}
    seen = set()
    out = ""
    for n, (name, line, lead, more) in enumerate(CULTURE_PICKS):
        slugs = [lead] + list(more)
        bad = [x for x in slugs if x not in shown or x in seen]
        if bad or len(more) > 3 or len(set(slugs)) != len(slugs):
            raise SystemExit(f"CULTURE_PICKS '{name}' needs a lead and up to 3 more listed posts, none repeated; problem: {bad or slugs}")
        seen.update(slugs)
        hid = f"cd-{slugify(name)}"
        lp = post(lead)
        lead_html = (f'<article class="cd-lead"><p class="cd-tag">Lead story</p>'
                     f'<h3><a href="/blog/{lead}/">{esc(lp["title"])}</a></h3>'
                     f'<p class="cd-sum">{esc(lp["summary"])}</p>'
                     f'<p class="cd-meta"><time datetime="{lp["date"]}">{nice(lp["date"])}</time> &middot; {minutes(lead)} min read</p></article>')
        cards = "".join(f'<li><a href="/blog/{x}/"><span class="cd-ct">{esc(post(x)["title"])}</span>'
                        f'<span class="cd-cs">{esc(post(x)["summary"])}</span></a></li>' for x in more)
        out += (f'<section class="cd-col cd-c{n % 3}" aria-labelledby="{hid}">'
                f'<header class="cd-head"><h2 id="{hid}">{esc(name)}</h2>'
                f'<p class="cd-line">{esc(line)}</p></header>{lead_html}'
                + (f'<ul class="cd-cards">{cards}</ul>' if cards else "") + '</section>')
    return f"""<div class="page cdp">
<header class="cd-mast">
<h1>Culture</h1>
<p class="cd-dek">Psychology, culture and society, where they rub against each other. Three collections of stories from the site, picked by hand.</p></header>
<div class="cd-cols">{out}</div>
<p><a class="more" href="/blog/archive/">See every post in the archive</a></p>
</div>
"""


def build():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copy(ROOT / "site.css", OUT / "site.css")
    shutil.copy(ROOT / "favicon.svg", OUT / "favicon.svg")
    shutil.copy(ROOT / "share.png", OUT / "share.png")
    (OUT / "share").mkdir(exist_ok=True)
    kit = ""
    for p in sorted(listed(), key=lambda p: p["date"], reverse=True):
        slug = p["slug"]
        wide, tall = SHARE_DIR / f"{slug}.png", SHARE_DIR / f"{slug}-tall.png"
        if not (wide.exists() and tall.exists()):
            raise SystemExit(f"share images missing for {slug}: run python3 scripts/make_article_images.py")
        shutil.copy(wide, OUT / "share" / wide.name)
        shutil.copy(tall, OUT / "share" / tall.name)
        url = f"{SITE_URL}/blog/{slug}/"
        kit += (f'<section class="pk" aria-labelledby="pk-{slug}"><h2 id="pk-{slug}"><a href="/blog/{slug}/">{esc(p["title"])}</a></h2>'
                f'<p class="pk-text">{esc(p["title"])}<br>{esc(p["summary"])}<br>{url}</p>'
                f'<p class="pk-links"><a href="/share/{slug}.png" download>Link preview image<span class="sr-only"> for {esc(p["title"])}</span>, 1200 by 630</a>'
                f'<a href="/share/{slug}-tall.png" download>Social image<span class="sr-only"> for {esc(p["title"])}</span>, 1080 by 1350</a></p></section>')
    write("press-kit/index.html", page("/press-kit/", "Press kit", "Share text and images for every article.", simple(
        "For sharing", "Press kit",
        "Share text and two images for every article. Select the text to copy it. Nothing here is posted anywhere automatically.",
        kit).replace('<div class="page">', '<div class="page pkp">', 1)))
    shutil.copy(ROOT / "logo.png", OUT / "logo.png")
    shutil.copy(ROOT / "apple-touch-icon.png", OUT / "apple-touch-icon.png")
    shutil.copytree(ROOT / "podcasts", OUT / "podcasts")
    if (ROOT / "audio").is_dir():  # essay narrations made by scripts/make_audio.py
        shutil.copytree(ROOT / "audio", OUT / "audio")
    shutil.copytree(ROOT / "fonts", OUT / "fonts")
    if COVERS.exists():
        shutil.copytree(COVERS, OUT / "video-covers")
    # Printable handouts (PDF worksheets), served from this site only.
    shutil.copytree(ROOT / "handouts", OUT / "handouts")
    (OUT / "CNAME").write_text("hoto.lol\n")
    (OUT / ".nojekyll").write_text("")
    (OUT / "ads.txt").write_text("google.com, pub-2462240112532447, DIRECT, f08c47fec0942fa0\n")
    # Search engines may crawl the site. The civic guide and voting demo stay out of search
    # through their own "noindex" tag (crawlers must be allowed in to read it), and are left
    # out of the sitemap.
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n")

    for slug, f in FRAMING.items():
        assert any(p["slug"] == slug for p in POSTS), f"framing for unknown post {slug}"
        assert f["theme"] in THEMES, f"unknown theme for {slug}"
        assert not f.get("related") or any(p["slug"] == f["related"] for p in POSTS), f"bad related link in {slug}"

    desc = "A dissident blog about mental health, culture and power. Sourced articles, reading collections and free printable zines."
    # The home page and /blog/ are the same front page. hoto.lol/ currently redirects to /blog/.
    write("index.html", page("/", None, desc, front_page()))
    write("blog/index.html", page("/blog/", "Writing", desc, front_page()))

    for p in POSTS:
        write(f"blog/{p['slug']}/index.html", page(f"/blog/{p['slug']}/", p["title"], p["summary"], essay_page(p), published=p["date"]))
    assert all(any(p["slug"] == x for p in POSTS) for x in SERIES["parts"]), "series lists an unknown post"
    write(SERIES_PATH.lstrip("/") + "index.html", page(SERIES_PATH, SERIES["title"], SERIES["lede"], series_page()))
    write("blog/archive/index.html", page("/blog/archive/", "Archive", f"The hoto.lol archive, newest first, grouped by year.", archive_page()))
    for t in THEMES:
        write(subject_path(t).lstrip("/") + "index.html",
              page(subject_path(t), t, f"Articles about {t.lower()}, newest first.", subject_page(t)))

    cards = "".join(episode_card(e, tape=i + 1) for i, e in enumerate(EPISODES))
    write("podcasts/index.html", page("/podcasts/", "Podcast", "Podcast episodes: thinking out loud about hard questions.", simple(
        "hoto.lol podcast", "Podcast",
        "Audio on the same questions I write about. It's my opinion, and it isn't therapy.",
        cards).replace('<div class="page">', '<div class="page radio">', 1)))

    rules = "".join(f"<h3>{esc(a)}</h3><p>{esc(b)}</p>" for a, b in RULES)
    ideals = "".join(f"<h3>{esc(a)}</h3><p>{esc(b)}</p>" for a, b in IDEALS)
    write("how-i-argue/index.html", page("/how-i-argue/", "About this blog", "What this blog is and a few things I try to do here.", simple(
        "About", "About this blog",
        "hoto.lol is an independent publication about mental health, culture and power. It mixes personal essays, which are opinion, with sourced features on psychology and its history.",
        f"""{BACKGROUND}
<h2>A few things I try to do</h2>
<div class="rules-page">{rules}</div>
<h2>Try it yourself</h2>
<p>The same votes can produce different winners under different counting rules. <a href="/vote/">See how with made-up ballots</a>.</p>
<h2 id="philly">In Philly?</h2>
<p>I put together a list of <a href="/philly/">places to get organized in Philadelphia</a>, from block captains to tenant unions.</p>
<h2>What this is not</h2>
<p>{UNOFFICIAL}</p>
<p>{TEACHERS}</p>
<p>I also make short videos about what I'm learning in therapy school. You can watch them on {TIKTOK_LINK}.</p>
<p><a class="more" href="/blog/archive/">← All writing</a></p>""").replace('<div class="page">', '<div class="page ab">', 1)))

    # Civic guide: a standalone page, deliberately NOT built with page(), so it never
    # loads the AdSense script. Its own CSP blocks all network requests. Political and
    # social-location answers must never reach ads, analytics, or storage.
    quiz = (ROOT / "civic" / "quiz.html").read_text(encoding="utf-8")
    assert "googlesyndication" not in quiz and "adsbygoogle" not in quiz, "civic guide must not load ads"
    assert "connect-src 'none'" in quiz, "civic guide must keep its no-network CSP"
    plain_link = '<link rel="stylesheet" href="/site.css">'
    assert quiz.count(plain_link) == 1, "civic guide should link /site.css exactly once"
    placeholder = "<!--SITE_HEADER-->"
    assert quiz.count(placeholder) == 1, "civic guide must have exactly one header placeholder"
    civic_html = quiz.replace(placeholder, site_header("/civic/")).replace(plain_link, CSS_LINK)
    assert 'class="menu"' in civic_html, "civic guide must include the phone menu"
    assert 'href="/blog/#start"' not in civic_html and '>Questions</a>' in civic_html, "civic guide header is out of date"
    write("civic/index.html", civic_html)

    # Voting demo: a standalone page like the civic guide (own no-network CSP, one inline script,
    # no AdSense). vote/voting.js holds the counting code and is tested by vote/test.js (node).
    demo = (ROOT / "vote" / "demo.html").read_text(encoding="utf-8")
    assert "googlesyndication" not in demo and "connect-src 'none'" in demo, "voting demo must stay ad-free and no-network"
    assert demo.count("<!--SITE_HEADER-->") == 1 and demo.count("/*VOTING_JS*/") == 1 and demo.count(plain_link) == 1
    vote_html = (demo.replace("<!--SITE_HEADER-->", site_header("/vote/"))
                 .replace(plain_link, CSS_LINK)
                 .replace("/*VOTING_JS*/", (ROOT / "vote" / "voting.js").read_text(encoding="utf-8")))
    write("vote/index.html", vote_html)

    # Footnote: a daily rare-answer game. A standalone page like the voting demo (own no-network
    # CSP, one inline script, no AdSense). Not in the nav, sitemap or search yet.
    game = (ROOT / "footnote" / "game.html").read_text(encoding="utf-8")
    assert "googlesyndication" not in game and "connect-src 'none'" in game, "footnote game must stay ad-free and no-network"
    assert game.count("<!--SITE_HEADER-->") == 1 and game.count(plain_link) == 1
    write("footnote/index.html", game.replace("<!--SITE_HEADER-->", site_header("/footnote/")).replace(plain_link, CSS_LINK))


    # How to get organized in Philadelphia: a hand-checked list of local groups (no ads, no asks for money).
    # Every group was checked against its own page or local news in November 2026.
    write("philly/index.html", page("/philly/", "Community organizing in Philadelphia", "Local groups in Philadelphia where neighbors organize together: blocks, renters, fridges, co-ops, libraries and community groups.", street_press(simple(
        "Philadelphia", "Community organizing in Philadelphia",
        "I grew up in Philadelphia, and this is the list I wish I'd had.",
        """<p>Each group has what it does, who can join and one first step. I checked every group in November 2026, but contacts change, so open the link before you go. Listing a group isn't an endorsement.</p>
<h2 id="start">Where to start</h2>
<ol>
<li><a href="#block">Become a block captain</a></li>
<li><a href="#rent">Organize where you rent</a></li>
<li><a href="#fridges">Stock a community fridge</a></li>
<li><a href="#coops">Join a food co-op</a></li>
<li><a href="#library">Get a library card</a></li>
<li><a href="#community">Find your community</a></li>
<li><a href="#work">Talk with your coworkers</a></li>
<li><a href="#political">Learn with a political group</a></li>
</ol>
<h2 id="block">Become a block captain</h2>
<p>A block captain is a neighbor who organizes cleanups, block parties and trash-day reminders, with tools and help from the City's Philadelphia More Beautiful Committee. Any resident can do it.</p>
<p><strong>First step:</strong> call <a href="tel:+12156853971">(215) 685-3971</a> to ask for a petition or to find out if your block already has a captain. Then get signatures from half your block plus one and mail it back.</p>
<p class="actions"><a class="cta" href="https://phila.gov/services/trash-recycling-city-upkeep/become-a-block-captain">Become a block captain</a></p>
<h2 id="rent">Organize where you rent</h2>
<p>Most tenant organizing starts with neighbors in one building talking to each other about repairs, rent and how they're treated. Tenant unions are growing here. <a href="https://whyy.org/articles/philadelphia-tenant-unions-organizing-landlords-accountability/">WHYY reported</a> that Philly went from about five known tenant associations before the pandemic to more than twenty.</p>
<p>Philly DSA's Renters' Justice Collective helps tenants organize their buildings to push for repairs, and it holds open monthly meetings.</p>
<p><strong>First step:</strong> knock on one neighbor's door and ask how repairs have been going for them.</p>
<p class="actions"><a class="cta" href="https://www.phillydsa.org/tenant_organizing">Meet the Renters' Justice Collective</a></p>
<h3 id="rent-help">If you need help right now</h3>
<p>PhillyTenant.org is a free guide made by legal aid and tenant groups in the city, including Community Legal Services, Philadelphia Legal Assistance and the Tenant Union Representative Network (TURN). It covers evictions, repairs, moving out, help paying back rent, and subsidized housing, in English, Spanish and Chinese.</p>
<p>The same site runs the Philly Tenant Hotline: <a href="tel:+12674432500">(267) 443-2500</a>. You can talk with a housing counselor at TURN, get free legal information, and get connected to free lawyers. TURN also runs free Know Your Rights webinars every day.</p>
<p>In some zip codes, low-income tenants facing eviction can get a free lawyer through Right to Counsel. The hotline can tell you if you qualify.</p>
<p class="actions"><a class="cta" href="https://phillytenant.org/">Know your rights as a renter</a></p>
<p><a href="https://phillytenant.org/legal-help/">Philly Tenant Hotline and legal help</a></p>
<h2 id="fridges">Stock a community fridge</h2>
<p>Community fridges are free fridges and pantries on the sidewalk, open all day, stocked by neighbors. Anyone can take food, and anyone can give.</p>
<p><strong>First step:</strong> drop off food that follows the fridge's posted rules, or sign up to help clean and restock.</p>
<ul>
<li><a href="https://www.mamateefridge.com/volunteer">Mama-Tee Community Fridge</a>, about 18 fridges across the city</li>
<li><a href="https://southphillyfridge.com/take-action">South Philadelphia Community Fridge</a></li>
<li><a href="https://www.germantowncommunityfridge.com/get-involved">Germantown Community Fridge</a></li>
<li><a href="https://coralstreetfridge.com/">Coral Street Fridge</a>, Kensington</li>
<li><a href="https://www.northwestmutualaidcollective.org/volunteerwithus">Northwest Mutual Aid Collective</a>, meal deliveries to older neighbors</li>
</ul>
<h2 id="coops">Join a food co-op</h2>
<p>A food co-op is a grocery store owned by the people who shop there. Anyone can shop. Owning a share is a one-time investment you can pay off slowly, and each of these has a program that lowers the cost if money is tight.</p>
<p><strong>First step:</strong> shop there once and ask at the register how membership works.</p>
<ul>
<li><a href="https://weaversway.coop/membership/membership-opportunities">Weavers Way</a>, Mt. Airy, Chestnut Hill and Germantown. $400 over time, $30 a year.</li>
<li><a href="https://mariposa.coop/join">Mariposa Food Co-op</a>, West Philly. $200 with payment plans.</li>
<li><a href="https://southphillyfoodcoop.nationbuilder.com/join">South Philly Food Co-op</a>. $300, and you can start with $5.</li>
</ul>
<h2 id="library">Get a library card</h2>
<p>In 1731, Ben Franklin and his friends started the Library Company so people could share books none of them could afford alone. The Free Library carries that idea today. A card is free if you live, work, pay taxes or go to school in the city, and branches host free programs.</p>
<p class="actions"><a class="cta" href="https://know.freelibrary.org/MyResearch/register/policy">Get a free library card</a></p>
<p><a href="https://libwww.freelibrary.org/branches/brnlist.cfm">Find your branch</a></p>
<h2 id="community">Find your community</h2>
<p>Some groups organize around who you are and where you're from. As a Vietnamese American, these are the ones I'd look at first.</p>
<ul>
<li><a href="https://www.vietlead.org">VietLead</a>, South Philly. Vietnamese and Southeast Asian community organizing: healing, youth leadership, health and civic work.</li>
<li><a href="https://aaunited.org/">Asian Americans United</a>, Chinatown. Youth leadership, the Mid-Autumn Festival, and know-your-rights help.</li>
<li><a href="https://phillythrive.nationbuilder.com/campaign">Philly Thrive</a>, Grays Ferry. Neighbors of the old refinery site pushing for clean air and a real say in what gets built there.</li>
</ul>
<h2 id="work">Talk with your coworkers</h2>
<p>If you have a job, the closest group is the people you already work with.</p>
<p><strong>First step:</strong> if your workplace has a union, go to one meeting. If it doesn't, talk with one coworker about what's hard at work.</p>
<h2 id="political">Learn with a political group</h2>
<p>Some people want to organize through politics too. Philly DSA runs a monthly series of New Member 101, Socialism 101 and Organizing 101, and says curious people are welcome. Dues are pay what you can, or you can ask for a waiver. I'm listing it because it's active in the city. I'm not telling anyone how to vote or what to join.</p>
<p class="actions"><a class="cta" href="https://www.phillydsa.org/getinvolved">Philly DSA: how to take part</a></p>
<p>If you'd rather start by learning with friends, here's <a href="/reading-circle/">how to start a reading circle</a>.</p>
<h2 id="hope">What I'm hoping for</h2>
<p>I'll keep this list updated as I learn more, and fix anything that goes out of date. If you're in Philly, I hope one of these fits your week. Picking one is enough.</p>
<p><a class="more" href="/blog/">← Back to home</a></p>"""))))

    # Start a reading circle: a plain how-to for a small study group (no sign-up, no asks for money).
    write("reading-circle/index.html", page("/reading-circle/", "Start a reading circle", "A simple way to start a small reading group with friends: five steps, four questions for every meeting, and a six-week reading list.", clubhouse(simple(
        "Reading and discussion", "Start a reading circle",
        "A lot of big movements started small, with a few people reading and talking at a kitchen table. You can start one with your friends this week. You don't need to be an expert. I'm still learning too.",
        """<p class="actions"><a class="cta" href="/handouts/reading-circle-packet.pdf">Print the reading circle packet (PDF, 7 pages)</a></p>
<h2 id="start">How the circle works</h2>
<ol>
<li><strong>Ask 3 to 5 people you trust.</strong> Friends, classmates, coworkers, family. Small is good, because everyone gets to talk.</li>
<li><strong>Pick a time and a place.</strong> Once a week for an hour. A living room, a library room or a park bench all work.</li>
<li><strong>Read one short piece each week.</strong> A chapter or an essay. If someone didn't finish, they should still come.</li>
<li><strong>Talk with the same four questions.</strong> They're below, and they keep things simple.</li>
<li><strong>After a few weeks, pick one thing to do together.</strong> It could be a need on your block, at school or at work.</li>
</ol>
<h2 id="questions">The four questions</h2>
<ol>
<li>What stood out to you?</li>
<li>Where do you see this in our lives right now?</li>
<li>What confused you, or what do you disagree with?</li>
<li>What's one small thing we could try?</li>
</ol>
<h2 id="list">Six-week reading list</h2>
<p>These are books I'm reading now. Most of them are at the public library.</p>
<ol>
<li><strong>Week 1:</strong> Frantz Fanon, "Racism and Culture," in <cite>Toward the African Revolution</cite>. A short speech from 1956.</li>
<li><strong>Week 2:</strong> Karl Marx and Friedrich Engels, <cite>The Communist Manifesto</cite>, Part I. It's short and still argued about, so read it and decide what you think.</li>
<li><strong>Week 3:</strong> Walter Rodney, <cite>How Europe Underdeveloped Africa</cite>, chapter 1. What "development" means, and who it's measured for.</li>
<li><strong>Week 4:</strong> Johanna Fernández, <cite>The Young Lords</cite>, any one chapter. Young people in East Harlem who started by asking neighbors what they needed.</li>
<li><strong>Week 5:</strong> Gal Beckerman, <cite>The Quiet Before</cite>, the introduction. Why the slow talking before a movement matters.</li>
<li><strong>Week 6:</strong> Thomas Sowell, <cite>Intellectuals and Society</cite>, any one chapter. A view from the other side, and good practice in hearing people you disagree with.</li>
</ol>
<h2 id="rules">A few ground rules</h2>
<ul>
<li>Everyone gets a turn before anyone talks twice.</li>
<li>Push on ideas and stay kind to people.</li>
<li>What people share about their lives stays in the room.</li>
<li>Nobody has to agree, and nobody has to have read everything.</li>
</ul>
<h2 id="next">Local organizing</h2>
<p>When your circle is ready to act, the <a href="/philly/">Philly organizing list</a> has places to plug in, from block captains to tenant groups.</p>
<p>There's a <a href="/handouts/reading-circle-packet.pdf">printable packet</a> with a one-page handout for each week. Change anything to fit your group.</p>
<p class="actions"><a class="cta" href="/philly/">Philadelphia organizing guide</a></p>
<p><a class="more" href="/blog/">← Back to home</a></p>"""))))

    # Reading list: Nick's books, grouped, with what each argues and why it's on the path.
    # No buy or affiliate links; sources are plain links to publishers and reference pages.
    write("rabbit-holes/index.html", page("/rabbit-holes/", "Down the rabbit hole",
          "Four reading paths through hoto.lol, a few posts each, picked by hand.",
          simple("Reading paths", "Down the rabbit hole", "Four reading paths through the site. Each is a few posts that talk to each other, picked by hand. Start anywhere.",
                 rabbit_holes_page()).replace('<div class="page">', '<div class="page rhp">', 1)))
    write("zine/index.html", page("/zine/", "The zine rack",
          "Four articles from the archive in each zine issue. Read the complete editions online or print a copy.", zine_catalog()))
    for z in zine_issues():
        NOINDEX_PATHS.add(zine_read_path(z))
        write(f"zine/issue-{z['no']}/read/index.html", page(zine_read_path(z), f"Zine issue {z['no']}, full text: {z['title']}",
              f"The four articles of hoto.lol zine issue {z['no']}, complete, on one page.", zine_read_page(z)))
        write(f"zine/issue-{z['no']}/index.html", page(zine_path(z), f"Zine issue {z['no']}: {z['title']}",
              f"Issue {z['no']} of the free, printable hoto.lol zine. {z['line']}", zine_page(z)))
    write("updates/index.html", page("/updates/", "Updates",
          "Articles, zine issues and reading selections from hoto.lol, newest first, with an RSS feed.",
          simple("Updates", "Updates", "Keep up with new writing and editions from hoto.lol.",
                 updates_page()).replace('<div class="page">', '<div class="page upp">', 1)))
    if weekly_released():
        write("weekly-reading/index.html", page("/weekly-reading/", "Weekly reading",
              "One article from the hoto.lol archive and two of the sources it cites. Twelve selections, released on Thursdays.", weekly_index()))
    for w in weekly_released():
        write(f"weekly-reading/{w['date']}/index.html", page(weekly_path(w), f"Weekly reading: {weekly_head(w)}",
              (html.unescape(note_parts(w)[1]) if note_parts(w) else f"Weekly reading, selection {w['n']}: one article and two of the sources it cites."), weekly_page(w)))
    write("sources/index.html", page("/sources/", "Sources",
          "The sources hoto.lol articles cite, listed by subject and article. Papers, books, reporting and historical records.",
          simple("Reference", "Sources", "The research, books and records the articles cite, in one place, so you can go to the originals.",
                 sources_page()).replace('<div class="page">', '<div class="page sxp">', 1)))
    write("questions/index.html", page("/questions/", "Questions",
          "Three questions, each read at three scales: in one life, between people, and in institutions.",
          simple("Questions", "Questions", "Three questions this site keeps returning to. Each is read at three scales: in one life, between people, and in institutions.",
                 questions_page()).replace('<div class="page">', '<div class="page qp">', 1)))
    write("culture/index.html", page("/culture/", "Culture",
          "The hoto.lol culture desk: stories on identity, everyday social rules, and institutions and the people who pushed back.",
          culture_page()))
    write("reading-list/index.html", page("/reading-list/", "Reading list", "Seven books I'm reading to understand capitalism and what people have done about it, with what each one argues and one strong view from the other side.", library(simple(
        "Books", "Reading list",
        "These are the books I'm reading to understand how our economy got this way, and what people have done to change it. I'm still learning, so read them with me and argue with them too.",
        """<p>I grouped them so you can pick a place to start. Six of them are also the six weeks of the <a href="/reading-circle/">reading circle</a>, and there's a <a href="/handouts/reading-circle-packet.pdf">printable packet</a> with a page for each week. Most of them are at the public library.</p>
<h2 id="start">Ideas and organizing</h2>
<h3 id="manifesto">The Communist Manifesto</h3>
<p><strong>Karl Marx and Friedrich Engels, 1848.</strong> A short pamphlet that says the history of society is a history of conflict between classes. It argues that working people would one day overthrow capitalism and end private property.</p>
<p><strong>Why it's here:</strong> almost every argument about capitalism still circles back to it. It's short, so you can read it yourself and decide what you think. In the reading circle it's <a href="/reading-circle/#list">week 2</a>.</p>
<h3 id="fanon">Toward the African Revolution</h3>
<p><strong>Frantz Fanon, essays from 1952 to 1961, collected in 1964.</strong> Articles, essays and letters, many first printed in the underground newspaper of Algeria's National Liberation Front. They follow his thinking on racism, colonialism and the fight for African independence.</p>
<p><strong>Why it's here:</strong> Fanon treats racism and colonialism as systems that people built, which means people can take them apart. That's how I want to look at capitalism too. Start with "Racism and Culture," a speech he gave in 1956. In the reading circle it's <a href="/reading-circle/#list">week 1</a>.</p>
<h3 id="quiet-before">The Quiet Before: On the Unexpected Origins of Radical Ideas</h3>
<p><strong>Gal Beckerman, 2022.</strong> Beckerman argues that radical ideas usually take shape in small, private spaces where a few people can talk things through. He worries social media is crowding those spaces out.</p>
<p><strong>Why it's here:</strong> it explains why slow conversations in small groups matter before any big change. That's the whole idea behind a reading circle. In the circle it's <a href="/reading-circle/#list">week 5</a>.</p>
<h2 id="history">History</h2>
<h3 id="rodney">How Europe Underdeveloped Africa</h3>
<p><strong>Walter Rodney, 1972.</strong> Rodney argues that the gap between Europe and Africa came from Europe exploiting Africa, and that colonialism left damage that lasts today.</p>
<p><strong>Why it's here:</strong> it shows how one place's wealth can be tied to another place's poverty. It also asks who "development" is measured for. In the reading circle it's <a href="/reading-circle/#list">week 3</a>.</p>
<h3 id="young-lords">The Young Lords: A Radical History</h3>
<p><strong>Johanna Fernández, 2020.</strong> The history of the Young Lords, poor and working-class Puerto Rican young people in Chicago and New York who modeled themselves on the Black Panther Party. Fernández shows how their protests won reforms and helped spread socialist ideas in the U.S.</p>
<p><strong>Why it's here:</strong> it shows people organizing around what their own neighborhood needed. In the reading circle it's <a href="/reading-circle/#list">week 4</a>.</p>
<h2 id="other-side">A contrasting argument</h2>
<h3 id="sowell">Intellectuals and Society</h3>
<p><strong>Thomas Sowell, 2009 (expanded in 2011).</strong> Sowell argues that intellectuals shape policy mostly by shaping public opinion, and that they're rarely held to account when their ideas fail. He says their fixes for society have often been badly wrong.</p>
<p><strong>Why it's here:</strong> a lot of his critique lands on people who think the way I do. A reading path that only agrees with itself isn't worth much, and if I can't answer his best points, I want to know that. In the reading circle it's <a href="/reading-circle/#list">week 6</a>.</p>
<h2 id="fiction">Fiction</h2>
<h3 id="vonnegut">Slaughterhouse-Five</h3>
<p><strong>Kurt Vonnegut, 1969.</strong> An antiwar novel about Billy Pilgrim, an American prisoner of war who survives the firebombing of Dresden and comes "unstuck in time." It's funny and grim at once.</p>
<p><strong>Why it's here:</strong> it's about ordinary people getting used up by big systems. One line, from a made-up propaganda pamphlet in the book, says "America is the wealthiest nation on Earth, but its people are mainly poor, and poor Americans are urged to hate themselves." It isn't in the six weeks, so it works as a seventh meeting.</p>
<h2 id="next">What I want to do next</h2>
<p>I'm reading these slowly, and I want to keep adding to this list as I learn, especially history from closer to home. If you want to read with friends, the <a href="/reading-circle/">reading circle page</a> has five steps and four questions, and that's enough to start.</p>
<h2 id="sources">Sources</h2>
<ul class="sources"><li>Encyclopaedia Britannica, <a href="https://www.britannica.com/topic/The-Communist-Manifesto">The Communist Manifesto</a>.</li><li>Grove Atlantic, <a href="https://groveatlantic.com/book/toward-the-african-revolution/">Toward the African Revolution</a> (publisher's description).</li><li>Wikipedia, <a href="https://en.wikipedia.org/wiki/Toward_the_African_Revolution">Toward the African Revolution</a> (French edition of 1964, and the 1956 speech).</li><li>Penguin Random House, <a href="https://www.penguinrandomhouse.com/books/552622/the-quiet-before-by-gal-beckerman/9781524759186">The Quiet Before</a> (publisher's description).</li><li>Verso, How Europe Underdeveloped Africa (publisher's description, via <a href="https://www.harvard.com/book/9781788731188">Harvard Book Store</a>).</li><li>UNC Press, <a href="https://uncpress.org/book/9781469653440/the-young-lords">The Young Lords: A Radical History</a> (publisher's description).</li><li>Basic Books, Intellectuals and Society, revised and expanded edition (publisher's description, via <a href="https://www.harvard.com/book/9780465025220">Harvard Book Store</a>).</li><li>Encyclopaedia Britannica, <a href="https://www.britannica.com/topic/Slaughterhouse-Five">Slaughterhouse-Five</a>.</li><li>Open Culture, <a href="https://openculture.com/2017/05/kurt-vonnegut-ponders-why-poor-americans-are-taught-to-hate-themselves.html">the Slaughterhouse-Five passage on poor Americans</a>.</li></ul>
<p class="actions"><a class="cta" href="/reading-circle/">Start a reading circle</a></p>
<p><a class="more" href="/blog/">← Back to home</a></p>"""))))

    # Map your social location: a reflection page built on Hays' ADDRESSING framework, Crenshaw's
    # intersectionality and Bronfenbrenner's circles. Nothing is typed in or saved; no script, no form.
    write("social-location/index.html", page("/social-location/", "Map your social location", "A short interview about the groups you belong to, laid out as a map at three levels: micro (you), meso (your communities) and macro (society). Nothing is typed in, saved or sent.", simple(
        "Reflection", "Map your social location",
        "A short interview. Pick the words that fit you, skip anything you like, and see your map at the end.",
        """<div class="prose">
<p>Your social location is the mix of groups you belong to, like your age, your culture, your class, and your gender. Where you stand shapes what you can see easily, and what's hard to see.</p>
<p>Social workers and therapists often look at a life on three levels. <strong>Micro</strong> is you. <strong>Meso</strong> is the communities and places around you. <strong>Macro</strong> is the larger society: its history, laws, and messages.</p>
</div>
""" + SL.interview_html() + """
<p class="actions"><a class="cta" href="/handouts/map-your-social-location.pdf">Print the handouts (PDF, 4 pages)</a></p>
<h2 id="deeper">Questions to sit with</h2>
<p>The interview is a start. These questions go slower, and they work well on paper.</p>
<div class="prose">
<p>Therapists in training are asked to map their own before they try to understand anyone else's. These questions come from what I'm learning in my program. Go slowly, and skip anything that doesn't feel right today.</p>
<h3 id="parts">The parts of you</h3>
<p>Psychologist Pamela Hays made a list called ADDRESSING. Each letter is one part of who we are. Read each question and notice what comes up.</p>
</div>
<ol class="alist series-list"><li class="arow"><span class="part-no">A · Age and generation</span>What was happening in the world while you grew up, and how did it shape what feels normal to you?</li><li class="arow"><span class="part-no">D · Developmental disability</span>Growing up, were the places around you built for the way your body and mind work?</li><li class="arow"><span class="part-no">D · Disability later in life</span>Has an illness, injury, or change in your body or mind changed how the world treats you?</li><li class="arow"><span class="part-no">R · Religion and spirituality</span>What did your family believe, and what do you believe now?</li><li class="arow"><span class="part-no">E · Ethnic and racial identity</span>How do you describe your ethnicity and race? How do other people describe it?</li><li class="arow"><span class="part-no">S · Socioeconomic status</span>Growing up, did money feel steady or uncertain? What about now?</li><li class="arow"><span class="part-no">S · Sexual orientation</span>When have you felt free, or not free, to be open about who you love?</li><li class="arow"><span class="part-no">I · Indigenous heritage</span>Do you have Indigenous roots? Whose land do you live on now?</li><li class="arow"><span class="part-no">N · National origin</span>Where were you born, where were your parents born, and what language did you hear at home?</li><li class="arow"><span class="part-no">G · Gender</span>What did people expect of you because of your gender?</li></ol>
<div class="prose">
<p>Now look back over your answers. Which parts do you think about almost every day? Which ones rarely cross your mind?</p>
<p>The parts we rarely think about are often the ones where the world was already built for us. Peggy McIntosh wrote about this in 1989 as a kind of invisible backpack of advantages that people don't notice they're carrying.</p>
<details><summary>A question to sit with</summary><p>Pick one part you rarely think about. What might someone who stands in a different place on that part have to think about every day?</p></details>
<h3 id="overlap">Where the parts overlap</h3>
<p>In 1989, law professor Kimberlé Crenshaw gave a name to something people had lived for a long time. She called it intersectionality. It means the parts of us overlap, and the overlap can matter more than any one part alone.</p>
<p>She pointed to a 1976 case where Black women sued General Motors. The court said there was no race discrimination because GM hired Black men, and no sex discrimination because GM hired white women. The women who were both Black and women fell through the gap.</p>
<details><summary>Questions to sit with</summary><p>Has there been a time when two parts of you together changed how you were treated, more than either one would alone?</p><p>Which of your parts seem to get noticed first by other people? Which ones stay hidden?</p></details>
<h3 id="circles">The circles around you</h3>
<p>Psychologist Urie Bronfenbrenner pictured a person in the middle of circles. Family and friends are closest. Farther out are things like a parent's job and the local school board. On the outside are culture and laws. Later he added one more layer, time itself.</p>
<details><summary>Closest circle</summary><p>Who was around you every day growing up? Who is around you now?</p></details>
<details><summary>The circles you never saw</summary><p>What decisions shaped your life that you weren't in the room for, like a parent's work schedule or a school's budget?</p></details>
<details><summary>The outer circle</summary><p>What did your culture and your country tell you a good life looks like? Do you still believe it?</p></details>
<details><summary>Time</summary><p>What big events happened during your life, and how old were you when they did?</p></details>
<h2 id="after">After you finish</h2>
<p>Some of these questions can bring up heavy things. It's okay to stop. If you're in crisis, you can call or text <a href="tel:988">988</a>.</p>
<p>This page is for reflection. It isn't a test or a diagnosis, and it can't tell you who you are. Only you can do that, and your answers can change over time.</p>
<p>If you want to keep going, these posts build on the same ideas:</p>
<ul><li><a href="/blog/social-location-where-you-stand/">Social location: where you stand decides what you see</a></li><li><a href="/blog/privilege-is-everything-you-never-had-to-think-about/">Privilege is everything you never had to think about</a></li><li><a href="/blog/what-therapy-ethics-codes-miss-about-culture/">What therapy ethics codes get right and miss about culture</a></li></ul>
<h2 id="sources">Sources</h2>
<ul class="sources"><li>Hays, P. A. (2016). <i>Addressing Cultural Complexities in Practice</i> (3rd ed.). American Psychological Association.</li><li>Crenshaw, K. (1989). Demarginalizing the intersection of race and sex. <i>University of Chicago Legal Forum</i>, 1989(1), 139–167.</li><li><i>DeGraffenreid v. General Motors</i>, 413 F. Supp. 142 (E.D. Mo. 1976).</li><li>McIntosh, P. (1989). White privilege: Unpacking the invisible knapsack. <i>Peace and Freedom</i>.</li><li>Dimock, M. (2019). Defining generations: Where Millennials end and Generation Z begins. Pew Research Center.</li><li>Office of Management and Budget (2024). Revisions to Statistical Policy Directive No. 15: Standards for maintaining, collecting, and presenting federal data on race and ethnicity.</li><li>Bronfenbrenner, U. (1979). <i>The Ecology of Human Development</i>. Harvard University Press.</li></ul>
</div>
<p><a class="more" href="/blog/">← Back to home</a></p>""").replace('<div class="page">', '<div class="page fn">', 1)))

    # Start here: an introduction for readers (round 57).
    write("start-here/index.html", page("/start-here/", "Start here", "Where to begin: three pieces, the latest zine, and ways to browse the rest.", simple(
        "Start here", "Start here",
        "Essays and sourced features on mental health, culture and power. Start with any piece that interests you.",
        start_body() + """
<p>If you think I've got something wrong, that's okay. Read the other side's best case and decide for yourself.</p>
<p><a class="more" href="/blog/">← Back to home</a></p>""").replace('<div class="page">', '<div class="page sh st">', 1)))
    # Where do you stand?: thirty statements, no script, no form, no score. Nothing is typed, saved or sent.
    write("where-do-you-stand/index.html", page("/where-do-you-stand/", "Where do you stand?", "Thirty statements about sharing, work, home, care, power and hope. No score, no label, and nothing is saved or sent.", simple(
        "Reflection", "Where do you stand?",
        "Thirty statements about sharing, work, home, care, power and hope. Pick \"That's me,\" \"Not sure\" or \"Not me\" for each, or skip it. The summary at the end shows the ideas linked to the statements you marked \"That's me.\"",
        """<div class="prose">
<p>This site has a point of view, and these questions come from it. They are about sharing, fair work and care. Agree or disagree as you go.</p>
<p>There's no score, no label, and no wrong answer.</p>
</div>
""" + WS.questionnaire_html() + """
<h2 id="next">Further reflection</h2>
<p>If you said "That's me" a lot, you already believe much of what this blog argues. If you didn't, I'd still like you to stick around and push back.</p>
<p class="actions"><a class="cta" href="/social-location/">Map your social location</a></p>
<p><a class="more" href="/start-here/">Start here</a></p>""")))
    # Privacy
    write("privacy/index.html", page("/privacy/", "Privacy", "How this site handles your data and ads.", simple(
        None, "Privacy", None, """<p>I don't want your data. There are no accounts, and nothing you type here is sent to this site.</p>
<h2>Ads</h2>
<p>This site does not currently show ads. If that changes, this page will be updated before any ads appear.</p>
<h2>Civic guide</h2>
<p>The <a href="/civic/">civic guide</a> has no ads, trackers, or analytics. It blocks all network requests, so your answers cannot be sent anywhere. Answers are kept only in the open page, never saved to your browser, and disappear when you leave or press “Reset all answers.” Your political answers are never used for ads, accounts, or retargeting.</p>
<h2>Podcast audio</h2>
<p>Episodes are hosted on this site and only load when you press Play.</p>
<h2>Fonts</h2>
<p>The fonts are stored on this site too. Showing text never contacts a font service or any other outside server.</p>""")))

    write_sitemap()
    write_feed()

    # 404
    write("404.html", page("/404", "Not found", "Page not found.", simple(
        None, "Sorry, I can't find that page.", None,
        '<p>It may have moved, or the link might be off. Here are some places to start.</p>'
        + not_found_links()
        + '<p class="actions"><a class="cta" href="/blog/">Back to home</a></p>')))


SITEMAP_PAGES = ["/blog/", "/blog/archive/", "/start-here/", "/questions/", "/updates/", "/sources/", "/rabbit-holes/", "/zine/", "/culture/", "/where-do-you-stand/", "/social-location/", "/podcasts/", "/how-i-argue/", "/philly/", "/reading-circle/", "/reading-list/", "/privacy/"]


def write_sitemap():
    """sitemap.xml: every page search engines may list. Never the civic guide or voting demo."""
    newest = max(p["date"] for p in listed())
    rows = [(path, newest if path == "/blog/" else None) for path in SITEMAP_PAGES]
    rows += [(subject_path(t), None) for t in THEMES]
    rows += [(zine_path(z), z["date"]) for z in zine_issues()]
    if weekly_released():
        rows += [("/weekly-reading/", weekly_released()[-1]["date"])] + [(weekly_path(w), w["date"]) for w in weekly_released()]
    rows += [(f"/blog/{p['slug']}/", p["date"]) for p in listed()]
    urls = "".join(f"<url><loc>{SITE_URL}{html.escape(path)}</loc>" + (f"<lastmod>{d}</lastmod>" if d else "") + "</url>\n"
                   for path, d in rows)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "</urlset>\n",
                                     encoding="utf-8")


def rfc822(d):
    import datetime
    return datetime.datetime.strptime(d, "%Y-%m-%d").strftime("%a, %d %b %Y 12:00:00 +0000")


def not_found_links():
    """The 404 page: the newest posts and the subjects, so a wrong link still leads somewhere.
    Links are absolute because the 404 page is served at any address."""
    newest = sorted(POSTS, key=lambda p: p["date"], reverse=True)[:5]
    posts = "".join(f'<li><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></li>' for p in newest)
    subjects = "".join(f'<li><a href="{subject_path(t)}">{esc(t)}</a></li>' for t in THEMES)
    return (f'<div class="lost"><section aria-labelledby="lost-new"><h2 id="lost-new">Newest writing</h2><ul>{posts}</ul></section>'
            f'<section aria-labelledby="lost-sub"><h2 id="lost-sub">Browse by subject</h2><ul>{subjects}</ul></section></div>')


def feed_body(slug):
    """A post's full text for feed readers, with site links made absolute so they work outside hoto.lol."""
    body = corrections_html(slug) + body_of(slug)
    return re.sub(r'(href|src)="/(?!/)', lambda m: f'{m.group(1)}="{SITE_URL}/', body)


def write_feed():
    """feed.xml: RSS 2.0 for articles and released zine issues, newest first by publication date.
    Links double as stable guids; dates come from the posts and the issue queue, never from the build."""
    by_slug = {p["slug"]: p for p in listed()}
    rows = []
    for p in listed():
        rows.append((p["date"], 0, f"/blog/{p['slug']}/",
            f"<item><title>{html.escape(p['title'])}</title>"
            f"<link>{SITE_URL}/blog/{p['slug']}/</link><guid>{SITE_URL}/blog/{p['slug']}/</guid>"
            f"<pubDate>{rfc822(p['date'])}</pubDate><description>{html.escape(p['summary'])}</description>"
            f"<content:encoded>{html.escape(feed_body(p['slug']))}</content:encoded></item>\n"))
    for z in zine_issues():
        inside = "".join(f'<li><a href="{SITE_URL}/blog/{x}/">{html.escape(by_slug[x]["title"])}</a></li>' for x in z["picks"])
        desc = f'A printable zine issue, curated from the archive. {z["line"]}'
        rows.append((z["date"], 1, zine_path(z),
            f"<item><title>{html.escape('Zine issue ' + z['no'] + ': ' + z['title'])}</title>"
            f"<link>{SITE_URL}{zine_path(z)}</link><guid>{SITE_URL}{zine_path(z)}</guid>"
            f"<pubDate>{rfc822(z['date'])}</pubDate><description>{html.escape(desc)}</description>"
            f"<content:encoded>{html.escape('<p>' + html.escape(desc) + '</p><ul>' + inside + '</ul>')}</content:encoded></item>\n"))
    for w in weekly_released():
        p = by_slug[w["slug"]]
        desc = f'Weekly reading: {p["title"]}, with two of the sources it cites.'
        inner = (f'<p><a href="{SITE_URL}/blog/{w["slug"]}/">{html.escape(p["title"])}</a></p><ol>'
                 + "".join(f"<li>{x}</li>" for x in w["sources"]) + "</ol>")
        n = note_parts(w)
        if n:
            desc = html.unescape(n[1])
            body = re.sub(r'href="/', f'href="{SITE_URL}/', re.sub(r"<h3>", "<h4>", n[2]).replace("</h3>", "</h4>"))
            inner = (f"<h3>{html.escape(n[0])}</h3><p><em>{SOURCE_NOTE_LABEL}</em></p>{body}"
                     f"<p>This week&rsquo;s reading from the archive:</p>" + inner)
        rows.append((w["date"], 2, weekly_path(w),
            f"<item><title>{html.escape('Weekly reading: ' + (n[0] if n else p['title']))}</title>"
            f"<link>{SITE_URL}{weekly_path(w)}</link><guid>{SITE_URL}{weekly_path(w)}</guid>"
            f"<pubDate>{rfc822(w['date'])}</pubDate><description>{html.escape(desc)}</description>"
            f"<content:encoded>{html.escape(inner)}</content:encoded></item>\n"))
    items = "".join(r[3] for r in sorted(rows, key=lambda r: r[:3], reverse=True))
    (OUT / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/" xmlns:atom="http://www.w3.org/2005/Atom"><channel>\n'
        f"<title>{SITE}</title><link>{SITE_URL}/blog/</link>"
        f'<atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>'
        "<description>A dissident blog about mental health, culture and power. Sourced articles, reading collections and free printable zines. Education and opinion, not therapy or advice.</description>"
        "<language>en-us</language>\n" + items + "</channel></rss>\n", encoding="utf-8")


CRISIS = ('In crisis? Call or text <a href="tel:988">988</a> (U.S.) or call <a href="tel:911">911</a> for an emergency.')
FOOTER_LINES = [
    STAND_FOOT,
    "Everything here is education and opinion. It is not therapy, diagnosis, or treatment, and it is not a substitute for a licensed professional.",
    'This site currently shows no ads. <a href="/privacy/">Privacy</a>.',
]
# The civic guide is a standalone page with its own two-line footer, written for its no-ads, no-network promise.
OWN_FOOTER = {"civic/index.html", "vote/index.html", "footnote/index.html"}
EXTERNAL_ASSET = re.compile(r'<(?:link|script|img)\b[^>]*?\b(?:src|href)\s*=\s*["\']?(?:https?:)?//', re.I)
# A canonical link to this site's own full address is a label for search engines, not a load.
OWN_CANONICAL = re.compile(r'<link rel="canonical" href="https://hoto\.lol/[^"]*">')
PLACEHOLDER = re.compile(r"\[(?:[A-Z]|\d+|TODO|TBD|XX+|\.\.\.|insert[^\]]*|placeholder[^\]]*)\]", re.I)


def check_output():
    """Fail the build on mistakes that are easy to ship and hard to see."""
    errors = []
    for f in sorted(OUT.rglob("*.html")):
        rel = f.relative_to(OUT).as_posix()
        text = f.read_text(encoding="utf-8")
        rest = text
        for b in POST_BODIES:
            rest = rest.replace(b, "")
        if "\u2014" in rest:
            errors.append(f"{rel}: em dash outside an essay body")
        if m := EXTERNAL_ASSET.search(OWN_CANONICAL.sub("", text)):
            errors.append(f"{rel}: external URL in a link, script or img tag: {m.group(0)[:80]}")
        if CRISIS not in text:
            errors.append(f"{rel}: crisis strip text is missing or changed")
        if "speechify" in text.lower():
            errors.append(f"{rel}: links to Speechify; host the audio on this site instead")
        if rel not in OWN_FOOTER:
            errors += [f"{rel}: footer line missing: {line[:40]}" for line in FOOTER_LINES if f"<p>{line}</p>" not in text]
        if m := PLACEHOLDER.search(re.sub(r"<(script|style)\b.*?</\1>", "", rest, flags=re.S)):
            errors.append(f"{rel}: leftover placeholder text {m.group(0)}")
    if errors:
        raise SystemExit("Build checks failed:\n  " + "\n  ".join(errors))


if __name__ == "__main__":
    build()
    check_output()
    print("Built", sum(1 for _ in OUT.rglob("*.html")), "pages into", OUT)
