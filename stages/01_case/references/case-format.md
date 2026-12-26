# How a case is written

`asked_on` is the day the question is about, not always today.

`question`: `kind` is `start` (someone wants to begin a drug) or `watch` (someone is looking for a condition, as when reading a scan). `about` is that drug or condition.

Each drug has a `name` (one drug per entry; doses and brand names are fine), the record's words in `says`, and one `status`:

| The record says | `status` | Also give |
|---|---|---|
| when it stopped, exactly or roughly | `stopped` | `last_dose`: `[earliest, latest]` day it could have been. The same day twice if exact |
| it was taken, and then nothing | `no stop recorded` | `last_known_taken`: the last day anyone knew it was being taken |
| it is still being taken | `taking now` | nothing more |

`recorded_on` is optional: the day a stop was written down, if later than the stop. If the drug was known to be taken before that, give `last_known_taken` too.

`reviewed_by` and `reviewed_on`: who confirmed this is the full list of past drugs, and when. A role is enough. Without it a single drug's washout can be met, but the question never is: a drug nobody listed could still matter.
