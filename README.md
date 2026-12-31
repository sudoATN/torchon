<p align="center"><picture><source media="(max-width: 767px)" srcset="images/banniere_en_tel.webp"><img src="images/banniere_en.webp" width="100%" alt="Torchon. Talk messy. Get a clean prompt. Free. In beta. Windows 11. Torchon is mogging your dogshit prompt"></picture></p>

<br>

<p align="center"><a href="https://sudoatn.github.io/sudoATN/torchon/"><picture><source media="(max-width: 767px)" srcset="images/demo_en_tel.webp"><img src="images/demo_en.webp" width="50%" alt="Try the recorded demo in your browser"></picture></a><a href="#install"><picture><source media="(max-width: 767px)" srcset="images/installer_en_tel.webp"><img src="images/installer_en.webp" width="50%" alt="Install Torchon"></picture></a></p>

<br>

<p align="center"><sub>The slogan is a joke, in internet slang. The <a href="#results">actual results</a> are further down, and they brag a lot less. · <a href="README.fr.md">Version française</a></sub></p>

<br>

You know exactly what you want. Then you type it, and out comes one endless sentence with three typos and a change of heart in the middle.

It happens to everyone, and it's exactly what Torchon is for.

Type or talk the way you normally do. Torchon turns the ramble into a clear prompt, and you paste that into the AI you already use.

It won't answer your question. It just gets it ready to be asked.

<br>

In French, a "torchon" is a rag. It's also what a teacher calls a messy, badly written page. Handy, for an app that does the wiping.

<br>

Free, for Windows 11. The code is there to read.

**This is Torchon 1.0 beta**, and so far it has only been tried on a single PC.

