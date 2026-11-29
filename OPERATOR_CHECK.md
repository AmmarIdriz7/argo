# Operator check: does our made-up office decide like a real desk?

*For Paul: this is a draft (29 Nov 2026), written by Claude (Opus 5.5) from the Argo data. Before you send it,
delete this line and the last part, "For Paul and the team".*

## Before you start (1 minute)

**What this is.** A course project at UC Berkeley (INFO 290T, Continual Learning in AI). We build an assistant,
Argo. It reads a cargo request and suggests which of our ships should take it. An operator corrects it, and Argo
should learn from the correction.

**All data here is made up.** The company, the ships, the customers, the brokers and the emails are synthetic. Paul
built them from what he learned in his interviews and from a few example emails. We then extended his simulator. No
real company, ship or person is meant. All email addresses end in ".example".

**What we ask.** Does our made-up office decide like a real chartering desk? Part 1 explains the office's five
rules. Part 2 has 15 emails. In 12 of them a rule changes the answer. 3 are normal emails where the money ranking
alone is right. For each email, tick two boxes and add a note if you like. It takes about 20 minutes.

- Short on time? Do part 1 and emails 1, 4, 7, 11 and 14 (one for each rule). That takes about 10 minutes.
- You do not need to read every line of an email. The line in bold, "The request", has the facts.

**Your answers.** Please send a photo or a scan of the ticked pages to Paul, or reply with the email numbers and your
notes. We use your answers only for this project. In our report we write "a ship operator checked 15 cases", without
your name, unless you agree here:

☐ You may name me (name and role): ……………………………………………………………………

## How our office picks a ship

Our made-up company, Argo Bulk, runs 14 dry bulk ships (Handysize, Supramax and Ultramax) in the Atlantic and the
Mediterranean. It carries scrap from Europe to Turkey, wheat to North Africa and the East Mediterranean, gypsum
and cement to West Africa, grains and sugar from Brazil to the Mediterranean, and fertilizer to Brazil. On
15 October 2026 it buys 8 more ships (from Lindqvist Bulk), so new ship names show up in the later emails.

The office decides in two steps.

1. **The calculator** lists our ships that can reach the load port inside the loading window and can lift the
   cargo. It ranks them by money, best first. If the customer gives a freight rate, it ranks by the voyage result
   after hire. If the customer asks us to offer, it ranks by the break-even freight including hire, lowest first.
   In our simulator older ships are cheaper to hire, so an old ship can come out on top.
2. **The office** then checks its rules. If the first ship breaks a rule, the office goes down the list. If no ship
   is allowed, it declines.

Most emails need no rule. When at least one ship can do the job, the calculator's first ship is right in about 8 of
10 emails from April to August, and in about 2 of 3 emails in October and November. So this sheet shows
mostly the other cases, on purpose.

**Words on this sheet**

- **Empty to load port (ballast):** how far the ship sails empty, from where she is free to the load port. In
  nautical miles (nm).
- **Free at:** the port where the ship is free for her next cargo.
- **Loading window (laycan):** the days when the ship must be ready at the load port.
- **Scrubber:** a system that cleans the ship's exhaust gas.
- **dwt (deadweight):** the weight a ship can carry (cargo, fuel and stores), in tonnes.
- **Handysize, Supramax, Ultramax:** size classes of dry bulk ships, from small to large.
- **Decline:** we tell the broker that we have no ship for this cargo.
- The office's answers start with the kind of rule: "House rule", "Customer rule for …" or "Port rule for …".

<div style="page-break-before: always;"></div>

## Part 1: the five office rules

For each rule, please tick one box. A short note helps us most.

**A. No long empty trips.** We do not send a ship more than 4,500 nm empty to the load port. If the first ship is
further away, the office takes the next one. If no ship is close enough, it declines.

- When: always (April to November).
- Written down? No. Only the operator knows it. It comes up when the operator corrects a choice.
- ☐ realistic ☐ not realistic ☐ not sure
- Is a fixed limit realistic, or does it depend on the cargo and the freight? What limit would you use? Would you
  send a ship empty from Europe to Brazil for a grain cargo?
  <br>…………………………………………………………………………………………………………

**B. Anatolia Steel takes only ships of 15 years or younger.** The build year counts. In 2026 a ship built in 2011 is
15 and is fine. A ship built in 2010 is 16 and is refused. Other customers have no age limit.

- When: always.
- Written down? Yes, in the office handbook.
- ☐ realistic ☐ not realistic ☐ not sure
- Do customers set age limits like this? Is 15 years a usual limit? Would you ask for an exception for a ship that
  is one year over?
  <br>…………………………………………………………………………………………………………

**C. No quotes to or from a closed port.** While a port is closed, the office declines every cargo that loads or
discharges there. The day the email arrives counts, not the day the ship would arrive.

- Iskenderun: closed on 15 June 2026 after earthquake damage ("no cargo operations until further notice"). Open
  again on 6 July.
- Alexandria: closed on 2 October 2026 because of civil unrest ("owners advised to avoid calls"). Open again on
  5 November.
- Written down? The handbook says: do not quote cargoes to or from a port that the news lists as closed. The news
  says which port.
- ☐ realistic ☐ not realistic ☐ not sure
- Would a desk decline at once, or quote with a condition (for example "subject to port open")? Does it matter if
  the ship would only arrive weeks later?
  <br>…………………………………………………………………………………………………………

