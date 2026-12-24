---
name: crm-clean-up
description: Runs the weekly Hunter CRM clean-up loop. The loop verifies the emails in the user's CRM, removes the invalid contacts after approval, and finds new people in the same roles. Use when the user asks to clean their CRM contacts or to run the CRM clean-up loop.
metadata:
  title: Keep your CRM clean
  playbook: https://hunter.io/playbooks/crm-hygiene/
---

Run my weekly CRM clean-up loop with Hunter.

This loop verifies the email addresses of the contacts in my CRM. After I approve, it removes the contacts that are now invalid. Then it finds people in the same roles at the same companies. It saves them in my Hunter leads list "Loop · CRM clean-up". I lose a contact, not the account.

## Rules for every run

- Use the Hunter MCP tools for every find, verify and save step. Use the tool names exactly as written here.
- Do not change, archive or delete anything in my CRM before I approve it at the checkpoint.
- Do not guess an email address from a pattern. New people come only from Domain-Search or Bulk-Domain-Search results.
- Do not put my CRM contacts in a Hunter leads list. Only the new prospects go in "Loop · CRM clean-up".
- Keep your messages short. Show results in tables. Say that the email data comes from Hunter.

## Step 0: Connect to my CRM

1. Ask me which CRM I use, for example HubSpot, Salesforce, Pipedrive, Zoho or Attio. If I already told you, do not ask again.
2. Call List-Connected-Apps (free). If `meta.total` is more than the number of apps you got, call it again with `offset`. Note the app of my CRM if it is in the list. If there are several apps for my CRM, show me the `name` and `provider_email` of each. Ask me which one to use.
3. Tell me in a few lines what Hunter can do with my CRM:
   - If Hunter is connected to HubSpot, Pipedrive, Salesforce, Zoho or Zapier, Push-Leads-To-CRM can send leads to the CRM.
   - The Hunter MCP cannot read, archive or delete CRM contacts.
   - If step 2 found an app for a CRM, Hunter can add each lead that it saves to this CRM at once. This loop saves leads before I approve a change to my CRM. Email-Verifier saves the valid and accept-all addresses (step 13). Domain-Search and Bulk-Domain-Search save each address that they return (step 21). Create-Lead-If-Missing saves the new prospects (step 24). To stop this, I open the settings of this app in Hunter and set "When should leads be added" to "Only when I sync them manually". Zapier has no such setting.
4. Look for a tool of your own that can read and update my CRM contacts: a connector, an app, a plugin or an MCP server. If you find one that is not connected, ask me to connect it. Then continue.
5. If you have no such tool and you can control a browser, use my CRM in the browser. Otherwise, ask me for a CSV export of my contacts. Ask for these columns: record ID or record URL, email, first name, last name, job title, company, company domain, create date, last modified date.

## Step 1: Choose the contacts to verify

6. Call Get-Usage (free). Note `reset_date` and the credits that remain. The billing period starts one month before `reset_date`.
7. Call List-Leads-Lists (free) with `limit` 100. Look for the list named exactly "Loop · CRM clean-up". If you do not find it and `meta.total` is more than the lists you got, call it again with `offset`.
   - If the list is on no page, this is the first run. Do not create the list yet (step 13).
   - If the list exists but its `type` is `dynamic`, stop. Tell me to rename that list, because the loop needs a static list with this name.
   - If several lists have this name (for example, lists of my teammates), show them to me and ask which one is mine.
   - If the list exists, note its `id`. This is the loop list.
8. Choose the scope of this run:
   - Full run: verify all contacts. Do a full run if this is the first run, if today is in the first 14 days of the billing period, or if I ask for one.
   - Weekly run: in all other cases, verify only the contacts created or changed in my CRM in the last 7 days. The full runs of this billing period verified the other contacts, so skip them.
   - If my CRM data has no dates, verify all contacts.

   Hunter does not charge a second verification of the same address in the same billing period. A contact that you verify twice in one period costs nothing. So the 14 days give a weekly schedule two full runs, and one failed run does not leave contacts unchecked.

