# NDIA quarterly series

Source: [NDIA Supplement P](https://dataresearch.ndis.gov.au/reports-and-analyses/quarterly-report-supplements).
© National Disability Insurance Scheme Agency 2013. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), subject to the [NDIA exclusions](https://dataresearch.ndis.gov.au/copyright). SDAHC has selected and normalised figures, calculated shares and compared quarters.

Each history file contains the cutoff, retrieval time (UTC), original URL, SHA-256, review alerts and tables. The table key is the Supplement P number. AU is the published Total (National for P.3). Each row stores the Excel row number first, then values from column B in the order in scripts/sda/schema.json. The geography is column A. Only B:C of P.1 and B of P.2 are retained. P.1 row 89 is the ACT district, distinct from row 88. Missing and suppressed cells stay null with original cells under unavailable. P.3 is omitted when the September date is ambiguous. Never sum provider counts across jurisdictions.

| Table | Unit and meaning |
|---|---|
| P.1 | SDA in use and eligible but unused, by service district |
| P.2 | Annualised SDA commitments, AUD. Paid amounts are not covered |
| P.3 | Providers active in the period stated by NDIA |
| P.4, P.5, P.6 | Enrolled dwellings by building type, design and capacity, respectively |
| P.8 | Unfinished unenrolled dwellings, excluded from enrolled stock |
| P.9, P.10 | People with an identified need by status and decision design |

Regional rows are SA4. State subtotals and AU must not be added to regional counts. Public history is a consecutive subset of reviewed periods. The review report and regional CSV include held observations. The March baseline state sum of commitments is AUD 1 below the national figure. Always use the official national cell.
