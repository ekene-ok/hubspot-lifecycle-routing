# HubSpot workflows

How to build the rules in HubSpot's workflow editor. They follow the specs proposed in the [CRM data hygiene audit](https://github.com/ekene-ok/crm-data-hygiene-audit/blob/main/docs/03_hubspot_workflow_specs.md), now with a lead score and capacity-aware routing. Plan requirements are noted where a feature depends on the HubSpot subscription.

## Before you start

1. Run `python src/hubspot_setup.py --apply` with a developer test account token to create the custom properties
2. Build the lead score in HubSpot's lead scoring tool with two groups that match `config/scoring.yaml`: **Fit** (company size, job role, work email) and **Engagement** (pricing page views, webinar attendance, workspace usage). Lead scoring with separate fit and engagement groups needs Marketing Hub or Sales Hub Professional or Enterprise
3. Add the sales reps as users with paid Sales seats, in two teams: **Large accounts** (Ava, Marcus, Ines) and **Inbound** (Priya, Jonah, Leah, Sam)

## WF-1: become an MQL

| | |
|---|---|
| **Object** | Contact |
| **Trigger** | Lead score is 40 or more, **or** form submission on the demo request form |
| **Actions** | Set Lifecycle stage to Marketing Qualified Lead |
| **Why 40** | Contacts at 40 and up became customers at 7.7% to 16.7%, against 1.2% to 3.1% below it ([results/score_bands.csv](../results/score_bands.csv)) |

## WF-2: assign an owner

| | |
|---|---|
| **Object** | Contact |
| **Trigger** | Lifecycle stage becomes Marketing Qualified Lead **and** Contact owner is unknown |
| **Actions** | 1. If the associated company has an owner, copy it to the contact and set Routing rule to "Existing account owner". 2. Else if company size is 201 or more, **Rotate record to owner** across the Large accounts team, by region. 3. Otherwise rotate across the Inbound team. 4. Set MQL first-touch due to now plus 24 hours. 5. Notify the owner |
| **Capacity** | HubSpot's rotate action does not check workload. Review the owner load report weekly and remove a rep from the rotation when they hold 40 or more open MQLs |
| **Requirements** | Rotate record to owner needs Sales Hub Professional or Enterprise |

## WF-3: 24-hour follow-up alert

| | |
|---|---|
| **Object** | Contact |
| **Trigger** | MQL first-touch due is in the past **and** no call, email or meeting logged since becoming an MQL |
| **Actions** | 1. Create a task for the owner. 2. Notify their manager. 3. After another 24 hours with no touch, set Lifecycle stage back to Lead (clear the stage first, then set it) and enrol the contact in nurture emails |

## WF-4: product-qualified accounts

| | |
|---|---|
| **Object** | Company |
| **Trigger** | Active users (30 days) is 6 or more **and** recordings (30 days) is 25 or more **and** plan is Free, Creator or Pro |
| **Actions** | 1. Set Product qualified to Yes. 2. If no owner, rotate across the Inbound team. 3. Task: "Product-qualified account: review usage and reach out within 2 business days" |
| **Depends on** | Product usage synced to company properties daily |