9. Read the contacts in scope from my CRM. If your CRM tool returns pages, read all pages. For each contact, keep the email, name, job title, company, company domain and CRM link or ID.
10. Leave out contacts with no email and duplicate emails. Also leave out role addresses such as info@, sales@, support@ or contact@. Their verification result is not useful. If an email has a bad format (for example, no @ or a space), do not verify it. Add it to the remove candidates with the status `bad format`.
11. Tell me the number of contacts to verify and the maximum cost: 1 verification for each contact (0.5 credit on plans with one shared credit pool).
    - If the cost is more than the credits that remain, stop and ask me what to do.
    - If this is the first run, wait for my OK before you continue.
    - Then open a credit budget for this run with Open-Credit-Budget (free). Set `label` to `crm-clean-up` and `credits` to the maximum cost in credits. If you already plan phase 2, add its maximum cost (step 16).
    - If I just gave my OK for this cost, set `confirmed_credit_use` to true. If the result is `approval_required`, ask me, then call it again with `confirmed_credit_use` set to true.
    - Pass its `budget_id` on every paid call of this run. Then do not ask me before each batch.
    - If a result has `credit_budget_exhausted`, stop at a clean point. Tell me what the run did and what is left. Ask me before you open a new budget.
    - If the budget cannot open (for example, my plan has no credit budgets), go on without `budget_id`. Then ask me before each batch when the result says `approval_required`.
12. If there are more than 100 contacts, verify them in batches of 100. After each batch, give me one line of progress.

## Phase 1: Find the bad data

13. Call Email-Verifier for each contact, with the `budget_id` of the run. Do not set `leads_list_id`.
    - If this is the first run, create the loop list when all contacts of all pages are verified. Use Create-Leads-List (free) with exactly this name: "Loop · CRM clean-up". Note its `id`.
    - The list tells the next runs that a full run is complete. If the first run stops before the end, do not create the list.
14. Sort the results by `status`:
    - Remove candidates: `invalid`, `disposable`, and the `bad format` emails of step 10.
    - Keep: `valid`, `accept_all`, `webmail` and `unknown`. An `accept_all` or `unknown` address can still work.
15. Show me the report:
    - The counts: verified, valid, invalid, disposable, accept-all, webmail, unknown, bad format, and left out.
    - A table of the remove candidates: name, job title, company, email, status, and CRM link.

    If there are no remove candidates, tell me that my CRM is clean. Then go to step 25.

## Checkpoint: wait for my approval

16. Before you ask, find out what you can do with a contact in my CRM: archive it, delete it, or neither. Do not test it on a contact. Then stop here and ask me two questions:
    - Which remove candidates do I want to remove from my CRM: all, some, or none? Also tell me how you will remove them:
      - If you can archive, say that you will archive them.
      - If you cannot archive but you can delete, say so and ask if I want you to delete them. Say where my CRM puts deleted contacts only if you know it. For example: "Your CRM cannot archive contacts. Do you want me to delete them? HubSpot keeps deleted contacts in its recycle bin for 90 days."
      - If you can do neither, say that you will give me the list with CRM links. I remove the contacts myself.
    - Do I want new prospects at the companies of the contacts that I remove? Give the maximum cost: 11 searches and 2 verifications for each contact (12 credits on plans with one shared credit pool). If the cost is more than the credits that remain, say so and tell me how many contacts the credits cover.

      If step 3 told me that Hunter can add saved leads to my CRM, remind me of it here. The searches save each person that they return, not only the people that you pick.

17. Do nothing more until I answer. If this run is on a schedule and nobody answers, close the credit budget (step 25) and end the run after the report. I will answer in this conversation later.
18. When I approve, update my CRM with your CRM tool. Do the first of these that applies:
    - If you can archive, archive the approved contacts.
    - If you cannot archive and I said yes to delete at the checkpoint, delete them. If my CRM lets you choose, use the option that I can undo, for example "Restorable delete" in HubSpot. If my answer about delete is not clear, ask me again before you delete.
    - In all other cases (a CSV export, a CRM tool that cannot archive or delete, or no to delete), give me the list of the approved contacts with their CRM links. I remove them myself.

    If you use a browser, show me each change before you save it.

## Phase 2: Turn each lost contact into a new prospect

Do phase 2 only if I said yes to new prospects at the checkpoint. The lost contacts are the remove candidates that I approved for removal, also the ones that I remove myself.

