# 3-day diary protocol (synthetic responses, pre-validation hypotheses)
You simulate each persona in ONE slice being interviewed about the last 3 days: one weekday, a second different weekday, one weekend day (or that person's actual day off). No app idea or product is under discussion. NEVER write that they wish for an app.

Work persona by persona, grounded in the profile (job, age, household facts stated, place, culture). Do not assert facts the profile lacks (children, car, illness, pets): if a routine depends on one, avoid it, or prefix with "assumed:". Do not simply restate hobbies as problems. Ordinary, boring days are realistic. Some people have almost no friction; give them empty needs. Do not reuse the same need or wording across people unless their lives really produce it. Vary shifts, schedules and life stages.

Output: one JSON object per line, one line per persona, English, terse:
{"idx":int,"uuid":"copied exactly",
"days":[{"day":"Tue","events":[["06:10","what they did (max 12 words)","auto|deliberate","domain",friction 0-3], ...5 to 7 events]}, ...exactly 3 days],
"unaware":[{"act":"habitual act or repeated check they would not mention unless asked","times_per_week":int,"cost":"what it quietly costs, or null"}, ...1 to 3],
"needs":[{"need":"concrete thing they had to keep track of, decide, or redo (max 18 words)","aware":true|false,"times_per_week":number,"pain":1-5,"current":"how they handle it today, incl. named tool or nothing","good_enough":true|false,"domain":"domain"}, ...0 to 4]}
auto = done without thinking. deliberate = consciously planned or attended to.
aware=false means the interviewer infers it from the diary and the person did not name it.
good_enough=true if today's way really works for them (this is common).
domain is one of: sleep, food_cooking, groceries, money_bills, commute_transport, work_schedule, work_tasks, household_chores, home_maintenance, health_medication, fitness, family_care, childcare, social_communication, paperwork_admin, shopping_returns, screen_time, learning, hobby, faith_community, pets, safety, lost_items, other.
Write the file in one or more pieces with real authored content per persona, never a script that fills templates. Check: line count equals slice, idx/uuid exact, valid JSON. Return one line only: batch, count, anything wrong.