If it acts up on yours, please [tell me](https://github.com/sudoATN/torchon/issues). That's what betas are for.

Once it has behaved on two or three more, it gets to be plain 1.0.

<br>

<br>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_demo_en_tel.webp"><img src="images/titre_demo_en.webp" width="100%" alt="Watch it work"></picture></h3>

<br>

<p align="center"><picture><source media="(max-width: 767px)" srcset="images/scene_en_tel.webp"><img src="images/scene_en.webp" width="100%" alt="Demo: someone dictates a messy request for their game and changes their mind halfway. One click and a wait, sped up here, and the same request comes out clean, ready to copy."></picture></p>

<p align="center"><sub>Real output, not edited. I just sped the video up: it's 44 seconds in real time.</sub></p>

<br>

**[Play with the demo in your browser](https://sudoatn.github.io/sudoATN/torchon/).** There's nothing to install.

The answers in there are recorded, so think of it as a trailer rather than the live AI.

<br>

<details>
<summary><b>How the demo was filmed</b></summary>
<br>

Filmed on 28 December 2026, before the last changes. The output is real and nobody touched it up.

The talking, the wait and the writing are sped up. In real time it takes 44 seconds, on a laptop with 8 GB of memory.

The voice doing the dictating is synthetic. This was the first message tried.

</details>

<br>

<br>

<a name="an-example"></a>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_exemple_en_tel.webp"><img src="images/titre_exemple_en.webp" width="100%" alt="Rant in, prompt out"></picture></h3>

<br>

Someone wants a website for their dog walking business. They open an AI and just start typing.

<br>

<p align="center"><picture><source media="(max-width: 767px)" srcset="images/exemple_en_tel.webp"><img src="images/exemple_en.webp" width="100%" alt="You write: ok so basically i want a landing page for my dog walking thing, like not too corporate, prices are 15 for 30 min and 25 for an hour, no wait 22 for an hour, and people should be able to book but NOT pay online i dont wanna deal with that Torchon gives you: I need a landing page for my dog walking business that is not too corporate. The prices are 15 for 30 minutes and 22 for an hour. People should be able to book appointments, but they shouldn&#x27;t be able to pay online."></picture></p>

<br>

The price that changed mid-sentence? Settled: 22, not 25.

The very loud NOT about paying online? Still in there, just calmer.

<p align="center"><sub>Real output, not edited, 29 December 2026. I picked one that came out right. Some don't: see the <a href="#known-limits">known limits</a>.</sub></p>

<br>

<details>
<summary><b>Read this example as text</b></summary>
<br>

You write:

> ok so basically i want a landing page for my dog walking thing, like not too corporate, prices are 15 for 30 min and 25 for an hour, no wait 22 for an hour, and people should be able to book but NOT pay online i dont wanna deal with that

Torchon gives you:

> I need a landing page for my dog walking business that is not too corporate. The prices are 15 for 30 minutes and 22 for an hour. People should be able to book appointments, but they shouldn't be able to pay online.

</details>

<br>

<br>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_faits_en_tel.webp"><img src="images/titre_faits_en.webp" width="100%" alt="AI can’t read minds"></picture></h3>

<br>

It only knows what you typed. So what happens when you type it badly?

Researchers have measured that. To picture it, let's send the dog walking message to HuhAI, an AI I made up for the occasion.

<br>

<img src="images/heinia.webp" width="20" alt=""> You send it in bits: "prices are 15 for 30 min", then "25 for an hour", then "no wait 22". HuhAI goes: "Huh?"

### 39% lower performance on average

When a request arrives in small pieces instead of one complete message.

<sub>According to [a study of 15 AI models on six kinds of tasks](https://arxiv.org/abs/2505.06120) (Laban et al., 2025)</sub>

<br>

<br>

<img src="images/heinia.webp" width="20" alt=""> You send it in one go, typos and all: "i dont wanna deal with that". HuhAI goes: "Huh??"

### 8 to 21% fewer correct answers

With simple typos in the question.

<sub>According to [a study of nine AI models that look up answers in documents](https://arxiv.org/abs/2504.08231); averages by question set, with one of the two search engines tested (Cao et al., 2025)</sub>

<br>

<br>

<img src="images/heinia.webp" width="20" alt=""> Now you get a question first: "What is the name of your business?" You tell it. HuhAI goes: "Ah!"

### Up to 74% better

When the AI can ask for what's missing instead of guessing.

<sub>According to [a study on coding tasks](https://arxiv.org/abs/2502.13069) (Vijayvargiya et al., 2025)</sub>

<br>

HuhAI is made up. The numbers aren't.

These studies show the problem. They did not test Torchon.

<br>

<br>

<a name="what-you-forgot-to-say"></a>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_niveaux_en_tel.webp"><img src="images/titre_niveaux_en.webp" width="100%" alt="Pick your polish"></picture></h3>

<br>

A quick text to a friend needs a wipe. The website you've been dreaming about deserves a proper scrub.

You choose, message by message.

<br>

<p align="center"><picture><source media="(max-width: 767px)" srcset="images/niveaux_en_tel.webp"><img src="images/niveaux_en.webp" width="100%" alt="Clean. Your message, minus the mess. Nothing added. Sharp. The clean text plus your answers to its questions, and one line of advice when it helps. Making something, like a site or a logo? It also spells out a vague word such as &quot;simple&quot;. Masterclass. The clean text plus your answers, and a few lines of advice when they help. If you&#x27;re making something, it spells out up to three vague words."></picture></p>

<br>

<details>
<summary><b>The questions it asks, and the dog walker in Sharp</b></summary>
<br>

Your AI is already good at its job. What it can't know is the thing you had in mind and never wrote down.

So Torchon can ask you up to three questions. Two words will do. Or skip them: an empty answer leaves no trace. There's one last box, "Anything else that matters?", for whatever didn't fit.

With **Sharp**, the dog walking message got one question: "What is the name of your business?" The answers were typed for this example: "Happy Paws", and in the last box, "the button should open my calendar". Out came this:

> I need a landing page for my dog walking business that is not too corporate. The prices are 15 for 30 minutes and 22 for an hour. People should be able to book appointments, but they shouldn't be able to pay online.
>
> Business name: Happy Paws. The button should open my calendar.
>
> The first screen has to be enough: what this is, the mood, and a single action, easy to find again everywhere.

</details>

<br>

<br>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_differences_en_tel.webp"><img src="images/titre_differences_en.webp" width="100%" alt="What makes it different"></picture></h3>

<br>

There are already good free instruction files that do something close, inside an AI tool.

Torchon does its thing outside. Here's what that changes.

<br>

<p align="center"><picture><source media="(max-width: 767px)" srcset="images/differences_en_tel.webp"><img src="images/differences_en.webp" width="100%" alt="It has its own window. A small app that sits next to whatever you&#x27;re doing. It works with any AI. You get plain text. Paste it wherever you like. It runs at home. The model that rewrites your message and the one that listens to your voice both run on your PC. It leaves your AI quota alone. The catch: it&#x27;s slower than a big online AI, and its model is smaller."></picture></p>

<br>

<br>

<a name="install"></a>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_installer_en_tel.webp"><img src="images/titre_installer_en.webp" width="100%" alt="Let’s get it running"></picture></h3>

<br>

Fair warning: there's no one-click installer yet. You install Python and Git, paste two lines, and let your PC get on with it.

Count on about 35 minutes at 50 Mbit/s, or more if your connection or your PC likes to take its time. Put the kettle on.

<br>

**What you need**

Windows 11, an Intel or AMD processor, and **8 GB of memory**.

About 13 GB of free disk space, and the patience for **a 7.8 GB download**.

Sorry, no ARM PCs (Snapdragon) and no Windows 11 in S mode.

<br>

**First, two things to install**

[Python 3.12, 64-bit](https://www.python.org/downloads/release/python-31210/) and [Git for Windows](https://git-scm.com/download/win).

<br>

**Then, four steps**

1. **Close every Terminal window and open a fresh one**: Start menu, type `Terminal`, press Enter.

2. Paste this, press Enter, and wait for a line ending with `>` to come back.

   ```
   git clone https://github.com/sudoATN/torchon
   ```

3. Close your other programs, paste this, and press Enter. **Stick around until the download starts.** After that, your PC can manage without you, as long as it stays awake.

   ```
   .\torchon\Installer.bat
   ```

4. When you see "Ready", read whatever is written below it, press any key, and double-click the Torchon icon on your desktop.

<br>

One serious thing. Torchon's scripts are not signed, and Windows can be wary of that.

If it blocks a file, never turn your protection off for Torchon.

Stuck? Head to [If something goes wrong](#if-something-goes-wrong).

<br>

<details>
<summary><b>Before you start: Python, Git and your PC</b></summary>
<br>

- **Your PC.** Windows 11, an Intel or AMD processor, 8 GB of memory, about 13 GB of free disk space. ARM PCs (Snapdragon) are not supported in this beta, and the installer may not warn you.
- **S mode, school and work PCs.** Windows 11 in S mode only accepts apps from the Microsoft Store, so Torchon can't run there. A school or work PC may turn it down too.
- **[Python 3.12, 64-bit](https://www.python.org/downloads/release/python-31210/).** Scroll to near the bottom of that page and take "Windows installer (64-bit)". Open it, click *Install Now*. Skip the 32-bit and ARM64 files.
- **About that "superseded" message.** The page will tell you there's a newer 3.12. There is, with security fixes, but it has no Windows installer, so Torchon sticks with 3.12.10 for now. A newer Python can live next to it. It just can't stand in for it.
- **[Git for Windows](https://git-scm.com/download/win).** Take "Git for Windows/x64 Setup", open it, and accept what it suggests on every screen.
- **Only if you want dictation: [Microsoft Visual C++](https://aka.ms/vc14/vc_redist.x64.exe).** Many PCs already have it. If yours doesn't, the installer will say so. The window and the rewriting work fine without it.

</details>

<br>

<details>
<summary><b>The four steps in detail</b></summary>
<br>

**Step 1: why a fresh Terminal?** Because an old one may not notice that Git and Python have just moved in.

Look at the start of the line. That's the folder Torchon will go in, and it should look like `C:\Users\your-name>`.

- If it says `C:\Windows\System32`, Terminal is running as administrator. Close it and open it normally.
- If it's some other folder, type `cd ~` and press Enter.
- Stay away from folders that OneDrive backs up, often Documents and the Desktop. Torchon keeps your last messages in its own folder, and OneDrive would copy them online.

**Step 2: did it work?** If a line starts with `fatal:`, it didn't. See [If something goes wrong](#if-something-goes-wrong).

**Step 3: the big one.** If memory is short, the installer waits for you to press Enter before doing anything, which is why you should stay for the start. Then it downloads about 7.8 GB (it will show about 7,400 MB). At 50 Mbit/s, that takes over 20 minutes. Finally the AI loads its own instructions, once and for all.

**Step 4: the finish line.** If your region is set to French, "Ready" will read "C'est prêt".

</details>

<br>

<details>
<summary><b>The slow end of step 3</b></summary>
<br>

Once everything is downloaded, the AI still has to read its instructions. On my 8 GB laptop that takes about 14 minutes. It can look stuck. Slow is normal here.

- **Before.** Plug the PC in and close anything heavy. If memory is short, the installer tells you at the start: close a few programs, then press Enter.
- **During.** Keep the PC awake and the lid open. If memory is still short, the installer waits up to five minutes, then finishes without this step and says so.
- **Had enough?** Press Ctrl+C. Torchon already works by then and its icon is on your desktop, but your first messages will be much slower. If Windows asks "Terminate batch job (Y/N)?", type Y and press Enter. You'll see "Stopped" instead of "Ready".
- **Changed your mind?** Run `Installer.bat` again and it will finish the job.

</details>

<br>

<details>
<summary><b>Good to know: safety, files, options</b></summary>
<br>

**Permissions.** Torchon itself needs no administrator rights. Installing Git or Visual C++ does, and maybe Python too.

**Why 7.8 GB?** Mostly brains. The AI models come from Hugging Face: 4.3 GB for the main one, 2.7 GB for the smaller one, 0.7 GB for dictation. The engine (Ollama's build) and the dictionaries I made come from GitHub, about 0.1 GB. The Python libraries come from PyPI, about 40 MB.

**What lands on your disk.** Everything goes in the `torchon` folder. The only things outside it are the desktop icon, pip's cache and some temporary files.

**What gets checked.** Every file the installer downloads has a fixed version and is checked against its SHA-256 before use, so a damaged or swapped file gets caught. That's not the same as a signature on Torchon itself. Python, Git and Visual C++ aren't covered either: those come straight from their publishers.

**Want to check your copy before running it?** It's optional. Type `cd torchon`, then paste this line. If all you see is "Done", every file matches the list in `SHA256SUMS.txt`.

```powershell
Get-Content SHA256SUMS.txt | ForEach-Object { $h, $f = $_ -split '  ', 2; if ((Get-FileHash $f).Hash -ne $h) { "DIFFERENT: $f" } }; "Done"
```

Then `Get-FileHash SHA256SUMS.txt` must show the SHA-256 written in the [release notes](https://github.com/sudoATN/torchon/releases). It's an extra check, not a guarantee, since the notes and the files sit on the same GitHub account. Type `cd ..` before going on to step 3.

**Please don't use the GitHub ZIP.** Torchon's scripts are not signed, and Windows can block files that come from a downloaded ZIP. Files fetched with Git don't carry that mark, so Windows may say nothing at all. Silence is not approval. You're welcome to read `Installer.bat` and `installer.py` first. And if unsigned scripts make you uneasy, sit this one out for now. No hard feelings.

**Smart App Control can still block Torchon, even with Git.** Some of the Python libraries it uses are not signed, and `--verifier` doesn't test for this. If Windows blocks a file, never turn your protection off for Torchon. [Tell me](https://github.com/sudoATN/torchon/issues) the file's name instead.

**Extra commands.** All optional. Type them inside the folder (`cd torchon` first). The last two replace the plain `Installer.bat` of step 3, before the big download.

- `.\Installer.bat --verifier` checks your PC, and checks that every download is online and has the right size. It needs the internet and installs nothing.
- `.\Installer.bat --petite` skips the larger model. That's 3.5 GB to download instead of 7.8 and about 9 GB of free space instead of 13, for clearly weaker texts. It remembers your choice; `--grande` undoes it.
- `.\Installer.bat --sans-lecons` skips the long last step.

**The icon near the clock.** It opens Torchon, switches between English and French, and can start it with Windows (off by default). Can't see it? Windows 11 often tucks it behind the small arrow ^ next to the clock.

</details>

<br>

<br>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_franc_en_tel.webp"><img src="images/titre_franc_en.webp" width="100%" alt="The honest bit"></picture></h3>

<br>

**I do not promise better answers than with your raw message.**

In my test the text did come out clearer: AI judges gave it 9.5 out of 10, against 7.5 for the raw messages.

Whether your AI then gives you a better answer is another story, and my own tests do not show it.

<br>

**It gets things wrong sometimes.**

A detail can go missing, or come out changed. Read it before you send it.

And no warning doesn't mean no mistake.

<br>

**Health, legal, money: read every word again. Every time.**

Torchon can mix up two doses, two people or two amounts without noticing.

<br>

It's all below, including the parts that don't flatter me.

<br>

<a name="results"></a>

<details>
<summary><b>Full results</b></summary>
<br>

The slogan is a joke. This part isn't. **I do not promise better answers than with your raw message.** My own tests do not show it.

**The 1.0 beta**

| What I measure | Result |
| --- | --- |
| The text itself, scored out of 10 on 31 December: 30 new messages, two AI judges each | Clarity: raw 7.5, Clean 9.5. Faithfulness: Clean 9.25; the raw message counts as 10, since it is the reference |
| Which text the judges prefer, in that same test (60 opinions) | Clean 38, raw 13, tie 9 |
| The 29 December test, on an earlier build: 30 other messages | Clarity: raw 5.5, Clean 8.7. Faithfulness: raw 10, Clean 8.8 |
| The 9 messiest messages of that 29 December test | Clarity: raw 2.5, Clean 7.8. Faithfulness: raw 9.9, Clean 8.2 |
| Blind attack on the checks: 200 faulty texts, written by AIs that had not worked on them | 135 flagged by a note, 5 corrected, 60 let through with no note. Replayed on this version: same figures |
| Second blind attack, 30 December, on 123 new messages: 246 faulty texts and 246 faithful ones, written by AIs | 96 faulty texts let through with no note; 96 faithful texts got a note they did not need (32 of the 123 that stayed close to the message). Replayed on this version: 89 let through, 99 needless notes |
| Short message (5 tries), time until the text / until everything is done, questions included | 17 to 34 seconds / 53 to 81 seconds |
| Long message, about 2,000 characters (2 tries), same two times | about 3.5 minutes / 5 to 7 minutes |

All of these times come from one laptop: Intel Core i5-1035G4, 8 GB of memory. An entry-level processor will be slower. How much slower, I haven't measured.

**Before you quote these numbers.** They score the rewriting, not the answers an AI gives afterwards. On 31 December the judges knew which text was Torchon's, which may have helped it. On the 29th they didn't. The messages were different too, so the gap between the two tests is not a measure of progress.

The 31 December test turned up a serious fault. I fixed it and added a check, but I haven't had the texts scored again, so expect some faults on your messages too. Sharp and Masterclass weren't scored in this round.

**27 December 2026, before this version: which shape of prompt works?** 25 messages, a large AI answering, AI judges, 50 scores per line. The prompts were mock-ups written for the test, not real output from Torchon.

| What is sent | Average out of 10 |
| --- | --- |
| The raw message | 8.01 |
| Rewritten, with advice made to measure | 7.92 |
| Rewritten only | 7.91 |
| Rewritten, with orders to think and check | 7.08 |
| Rewritten under headings, with lists of requirements (Torchon does not do this) | 6.70 |

Call the first three a tie. Advice seemed to help on the 12 texts meant to be sent or handed in (8.35, against 7.62 raw), and to hurt on the 8 plans, recipes and explanations (7.41, against 8.34).

**26 December 2026, an older version with the smaller model.** 8 messages, a light AI answering, two AI judges: raw 4.9, Clean 4.6, Sharp with the answers 6.3, Masterclass with the answers 7.3. What seems to make the difference is answering the questions, not the rewriting. Pinch of salt required: the people were invented, another AI answered for them, and the judges knew their situation, which favours the prompts that contain it.

All of these tests are small, and I ran them myself. The messages aren't published, because many were written to imitate real people and they're still used for testing.

</details>

<br>

<a name="known-limits"></a>

<details>
<summary><b>Known limits</b></summary>
<br>

**What can happen to your text**

- **Better answers are not proven.** The [results](#results) say so plainly. If your message is already short and clear, send it straight to your AI.
- **A rewrite can lose or change something.** On 31 December, over 30 messages, faithfulness scored 9.25 out of 10, against 10 for the raw message. At least one judge found a fault in 8 texts, and 4 of those carried no note. One of the four was serious: an election announced for the wrong position. That one is fixed, but it may have cousins. On 29 December it was 12 texts, 7 of them with no note. A French one, for the record: "rappelle ta sœur, elle a essayé 3 fois" (call your sister back, she tried three times) became "rappelle à ta sœur qu'elle a essayé trois fois" (remind your sister that she tried three times). Not quite the same phone call.
- **Health, legal, money: always read everything again.** Torchon can mix up two doses, two people or two amounts without noticing. When your message is about health, or about something to keep from someone, a line under the text reminds you. It depends on the words you use, so if it isn't there, that proves nothing.
- **The model is small.** It sometimes gets the wrong end of the stick, above all when a message juggles several topics, talks to several people or changes its mind more than once.
- **The checks miss things.** In my two blind attacks, 156 faulty texts out of 446 got no note at all. In the second one, 96 faithful texts out of 246 got a note for nothing. So no note does not mean no mistake. Except in a very long list, the code never puts a lost detail back itself: at best, the model writes again or a note points it out. Over about 6,000 characters, the meaning check is lighter and only reports clear losses. Part of the check does not run on code blocks, or after *Shorter*.
- **Morning and evening get mixed up.** Write "at 8" while thinking of the evening, and the text may say the morning. Spell it out.
- **Two people or two things can swap places** when you say not to do something. "Don't tell Paul about Lea's gift" could become "don't tell Lea about Paul's gift", with no note. There goes the surprise.
- **A text you received can boss it around.** Paste an email that contains an instruction, and the small model may sometimes obey it instead of just rewriting your message.
- **Some questions and some advice miss the point.** Leave the box empty, or use Clean.
- **It really only speaks English and French.** It may recognise and tidy other languages, with much less care, no questions and no advice.
- **12,000 characters at most.** Long messages are slow, too: about three and a half minutes for 2,000 characters on my laptop.

**The shortcut**

- **It can paste your old text.** After 2.5 seconds, it puts back what you had copied before. An app slower than that may paste the old copy instead. Your clean text is safe under *Recent texts*.
- **It gives back plain text.** Bold and lists are gone. If the selection contains an image or a hidden link, Torchon won't paste and leaves that to you. Ctrl+Z brings the old text back.
- **Select your text first.** With nothing selected, some editors, such as Obsidian, copy the whole line, and the clean version may land right in the middle of it. Ctrl+Z undoes it.
- **It can celebrate too early.** In a field you can read but not edit, it says "Clean" even though nothing changed.

**Dictation, and the beta itself**

- **Dictation mishears.** It misses many full stops. With the previous version and a French accent, about seven English words out of ten came out right inside a French sentence (tested with synthetic voices). It stops after five minutes, or after about twelve seconds of silence; click the microphone to carry on. On a hot or slow PC, the text can trail behind your voice.
- **One PC so far.** It's a beta, and it's Windows only.

</details>

<br>

<br>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_reste_en_tel.webp"><img src="images/titre_reste_en.webp" width="100%" alt="Down the rabbit hole"></picture></h3>

<br>

How it works, what it keeps, how to get rid of it. Open whatever you're curious about.

<br>

<a name="two-ways-to-use-it"></a>

<details>
<summary><b>Two ways to use it</b></summary>
<br>

**The window.** Write or dictate, press *Transform*, choose a level, copy. Once the text is ready, two more icons show up at the top: *Shorter* tightens the text, *Redo* gives you another version. Hover over them to see which is which. Want to start over? *New message*, the pencil at the top, empties the box, and your old text waits under *Recent texts*.

**The shortcut.** Select text in most apps, press **Ctrl+Alt+T**, and the Clean version takes its place. A few things to know:

- Switched to another window while it was thinking? Nothing gets pasted. The text waits in your clipboard.
- Copied something else in the meantime? Your copy is kept, and the text is in the window under *Recent texts*.
- The shortcut pastes without showing any warning, so read the text again. The warnings live in the window, under *Recent texts* (the clock icon at the top).

**Please don't use the shortcut in a terminal.** It copies with Ctrl+C, which can stop your program. It refuses to run in Windows Terminal, the classic console, Git Bash and PuTTY, but it doesn't recognise the others, such as the one inside VS Code.

![The Torchon window in its three looks: ice, emerald and dark](images/torchon.jpg)

*Ice, emerald or dark. The picture shows the French window; yours follows the language of Windows, French or English.*

</details>

<br>

<a name="how-it-works"></a>

<details>
<summary><b>How it works</b></summary>
<br>

Less magic than you'd think. Most of it is ordinary code. The language model does the writing, and helps where code alone would be guessing.

1. **It reads.** Torchon looks for slang, abbreviations and changes of mind ("Tuesday, no wait, Thursday" means Thursday). It tries to leave out what you said to someone else in the room. Code, links and commands are set aside, then put back exactly as they were. If the AI drops a link or a command, a note tells you, but Torchon does not put it back; a whole block of code it drops is added at the end. Very long lists (about 18 words or more in a row) are also set aside, tidied by code and put back.
2. **It writes.** A local model, Gemma 4 E4B, rewrites the message while you watch.
3. **It checks its work.** Code looks for lost numbers, dropped or reversed prohibitions and the wrong language. If the mistake is serious and certain, the model has a second go. That includes a "do not" that was clearly turned into its opposite, and an "if" whose two outcomes were swapped. The second text can be wrong too. If it's still unusable, you get your own message back, simply tidied.
4. **It compares the meaning.** Torchon cuts your message into pieces (requests, conditions, things not to do, facts, reasons) and looks for each one in the new text. If one seems to be gone, Torchon doesn't put it back itself: it tells you in a note. The exception is a very long list, where code puts missing items back. Beyond those lists, code corrects two things, and only when it is certain: it puts back two values that were swapped, and it settles a hesitation the AI copied as it was ("Tuesday, no wait, Thursday"). Any other value you dropped that is still in the text only gets a note.
5. **It owns up.** Whatever Torchon couldn't settle shows in grey under the text: "To check, I may have left out…". Three notes at most, never copied with the prompt. A note can be wrong, and a mistake can slip through without one.
6. **It asks and advises.** The questions are prepared while you can already copy your text. The advice comes from 54 short cards written in advance, one per kind of work, and the model drops the lines that don't fit.

**Why some topics get no advice.** Recipes, workouts, repairs, studying and trips get none. In my test, advice lowered the scores on plans, recipes and explanations. Trips I haven't tested.

**What it does with vague words.** For creative work (a site, a game, a logo, a story...), if you say "simple" or "scary", Torchon can add a ready-made description, written in your name and presented as a lead. It comes from a fixed list and the model doesn't filter it. Not what you meant? Delete it.

**Dictation** runs on your PC too, with Parakeet (NVIDIA). Words appear as you speak. Your "uh" and your false starts stay in the box on purpose, because the reading step deals with them. You can mix French and English in one sentence.

**Memory.** The model is loaded when you click and leaves when the work is done. If less than about 2.2 GB is free at that moment, a smaller model (Gemma 4 E2B) takes over, and the window tells you.

</details>

<br>

<a name="privacy"></a>

<details>
<summary><b>Privacy</b></summary>
<br>

The short version: your text and your voice are processed on your PC. The long version, with every footnote:

- **Online.** This version has no server, no account and no statistics, and once installed it does not go online. A public counter is planned. It will stay off until you say yes.
- **Your voice.** Dictation is never saved as audio. The library behind it, onnxruntime, opens no connection either, but it can write usage events that Windows may pass on to Microsoft, depending on your Windows privacy settings. Torchon turns them off as soon as the library is loaded.
- **The window.** It relies on WebView2, a Microsoft component of Windows, which can contact Microsoft for its own updates. I saw no message text in those exchanges, but I could only check part of them.
- **Recent messages.** Your last ten are kept in plain text in `appli/donnees/`, with up to three drafts, so you can find them again.
- **Names.** From the first time it sees them, Torchon also notes the proper names in the messages you type or paste in the window (the last 120), to recognise in dictation those seen at least twice. *Erase all*, which shows at the top of *Recent texts* as soon as there is one text in the list, deletes the texts and these names.
- **The clipboard.** The shortcut copies the text you selected, and *Copy* puts the clean text in the Windows clipboard. If clipboard history (Win+V) is on, these texts may stay there, and *Erase all* does not remove them. If clipboard sync across devices is on, Windows may also send them to Microsoft.
- **The bit that stays awake.** After you close the window, a small program keeps running: it's the icon near the clock. It waits for the shortcut and does not record what you type. *Quit*, in its menu, stops it.
- **Error log.** When something fails, Torchon writes a short log on your PC, `appli/donnees/journal.txt`. It is not meant to contain your messages, but it can show your Windows user name. It is never sent, and *Erase all* does not remove it.
- **And then it's out of my hands.** Once you paste the prompt into an online AI, that service's rules apply.

</details>

<br>

<a name="update"></a>

<details>
<summary><b>Update</b></summary>
<br>

1. Right-click the Torchon icon near the clock (often behind the small arrow ^), choose *Quit*, and close the window.
2. Open Terminal. If you installed Torchon outside your user folder, first go to the folder that contains `torchon`.
3. Paste these two lines, one after the other:

```
git -C torchon pull
```

```
.\torchon\Installer.bat
```

Your recent texts and the files you already downloaded stay put. If the AI's instructions have changed, it reads them again, and that can be as long as the first time.

</details>

<br>

<a name="if-something-goes-wrong"></a>

<details>
<summary><b>If something goes wrong</b></summary>
<br>

It happens, especially in a beta. Find your message below.

**Not in the list?** [Open an issue](https://github.com/sudoATN/torchon/issues) (you need a free GitHub account) with the step, the exact message, your processor and memory. That page is public, so use an invented example, never your real message, and remove your Windows user name.

**While installing**

**The download stopped.** Open Terminal and paste `.\torchon\Installer.bat` again. Finished files are kept, and a large file continues where it stopped.

**"Does not match the original."** Run the installer again: the damaged file is not used. If it keeps happening, [open an issue](https://github.com/sudoATN/torchon/issues).

**`git` is not recognised, or Python 3.12 is not found right after you installed it.** Close every Terminal window and open a new one. If Python 3.12 is still nowhere to be found, install the [64-bit version](https://www.python.org/downloads/release/python-31210/) from python.org, then run `Installer.bat` again.

**`destination path 'torchon' already exists`.** You already have the folder. Paste only the last line, `.\torchon\Installer.bat`. To get a newer version, see [Update](#update).

**`.\torchon\Installer.bat` is not recognised.** Either step 2 failed, or Terminal is in the wrong folder. Type `cd ~`, press Enter, and paste the line again. If you chose another folder, go there first.

**The PC went to sleep.** Look at the Terminal window first, since the install may carry on by itself. If it has stopped, run `Installer.bat` again: it picks up where it stopped.

**Windows refuses to open the `.bat` file.** Torchon's scripts are not signed, and Windows is wary of that. Never turn your protection off for Torchon. If you used the ZIP, that is not the supported way: see [Install](#install), and read the scripts first if you are unsure. If you used Git, your PC may be in S mode or managed by a school or a company: stop there and [tell me](https://github.com/sudoATN/torchon/issues).

**"A library refuses to load", or Windows blocks a file.** Do not turn your protection off. [Open an issue](https://github.com/sudoATN/torchon/issues) with the message you see.

**While using it**

**The window does not open.** Torchon needs Microsoft Edge WebView2, normally already in Windows 11. If it's missing, get it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/).

**Ctrl+Alt+T does nothing.** Open Torchon once after starting your PC: that's what turns the shortcut on. If another program already uses it, Torchon takes Ctrl+Alt+R or Ctrl+Alt+P. Right-click the icon near the clock to see which one.

**The first message takes minutes.** The last step of the install was skipped or stopped, or the smaller model took over for the first time (the install doesn't prepare that one). Let it finish. If you stop it during this first reading, the work is lost and the next try starts again from zero. Later messages are faster.

**"Memory is full" or "Small AI, memory was short".** Close a program or two, then try again.

**Dictation does not start.** Install [Microsoft Visual C++](https://aka.ms/vc14/vc_redist.x64.exe), or update it, then open Torchon again. Nothing else to reinstall.

**"Windows is blocking the microphone".** In Windows settings, under *Privacy & security*, then *Microphone*, allow desktop apps.

</details>

<br>

<a name="uninstall"></a>

<details>
<summary><b>Uninstall</b></summary>
<br>

Sorry to see you go.

1. Right-click the icon near the clock (Windows 11 often hides it behind the small arrow ^). Untick *Start with Windows* if you had turned it on, choose *Quit*, then close the window.
2. Delete the `torchon` folder (usually in your user folder) and the desktop icon. If Windows says the folder is in use, Torchon is still running: quit it from that icon first.

A few crumbs can remain: pip's usual cache, and temporary folders that the window leaves in Windows' `Temp` folder. Python, Git and Visual C++ stay too. Remove them from the Windows settings only if nothing else uses them.

</details>

<br>

<br>

<a name="ais-part-in-making-torchon"></a>

<h3><picture><source media="(max-width: 767px)" srcset="images/titre_ia_en_tel.webp"><img src="images/titre_ia_en.webp" width="100%" alt="Who made this?"></picture></h3>

<br>

The idea, the main decisions and the final design are mine, and I tried Torchon on my own messages. The code and most of the tests were written by Claude, Anthropic's AI. If something is broken, tell me: it's my project.

<br>

That's it. You made it to the end of a README, which almost nobody does.

[Go make a mess.](#install) Torchon will hold the rag.

<br>

<br>

<a name="credits-and-license"></a>

<sub>Torchon is free, at home and at work. You can read its code, but please don't republish it, sell it or build your own version from it: that isn't allowed ([PolyForm Strict license](LICENSE), plus my permission to use Torchon at work). The dictionaries, and the small word tables made from them, come from Wiktionary and stay under CC BY-SA 4.0. Torchon relies on Gemma 4 (Google), Parakeet (NVIDIA), llama.cpp, Ollama, onnx-asr, onnxruntime and pywebview: see [CREDITS.md](CREDITS.md). The ice look and the pictures on this page use a photo of Lake Baikal ice by Anastasiia Starikova ([Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Пузыри_воздуха_в_байкальском_льду.jpg), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), cropped and colour graded. None of them endorses Torchon.</sub>