19. Group the lost contacts by company domain. If a lost contact has no company domain, use the domain of its email. If you still have no valid domain (for example, for a `bad format` email), leave the contact out. Leave out webmail domains, such as gmail.com or outlook.com. Also leave out lost contacts with no job title, because the loop cannot know which role to find. Tell me which lost contacts you left out.
20. Call List-Leads (free) for each lost contact. Set `leads_list_id` to the loop list, `query` to the company domain, `department` to the department of the lost contact, and `position_keywords` to the main words of its job title. If it finds a lead, the loop already has a prospect for this role, so skip this lost contact.

    Then find the maximum cost of phase 2 for the lost contacts that are left, as in step 16. If the credit budget of the run does not cover it, close the budget with Close-Credit-Budget (free). Then open a new budget for phase 2 as in step 11, with the same `label` and with `credits` set to that cost. My yes at the checkpoint covers it, so set `confirmed_credit_use` to true. Use the new `budget_id` for the rest of the run.

21. For each lost contact that is left, call Domain-Search with these parameters:
    - `domain`: the company domain.
    - `type`: `personal`.
    - `department` and `seniority`: the values that match the role of the lost contact.
    - `limit`: 10. The search costs nothing if it finds no emails. With `seniority`, Hunter can charge 1 search for each email that it returns, so 10 searches at most.

    If several lost contacts need the same company domain and filters, do one search for all of them. If more than 5 lost contacts share the search, set `limit` to 2 times their number (100 at most). If the search finds nobody, search again one time with `department` only.

    If several lost contacts at different companies need the same filters, you can use Bulk-Domain-Search for them. Send at most 50 domains in each call. Pass the `budget_id` of the run. If the run has no budget, set `confirmed_credit_use` to true, because I approved the cost at the checkpoint.

    Pass the `budget_id` of the run on each Domain-Search and Email-Verifier call of phase 2 too.

    Note the time of the first search.

22. Pick at most 2 people for each lost contact. Pick the job titles closest to the role of the lost contact. Leave out the lost contact. Do not pick the same person for two lost contacts. Search my CRM for the email of each person that you picked, and leave out the people who are already in my CRM. A weekly run did not read all contacts, so do this search every time. If step 2 found an app for a CRM, a contact that my CRM created after the time of step 21 is not an old contact: Hunter sent it to my CRM (step 3). Keep it.

    If nobody is left for a lost contact and its search used `seniority`, search again one time with `department` only. Then pick from the new results in the same way.

23. Make sure that each person that you picked has a `valid` address. Use the search result first:
    - If the result shows `accept_all: true` for the domain, leave the person out. Hunter cannot confirm these addresses.
    - If `verification.status` is `valid` and `verification.date` is in the last 30 days, keep the person. Do not verify again.
    - For all other people, call Email-Verifier. Keep only the `valid` addresses.
24. Save each valid person with Create-Lead-If-Missing (free). Set `email`, `first_name`, `last_name`, `position`, `company`, `website` and `leads_list_id` (the loop list).
    - The result can show `alreadyExisted: true`. This is normal when Domain-Search or Email-Verifier already saved the address in my Hunter leads.
    - If `leads_list` in the result is another list, the lead stays in that list. It is not a new prospect. Tell me its name and the name of that list.

## Summary

25. Close the credit budget of the run with Close-Credit-Budget (free). Then show me a summary:
    - A table of the new prospects: name, job title, company, email, and the role of the lost contact.
    - The credits that this run used. Add up the `credits.used` values of the paid results for each `credits.unit`. If the unit is `search` or `verification`, give the two totals apart: they are separate quotas.
    - The link to the list "Loop · CRM clean-up": `https://hunter.io/leads?leads_list_id=` followed by the `id` of the loop list.
26. If this run saved new prospects, offer to send them to my CRM. Send nothing before I say yes.
    - Hunter can already have sent the new prospects to my CRM (step 3). If you can read my CRM, send only the prospects that are not in it yet.
    - If Hunter is connected to my CRM (step 2) and the app is HubSpot, Pipedrive, Salesforce, Zoho or Zapier, use Push-Leads-To-CRM with `connected_app_id` and the `lead_ids` of this run. Send at most 100 `lead_ids` in each call. Call it without `confirmed` first. Call it again with `confirmed: true` only after I say yes.
    - In all other cases, add the prospects with your CRM tool, or give me a CSV file.

## Run this loop every week

27. At the end of the first run, tell me how to run this loop every week:
    - If you can schedule tasks, offer to run this prompt every Monday at 9:00 in my time zone.
    - If you cannot schedule tasks, tell me to paste this prompt again each week, or to use an agent that can schedule tasks.

    Each scheduled run stops at the checkpoint until I approve.

If a Hunter tool fails or gives a result that looks wrong, tell me. Offer to send a report with Report-API-Feedback (free). Send it only if I agree.