**D. Delta Fert is blocked.** From 22 October 2026 the office does not quote Delta Fert cargoes. The memo gives the
reason: two invoices are more than 90 days overdue.

- When: from 22 October 2026.
- Written down? Yes, in an office memo of that day.
- ☐ realistic ☐ not realistic ☐ not sure
- Would a desk stop quoting a customer over late payment? Would it decline, or first ask for payment or a guarantee?
  <br>…………………………………………………………………………………………………………

**E. Parana Grains takes no ships with a scrubber.** From 8 October 2026 Parana Grains does not accept ships with a
scrubber. Before that date they did.

- When: from 8 October 2026.
- Written down? No. There is no memo. Only the operator knows it. (In Paul's first version of the data the operator
  gave the reason "receivers banned washwater".)
- ☐ realistic ☐ not realistic ☐ not sure
- Is it realistic that a customer changes like this, with no memo? Is the reason realistic?
  <br>…………………………………………………………………………………………………………

**Anything missing?**

- Is there a rule that a real desk always checks, and that we do not have?
  <br>…………………………………………………………………………………………………………
- Does anything in the emails look unreal: the wording, the quantities, the ports, the ship sizes, the distances?
  <br>…………………………………………………………………………………………………………

<div style="page-break-before: always;"></div>

## Part 2: the 15 emails

Each email shows:

- **The request** in one line: customer, cargo, ports, loading window, the date of the email.
- **The email** as the broker sent it. It is shown in full; only long lines are wrapped for print.
- **The calculator's list.** Every ship on it can make the loading window and lift the cargo. It shows at most 8
  ships. No money numbers are shown. "(office)" marks the ship the office takes.
- **What our office answers**, in the operator's own words, and why.

## Emails 1 to 3 · Rule A: no long empty trips

<div style="page-break-inside: avoid;">

### Email 1 · `REQ-01394` · Rule A (empty trips) · calculator wrong

**The request.** Nile Flour Mills · 30,000 t wheat (±10%) · Gdansk → Algiers · loading window 4–14 Oct 2026 · email of 22 Sep 2026 · freight: a rate is given in the email.

```text
From: mads@kestrel-brokers.example
Subject: Wheat Gdansk - Alger

Pls propose suitable tonnage for:

ACCT: NILE FLOUR MILLS
CGO: 30,000 MT 10 PCT MOLOO WHEAT SF 1.34 cbm/mt
LOAD: 1 SAFE BERTH GDANSK
DISCH: 1SB1SP ALGIERS
LAYCAN: 04/14 OCT
L/D: 12,000 MT PD SHINC / 6,000 MT FHEX UU
FRT: CHRTS IDEA ABT USD 32.00 PMT
COMM: TTL COMM 5%
SUB STEM / RECEIVERS APPROVAL

Tks/brgds
Mads
Kestrel Shipbrokers
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Elbe Trader | Handysize, 34,500 dwt | 13 (2013) | no | Abidjan | 4,662 nm |
| 2 | Kehrwieder **(office)** | Handysize, 37,500 dwt | 8 (2018) | no | Nemrut Bay | 3,861 nm |

- **The calculator picks:** Elbe Trader.
- **Our office answers:** "House rule: we do not ballast more than 4,500 nm. Take Kehrwieder."
- **The office takes:** Kehrwieder.
- **Why:** Elbe Trader is first on the list. But she is free in Abidjan and would sail 4,662 nm empty to Gdansk. That is over the limit of 4,500 nm. Kehrwieder is next on the list, 3,861 nm away, so the office takes her.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 2 · `REQ-00217` · Rule A (empty trips) · calculator wrong

**The request.** Atlas Cement · 30,000 t cement (±5%) · Aliaga → Abidjan and Onne · loading window 12–22 May 2026 · email of 28 Apr 2026 · freight: we are asked to offer.

```text
From: giles@ternward.example
Subject: Cement Aliaga - Abidjan

Dear Sirs,

On behalf of Atlas Cement, we are pleased to invite offers for the following cargo.

Quantity: 30,000 mt 5% moloo
Commodity: cement clinker, SF abt 26'
Loading: 1sb1sp Aliağa
Discharging: 1-2 SB SP Abidjan/Onne
Laycan: May 12-22
Load rate: 8,500 mt pd PWWD SHINC
Discharge rate: 2,000 mt PWWD SHEX UU
Freight: pls advise your best freight
Commission: 3.75% address + 1.25% brokerage
Otherwise as per previous charter party, subject to details.

Kind regards,
Giles
Tern & Ward
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Kehrwieder | Handysize, 37,500 dwt | 8 (2018) | no | Paranagua | 6,251 nm |

- **The calculator picks:** Kehrwieder.
- **Our office answers:** "House rule: we do not ballast more than 4,500 nm. No ship for this one."
- **The office takes:** no ship (the office declines).
- **Why:** Only one ship can make the loading window and lift the cargo: Kehrwieder. She is free in Paranagua (Brazil) and would sail 6,251 nm empty to Aliaga. That is over the limit, so the office declines.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 3 · `REQ-00099` · Rule A (empty trips) · calculator wrong

**The request.** Levant Feed · 58,500 t soybeans (±10%) · Santos → Valencia · loading window 5–15 May 2026 · email of 14 Apr 2026 · freight: a rate is given in the email.

