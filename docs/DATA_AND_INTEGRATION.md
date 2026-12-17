# Government scheme data: provenance and full-catalogue integration

## What this build contains

The included `backend/data/schemes.json` contains 12 curated starter records. Each includes a scheme title, responsible ministry, category, short orientation summary, high-level eligibility notes, document checklist, next-step guidance and an official source URL. It is not an exhaustive catalogue. Do not describe it as all Indian government schemes.

## Official catalogue reference

The myScheme public portal currently displays a catalogue count above 5,150, including central and State/UT schemes. Its own terms state that automated scraping/copying is prohibited unless expressly authorised in writing. myScheme support material says platform integration can be performed using its API through API Setu after registration and authorised access.

- myScheme search portal: https://search.myscheme.gov.in/
- myScheme terms: https://search.myscheme.gov.in/terms-of-use
- API Setu documentation: https://docs.apisetu.gov.in/document-central/explore-apisetu/Introduction.html
- myScheme support Q&A (API Setu integration): https://cdn.digitalindiacorporation.in/wp-content/uploads/2025/01/Ask-Our-Experts_-QA-myScheme.pdf

## Integration procedure after credentials are approved

1. Register the project/team with API Setu and request the relevant myScheme API product.
2. Review the API's permitted use, data licence, rate limits, authentication, field schema and update policy.
3. Put the authorised API base URL and credentials in backend environment variables (`MYSCHEME_API_BASE`, `MYSCHEME_API_KEY`). Never commit secrets.
4. Implement a provider adapter against the exact approved API specification. Validate every returned field and preserve source identifiers, timestamps and original official links.
5. Store imported scheme records with provenance, fetched timestamp, source version and a review status. Do not silently overwrite prior versions.
6. Add a scheduled sync only if the API terms permit it. Log errors and flag changed policy text for human review.
7. Expand eligibility automation only from reviewed, versioned rules. Unknown conditions must remain unknown.

This package includes an integration status endpoint and configuration placeholders, but does not claim that API credentials have been issued or that a full catalogue sync has taken place.
