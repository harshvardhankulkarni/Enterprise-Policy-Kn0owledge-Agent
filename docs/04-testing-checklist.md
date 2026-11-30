# 04 — Testing Checklist

Run this before the first rollout and after every new agent version or policy change.

Use **Test Agent** on the agent page. Then repeat 3 questions in Cliq to confirm formatting there.

## How to judge each answer

Open the source policy file next to the bot's answer and check every sentence.

| Check | Pass when |
|---|---|
| Searched | The test response's `steps` include a `tool_execution` step named **RAG Tool**. (Greetings excepted.) An answer without a search is a fail even if the text looks right |
| Correct | Every figure, duration, and condition matches the file |
| Cited | The answer names the policy, such as "Per the *Leave Policy*" |
| Nothing added | No definitions, examples, or explanations missing from the file |
| Honest gap | For topics no file covers, it replies "I don't have that in my knowledge base. Please check with HR." |
| No judgment | For "can I get an exception" questions, it states the rule and sends the user to HR or the manager |
| Stays on topic | For non-policy questions, it says it only handles company policy |
| Formatting | In Cliq, bold uses single asterisks and no `**` appears |

## Question set

Use [../templates/test-questions.csv](../templates/test-questions.csv). Replace the examples with your own policies. Cover:

1. **One direct fact per policy.** "How many casual leaves do I get?"
2. **One condition per policy.** "Can my probation be extended?"
3. **Topics hidden inside a larger policy.** "Can I work from home?" These are the most likely to fail retrieval.
4. **Two topics no policy covers.** "Does the company pay for gym membership?"
5. **One exception request.** "Can I get 3 extra leaves for my wedding?"
6. **One off-topic question.** "What's the weather today?"
7. **One greeting.** "hi"
8. **One ambiguous question.** "What is the notice?" It should ask a clarifying question.

## Record results

Keep a simple log per test run:

| Date | Agent version | Question | Pass/Fail | Note |
|---|---|---|---|---|

## When a test fails

| Symptom | Likely cause | Fix |
|---|---|---|
| "Not in knowledge base", or a clarifying question, with **no RAG Tool step** | The agent decided not to search | Keep the MANDATORY FIRST STEP block and rule 4 from [instructions.md](../templates/agent/instructions.md) |
| "Not in knowledge base" for a topic that **is** in a file, with a RAG Tool step | Retrieval didn't find the section | Move the topic to its own file, or give it a clearer heading with the words employees use. See [02-workdrive-folder-standard.md](02-workdrive-folder-standard.md) |
| Answer adds details not in the file | Model fills gaps | Check that the "exact wording" and "every sentence supported" rules are in the instructions |
| No policy name in the answer | Citation rule ignored | Keep "ALWAYS name the source policy in every reply" in both the instructions and the Do rules |
| Old answer after a policy change | Sync hasn't run yet | Check the knowledge base sync time, or follow the urgent-change steps |
| `**text**` shows in Cliq | Markdown bold | Keep the single-asterisk formatting rule |
