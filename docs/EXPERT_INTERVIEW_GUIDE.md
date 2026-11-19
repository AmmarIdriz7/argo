# Expert interview guide

For Paul. 30 to 45 minutes with someone who assigns ships to cargo or works next to people who do.

**Before you start.** Say what it is for: a university course project on AI assistants that keep learning from corrections. Nothing they say is published with their name unless they agree. Ask if you may record. If not, take notes.

**If you only have 15 minutes,** ask the questions marked ★.

## 1. The decision

1. ★ Walk me through the last time a cargo request came in. What did you look at, in what order, to decide which ship takes it?
2. How does a request reach you: email, chat, phone? Could you show or describe a typical one? How much shorthand is in it?
3. How many ships do you usually have to choose between for one request? How many are serious options?
4. How many requests a day? How many end with one of your ships taking the cargo?
5. ★ What makes a ship plainly wrong for a cargo? What makes one ship better than another when both could do it?

## 2. What is not written down

6. ★ What do you know about customers, ports or ships that is in no system or document? Two or three concrete examples.
7. Which customers have requirements on the ship: age, cranes, flag, a specific ship they will not take? How did you learn each one?
8. Are there ships you would rather not send somewhere, or keep in a certain region? Why?
9. If a new colleague started tomorrow, what would they get wrong in the first month?

## 3. How it changes

10. ★ What changed in the last year that altered which ship you pick? Think of ports closing, new ships, fuel or emissions costs, a customer you stopped working with.
11. When something like that changes, how do you find out? How long until everyone decides accordingly?
12. Has an old rule ever stayed in people's heads after it stopped being true?

## 4. Corrections

13. ★ If an assistant suggested a ship and you disagreed, what would you type as the reason? Give me the actual words for two cases.
14. How often would you bother to give a reason at all?
15. Which mistakes would be merely annoying, and which would make you stop using it?

## 5. Numbers we need

Rough ranges are enough.

16. Fleet size and mix of ship sizes at a company like yours
17. Typical loading window length, and how far ahead requests arrive
18. How far empty would you sail for a cargo before it stops being worth it?
19. Fuel per day for an older and a newer ship of the same size. Has emissions cost changed which one you pick?
20. What does a wrong pick cost, in days or in money?

## 6. Check our simulator

Show five to twenty generated requests with their candidate ships (Paul prints them from the simulator once A5 is done).

21. ★ For each: which ship would you pick, and why?
22. Does anything look unrealistic: the routes, the quantities, the wording, the candidates?

## 7. If data is possible

Ask whether any of these could be shared in anonymised form. Even five examples help.

- A few cargo request emails
- A position list: ships with where and when they are next free
- A handful of past decisions: request, ships considered, ship chosen, reason if recorded

## Afterwards

Within a day, write up: answers per question, the three most surprising things, and a list of changes to `configs/world.yaml`. Put notes in `data/expert/` (not committed) and the config changes in a PR.
