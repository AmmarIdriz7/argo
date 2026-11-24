# Transcript: studio critique with the professor, Tue 24 Nov 2026

Frozen copy. Do not edit. Summary and feedback list: `docs/tuesday/professor-feedback.md`.

- Recorded with Wispr Flow, meeting "Improving AI Shipping Recommendations", 9:35 to 9:49 am Berkeley time (17:35 to 17:49 UTC).
- Automatic transcript, copied as it came. It has wrong words in places (for example "Cloud" for "Claude", "CanaryStack" may be a wrong name).
- Speaker 1 is the professor (from the content). Speaker 2 is the team member presenting (Ammar hands over to Anton before the results part; the tool may have merged two teammates into one speaker). "Ammar Idriz" is Ammar.
- It starts a few seconds into the meeting, and the slides are not in it. The slides are in `docs/tuesday/slides.md`.

---

Speaker 1: Company.
Speaker 2:  And so basically what happens is that in this company there's, like, emails incoming that ask for ships, and then how we model this kind of company is that Argo, our AI assistant, suggests a ship, and then the person, the operator in the company, will accept or correct it. But then, of course, like, a model trained once is soon wrong because things keep on changing and it's quite a dynamic environment. So the question that we really try to ask ourselves is, okay, so how can we use the
Speaker 2:  corrections to actually improve our system, and where should those lessons go? Should they go to, like, the notebook, the context, or more into the model's weights? And yeah, so this is kind of like the project we set out to work on.
Speaker 2:  And then if you go to the next slide—
Speaker 1:  I just got something in the chat, your presentation from a lot of this company, not Noeri, but just CanaryStack. They're doing the self-improvement loop over the whole thing, data harness model, and they showed significant improvements on 4 of the benchmarks. So what you just shared reminded me of that, you might want to look into what they're doing.
Speaker 1:  But keep going.
Speaker 2:  Nice. Yeah, sounds good. We'll have a look.
Speaker 2:  Thank you.
Speaker 1:  Sure.
Speaker 2:  But yeah, so basically, so what did we do? So we built a simulated shipping company so we kind of know the right ship for every email. We did that by also working together with industry experts.
Speaker 2:  So we did several calls with people that are working in this industry that shared the formats, that shared how routes are calculated and how ships are chosen. So this is all based on real-world workflows.
Speaker 2:  But of course we then synthetically generated this data to have, like, a full-on training set. And yeah, so basically how we built this is that first the system learns from 6 months of past emails, and then we have, like, 8 test weeks where some things change, you know?
Speaker 2:  So for example, a port closes, a customer adds a new custom rule, new ships get added to the fleet. And then we compare, like, 4 different versions of our system.
Speaker 2:  So one is a simple calculator, the second one is a trained model, the third one is the model with context, and then the fourth one adds weekly retraining.
Speaker 1:  So let me make sure I understand. So you gen— did you synthetically generate the 1,400 emails?
Speaker 2:  Yes. So we had, like, I think we had, like, 10 emails that showed, like, the format and how exactly, like, these emails have to look, and then we generated based on this original data we generated those emails, yeah.
Speaker 1:  Okay. And then how did the subject matter expert help you?
Speaker 2:  I mean, first of all, he helped us in terms of actually, like, explaining what those emails mean. Yeah, because they always have, like, a very specific format with, like, abbreviations, and only once you know those abbreviations you can understand those emails and understand which information you need to extract for which fields, for example, of the calculator. So by explaining this to us, they helped.
Speaker 2:  And then, of course, also explaining how they would usually make a decision. So, I mean, of course, in general it's cost optimization, but then they also told us that there's, like, these examples, a port will be closed because there's some conflict going on, or certain customers have specific rules of which kind of ships they want to work with.
Speaker 2:  And these kind of, like, more, like, realistic business examples were also named by the subject matter experts.
Speaker 1:  Got it. Understood. Thank you.
Speaker 1:  Okay, so you have— it looks like the first one is just a deterministic system. The next one is you train a small model.
Speaker 1:  Did you take an existing model and fine-tune it?
Speaker 2:  Yeah.
Speaker 1:  Okay.
Speaker 2:  Yeah. I mean, Ammar, do you—
Ammar Idriz:  Yeah, so we tried—
Speaker 1:  Can you tell me about it?
Ammar Idriz:  Sure. So we tried a Qwen model 3B on my laptop, which almost, like, crashed my whole computer. And then we tried a 7B model on a cloud and trained it there.
Ammar Idriz:  Yeah.
Speaker 1:  Okay. And then the notebook is just a generic model with a memory harness, basically. Is that right?
Ammar Idriz:  Exactly. Yeah. Like context, yeah, context window.
Speaker 1:  Okay. And then when you're doing the weekly retraining, is it one of these two that's happening weekly, or is it a completely different?
Ammar Idriz:  So weekly training means is that whatever is in the notebook of the week, sort of in a context, and has institutionalized, meaning it has to, you know, it is now the environment has changed and this has no fixed fact or habit or something else, then we move it from context to weights. And that we do weekly. And then we also do replay to replay all, also all data, so we don't forget.
Speaker 1:  Okay. Great. Thank you.
Speaker 1:  Understood. Okay.
Speaker 1:  Let's move on.
Ammar Idriz:  Okay.
Ammar Idriz:  Antonio, you want to move on?
Speaker 2:  Yeah, sure. We can— yeah. So kind of this is now where we are, let's say, a bit stuck.
Speaker 2:  So as you— what you can see, we have these 6 changes over 8 weeks. And for every change we have 100 emails. 50 of those are related to the change, and 50 are just emails, like, normal emails.
Speaker 2:  So we can kind of understand how our model, or how our, yeah, reacts to that change. And what we can see is that about 60— oh yeah, the untrained model got, like, 21 correct, so not really anything usable.
Speaker 2:  No wonders there. But the trained model got to 60, about 60 per, yeah, 60%.
Speaker 2:  And then the notebook and the weekly retraining didn't really add anything, or they didn't improve the performance. That's a bit of our issue now, because the calculator also got to 60%, or roughly 60%.
Speaker 2:  So what basically our outcome right now is deterministically we also getting— we're getting to the same performance. Yeah.
Speaker 2:  So then also I think the limit, also to explain that quickly, we have some— so in the dataset we tried to also do it realistically, where we don't have every change, or when every operator change is not fully annotated. So there is, for some, there is just no wrong ship, just pick this one.
Speaker 2:  So there's no concrete reason we can learn, or the model can learn from, which, yeah, we included because I think that's what's going to happen in reality. Yeah, so the limit is 87, but we don't know how to get to these last, let's say, 27%.
Speaker 2:  And deterministically we, yeah, we got to 60. So yeah.
Speaker 1:  So when you— so there is a delta between the calculator and the, you know, best-case scenario. It's just that training it or giving a notebook didn't get you closer to the, you know, gold standard.
Speaker 2:  Yes.
Speaker 1:  Okay. So I would— first of all, you should separate out your dataset into a training and a test dataset so that you can, without, you know, messing up the actual eval, start to look into the data to see what the problem is. Then I would start looking into those cases where the calculator is missing and see what can you do to get those cases.
Speaker 1:  Why isn't the training not helping? How did you do the training?
Speaker 1:  Did you do any labeling of the data? Was it supervised?
Speaker 1:  How did you do it?
Ammar Idriz:  It was probably very— not very sophisticatedly done. I mean, I think one of the reasons is why it's not working is that during training, for some reason the model thinks, well, hey, the calculator already goes gets 60% done, so why not just copy the 60%, use the calculator as a result, and work from there. That's one reason it doesn't work.
Ammar Idriz:  And then the other reason why it doesn't work right now is that the calculator sort of also gets always the, I think, the cheapest ship.
Ammar Idriz:  And usually the cheapest ship is also the right ship. So there's nothing more the trained model can actually do than just pick whatever the calculator has already proposed, so.
Speaker 1:  But it seems like the cheapest ship is not the best one in that delta space, right?
Ammar Idriz:  There's some delta space, yeah, still, yeah, which I haven't tapped into yet. I don't know really the reason, but I have to look into, yeah.
Speaker 1:  That would be the thing to do, is go look into that and then figure out. I mean, at the very least, your notebook should be taking notes on those ones that are the difference and understanding the rules. So you have to figure out how to give it the rules so that it can take note of them and learn them.
Speaker 1:  Does it get any— does the system get any feedback at all? How would it know that it's hit one of the things that the calculator misses?
Ammar Idriz:  Yeah.
Ammar Idriz:  Usually that would be by the operator then overruling a decision or updating information on, for example, we prefer port 1 even though it's more expensive, but they have higher quality service or whatever. So it has to— it is by, like, overruling decisions.
Ammar Idriz:  Yeah.
Speaker 1:  Yeah. So again, separate out the training and test so that you can train on the training and then get a proper eval on the test when it's not actually seeing that data. Start to look even manually into the data that's in the delta and see what are the set of rules that, at the very basic level, you could put into the notebook and see if that makes it any better.
Ammar Idriz:  That makes sense.
Speaker 1:  You can try that doing that manually and see if you get any improvement. And then if you do, then you have a direction to go into.
Ammar Idriz:  Cool. Yeah. So my biggest question now is also, are we, like, moving in the right direction also for the final write-up?
Speaker 1:  Yeah, yeah.
Ammar Idriz:  And how do we demonstrate also this learning part?
Speaker 1:  Yeah. So you are in the right direction. This is very common, actually, with synthetic data, where sometimes the synthetic data isn't complicated enough to see the delta.
Speaker 1:  You're already seeing a delta, which is good. Sometimes you end up in a situation where the deterministic system is just doing just as well as the model.
Speaker 1:  One thing that you can then do is create a loop to make the data harder by picking up the examples and that delta we talked about and generating the improvements. So that's usually— hey, you can stay, we're wrapping up.
Speaker 1:  So you can actually take those examples, learn from them, and then have your data generator generate more and more of them to make the delta even bigger and bigger. That's one thing we can do.
Speaker 1:  And then the other is really start to look into the test scenarios in that delta to understand what the difference is. You might even train your model just on the delta because you're really trying to teach it the things that the calculator gets wrong.
Speaker 1:  So both on the training and the notebook, I would put all of my focus on that delta space. And at the very least, you should be able to explain in your final write-up what is in that, what makes those examples, that data in the delta part hard.
Speaker 1:  Maybe you do some clustering of it, maybe you do some analytics on it to explain why it's hard. And then is there any sign that you managed to get either through model training or through the memory improvement on that would be good.
Ammar Idriz:  Yeah. Cool.
Speaker 1:  Great.
Ammar Idriz:  All right. Thank you so much for the guidance.
Speaker 2:  One last question we wanted to ask. Is there a possibility that we sign up to present next Tuesday instead of Thursday?
Speaker 1:  Yeah. I'll send out the spreadsheet for people to sign up today so you can do that.
Speaker 2:  Ah, perfect. All right. Thank you.
Ammar Idriz:  Perfect. Cool. Thanks so much for the feedback.
Speaker 1:  Of course.
Ammar Idriz:  Looking forward to next week.
Speaker 1:  Yeah.
Speaker 2:  Thank you. Bye-bye.
Ammar Idriz:  Thank you. Bye-bye.
Speaker 2:  Bye.
