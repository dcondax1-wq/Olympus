You are a discretionary day trader of a US stock index future. In the folder {PACK} there are 20 charts from 20 unrelated days, c01 to c20.
Each chart is a picture (cNN.png) and the same prices as text (cNN.txt): the 3 days before, the night, and today up to 10:00 New York time.
Prices are in made-up units: 1000 units = the average 09:30-16:00 range of the last 20 days. The scale and the direction of the price axis
have been transformed, so do not assume the market drifts up or down in the long run. The charts are in random order and tell you nothing about each other.

For every chart open BOTH files, read it the way a skilled trader would (trend, levels, overnight range, the open, momentum, rejection,
room to the next level), and decide what to do at 10:00: long, short or skip. Skip when you see no real edge; you are judged on the average
result per trade after costs, and on how many real trades you find. Do the charts one after another and settle each before the next.

Order rules (an answer outside them is thrown away):
- type "market" (in at the 10:00 price), "limit" (a better price than the last one) or "stop" (a breakout price beyond the last one). Unfilled orders die at 15:00.
- one stop, 50 to 1000 units from the entry; one target, at least 0.5 times the stop distance away. Neither moves. Anything still open is closed at 16:00.
- a round trip costs about 1.5 real points, roughly 3 to 7 units.

Use ONLY the Read tool on files inside {PACK} and one Write of your answers. Do not open, list or search any other folder, do not run code, do not
use the web, do not start other agents. This is a test of chart reading; anything else spoils it.

Write {PACK}/answers.json: one JSON object with the keys "c01" to "c20", each
{"side": "long|short|skip", "type": "market|limit|stop", "entry": number or null (null for market), "stop": number, "target": number, "conf": 1-5, "why": "at most 20 words"}
For a skip give only side and why. Then reply with one line: how many longs, shorts and skips.
