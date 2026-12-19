# OPPORTUNITY ASSIGNMENTS (fixed: do not substitute)

Each member builds EXACTLY these 7 opportunities. Use the exact `id`, `title`, `category` and `provider` below.
The "site hint" is only a starting point from memory: it has NOT been verified. Find the provider's current official page (search the web, then open it), and use only that page for requirements and dates.

## Member 1 (`data/opportunities/m1.json`, `data/sources/<id>.txt`)
| id | title | category | provider | site hint |
| --- | --- | --- | --- | --- |
| m1-chevening | Chevening Scholarships | Scholarship | UK Foreign, Commonwealth and Development Office | chevening.org |
| m1-gsoc | Google Summer of Code | Internship | Google | summerofcode.withgoogle.com |
| m1-cern-summer-student | CERN Summer Student Programme | Internship | CERN | home.cern |
| m1-rotary-peace | Rotary Peace Fellowships | Fellowship | Rotary International | rotary.org |
| m1-imagine-cup | Microsoft Imagine Cup | Competition | Microsoft | imaginecup.microsoft.com |
| m1-turkiye-burslari | Turkiye Burslari Scholarships | Scholarship | Government of Turkiye | turkiyeburslari.gov.tr |
| m1-erasmus-mundus | Erasmus Mundus Joint Masters | Funded Programme | European Education and Culture Executive Agency | eacea.ec.europa.eu |

## Member 2 (`data/opportunities/m2.json`)
| id | title | category | provider | site hint |
| --- | --- | --- | --- | --- |
| m2-commonwealth-masters | Commonwealth Master's Scholarships | Scholarship | Commonwealth Scholarship Commission (UK) | cscuk.fcdo.gov.uk |
| m2-daad-study | DAAD Study Scholarships | Scholarship | DAAD (German Academic Exchange Service) | daad.de |
| m2-mitacs-globalink | Mitacs Globalink Research Internship | Research | Mitacs (Canada) | mitacs.ca |
| m2-un-internship | United Nations Internship Programme | Internship | United Nations | careers.un.org |
| m2-nasa-space-apps | NASA International Space Apps Challenge | Competition | NASA | spaceappschallenge.org |
| m2-stipendium-hungaricum | Stipendium Hungaricum Scholarship | Funded Programme | Tempus Public Foundation (Hungary) | stipendiumhungaricum.hu |
| m2-fulbright-pakistan | Fulbright Foreign Student Program (Pakistan) | Fellowship | USEFP / U.S. Department of State | usefp.org |

## Member 3 (`data/opportunities/m3.json`)
| id | title | category | provider | site hint |
| --- | --- | --- | --- | --- |
| m3-gates-cambridge | Gates Cambridge Scholarship | Scholarship | Gates Cambridge Trust | gatescambridge.org |
| m3-mext | MEXT Japanese Government Scholarship | Scholarship | Ministry of Education, Japan | studyinjapan.go.jp |
| m3-aga-khan-isp | Aga Khan Foundation International Scholarship Programme | Scholarship | Aga Khan Foundation | the.akdn |
| m3-daad-rise | DAAD RISE Germany | Research | DAAD | daad.de |
| m3-global-ugrad | Global UGRAD Exchange Programme (Pakistan) | Exchange | USEFP / U.S. Department of State | usefp.org |
| m3-hult-prize | Hult Prize | Competition | Hult Prize Foundation | hultprize.org |
| m3-csc-china | Chinese Government Scholarship (CSC) | Funded Programme | China Scholarship Council | campuschina.org |

## Rules
* If the provider's page is gone or no cycle is currently published, use the most recent published cycle, say so in `description`, and mention it in KNOWN LIMITS. Never replace the opportunity and never invent facts.
* Requirements come from the official eligibility text only. Copy `source_quote` word for word. Use the field table in the contract; rules that cannot be expressed go in as `documents` or `other` with operator `manual`.
* `official_url` must be the exact official page you read (https). `last_checked` and `last_verified` = the date you read it (use `config.today()`'s date if you cannot tell).
* Provide 5 to 9 requirements per opportunity. Application documents are `documents`/`manual` with classification `preferred` (see contract section 7). Use `examples/*.json` for the exact format. Include at least one `preferred` requirement across your 7, and a documents checklist.
* Write `data/sources/<id>.txt` (at least 150 words) from the same official page text.
* A human must open every `official_url` afterwards and confirm quotes and dates.
