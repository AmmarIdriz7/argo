# Talk between Ammar and Paul, 29 Nov 2026 (afternoon): the story, notes against weights, context and retrieval

- **When:** Sun 29 Nov 2026, early afternoon (Berkeley time). Saved at about 14:50 PST.
- **Who:** Ammar and Paul. Anton was not there.
- **Source:** a voice transcript that Ammar pasted into Claude Code. The speakers are not labelled in it. The full
  text is in section 4, unchanged.
- **Written up by:** Claude (Opus 5.5). Section 2 is Claude's check of each point against the data files. It was
  not part of the talk. Section 3 lists what went into the slides (version 4 of the live deck, 29 Nov).

Words: **notes** are the operator's corrections, filed on a **card** for a customer, port or ship (context memory).
**Weights** are the numbers inside the model; we train a small add-on (LoRA) every week (parameter memory).
**Replay** means: old cases are mixed into each training. **Day 0** is Argo without learning (run R1).

## 1. In short

1. Show a graph over the weeks: the learning system against the static one.
2. The 99% of notes feels obvious: once the operator's rule is in the prompt, the model follows it.
3. The interesting part is weights with replay against weights without replay, and how many cases weights need.
4. The story should move from training to context: we tried weights, context was much better, so we doubled down
   on context. Retrieval over documents does not fit our one-line rules.
5. The professor asked why some things go into the weights and others into the context. Answer that.
6. Next: the sealed exam world; maybe company documents (contracts, profiles) and corrections without a reason.

## 2. Each point, checked against the data

Sources: `~/argo-brain2/results/fresh/scores.json`, `REPORT.md`, `ANALYSIS.md`; `~/argo-brain2/results/watch/`;
`~/argo/PLAN_CENTRAL.md`; `~/argo/DISCUSSION_28NOV.md`; the run logs in `~/argo-brain2/runs/fresh-*`.