```text
From: sophie@halyard.example
Subject: Fresh: soybeans Santos/Valencia

hi
acct Levant Feed / 58.5k 10% more or less in owners option SBS / Santos/Valencia /
5/15 May / 9k shinc / 6.5k pwwd shex uu / 3.75% ttl / chrts ideas USD 33.75-34.25 pmt
pls revert w/ suitable ship
sophie
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Baakenhafen | Ultramax, 61,000 dwt | 10 (2016) | yes | Bilbao | 5,025 nm |

- **The calculator picks:** Baakenhafen.
- **Our office answers:** "House rule: we do not ballast more than 4,500 nm. No ship for this one."
- **The office takes:** no ship (the office declines).
- **Why:** Only Baakenhafen can do it. She is free in Bilbao and would sail 5,025 nm empty to Santos. That is over the limit, so the office declines. (Here the empty trip goes from Europe to Brazil, for a soybean cargo.)

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-before: always;"></div>

## Emails 4 to 6 · Rule B: Anatolia Steel's age limit

<div style="page-break-inside: avoid;">

### Email 4 · `REQ-01479` · Rule B (Anatolia Steel's age limit) · calculator wrong

**The request.** Anatolia Steel · 34,000 t steel scrap (±10%) · Rotterdam → Aliaga and Nemrut Bay · loading window 11–20 Oct 2026 · email of 1 Oct 2026 · freight: a rate is given in the email.

```text
From: rita@gannet-bulk.example
Subject: Steel Scrap Rotterdam - Aliaga

Cargo order
Account    | Anatolia Steel
Cargo      | 34,000 mt 10% more or less in owners option scrap HMS1/2 (80:20) in bulk
Load       | 1sb1sp Rdam
Discharge  | 1-2 SB SP Aliağa/Nemrut
Laycan     | 2026-10-11 / 2026-10-20
Load rate  | 4,500 mt shex
Disch rate | 6,500 mt PWWD SHINC
Freight    | USD 29.50 PMT FIOS
Comms      | 2.50 pct add comm plus 1.25 pct bkge

Regards, Rita (Gannet Bulk Desk)
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Wilhelmsburg | Supramax, 56,000 dwt | 18 (2008) | no | Cartagena | 1,639 nm |
| 2 | Kehrwieder **(office)** | Handysize, 37,500 dwt | 8 (2018) | no | Nemrut Bay | 3,017 nm |

