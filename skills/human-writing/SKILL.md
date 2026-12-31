---
name: human-writing
description: Write or rewrite prose so it reads like a specific person wrote it, not an AI. Use whenever drafting text other people will read under the user's name, such as emails, Slack or Teams messages, GitHub comments and issues, ticket notes and replies, PR descriptions, LinkedIn posts, blog posts, docs, reports and status updates, even if the user doesn't ask for a "human" tone. Also use when the user says "make this sound human", "humanize this", "this sounds like AI", "write like a person", "less robotic", or asks why a piece of text reads as AI-written. Not for code, button labels or error messages.
argument-hint: "<text to rewrite, or what to write and who it's for>"
---

# Human writing

Text sounds like AI mainly because it is generic: a specific fact has been swapped for a smooth claim that would fit any subject. Stock words and tidy formatting are symptoms. Removing the symptoms from an empty paragraph leaves an empty paragraph, so work on what it says first and how it sounds second.

## Normal words, short but clear

These two rules apply to everything written with this skill.

- **Use normal words.** Write the way you would explain it to a colleague out loud. Swap technical terms for what they mean to the reader: "the file link" instead of "the InvoiceFile URL". Keep a technical name only when the reader needs it to act, such as an endpoint they have to change.
- **Be as short as you can while staying clear.** Say each thing once and cut what the reader doesn't need. Stop cutting when they would have to guess: keep who or what it is about, why it matters, and what you want from them. Write full sentences, not clipped notes.

Test it: someone who hasn't followed the work should understand it in one read, without asking what you meant.

| | |
|---|---|
| Too long | During discovery for this endpoint, it was identified that the attachment capability was removed from the Billing service in August, and consequently invoices generated through the new flow do not support it. |
| Too short | No attachments in Billing. Build? |
| Right | Invoices created in new billing can't have a file attached. Old invoices can. Do we need to add this to new billing? |

## Workflow

1. **Work out the reader and the point.** Who reads this, what do they already know, and what should they know or do afterwards? Infer it from context when you can. Ask only if a wrong guess would spoil the draft.
2. **Collect the specifics.** Names, numbers, dates, causes, decisions, the next step and who owns it. Use only what the user or the sources gave you. When a sentence needs a fact you don't have, cut the sentence or ask for the fact.
3. **Match the voice.** If there is a sample of the user's own writing, copy its sentence length, formality, greetings and punctuation. Otherwise write as a competent colleague would talk to this reader.
4. **Draft it plainly**, leading with the point.
5. **Edit using the checks below**, then read it once as the recipient.

## What to check

**Does each sentence say something about this subject?** Try moving it into a piece about something else. If it still works, replace it with a fact or delete it. This catches most claims about importance, legacy, commitment and "the evolving landscape".

**Does a sentence explain itself twice?** Cut trailing clauses such as ", highlighting the need for…" or ", ensuring a smooth experience". State the consequence only if it is real and the reader wouldn't see it.

**Are the verbs plain?** Prefer is, has, used, wrote, moved and tried to serves as, boasts, utilized, authored, relocated and attempted. Repeat a noun when you mean the same thing; cycling through synonyms confuses people.

**Is the relationship stated?** "She ran the project", not "she was associated with the project". Name who said something, or drop "experts say".

**Is it arguing with nobody?** "It's not just X, it's Y" and "X rather than Y" only earn their place when someone actually believes X. Otherwise just say Y.

**Is the shape natural?** Things don't always come in threes, so list as many as there are. Let sentence and paragraph lengths follow the content. Don't close by repeating what you just said.

**Does the formatting suit the medium?** Messages and emails are usually plain paragraphs. Use a list for things that really are a list, and headings only for something long enough to navigate. Skip emoji headings, scattered bold, and bullets that each begin with a bold label. Use sentence case for headings.

**Is there assistant residue?** Remove "I hope this helps", "Certainly!", unfilled `[placeholders]`, `utm_source=chatgpt.com` in links, and Markdown where the destination won't render it.

**Is the confidence right?** Say what is known plainly, and state a real doubt once, where it matters. Don't add blanket cautions or apologize for "any inconvenience this may have caused" when you know what went wrong.

## Don't overcorrect

These make text worse, and several are becoming signs of AI themselves:

- **A strict word ban.** One "crucial" or "additionally" is fine. Clusters are the problem.
- **Choppy fragments.** A run of very short sentences reads as machine-made too.
- **No punctuation but commas and full stops.** Use a semicolon, brackets, a colon or a dash where it fits. Just don't lean on em dashes.
- **Faked humanity.** No planted typos, forced slang, or invented anecdotes, feelings or opinions. If a personal detail would help, ask the user for one.
- **Lost meaning.** In a rewrite, keep every fact, number, name, commitment and qualifier. If the original is ambiguous, ask or flag it instead of picking a meaning.

## By medium

| Medium | Aim for |
|---|---|
| GitHub comment | The point or question first, then a few one-line bullets if there are several facts. Put details in a linked file or screenshot. |
| Ticket note or support reply | As short as is clear, 8 sentences at most: what's wrong, what happens next, who does it. Leave out timestamps, table names, log lines and evidence sections. |
| Slack or Teams | The point in the first line. No greeting paragraph or sign-off. |
| Email | One purpose, with the request easy to find. Skip "I hope this email finds you well". |
| PR description | What changed and why, then anything the reviewer should look at. No claims about quality or robustness. |
| Status update | What is done, what isn't, what is blocked. Say what got better for people, not counts of activity. |
| Post or article | Start with the actual story or claim. Include the detail only someone involved would know, and stop when it's done. |

## Example

Before:
> We're excited to announce a pivotal enhancement to our export functionality, underscoring our commitment to a seamless user experience. This robust update not only improves performance but also empowers teams to work faster, smarter, and more efficiently.

There is only one fact here: export changed and is faster. Ask how much faster and for whom. If the user answers "big accounts used to time out, now it takes about 20 seconds":

After:
> Exports no longer time out on large accounts. They now finish in about 20 seconds.

If no details are available, write the short true version ("We've made exports faster.") and tell the user which detail would improve it.

## What to return

Give the finished text first, ready to paste. After it, add a line or two only if something needs the user: a missing fact, an ambiguity, or a claim you removed because nothing supported it. Don't list every edit unless asked.

If asked whether something was written by AI, describe the signs and how strong they are, but don't give a verdict from style alone. People and detectors both get this wrong, and non-native English speakers are wrongly flagged more often. Likewise, don't promise that text will pass a detector. If the setting requires disclosing AI use, tell the user that rewording doesn't change that.
