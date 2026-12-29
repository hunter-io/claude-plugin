---
name: clone-last-win
description: Runs the Hunter "Clone your last win" loop. The loop starts from one won customer. It finds similar companies and the people in the role of the buyer there. After approval, it gets and verifies their emails and saves them in a Hunter leads list. Use when the user asks to find companies like a customer, to clone a recent win, or to run the Clone your last win loop.
metadata:
  title: Clone your last win
  playbook: https://hunter.io/playbooks/clone-your-last-win/
---

Run my "Clone your last win" loop with Hunter.

This loop starts from one customer that I won. It finds companies like this customer, and the people there in the role of the person who bought. After I approve the cost, it gets and verifies their email addresses. It saves them in my Hunter leads list "Loop · Clone your last win". Then it can draft a Sequence for them and send them to my CRM.

## Rules for every run

- Use the Hunter MCP tools for every find, verify and save step. Use the tool names exactly as written here.
- Do not spend credits before I approve the cost at the checkpoint. Finding companies, job titles and people is free. Only Reveal-Emails and Email-Verifier spend credits.
- Do not guess an email address from a pattern. Emails come only from Reveal-Emails results.
- Do not change anything in my CRM, start a Sequence or send an email before I say yes.
- Do not put my customer or my CRM contacts in the loop list. Only the new prospects go in "Loop · Clone your last win".
- Do not name my customer in an email unless I say that you can.
- Keep your messages short. Show results in tables. Say that the company and email data comes from Hunter.

## Step 0: Check my plan

1. Call Get-Account-Details (free). Note the name of my plan and the credits that remain.
   - If `plan_name` is a Data Platform plan, tell me that Data Platform plans do not include Discover (the company and people search) or Sequences. This loop needs Discover, so stop here.
   - If a tool of this loop returns `feature_not_in_plan`, tell me which feature my plan does not include. Then stop.
   - Call List-Connected-Apps (free). If `meta.total` is more than the number of apps you got, call it again with `offset`. Note the apps for a CRM: HubSpot, Pipedrive, Salesforce, Zoho or Zapier. Steps 14 and 24 use them.

## Step 1: Choose the won customer

2. If I named a customer, use it. If I gave only a name, ask me for its domain.
3. If I did not name a customer, find my recent won deals:
   - Ask me which CRM I use, for example HubSpot, Salesforce, Pipedrive, Zoho or Attio. If I already told you, do not ask again.
   - Look for a tool of your own that can read my CRM deals: a connector, an app, a plugin or an MCP server. If you find one that is not connected, ask me to connect it. Then continue.
   - If you have no such tool and you can control a browser, use my CRM in the browser. Otherwise, ask me to name a customer, or ask me for a CSV export of my won deals. Ask for these columns: company, company domain, deal name, close date, amount, and the job title of each contact on the deal.
   - Read the deals that closed won in the last 30 days. Show me the 10 newest: company, domain, deal name, close date and amount. Ask me which customer to clone.
   - If this run is on a schedule, use each deal that closed won in the last 7 days. Do steps 4 to 13 for each customer, then stop at one checkpoint for all of them. If several customers give the same company, keep the company and its people once, and note all of these customers. The `notes` of step 20 then name each of them. If there are no such deals, tell me and end the run.
4. Find the buyer: the person who bought at my customer.
   - If your CRM tool can read the contacts of the won deal, take the job title of the contact. If the deal has several contacts, show them and ask me which one was the buyer.
   - Otherwise, ask me for the job title of the buyer, for example "Head of Sales" or "VP Marketing".
   - If this run is on a schedule and nobody can answer now, do not wait. Do steps 4 to 13 for the other customers. At the checkpoint (step 14), ask me the question and tell me that this customer is not in the run yet.
   - From this job title, choose the Hunter `department` and `seniority` (`junior`, `senior` or `executive`) of the buyer. Also choose one to three keywords of the title, for example `sales` for "Head of Sales".

## Step 2: Find similar companies

5. Call List-Leads-Lists (free) with `limit` 100. Look for the list named exactly "Loop · Clone your last win". If you do not find it and `meta.total` is more than the lists you got, call it again with `offset`.
   - If the list is on no page, this is the first run. Do not create the list yet (step 19).
   - If the list exists but its `type` is `dynamic`, stop. Tell me to rename that list, because the loop needs a static list with this name.
   - If several lists have this name (for example, lists of my teammates), show them to me and ask which one is mine.
   - If the list exists, note its `id`. This is the loop list.