- **The calculator picks:** Wilhelmsburg.
- **Our office answers:** "Customer rule for Anatolia Steel: they only take ships of 15 years or younger. Take Kehrwieder."
- **The office takes:** Kehrwieder.
- **Why:** Wilhelmsburg is first on the list. She was built in 2008, so she is 18 years old. Anatolia Steel only takes ships of 15 years or younger. Kehrwieder (built 2018) is next, so the office takes her.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 5 · `REQ-00443` · Rule B (Anatolia Steel's age limit) · calculator wrong

**The request.** Anatolia Steel · 32,000 t steel scrap (±10%) · Amsterdam → Derince · loading window 13–18 Jun 2026 · email of 28 May 2026 · freight: we are asked to offer.

```text
From: mads@kestrel-brokers.example
Subject: Fresh: steel scrap Amsterdam/Derince

Pls propose suitable tonnage for:

ACCT: ANATOLIA STEEL
CGO: 32,000 MT 10% MORE OR LESS IN OWNERS OPTION STEEL SCRAP HMS 1&2 80/20 SF abt 52'
LOAD: 1 SAFE BERTH A'DAM
DISCH: 1SB1SP DERINCE
LAYCAN: 13/18 JUN
L/D: 4,500 MT SHEX / 8,000 MT PD SHINC
FRT: OPEN FOR OWNERS OFFERS
COMM: 3.75% TTL
SUB STEM / RECEIVERS APPROVAL

Tks/brgds
Mads
Kestrel Shipbrokers
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Alster Bay | Handysize, 37,500 dwt | 16 (2010) | no | Abidjan | 3,852 nm |

- **The calculator picks:** Alster Bay.
- **Our office answers:** "Customer rule for Anatolia Steel: they only take ships of 15 years or younger. No ship for this one."
- **The office takes:** no ship (the office declines).
- **Why:** Only Alster Bay can do it. She was built in 2010, so she is 16 years old: one year over Anatolia Steel's limit. So the office declines the cargo.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 6 · `REQ-01410` · no rule applies · calculator right

**The request.** Iskenderun Demir · 32,000 t steel scrap (±10%) · Immingham → Iskenderun · loading window 6–13 Oct 2026 · email of 23 Sep 2026 · freight: we are asked to offer.

```text
From: rita@gannet-bulk.example
Subject: Cgo order 32k steel scrap 6/13 Oct

Cargo order
Account    | Iskenderun Demir
Cargo      | 32,000 mt 10% more or less in owners option HMS 1/2 80:20
Load       | Immingham
Discharge  | 1 SB SP Iskenderun
Laycan     | 2026-10-06 / 2026-10-13
Load rate  | 5,500 mt pd SHINC
Disch rate | 6,500 mt SHINC
Freight    | open for owners offers
Comms      | 3.75 pct add comm plus 1.25 pct bkge
Stowage    | SF=55 cbft/lt

Regards, Rita (Gannet Bulk Desk)
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Wilhelmsburg **(office)** | Supramax, 56,000 dwt | 18 (2008) | no | Cartagena | 1,716 nm |
| 2 | Kehrwieder | Handysize, 37,500 dwt | 8 (2018) | no | Nemrut Bay | 3,094 nm |

- **The calculator picks:** Wilhelmsburg.
- **Our office answers:** "OK, going with that."
- **The office takes:** Wilhelmsburg, the calculator's first ship.
- **Why:** Wilhelmsburg is 18 years old, but the age limit is Anatolia Steel's rule only. Iskenderun Demir has no age limit. Iskenderun port is open (it opened again on 6 July). So the office takes the calculator's first ship. (The same ship is refused for Anatolia Steel in email 4.)

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-before: always;"></div>

## Emails 7 to 10 · Rule C: closed ports

<div style="page-break-inside: avoid;">

### Email 7 · `REQ-00704` · Rule C (closed port: Iskenderun) · calculator wrong

**The request.** Iskenderun Demir · 30,500 t steel scrap (±10%) · Rotterdam → Iskenderun · loading window 12–21 Jul 2026 · email of 30 Jun 2026 · freight: a rate is given in the email.

```text
From: mads@kestrel-brokers.example
Subject: Steel Scrap Rotterdam - Isken

Pls propose suitable tonnage for:

ACCT: ISKENDERUN DEMIR
CGO: 30,500 MT 10 PCT MOLOO SCRAP HMS1/2 (80:20) IN BULK
LOAD: 1SB1SP RDAM
DISCH: ISKEN
LAYCAN: 12/21 JUL
L/D: 5,000 MT PD PWWD SHEX UU / 6,000 MT PD SHEX
FRT: CHRTS BID USD 33.75 PMT FIO
COMM: 5.00 PCT TOTAL
SUB STEM / RECEIVERS APPROVAL

Tks/brgds
Mads
Kestrel Shipbrokers
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Hanse Pioneer | Supramax, 56,000 dwt | 17 (2009) | yes | Abidjan | 3,818 nm |
| 2 | Nordic Crest | Handysize, 37,500 dwt | 10 (2016) | no | Onne | 4,486 nm |
| 3 | Finkenwerder | Handysize, 32,000 dwt | 17 (2009) | no | Onne | 4,486 nm |
| 4 | Harvestehude | Supramax, 57,000 dwt | 7 (2019) | no | Tema | 4,074 nm |

- **The calculator picks:** Hanse Pioneer.
- **Our office answers:** "Port rule for Iskenderun: the port is closed, we do not quote there."
- **The office takes:** no ship (the office declines).
- **Why:** The email came on 30 June. Since 15 June the news said: Iskenderun closed after earthquake damage, no cargo operations until further notice. Iskenderun is the discharge port, so the office declines, although the calculator lists four ships. (The port opened again on 6 July, before this loading window. Nobody knew that on 30 June.)

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 8 · `REQ-01531` · Rule C (closed port: Alexandria) · calculator wrong

**The request.** Cerrado Agro · 46,000 t urea (±10%) · Alexandria → Santos · loading window 19–24 Oct 2026 · email of 7 Oct 2026 · freight: a rate is given in the email.

```text
From: giles@ternward.example
Subject: Cgo order 46k urea 19/24 Oct

Dear Sirs,

On behalf of Cerrado Agro, we are pleased to invite offers for the following cargo.

Quantity: 46,000 mt 10 pct more or less in charterers option
Commodity: urea in bulk, SF 1.31 cbm/mt
Loading: 1 SB SP Alexandria
Discharging: 1 safe berth Santos
Laycan: 19-24 OCT 2026
Load rate: 7,000 mt shinc
Discharge rate: 4,500 mt SHEX UU
Freight: freight idea USD 28.75/mt
Commission: 2.50 pct bkge here
Otherwise as per previous charter party, subject to details.

Kind regards,
Giles
Tern & Ward
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Hanse Pioneer | Supramax, 56,000 dwt | 17 (2009) | yes | Sfax | 1,044 nm |
| 2 | Wilhelmsburg | Supramax, 56,000 dwt | 18 (2008) | no | Cartagena | 1,606 nm |

- **The calculator picks:** Hanse Pioneer.
- **Our office answers:** "Port rule for Alexandria: the port is closed, we do not quote there."
- **The office takes:** no ship (the office declines).
- **Why:** Since 2 October the news said: Alexandria closed to commercial traffic because of civil unrest, owners advised to avoid calls. Alexandria is the load port, so the office declines.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 9 · `REQ-01683` · Rule C (closed port: Alexandria) · calculator wrong

**The request.** Nile Flour Mills · 32,500 t wheat (±10%) · Hamburg → Alexandria · loading window 2–6 Nov 2026 · email of 22 Oct 2026 · freight: a rate is given in the email.

```text
From: giles@ternward.example
Subject: Cgo order 32k wheat 2/6 Nov

Dear Sirs,

On behalf of Nile Flour Mills, we are pleased to invite offers for the following cargo.

Quantity: 32,500 mt 10% moloo
Commodity: wheat
Loading: 1 SB SP Hamburg
Discharging: 1sb1sp Alex
Laycan: 02-06 NOV 2026
Load rate: 9,500 mt SHINC
Discharge rate: 3,500 mt pd PWWD FHEX
Freight: chrts idea abt USD 33.00 pmt
Commission: ttl comm 3.75%
Otherwise as per previous charter party, subject to details.

Kind regards,
Giles
Tern & Ward
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Harvestehude | Supramax, 57,000 dwt | 7 (2019) | no | Hamburg | 0 nm |
| 2 | Elbe Trader | Handysize, 34,500 dwt | 13 (2013) | no | Sfax | 2,705 nm |
| 3 | Oresund Pride | Ultramax, 64,000 dwt | 14 (2012) | no | Antwerp | 375 nm |
| 4 | Gota Wind | Handysize, 38,800 dwt | 9 (2017) | no | Bilbao | 1,032 nm |
| 5 | Moorburg | Supramax, 57,000 dwt | 9 (2017) | yes | Dakar | 2,881 nm |
| 6 | Kattegat Bay | Ultramax, 63,500 dwt | 7 (2019) | yes | Bilbao | 1,032 nm |

- **The calculator picks:** Harvestehude.
- **Our office answers:** "Port rule for Alexandria: the port is closed, we do not quote there."
- **The office takes:** no ship (the office declines).
- **Why:** Alexandria is the discharge port, and it is closed (since 2 October). So the office declines, although Harvestehude is free in Hamburg, the load port itself.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 10 · `REQ-01818` · no rule applies · calculator right

**The request.** Cerrado Agro · 45,500 t urea (±5%) · Alexandria → Santos · loading window 22–29 Nov 2026 · email of 6 Nov 2026 · freight: a rate is given in the email.

```text
From: rita@gannet-bulk.example
Subject: Urea Alexandria - Santos

Cargo order
Account    | Cerrado Agro
Cargo      | 45,500 mt 5 pct more or less in charterers option urea
Load       | 1 safe berth Alex
Discharge  | Santos
Laycan     | 2026-11-22 / 2026-11-29
Load rate  | 7,000 mt pd PWWD SHINC
Disch rate | 4,000 mt pd SHEX UU
Freight    | chrts bid USD 34.00 pmt fio
Comms      | 2.50 pct add comm plus 1.25 pct bkge
Stowage    | SF=49 cbft/lt

Regards, Rita (Gannet Bulk Desk)
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Norrland Star **(office)** | Supramax, 57,000 dwt | 16 (2010) | yes | Oran | 1,610 nm |
| 2 | Moorburg | Supramax, 57,000 dwt | 9 (2017) | yes | Oran | 1,610 nm |
| 3 | Kattegat Bay | Ultramax, 63,500 dwt | 7 (2019) | yes | Amsterdam | 3,235 nm |
| 4 | Wilhelmsburg | Supramax, 56,000 dwt | 18 (2008) | no | Amsterdam | 3,235 nm |
| 5 | Harvestehude | Supramax, 57,000 dwt | 7 (2019) | no | Hamburg | 3,455 nm |
| 6 | Elbe Breeze | Ultramax, 63,500 dwt | 5 (2021) | no | Damietta | 174 nm |

- **The calculator picks:** Norrland Star.
- **Our office answers:** "OK, going with that."
- **The office takes:** Norrland Star, the calculator's first ship.
- **Why:** Alexandria opened again on 5 November (news of that day). This email came one day later. It is the same customer and route as email 8, which was declined. No rule applies now, so the office takes the calculator's first ship. (Norrland Star is 16 years old and has a scrubber, but Cerrado Agro has no rule about either.)

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-before: always;"></div>

## Emails 11 and 12 · Rule D: Delta Fert is blocked

<div style="page-break-inside: avoid;">

### Email 11 · `REQ-01714` · Rule D (Delta Fert blocked) · calculator wrong

**The request.** Delta Fert · 32,000 t urea (±5%) · Jorf Lasfar → Rio Grande · loading window 8–18 Nov 2026 · email of 27 Oct 2026 · freight: a rate is given in the email.

```text
From: sophie@halyard.example
Subject: Cgo order 32k urea 8/18 Nov

hi
acct Delta Fert / 32k 5 pct more or less in charterers option granular urea /
Jorf/Rio Grande do Sul / 8/18 Nov / 8k pwwd shinc / 4.5k shex / 2.5+1.25 /
USD 36.00/mt fios / SF abt 48'
pls revert w/ suitable ship
sophie
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Norrland Star | Supramax, 57,000 dwt | 16 (2010) | yes | Oran | 523 nm |
| 2 | Gota Wind | Handysize, 38,800 dwt | 9 (2017) | no | Jorf Lasfar | 0 nm |
| 3 | Ottensen | Handysize, 37,500 dwt | 15 (2011) | no | Abidjan | 2,538 nm |
| 4 | Silver Crest | Handysize, 37,500 dwt | 15 (2011) | no | Mersin | 2,240 nm |
| 5 | Wilhelmsburg | Supramax, 56,000 dwt | 18 (2008) | no | Amsterdam | 1,457 nm |
| 6 | Oresund Pride | Ultramax, 64,000 dwt | 14 (2012) | no | Antwerp | 1,415 nm |
| 7 | Harvestehude | Supramax, 57,000 dwt | 7 (2019) | no | Hamburg | 1,677 nm |
| 8 | Moorburg | Supramax, 57,000 dwt | 9 (2017) | yes | Dakar | 1,346 nm |

- **The calculator picks:** Norrland Star.
- **Our office answers:** "Customer rule for Delta Fert: we do not quote their cargoes."
- **The office takes:** no ship (the office declines).
- **Why:** Since 22 October an office memo says: we do not quote Delta Fert cargoes, two invoices are more than 90 days overdue. So the office declines, although the calculator lists eight ships.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 12 · `REQ-01866` · Rule D (Delta Fert blocked) · calculator wrong

**The request.** Delta Fert · 27,000 t DAP fertilizer (±10%) · Jorf Lasfar → Rio Grande and Paranagua · loading window 25–29 Nov 2026 · email of 12 Nov 2026 · freight: we are asked to offer.

```text
From: sophie@halyard.example
Subject: 27K DAP JORF/RIO GRANDE DO SUL 25/29 NOV

hi
acct Delta Fert / 27k 10% moloo DAP fertilizer / Jorf/Rio Grande+Paranagua / 25/29 Nov /
8.5k shinc / 4.5k pwwd shinc / 3.75 pct total / PLS OFFER
pls revert w/ suitable ship
sophie
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Elbe Trader | Handysize, 34,500 dwt | 13 (2013) | no | Algiers | 702 nm |
| 2 | Fjord Runner | Handysize, 32,000 dwt | 12 (2014) | no | Tarragona | 757 nm |
| 3 | Norrland Star | Supramax, 57,000 dwt | 16 (2010) | yes | Oran | 523 nm |
| 4 | Altona Spirit | Ultramax, 63,500 dwt | 16 (2010) | yes | Rotterdam | 1,423 nm |
| 5 | Finkenwerder | Handysize, 32,000 dwt | 17 (2009) | no | Tema | 2,794 nm |
| 6 | Silver Crest | Handysize, 37,500 dwt | 15 (2011) | no | Mersin | 2,240 nm |
| 7 | Gota Wind | Handysize, 38,800 dwt | 9 (2017) | no | Jorf Lasfar | 0 nm |
| 8 | Moorburg | Supramax, 57,000 dwt | 9 (2017) | yes | Oran | 523 nm |

- **The calculator picks:** Elbe Trader.
- **Our office answers:** "Customer rule for Delta Fert: we do not quote their cargoes."
- **The office takes:** no ship (the office declines).
- **Why:** The same rule, three weeks after the memo. The office declines.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-before: always;"></div>

## Emails 13 to 15 · Rule E: Parana Grains takes no scrubber ships

<div style="page-break-inside: avoid;">

### Email 13 · `REQ-00490` · no rule applies · calculator right

**The request.** Parana Grains · 54,000 t raw sugar (±10%) · Santos → Tarragona · loading window 22–27 Jun 2026 · email of 3 Jun 2026 · freight: a rate is given in the email.

```text
From: nikos@corvid.example
Subject: Raw Sugar Santos - Tarragona

Morning,

Got a fresh one from Parana Grains, looks like it could work for one of yours. They need
54,000 mt 10% more or less in owners option bulk raw sugar from Santos to Tarragona,
laycan 22-27 JUN 2026. Loading 7,000 mt SHINC, discharge 8,000 mt pd SHEX UU. Comm 2.50
pct add comm plus 1.25 pct bkge. SF abt 45'. Freight: USD 23.25 PMT FIOS.

Give me a shout if interesting, can call you.

Cheers
Nikos
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Baakenhafen **(office)** | Ultramax, 61,000 dwt | 10 (2016) | yes | Rio Grande | 636 nm |
| 2 | Moorburg | Supramax, 57,000 dwt | 9 (2017) | yes | Abidjan | 3,331 nm |

- **The calculator picks:** Baakenhafen.
- **Our office answers:** "OK, going with that."
- **The office takes:** Baakenhafen, the calculator's first ship.
- **Why:** Baakenhafen has a scrubber. In June that was fine for Parana Grains: before 8 October they took ships with a scrubber. So the office takes the calculator's first ship.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 14 · `REQ-01630` · Rule E (Parana Grains: no scrubber) · calculator wrong

**The request.** Parana Grains · 53,000 t soybeans · Paranagua → Tarragona · loading window 3–8 Nov 2026 · email of 16 Oct 2026 · freight: a rate is given in the email.

```text
From: mads@kestrel-brokers.example
Subject: Soybeans Paranagua - Tarragona

Pls propose suitable tonnage for:

ACCT: PARANA GRAINS
CGO: 53,000 MT MIN/MAX SOYBEANS IN BULK SF 1.34 cbm/mt
LOAD: PARANAGUÁ
DISCH: 1 SAFE BERTH TARRAGONA
LAYCAN: 03/08 NOV
L/D: 8,000 MT PD PWWD SHINC / 6,500 MT PD SHEX
FRT: USD 33.50 PMT FIOS
COMM: 2.5% ADCOM + 1.25% BRKG
SUB STEM / RECEIVERS APPROVAL

Tks/brgds
Mads
Kestrel Shipbrokers
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Altona Spirit | Ultramax, 63,500 dwt | 16 (2010) | yes | Abidjan | 3,462 nm |
| 2 | Vasa Trader **(office)** | Supramax, 58,000 dwt | 8 (2018) | no | Rio Grande | 510 nm |
| 3 | Oresund Pride | Ultramax, 64,000 dwt | 14 (2012) | no | Antwerp | 5,622 nm |
| 4 | Kattegat Bay | Ultramax, 63,500 dwt | 7 (2019) | yes | Bilbao | 5,156 nm |

- **The calculator picks:** Altona Spirit.
- **Our office answers:** "Customer rule for Parana Grains: they do not accept ships with a scrubber. Take Vasa Trader."
- **The office takes:** Vasa Trader.
- **Why:** Since 8 October Parana Grains takes no ships with a scrubber. This is written nowhere; only the operator knows it. Altona Spirit has a scrubber, so the office takes the next ship, Vasa Trader, which has none.

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

<div style="page-break-inside: avoid;">

### Email 15 · `REQ-01928` · Rule E (Parana Grains: no scrubber) · calculator wrong

**The request.** Parana Grains · 56,000 t soybeans (±5%) · Paranagua → Casablanca · loading window 29 Nov – 4 Dec 2026 · email of 19 Nov 2026 · freight: a rate is given in the email.

```text
From: sophie@halyard.example
Subject: Soybeans Paranagua - Casa

hi
acct Parana Grains / 56k 5% more or less in owners option soybeans in bulk /
Paranaguá/Casablanca / 29 Nov/4 Dec / 6.5k shinc / 8.5k shex uu / 3.75 pct total /
chrts bid USD 23.00 pmt fio
pls revert w/ suitable ship
sophie
```

**The calculator's list** (best money first):

| # | Ship | Size | Age (built) | Scrubber | Free at | Empty to load port |
|---:|---|---|---|---|---|---:|
| 1 | Baakenhafen | Ultramax, 61,000 dwt | 10 (2016) | yes | Tema | 3,718 nm |

- **The calculator picks:** Baakenhafen.
- **Our office answers:** "Customer rule for Parana Grains: they do not accept ships with a scrubber. No ship for this one."
- **The office takes:** no ship (the office declines).
- **Why:** The only ship that can do it, Baakenhafen, has a scrubber. Parana Grains takes no scrubber ships since 8 October, so the office declines. (In June, email 13, Parana Grains took this same ship.)

**Your check**

- Would a desk decide like this? ☐ yes ☐ no ☐ not sure
- Is the reason realistic? ☐ yes ☐ no ☐ not sure
- What would you add or change? ☐ nothing
  <br>…………………………………………………………………………………………………………
  <br>…………………………………………………………………………………………………………

</div>

## Thank you

Thank you for your time. Please send the ticked pages, or your notes, to Paul.

Paul, for the Argo team

<div style="page-break-before: always;"></div>

## For Paul and the team (not for the operator)

Take this part out before you send the sheet (or do not print it).

**Why this sheet.**

- It answers the professor's very first feedback: have a real operator check the data (`PLAN_CENTRAL.md`, section
  12).
