# Great Jimmy

The running story inside Jimmy Castaway: an original plot in twelve chapters, one per real day, each about one to two minutes long. British humour, British references. Real people are never named. The code is the "running story" block in `screensaver/jimmy-castaway.html`.

## Characters

| Who | What they are like | Seen in |
| --- | --- | --- |
| Jimmy | Wants to be left alone. Offers everyone tea. Talks himself into running a country | All |
| Pinch the crab | Says nothing, wins everything. Wears a bowler hat and blue rosette once elected | All |
| Brenda | Planning Enforcement, Lower Wetting Borough Council. By the book, slowly on Jimmy's side. Blonde, hi-vis top, navy shorts | 2, 6, 10, 12 |
| Giles | Knows a chap in government. Pink shirt, cream shorts, very smooth | 7, 10 |

## Chapters

| # | Title | What happens | What stays on the island afterwards | Where the jokes come from |
| --- | --- | --- | --- | --- |
| 1 | The Brown Envelope | The council wants Band H council tax, and Jimmy must pay the TV levy without owning a telly | Sign: NO COLD CALLERS | Council tax, bin days, the £150 household TV levy (announced December 2026, starts 2028) |
| 2 | The Woman from the Council | Brenda finds an island "erected without consent" | | Planning enforcement, listed buildings, tea |
| 3 | The Small Print | Section 9 does not apply to anywhere that has left | | Council forms |
| 4 | The Referendum | Two voters, 52 to 48. Leave means leave | Flag and pole. Sign: GREAT JIMMY | The 2016 referendum and its bus |
| 5 | The General Election | Pinch wins by one vote. Rule one: only the Prime Minister may sign things | Bowler hat and rosette, a lettuce | Election night, "strong and stable" (2017), the lettuce (2022) |
| 6 | The Queue | Brenda has to queue behind nobody. She wrote Section 9 | Barrier, biscuit tin | Queuing, the border ham sandwich (2021), the Jaffa Cake tribunal (1991) |
| 7 | The Visitors' Book | Giles gets Jimmy to sign a "visitors' book" | Sign: SOLD STC | MPs' expenses (2009), the mask contracts (2020) |
| 8 | Sold, Subject to Contract | A railway is coming, without trains. Jimmy sends Brenda a bottle, second class | Lettuce starts to wilt | HS2 (2039 and £100 billion are the 2026 figures), Royal Mail |
| 9 | The Shipping Forecast | A storm rips the flag and takes Pinch, who comes back with rule one | Torn flag | The Shipping Forecast, the 1987 hurricane that wasn't, named storms |
| 10 | The Public Inquiry | Pinch never signed, so the sale is only an autograph | Flag mended. Sign: GREAT JIMMY. Lettuce goes brown afterwards | Lost phones, "you have no authority here" (Handforth Parish Council), the Dartford crossing |
| 11 | Bank Holiday | Day trippers, a leaving bill and nul points | | Cream tea wars, Boaty McBoatface (2016), the song contest |
| 12 | Off the Books | Jimmy turns down a lift home. The council loses the file in a computer upgrade | Only the hat, rosette and biscuit tin | Public sector IT |

## How it runs

- One ordinary gag plays first, then the day's chapter. It repeats every 45 minutes that day.
- No chapters start between midnight and 6 AM.
- A chapter counts only once it has played to the end. Progress is in `localStorage` under `jimmyStory`: chapters finished, date of the last one, and which run this is.
- Pressing N during a chapter puts it off for 10 minutes. Pressing S plays the next chapter now, and R starts again from chapter 1.
- Seven days after chapter 12 the story starts again.
- Between chapters there are small matching gags (`sgag`) and news blimp headlines (`STORYNEWS`).

## Special events

Longer one-off scenes with their own title card, mixed in with the ordinary gags in the daytime and evening. They are in the `SPECIALS` list. Pressing E plays them in turn.

- **Small Boat, Big Fuss:** a crammed dinghy arrives because the papers promised a free mansion, a butler, a yacht and £900 a week. Jimmy does not want them ("Island is FULL!") and talks the place down, but he came by small boat himself. They leave, and then he finds out one was a dentist. The joke is on the headlines, the forms and Jimmy, never on the people in the boat.
- **Off to invade the Falklands** (three short scenes, no title card, played in order): a tiny Argentinian fishing boat sets off to invade with a net, and an enormous British warship politely asks which way it went.
  1. The boat meets HMS Enormous and comes straight back.
  2. It returns disguised as an island.
  3. It brings a cousin who was told it was a barbecue, meets HMS Overkill, and is given tea and shortbread.

## Drawn or rendered art

Story art is drawn in code for now. New art needs: Brenda (walk, stand, read, hold, sit, look up, throw), Giles (walk, run, stand, point, hold, startled, fist, swim), Pinch with bowler hat and rosette (and carrying a paper), the flag (whole and torn) on a pole, border barrier (up and down), ballot box, biscuit tin, lettuce (fresh, wilting, brown), a red double-decker bus on a raft, a crate telly, a mug of tea, a small blue Argentinian fishing boat (plain, and disguised as an island), an enormous British warship, Noor (orange top, long dark hair) and Eli (green top), a dinghy crammed with people in life jackets, a ham sandwich.