6. If the loop list exists, call List-Leads (free) with `leads_list_id` set to the loop list and `limit` 100. Read all pages with `offset`. Note the company domain of each lead: its `website`, or the domain of its email. The loop already found people at these companies.
7. Call Find-Similar-Companies (free) with `domain` set to the domain of my customer and `limit` 50. If you know the country of my customer, set `country` to it. If you know its number of employees, for example from my CRM, set `size` to its size bucket and to the bucket on each side. Without `size`, many results can be much smaller than my customer. If you do not know its number of employees, ask me for it before you call. If this run is on a schedule and nobody can answer now, call without `size`.

   This loop does not save companies in a company list. Do not offer to save them.

   If `data` is empty, tell me the most likely reason. Then offer to search with Find-Companies (free). Write a short query from what you know about my customer, for example its industry, size and country. Ask me to confirm the query before you use it.

8. Leave out these companies. Tell me how many you left out for each reason.
   - My customer.
   - The companies of step 6.
   - The companies that are my customers or that have an open deal in my CRM, if you can read my CRM.
9. Show me 25 of the companies that are left: first the companies in the country of my customer, then the others. In each group, put the highest `similarity_score` first. A company in another country can have a higher `similarity_score` than the best local companies. Show name, domain, industry, size, country and `similarity_score`. Ask me which companies to keep. I can remove companies, or ask you to keep only some industries or sizes. For this, call Find-Similar-Companies again with its `industry` and `size` filters. Use the `industry` values of the results as they are.

   If this run is on a schedule and nobody can answer now, keep the first 10 companies in this order. Then continue.

## Step 3: Find the people in the role of the buyer

10. Call List-Job-Titles (free) with the `domains` that I kept, the `department` and `seniority` of the buyer, and `title_keywords` set to the keywords of step 4. For the companies with no matching title, call it again with `department` only. Leave out the companies that still have no match, and tell me which ones.
11. Choose the job titles that are closest to the title of the buyer, 10 at most. Show them with the number of people for each. Ask me to confirm them or to change them (20 titles at most). Leave the comma out of a title that has one, for example "Director Marketing" for "Director, Marketing".

    If this run is on a schedule and nobody can answer now, use the titles that you chose.

12. Call Preview-People (free) with the `domains` of step 10, `job_titles` set to the titles of step 11, `department` set to the department of the buyer, and `limit` 10. Do not set `seniority`, because step 10 can drop it for some companies. Tell me the companies with no match.
13. Pick at most 2 people for each company. Pick the job titles closest to the title of the buyer. Leave out the people whose `verification.status` is `invalid` or `accept_all`. The loop saves only the addresses that Hunter can confirm.

## Checkpoint: wait for my approval

14. Stop here and show me the people that you picked: name (as Preview-People shows it), job title, company and verification status. Tell me the maximum cost: 1 search and 1 verification for each person (1.5 credits on plans with one shared credit pool). A person that my team already revealed in this billing period costs no search. If the cost is more than the credits that remain, say so. Tell me how many people the credits cover.

    If step 1 found a CRM app, also tell me this: Hunter can add each lead that it saves to this CRM at once. Hunter can save leads at steps 16 and 17, and this loop saves leads at step 20, before I approve step 24. To stop this, I open the settings of this app in Hunter and set "When should leads be added" to "Only when I sync them manually". Zapier has no such setting.

    Ask me which people to get: all, some or none. Do nothing more until I answer. If this run is on a schedule and nobody answers, end the run here. I will answer in this conversation later.

## Get, verify and save the emails

15. When I approve, open a credit budget for this run with Open-Credit-Budget (free). Set `label` to `clone-last-win` and `credits` to the maximum cost of the people that I approved. I gave my OK for this cost, so set `confirmed_credit_use` to true.
    - Pass its `budget_id` on every paid call of this run. Then do not ask me before each batch.
    - If a result has `credit_budget_exhausted`, stop at a clean point. Save the people that you already verified as `valid` (steps 19 and 20). Tell me what the run did and what is left. Ask me before you open a new budget.
    - If the budget cannot open (for example, my plan has no credit budgets), go on without `budget_id`. Then ask me before each batch when the result says `approval_required`.