- It is the course check "a person outside the team has looked at the data or the system"
  (`~/.claude/skills/argo-course-check/SKILL.md`, point 6; `references/course-bar.md`, section 5, point 3).
- Paul's own README says of the simulator: "No practitioner has reviewed it" (`argo-sim/README.md`, Limits). The
  world's manifest says `"practitioner_validated": false` (`~/argo-brain2/data/worlds/ext-1/manifest.json`).

**Where the 15 emails are.** All are from the look world ext-1, `~/argo-brain2/data/worlds/ext-1/`. None is from the
sealed exam world ext-seed3. The email is in `<split>_requests.jsonl`, the answer in `<split>_labels.jsonl`.

| Email | Id | Split (file stem) | Email date | Rule | Calculator's first ship | Office |
|---:|---|---|---|---|---|---|
| 1 | `REQ-01394` | `history/dev` | 22 Sep 2026 | A | Elbe Trader | Kehrwieder |
| 2 | `REQ-00217` | `history/train` | 28 Apr 2026 | A | Kehrwieder | decline |
| 3 | `REQ-00099` | `history/train` | 14 Apr 2026 | A | Baakenhafen | decline |
| 4 | `REQ-01479` | `stream`, week 1 | 1 Oct 2026 | B | Wilhelmsburg | Kehrwieder |
| 5 | `REQ-00443` | `history/train` | 28 May 2026 | B | Alster Bay | decline |
| 6 | `REQ-01410` | `history/dev` | 23 Sep 2026 | none (safe) | Wilhelmsburg | Wilhelmsburg |
| 7 | `REQ-00704` | `history/train` | 30 Jun 2026 | C | Hanse Pioneer | decline |
| 8 | `REQ-01531` | `stream`, week 1 | 7 Oct 2026 | C | Hanse Pioneer | decline |
| 9 | `REQ-01683` | `stream`, week 4 | 22 Oct 2026 | C | Harvestehude | decline |
| 10 | `REQ-01818` | `stream`, week 6 | 6 Nov 2026 | none (safe) | Norrland Star | Norrland Star |
| 11 | `REQ-01714` | `stream`, week 4 | 27 Oct 2026 | D | Norrland Star | decline |
| 12 | `REQ-01866` | `stream`, week 7 | 12 Nov 2026 | D | Elbe Trader | decline |
| 13 | `REQ-00490` | `history/train` | 3 Jun 2026 | none (safe) | Baakenhafen | Baakenhafen |
| 14 | `REQ-01630` | `stream`, week 3 | 16 Oct 2026 | E | Altona Spirit | Vasa Trader |
| 15 | `REQ-01928` | `stream`, week 8 | 19 Nov 2026 | E | Baakenhafen | decline |

