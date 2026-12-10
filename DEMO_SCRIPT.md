# FlyTrace — 5 minute voiceover

Read only the lines marked **Say**. Everything else is for you, off mic.

Target length is 4:50, so the last sentence lands before a hard five-minute cut. Speak a little slower than conversation. One dry run first.

Open https://flytrace.streamlit.app/ a minute before you record. If the page says the app is asleep, click **Yes, get this app back up!** and wait until FlyTrace is on screen.

Stay on **Midnight gate evaluation**. Leave **Frame dropout** off until the comparison section.

Do not click **Jump to finding**, the battery rows, or **Open … in replay**. Those move the clock backward. Do not open the assignment PDF on this recording.

If you are running long, use the cuts at the bottom. Do not cut the alert, the truck search, the three questions, the dropout table, or the process close.

## Cue sheet

| Time | On screen | You do |
| --- | --- | --- |
| 0:00 | Replay review, midnight, clock at 0 | Talk. Do not click. |
| 0:15 | Same | Click **Run demo**. Keep talking while it plays. |
| 0:35 | Replay finished, `20 / 20 s` | Point at the summary, then **Earlier findings**. |
| 1:45 | Frame Search | **Truck only**. Do not open the frame. |
| 2:10 | Replay review, still at the end of the pass | Three questions, in order. |
| 3:05 | Rule comparison, dropout off | Show the clean scores. |
| 3:25 | Dropout on | Show the table change. |
| 3:45 | Same page | Scale, then process until 5:00. |

## 0:00 — What this is

Replay review is already open. Midnight gate evaluation. Clock at the start.

**Say:**

This is FlyTrace. One docked drone watches a gate, and the owner gets a log of what was seen plus an alert only when the frames support it. Video here is simulated. Each frame is a caption. Position, altitude, and battery join that same second. This pass starts at 23:59:54.

## 0:15 — Run the midnight pass

Click **Run demo**. The replay takes about twenty seconds. Keep talking. Do not click anything else until it stops on `20 / 20 s`.

**Say while it plays:**

The alert waits for six seconds of the person at the gate. A gap over three seconds drops the episode. There: person loitering at Juniper Gate, midnight, inside the 22:00 to 06:00 shift. Vehicles follow once the person leaves.

When the bar reaches the end, then continue. Point as you name each thing. Do not click the battery buttons.

**Say:**

The pass is finished. 00:00:14 is the time of night, twenty seconds after 23:59:54. The summary is one sentence for the whole video: one after-hours alert at midnight, two evidence gaps, three vehicle visits, the battery warned twice, and the van was observed twice.

The card that is open is the later gap: missing gate observations at the dock approach, altitude 6 metres. Under it: do not treat this gap as an all-clear.

Open **Earlier findings**. Leave **Jump to finding** alone.

**Say:**

Here is the alert. Person loitering at Juniper Gate, 00:00:00, drone at Juniper Gate, altitude 11 metres. The recommendation is: review the cited frames and notify the after-hours contact. The evidence is a six-second span with no gap over three seconds. I am not naming the person. The captions never say who it is.

Point down the vehicle log.

**Say:**

Visit 1 is the van. Visit 2 is the car. The truck is an ambiguous continuation, because frames are missing around it, so it is not a return. Visit 3 is the van again. Same phrase, with a clear gate between the visits: van observed twice. Battery hit 20 percent, then 19. The recommendation is: return to the dock before the next pass.

## 1:45 — Index

Click **Frame Search**. Open **Object type** and choose **Truck only**. Do not click **Open V5 in replay**.

**Say:**

Frames are stored for each replay and searched by time or by object. Truck only returns one frame: V5, truck at gate, second 17. Search is allowed to see the whole recording. The analyst is not. It answers only from frames up to the clock.

## 2:10 — Ask the analyst

Click **Replay review**. Check the clock is still `20 / 20 s` and the summary still mentions the van twice. If the clock has reset, click **Run demo** and let it finish before you ask.

Leave the question box empty. Click **Ask the analyst**.

**Say:**

Empty question. The analyst returns that same one-sentence summary, from the findings through this second.

Type `What objects were in the video?` and click **Ask the analyst**.

**Say:**

What objects were in the video? A person on frames N0, N1, and N2. A van on V0, V1, and V7. A car on V3. A truck on V5.

Replace the question with `Who is at the gate?` and ask again.

**Say:**

Who is at the gate? It refuses. These captions do not establish identity or intent. Rules raise the alerts. The analyst only reads those findings and the frames through this second.

## 3:05 — The experiment

Click **Rule comparison**. Dropout is still off.

**Say:**

These are three locked cases. Someone who stays for six seconds. Someone who leaves. Someone who is only there briefly. With every frame present, the basic timer and the gap-aware rule both show no false alerts and no misses.

Turn **Frame dropout** on. Wait until the table shows a 1 in the misses column.

**Say:**

Dropout deletes the captions from seconds 2 through 4. The basic timer ignores the hole, so it false-alerts Observed departure. The gap-aware rule sees the hole and misses Continuous presence. That miss is the point. It will not alert when it cannot cite the frames. This is the approach: speak only from stored frames, and stay silent when the middle of the episode is gone.

## 3:45 — Scale, then how you worked

Stay on this page. No more clicking.

**Say:**

Another dock, or another day, is another replay in the same index. The rules run on the new second and a small episode. The analyst runs only when someone asks, over findings already stored. A question about the whole site adds those findings up. It does not reread every frame.

**Say:**

Before I prompted, I split the work into a timeline, rules that alert only with frames, an index, and this screen. I kept captions instead of training a detector. Two days will not make a model trustworthy, and alerts stay with the rules.

I used an AI assistant in the editor. The constraint was: every alert and every answer cites a stored frame, and a question cannot see past the current second. It drafted the replay, the index, and the screen. I checked the cases this demo showed. The truck is stored as a truck. Six seconds at midnight raises the after-hours alert. A gap is not an all-clear. The van counts twice only with a clear frame between the visits. Anything the draft said beyond the frames, I cut.

With more time, a captioner would write this same record. Same rules, same index. This link is the prototype.

## If you remember your real first prompt

Use that sentence in place of “The constraint in front of it was…” Say what you actually typed. Keep the rest.

## If you are running long

Drop, in this order:

1. The visit-by-visit list. Keep “van twice, truck is not a return.”
2. The battery sentence.
3. The scale paragraph’s last sentence.

Do not drop the alert sentence, the truck frame, the identity refusal, the dropout result, or the process close.

## If you are ahead

You can add this, and nothing else, before the scale paragraph:

The same match is used for access. A visitor finding is raised only when the gate, the frame id, and the second hit one record. Otherwise the person stays unverified.

Do not switch scenarios during the take. Switching resets the clock.