| # | Said in the talk | Check | Verdict |
|---|---|---|---|
| 1 | A graph over the weeks: the learning system goes up, the static one stays flat. "Did we have it?" | Yes, since 29 Nov evening (version 2, "Week by week"). But the data look different: the static Argo (day 0) does **not** stay flat. It falls at each rule change (95% in week 1, 65% in week 4, 74% in week 8). Weights with replay also fall in week 4 (78%), then climb back to 97% in week 8. Notes stay at 97 to 100% every week. About 40 requests a week, so single weeks are noisy. | Partly right. The honest line is "static falls with every change, learning recovers". |
| 2 | Notes are "low-key obvious": with the note in the prompt the model gets 99%. Take notes out of the chart. | Following a rule that is in the prompt is the easy part, yes. And the operator always gives the rule, so this is the best case. But it was not free: at the check-in of 24 Nov the notes did nothing (the model ignored them). With every rule handed over, the untrained model got 81.7% of all 322 requests; after practice training 93.2% (REPORT.md, gate C). And the notes are not training data: they are written during the 8 weeks from the operator's corrections, so the first request of every new rule is still wrong. | Half right. Keep notes on the chart, but label them as the upper bound when the operator states the rule. |
| 3 | We removed the case "the operator just clicks No ship, no reason", because the model cannot learn from that. | True: decision 5 of 27 Nov, the operator always gives a reason (PLAN_CENTRAL.md, section 11). The old ceiling of 87% (24 Nov) came from corrections with no learnable reason. So every result holds only under this assumption. The watching night is the test of the other case (no reason): weights can learn from past choices alone, but need 1,600 to 3,200 cases. | True. Say it as the main limit. |
| 4 | The note goes into the system prompt; "we do not learn from notes, we just use them". | Not quite. Notes are not all in one system prompt. Each note is filed on the card of its customer, port or ship, and an email gets only the cards that match it. Writing the note and finding it again weeks later is the memory. "It learned to use notes" is also right: that skill came from the practice training, in the weights. | Mostly a wording issue. |
| 5 | Retrieval makes no sense: we only have one-line rules, no 100-page book. | RAG over documents is not needed for one-line rules, true. But the card lookup **is** a simple retrieval: by key (customer, port, ship), not by embedding. It matters once there are many notes; all notes in one prompt does not scale. | Half right: we already do keyed retrieval. |
| 6 | The exam world is "not annotated", so there may be no notes there. | Not so, by the plan: the sealed exam world comes from the same simulator, and the operator gives reasons there too. "Sealed" means nobody has looked at it. It tests whether the system works on new emails it was not built on. It does not test corrections without a reason. | Wrong assumption. |
| 7 | "I don't get why weights without replay are worse than day 0." | From week 3 on, the model without replay said "no" to the first question ("may we take this request?") 177 of 177 times. It broke 43 of 231 safe requests and lost the old age rule (20 of 20 right with replay, 6 of 20 without). It was trained only on each week's new cases and forgot what it could do before. That is catastrophic forgetting: learning made it worse than not learning. (ANALYSIS.md, points 3 and d.) | Explained; it is the key course result, not a bug. |
| 8 | "We doubled down on context and tried three different context setups; this one worked best." | No controlled comparison of context setups ran. The run where the model picks the card did not run. The 24 Nov "notebook with all notes" and the 29 Nov "cards" differ in many things at once (practice training, world, the two small questions). | Not supported as a result. Can be told as "how we got here", not as a measured comparison. |
| 9 | "When a new rule comes we have 700 emails, 80% right, the delta is 140, 3 rules, about 100 emails per rule." | The numbers are off. Old emails: 1,138, of which 727 need a decision; the calculator is right on 591 (81%); 136 are delta. Test weeks: 322 counted requests, 91 delta. The new rules come 14 (blocked customer), 20 (closed port) and 28 (Parana) times. Far fewer than 100. | Wrong numbers; the point (too few per rule) is even stronger. |
| 10 | "You need at least 3,000 examples to be on par with context." | Run W passed the bars between 1,600 and 3,200 cases, for the three old rules together, on a balanced test of 600 (98.0% at 3,200). A second run needed 3,200 to 6,400. "On par with context" was not measured on the same test. Our estimate per kind of refusal: 270 to 1,070 cases. | Roughly right; say "thousands, for three rules together", not "on par with context". |
| 11 | "A real business has few decisions, maybe one a week." | Guess. The team talk of 28 Nov said bigger desks get 200 to 1,000 emails a day. The better point: many emails, but each rule is rare and changes. | Reword. |
| 12 | Vertical AI: you cannot adjust the weights because there is not enough data. | Supported, with care: the weights did learn something (80% to 90% with replay), but they lag after a change and need replay. And the skill of reading a rule was learned in the weights (practice). | Good takeaway, if it says "weights for skills and stable patterns, context for rare changing facts". |
| 13 | Our emails are labelled examples; a real operator will never write a reason every time. | Partly right. The operator's reason is our assumption (see 3). The answer key is used for scoring and for the training target (allowed by Paul), never shown to the model. A missing reason is the biggest real-world gap. | True as a limit. |
| 14 | Build company documents (contracts, profiles, past voyages), withhold the operator's note, and let the model retrieve why. | A good next step, but it needs new synthetic data and a new task. Not before Tuesday. | Future work for the report. |
| 15 | Edge case: a rule changes back. | Already in the data: Alexandria reopened on 5 Nov. The first request after it was wrong (REQ-01811), the operator said so, a second note went on the card, the next 8 were right (too few to trust). Weights without replay got 0 of 9 there. | Already tested. |
| 16 | "Is this really distribution shift? I guess kind of." | Yes: concept drift. The right answer for the same kind of request changes (Alexandria closed, then open). Isolation: the base model is frozen, only the small add-on is trained. Inspectable memory: a person can read every note (by design; the wrong-note test did not run). | Right. |
| 17 | The professor asked us to say why some things go into the weights and others into the context. | Our evidence gives the answer: the skill (read a rule, answer yes or no) in the weights, by practice (81.7% to 93.2%); facts that change and that someone states in the context (99%, after one correction); patterns nobody states in the weights, with replay and thousands of cases. | Strong; make it a slide. |
| 18 | Eval and training must not know each other. | Set up so: look world to build on, check world, sealed exam world. All numbers so far are from the look world only. Say so. | True. |