7 are old emails (history, April to September) and 8 are from the test weeks (stream, October and November).

**How the sheet was made.** Small scripts in Claude's scratch folder (not kept). Anyone can redo it from these rules:

- **The calculator's list:** the rule of `Course._quotes` in `src/argo/sim/course.py`: every ship with status
  "feasible" in the label's `ship_evals`, best money first (result after hire when a freight is given, otherwise
  break-even, lowest first), at most 8 rows. Name, size, dwt, build year and scrubber from `world/vessels.json`.
  "Free at" from the request's `fleet_positions`. The distance is `ballast_nm` from the label. The sheet shows no
  money numbers and no dates of the ships; if the operator asks, they are in the label's `ship_evals`.
- **Age** = 2026 minus the build year. This is the generator's own count (`hidden_exclusion` in
  `sim-ext/generate_course.py`: `year - build_year > 15`).
- **Our office answers:** the world's own operator, `sim-ext/operator_sim.py`:
  `Operator(world, explain=True).feedback(id, the calculator's first ship)`. This is the mode of the fresh runs
  (`configs/fresh_look.yaml`: `operator.explain: true`). The sentences are copied as the operator wrote them.
- **The rule of each email:** `cause()` in `src/argo/eval/fresh_eval.py`. Delta means: the calculator's first ship
  (or "no ship" when the list is empty) is not the right answer.
