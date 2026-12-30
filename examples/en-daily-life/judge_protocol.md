# Judgment protocol
For each persona in the slice, judge the nine candidates in the brief from that person's profile and diary. One JSON object per line, one line per persona:
{"idx":int,"uuid":"copied exactly","scores":{"<all nine candidate ids>":1-5},"enough":["ids where this person's present way or an existing app already does the job"],"preferred_solution":"one candidate id, or none","adoption":"yes|maybe|no","payment":"lifetime|monthly|freemium|none","score":1-5,"reason":"한국어 1문장: 프로필·일지의 구체 요소 인용","objection":"한국어 1문장 또는 null","segment":"짧은 한국어 라벨"}
Rules:
- score meaning: 1 irrelevant, 2 slight, 3 might try once, 4 would keep using weekly, 5 would miss it if gone. Most scores for most people are 1-2. A 4 or 5 needs a recurring, unsolved item in that person's own diary or profile.
- preferred_solution = none when nothing beats today's way; then adoption=no. "score" equals the preferred candidate's score (or the highest score if none).
- adoption: yes = would install and still use it after a month; maybe = would try. adoption=no requires payment=none. freemium = would stay on free use. Few people pay for apps.
- Consider whether the person would do the manual step the app needs, uses a smartphone comfortably, and the stated limits.
- Never invent product features or profile facts. Do not reuse reason wording between people. Judge each person individually; no script that assigns scores by rule.
- Pass 2 only: also add "opinion_shift":"none|softened|hardened" (softened = more favourable, hardened = less favourable than that person's pass 1) and "shift_reason": Korean sentence or null. Read the neutral summary, then decide from the profile whether this person is moved by what others think. Many are not.
Check before finishing: line count equals slice, idx/uuid exact, nine score keys each, valid JSON.