## 3. What went into the slides (live deck, version 4, 29 Nov)

- A week-by-week chart in two main colors: static Argo (grey) against Argo that trains its weights every week with
  replay (blue), plus weights without replay (orange) and notes as a dashed upper bound. Overall numbers next to it.
- A slide "Weights learn the skill. Context holds the facts." (the professor's question, point 17).
- The story moves from training to context, and the takeaway names the vertical-AI point (few, changing decisions).
- Limits: the operator always gives a reason; next: the sealed exam world, then corrections without a reason and
  company documents.
- Versions 3, 2 and 1 stay in the deck, behind dividers.

Not done, because it is not backed by a run: a claim that three context setups were compared (point 8).

## 4. The transcript, as pasted (German, unchanged)

Was nochmal deutlich mehr Continuous Learning zeigen würde, ist, wenn wir eine Grafik bauen, die über die Wochen die Progression davon zeigt, wie die Accuracy vom lernenden System sich gegenüber dem statischen System verbessert. Ich glaube, das ist dann: Unser System lernt mit und wird auch besser über die Wochen.
Ich glaube, da kannst du eigentlich eine nice Grafik machen, so einen Graphen in zwei Colors. Der eine geht mehr nach oben, und der ist das lernende System. Der andere bleibt wahrscheinlich relativ konstant von seiner Accuracy her. Ich glaube, das ist ein nice Aspekt.
Hattest du das vorher schon drin? Ja, schon seit so zwei Stunden. Ah shit, okay, aber ich weiß nicht, ob ich die neueste Version angeguckt habe. Es sind ganz viele Slides, du musst das ein bisschen ... Lass mal, okay.
Das Coole ist Waits mit Replay und ohne Replay, was du zeigen kannst. Mit Notes ist eigentlich total dumm, meiner Meinung nach. Was bedeutet Notes? Was wir vorher gemacht haben, war: Wir haben dem Modell nicht alle Notes gegeben, um so ein bisschen realistisch nachzuvollziehen, zum Beispiel, wenn jemand einfach nur No Ship klickt ohne Erklärung, also dass es diese Szenarien auch gibt. Das Szenario haben wir jetzt komplett weggemacht. Warum? Weil wir gemerkt haben, das Modell kann nicht einfach lernen und verstehen, wenn da keine Erklärung ist.
Ja, macht ja auch Sinn. Da hatten wir Probleme. Dementsprechend haben wir versucht, das Problem zu beheben, indem wir überall die Notes angeben. Was passiert aber, wenn wir über die Note gehen? Weil dann obviously wird es ja schaffen, weil über ja eine Note ist, warum es klappen sollte oder nicht, und die Note tute in den Prompt rein.
In dem Prompt steht dann: Du darfst die Regel werden, keine Ahnung, keine Schiffe nehmen, die über 40 nautische Meilen haben, 4500. Dann schafft er es in allen, fast allen Fällen, immer die Dings richtig zu machen. Das ist quasi ein bisschen die Baseline, ist ein bisschen obvious, beziehungsweise auch in dem Chart: Wenn du Context Memory hast, was bedeutet, dass überall die Note des Operators dabei ist, hast du 99% Accuracy. Das ist low-key obvious.
Das sagt dann sozusagen einfach: Sobald das System die Note bekommt, kann es die richtige Entscheidung treffen. Das heißt, wir lernen gar nicht von den Notes eigentlich, sondern wir können einfach nur die Notes nutzen. Richtig, es hat gelernt, die Notes zu nutzen. Das konnte es davor zum Beispiel auch nicht.
Okay, wir bräuchten jetzt eigentlich. Wir haben ja noch die Exam World, die haben wir ja noch nie angegrührt. Exam World bedeutet wahrscheinlich, dass wir das Gelernte jetzt anwenden. Vielleicht steht dann keine Note mehr da.
Dann macht für mich eigentlich keinen Sinn, dass wir hier Notes ... Ja, das solltest du eigentlich wegmachen aus dem Chat. Ja, das macht für mich keinen Sinn, weil das einfach die Baseline ist. Das ist ja einfach Teil von unserer Training Data. Das ist ja keine Methode, oder? Doch, ist eine Methode. Also du tust es in Memory. Okay, also du tust es in dein System, das kommt und dann ist es in the Memory.
Aber ich glaube, da sollten wir halt noch mehr darüber sprechen: Was machen wir in the Memory? Weil ich glaube, so das Takeaway zu sagen: Okay, wir haben jetzt ja hier ein System, wo halt irgendwie Weights verändern einfach nicht so viel Sinn macht, weil wir nicht so viel Data haben. Es sind irgendwie so relativ wenige, aber dann irgendwie so ein bisschen besondere Decisions, wofür es irgendwie dann auch immer unterschiedliche Erklärungen gibt.
Das heißt, für uns so Data Weights anzupassen, macht nicht so viel Sinn. Aber deswegen ist voll interessant für uns halt zu verstehen: Wie können wir am besten Context, Context Engineering, ja, Context Engineering Harness, vielleicht auch Retrieval oder sowas machen und da dann die unterschiedlichen Methoden, die wir im Kurs gehabt haben, noch mal durchgehen? Meinst du, das macht Sinn?
Genau, genau. Also in der Story müssen wir es noch mal mehr emphasize, weil jetzt ist gerade noch ein bisschen zu viel aufs Training. Genau, die Story könnte ja so sein: Okay, wir haben das gemacht, haben gesehen, waits with replay viel besser als waits no replay. Ich check nicht, wieso jetzt zum Beispiel hier waits no replay schlechter ist als day zero, aber also das ist ja schon learning. Aber irgendwie alles, was wir im Context gemacht haben, war eigentlich viel besser.
Deswegen haben wir dann double down on Context gemacht und haben dann beim Context noch die drei unterschiedlichen Sachen ausprobiert und das hier hat irgendwie am besten funktioniert. Kann man auch sehen, über die 8 Wochen, wie das am besten funktioniert? Ja, ja, es hat am besten funktioniert, weil wir dem System gesagt haben, es soll die Note in den System Prompt tun.
Was zum Beispiel keinen Sinn macht, ist Retrieval, weil Retrieval bedeutet: Du hast irgendwo einen Batzen an Informationen, zum Beispiel so ein ganzes Buch, und das musst du jetzt in Retrieval tun. Sobald du etwas aus diesem Buch brauchst, benutzt du RAG, weil du das ganze Buch einmal kurz durchlesen, indexen und die richtige Information an der richtigen Stelle finden musst. Dafür benutzt du RAG.
Aber wir haben ja nie einen Case, wo wir, keine Ahnung, 100 Seiten an Informationen verwenden, sondern wir haben immer nur eine Rule. Das ist die Note vom Operator. Ship kann dessen wissen nicht. Es ist einfach eine Zeile. Also du brauchst kein Retrieval.
Gut, aber man könnte jetzt ja zum Beispiel sagen, man hätte Retrieval. Weil: Woher weiß der Operator sowas? Erstens: Wir könnten uns zum Beispiel Company Knowledge oder AGBs oder Charter Parties oder alles, was man wissen sollte über Shipping Operations, machen. Dann könnten wir auch natürlich ellenlange PDF-Dokumente darüber erstellen und dem Modell sagen: Statt dass du den Operator fragst, warum er das so geändert hat, versuch nachzuvollziehen und lies/retrieve aus den 1.000 Dokumenten, die wir dir gegeben haben, warum er so entschieden hat.
Aber das kann man machen, ist halt aber nur unnötig komplex. Ja, das stimmt, das stimmt. Das klingt schon sehr komplex. Aber das heißt: Right now nehmen wir sozusagen einfach an, alle Information für die Entscheidung ist in der Note drin. Entweder ist die Entscheidung richtig, weil wir halt einfach den Calculator genutzt haben. Oder die Information ist in der Note drin und das kann dann entweder halt in die Weights einfliegen. Oder wir nehmen halt die Information, die in den Notes ist, und schreiben das dann irgendeiner Art und Weise bei uns in den Kontext rein.
Genau, das passiert und deswegen ist es so gut. Oder wir haben jetzt halt ein so gutes System gebaut, dass er jetzt also mit der Memory und dem Kontext, den er hat, halt immer richtig liegt. Also so, so, so schlau ist das System dann schon.
Wenn du ihm sagst: „Du sollst keine über 405", ne? Wenn du das „Port ist geschlossen" sagst, dann wird er halt einen anderen Case nehmen. Also okay, aber haben wir dann auch so Edge Cases oder wollen wir dann noch mal mehr so Edge Cases ausprobieren, wenn sich's halt wieder zurückändert? Aber wenn du ihm dann sagst: „Es ändert sich wieder zurück", dann wird er es auch wieder richtig machen. Also dann passt er mal wieder den Kontext an, sozusagen. Das kriegt er auch gut hin, das checkt er.
Das könnten wir bauen, aber ich glaube nicht, dass es Bottleneck ist. Also wie funktioniert jetzt gerade der Kontext? Wir haben ja diese Cards. Er lädt halt pro Customer: Bevor er sich die Frage stellt, zieht er sich die Note vom Operator in seinen Kontext und sagt: „Hey, du bist Argo, du darfst keine Shipings nehmen, die über X." Genau und dann macht er es richtig.
Das ist, wie wenn ich dir sage: „Paul Kaur, du bist mein Agent, bitte kauf keinen Alkohol, weil ich keinen Alkohol trinke." Du gehst in den Laden und kaufst keinen Alkohol, weil ich dir gesagt habe. Aber es ist nicht so von wegen: „Du weißt, dass ich Muslim bin, trinke keinen Alkohol. Deswegen kaufst du keinen Alkohol." So ist es nicht.
An sich lernst du dann sozusagen die Regeln, die ich dir kontinuierlich gebe, indem du sie halt alle einfach immer in Kontext legst.
Wir könnten natürlich jetzt aber auch irgendwie versuchen, dann zu sagen: „Ey, wir versuchen, aus diesen Regeln eine Graph Database zu bauen, wo wir irgendwie unsere ganzen Customer-Informationen oder sowas abspeichern. Wir machen dann irgendwie Retrieval und vergleichen das irgendwie mit Context." Aber da müssen wir halt wahrscheinlich noch sehr viel andere Daten erstellen, ne?
Ich glaube, die E-Mails, die wir haben: Alles ist einfach viel zu wenig, damit Recreep Sinn macht. Oder wir haben auch gar keine. Hast du ein Company-Profil oder so? Was meinst du, Company? Ne, könnte ich ja noch erstellen. Aber ja, es ist halt auch alles wieder so künstlich komplex machen.
Was wir noch neu für Insights haben, die fand ich auch spannend, ist dieses Replay versus ohne Replay. Hier: Was ist das mit den 3.200 Examples? Genau, lernen kann ein Modell nur, wenn es genug E-Mails hat.
Wir haben aktuell, wenn eine neue Rule reinkommt, 700 E-Mails. Davon sind 80% richtig. Die, die im Delta sind, sind ja dann nur 140. Davon gibt's 3 Rules und eine Rule hat zum Beispiel 100 Examples, also 100 E-Mails. Das ist zu wenig zum Trainieren. Da checkt er die Rule noch nicht.
Ich habe ihm dann halt gesagt: Nimm eine Rule und skalier sie in den Examples hoch. Einfach dupliziere, mach neue Data für dich und dann measure bei jedem Punkt: Wie viele Examples hast du gebraucht, bis du die Accuracy bekommst, dass du irgendwas Gescheites hitten kannst?
Das ist eigentlich interessantes Learning. Man braucht halt mindestens 3.000 Examples im Training, dass du auf so eine Accuracy bekommst, dass es sich lohnt, die Weights zu verändern oder dass du zumindest on par bist mit Context.
Ja gut, aber das ist doch eigentlich übelstes spannendes Learning, dass wir jetzt sagen: Okay, weil wir haben jetzt ja versucht, so eine Firma möglichst so getreu nachzubauen, wo wir halt einfach ein Business haben, wo es nicht viele tatsächlich Business-Entscheidungen gibt. Ich meine, klar, vielleicht einmal die Woche. In einem realistischen Schiffs-Szenario machst du vielleicht sogar nur einmal die Woche eine Entscheidung, dein Schiff zu allocaten oder so.
Gut, du hast natürlich oft dann irgendwie No mit vielleicht irgendwelchen Erklärungen, aber das heißt, du kannst wahrscheinlich gar nicht so wirklich über die Weights gehen, sondern du musst halt gucken: Wie kannst du Kontext besser machen?
Deswegen glaube ich: Das ist trotzdem interessant von der Story und dann können wir halt sagen: Okay, wieso sind das Shortcomings in so Vertical AI, dass du halt einfach nicht irgendwie so Weights adjusten kannst, weil du nicht genug Data hast? Deswegen denke ich trotzdem, wir sollten noch mal darüber nachdenken: Wie können wir jetzt noch einen Claim dafür machen, dass wir unterschiedliche Context oder Systeme getestet haben oder Context getestet haben?
I guess, in so einer real Company ist es halt so: Du hast schon irgendwie deine Datenbanken. Du hast wahrscheinlich so Customer-Informationen, also alte Verträge mit denen. Dann weißt du natürlich irgendwie: Welche Voyages hast du gemacht, welcher Customer hat das gemacht, welches Boot war das? Hast du für jedes Boot irgendwie deine Datenbank? Das heißt, hast du dann wahrscheinlich schon so gewisse Komponenten, wo du vielleicht irgendwie so Retrieval draus machen kannst.
Aber am Ende ist halt die Entscheidungsfindung wahrscheinlich trotzdem im Head des Operators, mainly. Vielleicht sind manche Sachen davon in Verträgen festgehalten. Da könnte ich es schon noch mal versuchen, jetzt so zu modellieren. Können wir machen, dann haben wir noch mal ein drittes Ding, so können wir daneben tun. Dann wäre die Exercise aber: Das wäre dann wieder eine andere Exercise, das heißt, dem Modell die Operator-Gedanken oder Node vorzuenthalten.
Er hat eine Entscheidung, ja oder nein, und er soll dann quasi, basierend auf den ganzen Informationen aus dem RAG, aus den Contracts, aus dem Customer-Profil, aus den vielleicht vorherigen Entscheidungen des Operators, nachvollziehen, warum, oder in der Zukunft daraus lernen und in der Zukunft ähnliche Entscheidungen treffen, oder?
Ja, weil ich glaube, so in Reality werden wir niemals ... Ich meine, jetzt haben wir ja basically alles trainiert auf labeled examples, oder? Diese E-Mails sind ja nichts anderes als labeled examples, aber das werden wir in der Realität ja niemals haben, also zumindestens nicht in past training data. Keiner von diesen Typen hat ja dann da Bock, irgendwie jedes Mal zu schreiben, so oder das, was wir da jetzt so ungefähr claimen.
Ne, das Schiff ist falsch, nimm lieber das. Stimmt, aber ich glaube, das haben wir noch nicht gemacht. Wir haben noch eine Exam World, die wurde bisher noch nicht berührt und ich glaube, da ist eben nicht annotiert. Dann werden wir unsere Systeme darauf laufen lassen und dann noch mal benchmarken, ob es dann gelernt hat.
Okay, das heißt, das ist ja eigentlich spannend, aber das ist ja das Thema auch: was wir gelernt haben, Ding, du darfst ja Ewal und Training Data ja nie, also dürfen voneinander nicht wissen. Ja, ja, ja, safe. Deswegen ist es gerade noch getrennt. Ja, ist ja, ja, genau, so hatten wir es ja auch aufgesetzt.
Ich habe mich jetzt auch gefragt: In terms of Context haben wir doch auch unterschiedliche Methoden gelernt, aber die haben wir auch berücksichtigt, mal in den alten Slides. Dicker Fuck, Alter, hätten wir das einfach mal ein bisschen früher.
Hier:
- Parameter Memory
- Context Memory
Das sind zwei unterschiedliche Sachen zum Beispiel. Ja, aber das ist ja wieder Weights. Sehr Context, das auf der Context versus Weights. Ah, hier vielleicht, hier vielleicht: Distribution.
Okay, Correction becomes a node. Dass ich jetzt versuchen zu retrofiten, habe ich ihm gesagt: Nimm mal die Course Ideas und versuch sie mal zu mappen auf bei unserem Case.
- Distribution shift
- The world changes while Argo works
- Is this really distribution shift? I guess kind of.
- Isolation: only small add-on is trained
- inspectable memory
- Person can read every node
Ich glaube, was schon noch spannend sein könnte, wäre, so zu vergleichen, aber ich weiß nicht, ob das geht. So retrieval versus context und dann vielleicht auch so, keine Ahnung, wenn wir jetzt alles an Kontext irgendwie in eine File schreiben oder wenn wir halt so Probst immer neuen Plan.
Ja, wir hatten doch schon so unterschiedliche Ansätze, oder nicht? Ja, können wir noch gerne mal explorn. Ich weiß nicht ganz genau, was da alles passiert ist. Es gibt so:
- Du hast einen Systemprompt und da speicherst du alle Unterschiede ab.
- Du hast einen Systemprompt pro Customer.
- Du hast einen neuen Prompt für jede neue E-Mail, neu gelagert im Kontext.
Da gibt's schon Unterschiede aber ich weiß nicht. Wir haben halt auch wieder viel zu wenig Data und da ist halt wirklich geile Training. Fuck, okay, gut.
Was macht dann Sinn? Dann soll ich mich jetzt nochmal damit auseinandersetzen, mit Context und Retrieval, ob da noch irgendwas anderes von uns ausprobiert werden kann? I guess, wir können die Story auch so erzählen. Bis jetzt halt einfach bisher nicht so warm. Retrieval: Ich weiß halt nicht, was wir retrieven wollen.
Nochmal überlegen. Dann kannst du gerne nochmal überlegen. Ich fänd's halt sehr nice morgen, wenn wir halt wirklich so diesen continuous, also so diesen Visual. Ich find dieses Visual eigentlich gar nicht so schlecht. Das find ich auch sehr gut.
Sie hatte uns ja noch gesagt am Anfang, dass wir irgendwie so begründen sollen, wieso manche Sachen vielleicht in die Weights gehen und andere in Kontext. Das wäre vielleicht uns auch noch mal interesting. Dann lass das auch noch mal angucken.
Okay aber eigentlich sollten wir dann bis heute Abend so finally Take drauf haben und dann können wir morgen die Slides fertig machen. Morgen können wir die Decisions machen. Okay warte mal.

## 5. Follow-up idea (Ammar, same afternoon): learn from what the operator sends, not from what he says

### The idea, as pasted (German, unchanged)

ein Feedback, weil das ja mieser Abfuck ist. Alter, das wäre eigentlich viel besser. Er gibt uns kein Feedback, weil das ja übelster Abfuck für ihn ist, sondern der Operator: Es kommt die Anfrage rein, er gibt uns kein Feedback, weil das ja Abfuck für ihn ist, sondern er antwortet einfach.

Wir haben den Draft erstellt und wir können sehen, ob der Draft, den wir erstellt haben, und das, was er rausgeschickt hat, das Gleiche ist oder ob er Dinge verändert hat. Dann können wir basierend darauf die Cases sehen, wo er sozusagen "no customer dididid". Aber dann sagt er es nicht explizit, sondern wir müssen es eigentlich selber lernen.

Das wäre noch mal eine andere Art von Integration. Dann wäre es ein bisschen mehr ein lernendes System, weil es einen verfolgt und checkt: Okay, aber auch da ist nicht mehr genug Data, um zu lernen. Da ist wahrscheinlich dann auch wieder easier, noch schwieriger, so explicit rules rauszuziehen. Das macht auch nur Sinn, wenn du Unmengen an Data hast. Okay, aber nimm das mal als Idee auf und gib mir auch da noch mal Input.

### Claude's input

**What it is.** Learning from implicit feedback: Argo writes the draft, the operator sends his own reply, and the
difference (draft against sent) is the only signal. No reason is given. This is realistic (it is how a Copilot-style
assistant would see the world) and it is a course topic: learning from feedback that is weak and implicit.

**What the signal says, and what it does not.**
- If he sends another ship: the drafted ship was not allowed, the sent ship was. It does not say **why**. The two
  ships differ in many things at once (age, scrubber, distance, port), so one case cannot tell which one mattered.
- If he sends "no ship": even less. Every ship on the list was not allowed, for an unknown reason.

**We already have evidence for the weights version of this.** The watching night (`~/argo-brain2/results/watch/`) is
exactly "learn from the operator's choices, no reason": the label comes only from which ship he chose.
- It needed 1,600 to 3,200 cases to learn three old rules together (98.0% at 3,200, test of 600).
- It learned only the values it saw: training refused only 16- and 17-year-old ships, and a 20-year-old ship was
  refused 0 of 20 times.
- With 20 new Parana cases it learned the shortcut "say no": 43 of 50 scrubber ships refused (right), but also 35 of
  50 allowed Parana ships (wrong).
So Ammar's guess is right for the weights: with 14 to 28 cases per new rule, it does not work.

**The version that could work with little data: guess the rule in context, then test it.**
1. When the sent reply differs from the draft, let the model compare the two ships (or the list, for "no ship") and
   write a **guessed note**, marked as a guess: "Maybe Parana Grains does not take scrubber ships."
2. Keep several guesses if one case is not enough ("scrubber?", "built before 2012?").
3. Each later email of that customer either fits a guess or breaks it. Drop the guesses that break; promote a guess to
   a normal note after it fits, say, 3 times in a row.
4. Optional: ask the operator once, in one click ("Is it because of the scrubber? yes / no"). That is cheap for him
   and turns a guess into a stated rule.
This is still context memory, so it keeps its strengths (fast, readable, can be removed), but it no longer needs the
operator to explain.

**How we could test it with the data we have.** The simulator already records the operator's final choice. Run the
notes setup (R2) again with the operator's message hidden, and add the guess-and-test step. Compare three versions on
the same 8 weeks: stated reasons (today, 98.8%), guessed notes from the difference, weights from choices alone.

**Risks.**
- A 3B model may be weak at guessing the rule; ambiguous cases need several emails before one guess remains.
- "No ship" replies carry the least information; the closed port and the blocked customer are mostly "no ship".
- The first emails of each new rule will be wrong longer than with stated reasons.

**When.** Not before the talk on Tuesday. A possible step for the report (11 Dec), or a clearly named "next step":
"From stated reasons to implicit feedback: guess the rule in context, keep it only if later decisions confirm it."
In the talk it fits the limits line we already have ("our operator always states the rule").