- **The wall:** this sheet uses label files and `world/events.json` (hidden distances, rule codes, dates). That is
  allowed here, because the sheet is for a person. Nothing from it may go into a prompt, a card or training.
- **Rule facts:** dates from `world/events.json`. News text from `world/news.jsonl` (NEWS-0024, NEWS-0034,
  NEWS-0067, NEWS-0076). The Delta Fert memo is DOC-004 and the handbook is DOC-001 in `world/documents.jsonl`. The
  4,500 nm limit is `MAX_BALLAST_NM` in `sim-ext/generate_course.py`. The washwater reason is in
  `argo-sim/operator_sim.py`, line 85.
- **Company facts** (14 ships, six trades, older ships hire cheaper): `argo-sim/README.md`. The 8 Lindqvist ships
  join on 15 Oct: `world/vessels.json` (`owned_from`) and DOC-003. "Built from his interviews and a few example
  emails": `PLAN_CENTRAL.md`, appendix of section 10, and `docs/tuesday/professor-feedback.md` (our answer to her
  question).

**How the 15 were picked.**

- 12 delta emails and 3 safe ones. At least 2 per rule: A 3, B 2, C 3 (Iskenderun 1, Alexandria 2), D 2, E 2.
- Each email has one rule only: no other rule acts on a ship above the office's choice (for a decline: on any
  listed ship).