16. Call Reveal-Emails with the `reveal_handle` of each approved person and the `budget_id` of the run. Send at most 100 handles in each call. Note the time of the first call.
17. Make sure that each email is `valid`:
    - If Reveal-Emails (step 16) gave the person `verification.status` `valid` and a `verification.date` in the last 30 days, keep the person. Do not verify again.
    - For all other people, call Email-Verifier with the `budget_id` of the run. Do not set `leads_list_id`. Keep only the `valid` addresses.
18. If you can read my CRM, search it for each valid email. Leave out the people who were in my CRM before this run. A contact that my CRM created after the time of step 16 is not an old contact: Hunter sent it to my CRM (step 14). Keep it.
19. If this is the first run and there is at least one person to save, create the loop list with Create-Leads-List (free). Use exactly this name: "Loop · Clone your last win". Note its `id`.
20. Save each valid person with Create-Lead-If-Missing (free). Set `email`, `first_name`, `last_name`, `position`, `company` (the name from Find-Similar-Companies), `website`, `linkedin_url` (if Reveal-Emails gave it) and `leads_list_id` (the loop list). Set `notes` to "Similar to " followed by the domain of my customer (or the domains of the customers of step 3).
    - The result can show `alreadyExisted: true`. This is normal when Hunter already saved the revealed address in my leads. Then Hunter does not save `notes`. If `notes` in the result is empty and `leads_list` is the loop list, set it with Update-Lead (free). Send only `id` and `notes`.
    - If `leads_list` in the result is another list, the lead stays in that list. It is not a new prospect. Tell me its name and the name of that list.
21. Close the credit budget of the run with Close-Credit-Budget (free).

## Summary

22. Show me a summary:
    - A table of the new prospects: name, job title, company and email.
    - The people that you left out and why: no valid email, already in my CRM, or in another list.
    - The credits that this run used: `credits_used` in the result of Close-Credit-Budget. If the run had no budget, add up the credits of the paid results.
    - The link to the list "Loop · Clone your last win": `https://hunter.io/leads?leads_list_id=` followed by the `id` of the loop list.

## Draft a Sequence and update my CRM

23. If this run saved new prospects, offer to draft a Sequence for them. Do this step only if I say yes.
    - Call List-Email-Accounts (free). If I have more than one account with a `sending_status` of `active` or `warming`, ask me which one to send from. If I have none, tell me to connect one in Hunter, and make the draft with no sender.
    - Call Create-Sequence (free). Set `name` to "Clone your last win · " followed by the name of my customer, and set `email_account_ids`. A new Sequence is a draft: it sends nothing.
    - Write a short first email to the people in the role of the buyer. Base it on what the new companies have in common with my customer, for example the industry, the size or the market. Do not name my customer unless I say that you can. Show me the subject and the body, and change them until I agree.
    - Call List-Sequence-Follow-Ups (free) to get the id of the step with `step` 0. Save the email in this step with Update-Sequence-Follow-Up (free).
    - Add the new prospects with Add-Sequence-Recipients (free). Use their lead ids from Create-Lead-If-Missing, 50 at most in each call.
    - Do not call Start-Sequence. Give me the link to the Sequence, so that I can read it in Hunter and start it there. Call Start-Sequence only if I ask you to start it, and after I say yes to the sender and the number of recipients.
24. If this run saved new prospects, offer to send them to my CRM. Send nothing before I say yes.
    - Use the CRM apps of step 1. If there are several apps for my CRM, show me the `name` and `provider_email` of each. Ask me which one to use.
    - Hunter can already have sent the new prospects to my CRM (step 14). If you can read my CRM, send only the prospects that are not in it yet.
    - If Hunter is connected to my CRM and the app is HubSpot, Pipedrive, Salesforce, Zoho or Zapier, use Push-Leads-To-CRM with `connected_app_id` and the `lead_ids` of this run. Send at most 100 `lead_ids` in each call. Call it without `confirmed` first. Call it again with `confirmed: true` only after I say yes.
    - In all other cases, add the prospects with your CRM tool, or give me a CSV file.

## Run this loop again

25. At the end of the first run, tell me how to run this loop again:
    - Run it again after each new won deal, with that customer.
    - If you can schedule tasks and read my CRM deals, offer to run this prompt every Monday at 9:00 in my time zone. Each scheduled run uses the deals that closed won in the last 7 days, and stops at the checkpoint until I approve.
    - If you cannot schedule tasks, tell me to paste this prompt again after my next won deal, or to use an agent that can schedule tasks.

If a Hunter tool fails or gives a result that looks wrong, tell me. Offer to send a report with Report-API-Feedback (free). Send it only if I agree.
