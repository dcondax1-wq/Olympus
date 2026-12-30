# Paid work finder (`core/tools_income.py`)

Finds remote, online, fixed-price work Claude can do most of. It never applies, signs up, sends or pays. Nothing it shows is promised money.

| Say | Tool | What happens |
|---|---|---|
| "Find me paid online work" | `income_search` | Reads the sources below (max 45 page reads, about 20 s; asked again within 6 h it uses the saved pages, `fresh` = 1 h) |
| "Show the paid work" | `income_list` | Open finds, best first |
| "Evidence for gig 2" | `income_why` | The post's own words on pay, client and AI use, the link, the risks, every part of the score |
| "Write a proposal for gig 2" | `proposal_draft` | A draft with [brackets] to fill in. Never sent |

## A find passes every rule only if
fixed price (or part-time monthly) is written · the paying client is named · the post itself says AI help is fine. If the post is silent on AI the answer is "unknown", never "yes", and the find is marked "ask first".
A post without a price stays only when it asks for a quote. Everything else is thrown out with its reason in `$OLYMPUS_HOME/income/excluded.json`: contests, gambling, trading, unpaid or trial work, commission, anything to buy, using an identity, tests for others, breaking a site's rules, AI-training answers, calls, in person, hourly, full-time, wrong country, under $40, over $60,000, open bounties with no proof of money.

## Score = likely dollars per hour of his time
`chance x pay / (hours to apply + chance x his hours)`. Pay is the lowest number written; with no price it is our guess (hours x $40) and says so. **Chance (2 to 6% for a job post, half if they want proven experience) and his share of the work (30%) are guesses**, not measured. Replace them once he has real replies.

## Sources (rules read 2026-12-29; quotes are in `SOURCES`)
| Read | Rule |
|---|---|
| WordPress jobs (feed + each post's page) | [robots](https://jobs.wordpress.net/robots.txt) |
| We Work Remotely (feed) | [feed page](https://weworkremotely.com/remote-job-rss-feed) |
| Remotive, Jobicy, Himalayas (APIs) | [Remotive](https://remotive.com/api/remote-jobs), [Jobicy](https://jobi.cy/apidocs), [Himalayas](https://himalayas.app/terms#api) |
| Hacker News freelancer + hiring threads | [search API](https://hn.algolia.com/api) |
| GitHub bounty issues (search only) | [API terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms) |
| UK Contracts Finder | [API](https://www.contractsfinder.service.gov.uk/apidocumentation/home), Open Government Licence |

**Refused, so never read by the engine** (reason + link in `REFUSED`): Reddit, n8n and Make forums, Algora, Freelancer.com, Upwork, ReliefWeb, Remote OK, Arbeitnow, SAM.gov, Superteam Earn. ReliefWeb and SAM.gov would open with a free key he asks for himself.
Looked at, not wired: CanadaBuys (open data, but the few online jobs had no price), Grants.gov (grants, not paid work).

## Settings and limits
- `store.meta("income_facts", [...])`: true sentences about him that he confirmed. Without them a draft leaves the "About me" line in brackets.
- `store.meta("income_country", "...")`: default United States.
- His own mark (`status` = applied, skip) is never overwritten. Finds close by themselves when the deadline passes or the post is gone.
- Rules are word patterns: they miss some good posts and can keep a bad one. Read the post before answering it. A post that speaks to AI assistants is flagged and its instruction is not followed.
- Tests (`tests/test_core_income.py`) use invented posts and no network.
