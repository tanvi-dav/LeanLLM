"""Writes prompts.csv: 80 synthetic workplace prompts (40 designed as simple, 40 as complex).
'designed_as' is only my intention when writing them; the real label comes from judging the answers."""
import csv

SIMPLE = [
    'Reword this email to sound friendlier: "Send me the report by 5pm. I need it today."',
    'Rewrite this sentence to be more formal: "Hey, can we push the meeting to next week? Something came up."',
    'Fix the grammar and spelling: "Their going to send the invoice\'s tomorow, so we should of recieved them by friday."',
    'Summarise in one sentence: "The office will be closed on Monday 3 March for maintenance work on the heating system. Staff should work from home that day. The building will reopen as normal on Tuesday at 8am."',
    'Shorten this to under 20 words: "I just wanted to reach out and let you know that, unfortunately, I won\'t be able to attend the training session on Thursday afternoon because of a clash with a client meeting."',
    'Translate into French: "Thank you for your order. It will be delivered within three working days."',
    'Write a subject line for an email asking the team to submit their timesheets by Friday.',
    'Turn these notes into three bullet points: "budget approved, project starts in April, need two more developers, Sarah leads design"',
    'What is the Excel formula to add up the values in cells B2 to B20?',
    'Rephrase this to sound more confident: "I think maybe we could possibly try a new approach, if that\'s okay."',
    "Write a polite out-of-office reply for when I'm on annual leave until 14 April.",
    'Proofread: "Please find attatched the agenda for tomorows meeting. Let me know if their are any changes."',
    'Summarise this in two bullet points: "Sales rose 4% in the quarter. Online orders grew fastest, while in-store sales were flat. Returns fell slightly after the new policy was introduced."',
    'Suggest a short, friendly name for a team channel about office social events.',
    'Convert 45 minutes into hours as a decimal.',
    'Write a one-line thank-you message to a colleague who covered my shift.',
    'Make this sentence clearer: "The thing we talked about in the meeting about the stuff for the client needs doing soon."',
    'How do I freeze the top row in Excel?',
    'Rewrite this as a professional Teams message: "anyone know where the printer toner is?? its run out again"',
    'What does the abbreviation "EOD" mean in a work email?',
    'Turn this into a numbered list: "log in, open the expenses tab, upload your receipt, choose a cost code, submit for approval"',
    'Write a short reminder that the fire drill is at 11am tomorrow.',
    'Reword to remove jargon: "We need to leverage our synergies to move the needle on KPIs going forward."',
    'Give me three alternative words for "important" in a formal report.',
    'Write a polite message declining a meeting invitation because of a prior commitment.',
    'Summarise in one sentence: "Following feedback from staff, the canteen will now open at 7.30am instead of 8am, and will offer more vegetarian options from next month."',
    'Change this from passive to active voice: "The decision was made by the board to delay the launch."',
    'What is 15% of £2,400?',
    'Format this date in UK style: 2026-03-07.',
    'Write a short welcome message for a new team member called Sam who joins on Monday.',
    'Make this email shorter: "Hi all, I hope you are all well and having a good week. I am just writing to remind everyone that the quarterly team meeting is happening next Wednesday at 2pm in Room 4. Please do try to come along if you can. Thanks very much."',
    'Correct the punctuation: "lets meet at 3 pm in the main office bring your laptops"',
    "Write a title for a slide about this year's customer satisfaction results.",
    'Rewrite this feedback to be more constructive: "Your report was confusing and too long."',
    'List the days of the week that fall between Tuesday and Saturday.',
    'Paraphrase: "Employees must complete the data protection training before 30 June."',
    'Write a short calendar invite description for a 30-minute weekly check-in.',
    'Translate into Spanish: "The meeting has been moved to Thursday."',
    'What is the keyboard shortcut to undo in Microsoft Word on Windows?',
    'Tidy up this sentence: "So basically the client said they want it like done by next week or something."',
]