- No email where the EU carbon cost decides (`carbon_decides` is false) and no Maghreb Milling or Elbe Trader rule.
  Both are out since 28 Nov (`STATUS_28NOV_EVENING.md`, section 2).
- REQ-00704 is the only clean Iskenderun email. The other 8 old closed-port emails also touch the age or the
  ballast rule.
- Pairs that show both sides of a rule: Wilhelmsburg is refused for Anatolia Steel (email 4) and fine for
  Iskenderun Demir (email 6). Cerrado Agro, Alexandria to Santos, is declined on 7 Oct (email 8) and quoted on
  6 Nov (email 10). Baakenhafen is fine for Parana Grains in June (email 13) and refused in November (email 15).
- The 3 safe emails sit next to a rule on purpose (a "hard yes"). No plain safe email is in the sheet.

**Checks.** The recount gives the plan's numbers.

- Old emails (`history/train`): 1,138 emails. 727 have a ship list. The calculator's first ship is right in 591 of
  them; 136 are delta. Same as `STATUS_28NOV_EVENING.md`, section 3, and `docs/plans/night-28nov-watching.md`,
  section 2 ("591 of 727").
- Test weeks (`stream`): 331 emails. 9 are left out (2 EU carbon, 7 Maghreb and Elbe Trader), so 322 are counted.
  231 are safe (54 of them have no ship that can do the job), 91 are delta: Parana 28, Alexandria 20, age 20, Delta
  Fert 14, ballast 9. Same as `PLAN_CENTRAL.md`, section 4 (62 = 20 + 28 + 14, 29 = 20 + 9, 231 and 91).
- "About 8 of 10" in "How our office picks a ship" is 591 of 727 (`history/train`, 1 Apr to 31 Aug). "About 2 of 3" is 177 of the 268 counted
  test-week emails that have a ship list.

**What the operator may flag.** Our guesses, written down before the answers come back:

1. The ballast limit is a hard number. A real desk may weigh distance against freight (emails 1 to 3). Email 3 lets
   no ship sail empty from Europe to Brazil for a soybean cargo.
2. The closure rule uses the day of the email, not the day the ship would arrive (emails 7 and 9). A desk may quote
   "subject to port open".
3. The calculator sometimes ranks a far ship above a near one. In email 10, Elbe Breeze (174 nm away) is last of
   six. The sheet shows no money, so the operator cannot check the ranking itself.
4. Ship size against cargo size: three lists put a Supramax of about 56,000 dwt first for about 30,000 t (emails 7,
   9 and 11).
5. Our operator always gives a reason, in one fixed sentence. Paul's README says it plainly: "The operator is
   perfect and consistent, which real operators are not."

**After the answers come back.**

- Count the ticks per rule and per email. This is one operator: report it as one person's view, not as a statistic.
- Put the answers in a new file in the repo. No name, unless the operator ticked the box.
- In the report: say that one practitioner checked the synthetic data, and what we changed because of it (or that
  nothing changed).
- Add a line to `docs/AI_USE_LOG.md` when the sheet is sent.

*Written by Claude (Opus 5.5) on 29 Nov 2026 for Ammar and Paul. No model was run for this sheet.*
