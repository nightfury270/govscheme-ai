# Import the 2,066-scheme catalogue

The project includes an importer for a public, third-party processed dataset reporting **2,066 records** (527 central and 1,539 state/UT). It is derived from myScheme content but is **not** a live government feed and is not guaranteed to be the complete current portal catalogue.

## Import into the app database

Run this after installing backend requirements, with the backend virtual environment active:

```bash
cd backend
python import_myscheme_catalogue.py
```

The importer downloads the CSV from the source repository and inserts/updates records in the same SQLite or PostgreSQL database configured by `DATABASE_URL`. It refuses to import if fewer than 1,500 rows are downloaded. Then restart the API and check `GET /api/health` and `GET /api/schemes?limit=1`.

Source dataset: https://github.com/Aryan-Pardeshi/gov-myscheme-dataset
Original government portal: https://www.myscheme.gov.in/
Current portal catalogue dashboard: https://reports.myscheme.gov.in/

**Data quality:** Each record includes a source link where provided. Extracted eligibility, benefits, documents and process text may be incomplete or stale. Verify the exact current rules and application details on the linked official source. Do not treat similarity scores as eligibility decisions.