COMPLEX = [
    'Our customer complaints rose from 120 in Q1 to 210 in Q2, while orders rose from 8,000 to 9,500. Calculate the complaint rate for each quarter and explain whether customer service is getting worse.',
    'Summarise this contract clause and flag any legal risks for us as the supplier: "The Supplier shall indemnify the Customer against all losses, howsoever arising, without limit, including indirect and consequential losses."',
    'We have three suppliers: A costs £12,000 a year with 99% uptime, B costs £9,000 with 97% uptime, and C costs £10,500 with 98.5% uptime plus 24/7 support. Recommend one for a hospital appointment-booking system and justify the choice.',
    'Write a Python function that removes duplicate email addresses from a list, ignoring case, while keeping the original order.',
    'This Python code raises an error. Explain why and fix it:\ntotal = 0\nfor i in range(5):\n    total += str(i)\nprint(total)',
    'Draft a three-step plan to reduce staff turnover in a call centre where 40% of new starters leave within six months. Explain the reasoning behind each step.',
    'Analyse the risks of moving our customer database from an on-premises server to a public cloud provider, covering security, cost and compliance with UK GDPR.',
    'Our website conversion rate dropped from 3.2% to 2.1% after a redesign, but traffic rose 30%. Did revenue go up or down if average order value stayed at £50? Show your working.',
    'Explain the difference between a DPIA and a privacy notice under UK GDPR, and when an organisation needs each one.',
    'Write an SQL query that returns the top five customers by total spend in 2025 from the tables customers(id, name) and orders(id, customer_id, amount, order_date).',
    "A project is 6 weeks behind schedule with 10 weeks left, and the team can't grow. Suggest options for recovering the timeline and the trade-offs of each.",
    'Compare the pros and cons of a four-day working week for a 200-person software company, and give a recommendation.',
    'Our survey shows 72% of staff are satisfied overall, but satisfaction in the operations team is 41%. Suggest possible causes and how we could investigate them.',
    'Write a short business case for buying a £15,000 piece of software that saves 5 staff 3 hours each per week, assuming staff cost £25 an hour. Include the payback period.',
    'Explain why month-on-month sales figures might be misleading for a seasonal business, and suggest a better way to report them.',
    'Review this argument and identify its logical flaws: "Since we started the new training programme, sales went up. So the training caused the increase, and we should make it mandatory."',
    'Design a simple process for approving expense claims over £500, including who approves, what checks happen, and how to prevent fraud.',
    'Write a regular expression that matches UK postcodes, and explain each part of it.',
    'We need to choose between building an internal tool and buying a SaaS product. List the factors we should consider and how to weigh them.',
    'Product X sells 50 units a week, supplier lead time is 3 weeks, and we want 1 week of safety stock. What reorder point should we set, and why?',
    'Explain the trade-offs between accuracy and fairness when using a machine-learning model to shortlist job applicants.',
    'Draft a sensitive email to a team announcing that a popular project has been cancelled due to budget cuts, keeping morale as high as possible.',
    "Identify what's wrong with this Excel formula and fix it: =VLOOKUP(A2, Sheet2!A:B, 3, FALSE)",
    'Explain how a phishing attack typically works, and give five practical steps staff can take to avoid being caught out.',
    'Estimate the annual carbon emissions of running 10 office laptops 8 hours a day, 230 days a year, at 50W each, using a grid intensity of 0.2 kg CO2e per kWh. Show your working.',
    'Summarise the key arguments for and against allowing staff to use generative AI tools at work, and propose a balanced policy.',
    'We have 3 developers and 5 features estimated at 2, 3, 5, 8 and 13 days. Each developer has 9 working days this sprint. Plan the sprint to deliver the most value and explain your choices.',
    'Write a JavaScript function that checks whether a password is at least 12 characters long and contains a number and a symbol.',
    'A customer says our invoice overcharged them: they ordered 120 units at £4.50 each with a 10% discount on orders over 100 units, and were charged £540. Were they overcharged, and by how much?',
    'Explain what could cause a sudden spike in our cloud computing bill and how we could investigate it.',
    'Create an interview question to assess problem-solving for a junior data analyst, and describe what a strong answer would include.',
    'Our net promoter score fell from +32 to +18 in a year. Suggest the most likely areas to investigate and the data we would need.',
    'Explain the difference between correlation and causation using an example from retail, and why it matters for business decisions.',
    'Draft a risk register entry for a key supplier going out of business, including likelihood, impact and mitigations.',
    'Rewrite this paragraph for a board-level audience and add a clear recommendation: "The IT team have looked at the servers and they are old and might fail. We could replace them or move to the cloud. Both cost money."',
    'Analyse this monthly sales data and explain the trend: January 120, February 135, March 128, April 160, May 172, June 158.',
    'Debug this SQL and explain the problem: SELECT department, AVG(salary) FROM staff WHERE AVG(salary) > 40000 GROUP BY department;',
    'Explain how we could measure whether a new customer-service chatbot is actually helping, including metrics and how to avoid misleading results.',
    "A colleague's spreadsheet model shows a 300% return on a marketing campaign. List the questions you would ask to check whether that figure is believable.",
    'Propose how a small charity could use data to decide which fundraising events to keep, and what data it should start collecting.',
]

assert len(SIMPLE) == 40 and len(COMPLEX) == 40
with open("prompts.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["id", "designed_as", "prompt"])
    for i, p in enumerate(SIMPLE, 1):
        w.writerow([i, "simple", p])
    for i, p in enumerate(COMPLEX, 41):
        w.writerow([i, "complex", p])
print("wrote prompts.csv (80 prompts)")
