"""Download and import a published 2,066-record MyScheme-derived catalogue.

Source repository: https://github.com/Aryan-Pardeshi/gov-myscheme-dataset
Original portal: https://www.myscheme.gov.in/

This is a third-party processed extract, not a live government API feed. Verify
records and current rules against the linked official scheme page before use.
"""
import csv, io, re, sys, urllib.request
from datetime import date
from sqlalchemy import text
from app.database import Base, engine, SessionLocal
from app.models import Scheme

CSV_URL = 'https://raw.githubusercontent.com/Aryan-Pardeshi/gov-myscheme-dataset/main/gov_myscheme_data.csv'
STATE_NAMES = ['Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka','Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura','Uttar Pradesh','Uttarakhand','West Bengal','Andaman and Nicobar Islands','Chandigarh','Dadra and Nagar Haveli and Daman and Diu','Delhi','Jammu and Kashmir','Ladakh','Lakshadweep','Puducherry']

def pick(row, *keys):
    for key in keys:
        value = row.get(key)
        if value and str(value).strip(): return str(value).strip()
    return ''

def slugify(value):
    return re.sub(r'[^a-z0-9]+', '-', value.lower()).strip('-')[:175] or 'scheme'

def split_items(value):
    if not value: return []
    parts = re.split(r'\s*(?:\n|;|\|)\s*', value)
    return [p.strip(' •-\t') for p in parts if p.strip(' •-\t')][:30]

def main():
    print('Downloading published catalogue CSV...')
    req = urllib.request.Request(CSV_URL, headers={'User-Agent':'GovSchemeAI-StudentProject/1.0'})
    with urllib.request.urlopen(req, timeout=90) as response:
        raw = response.read()
    text_data = raw.decode('utf-8-sig', errors='replace')
    rows = list(csv.DictReader(io.StringIO(text_data)))
    if len(rows) < 1500:
        raise SystemExit(f'Safety check failed: only {len(rows)} source rows received; database not changed.')
    print(f'Source CSV rows received: {len(rows)}; mapped records will be upserted by scheme slug.')
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    inserted = updated = 0
    try:
        for row in rows:
            name = pick(row, 'Scheme Name', 'scheme_name', 'name')
            if not name: continue
            raw_level = pick(row, 'Level', 'level').lower()
            jurisdiction_field = pick(row, 'State / UT / Ministry', 'State/UT/Ministry', 'ministry', 'state')
            central = 'central' in raw_level or 'central' in jurisdiction_field.lower()
            matched_state = next((st for st in STATE_NAMES if st.lower() in jurisdiction_field.lower()), None)
            jurisdiction = 'Central' if central else (matched_state or jurisdiction_field or 'State/UT')
            tags = pick(row, 'Tags / Categories', 'Tags', 'Category', 'category')
            category = (re.split(r'[,;|]', tags)[0].strip() if tags else 'Other')[:100]
            official = pick(row, 'Official Link', 'official_url', 'Official URL')
            myscheme = pick(row, 'MyScheme URL', 'myscheme_url')
            official_url = official or myscheme or 'https://www.myscheme.gov.in/search'
            eligibility = pick(row, 'Eligibility Criteria', 'eligibility')
            general = pick(row, 'Eligibility (General)', 'Eligibility General')
            exclusions = pick(row, 'Exclusions / Ineligibility', 'Exclusions')
            elig_items = split_items(eligibility) or split_items(general)
            if exclusions: elig_items.append('Exclusions: ' + exclusions[:1500])
            if not elig_items: elig_items = ['Refer to the official scheme guidelines; eligibility details require verification.']
            slug = pick(row, 'Scheme Slug', 'slug') or slugify(name)
            existing = db.query(Scheme).filter_by(slug=slug).first()
            if existing is None:
                # Resolve rare slug collisions without discarding records.
                base_slug, n = slug, 2
                while db.query(Scheme).filter_by(slug=slug).first():
                    slug = f'{base_slug}-{n}'; n += 1
            values = dict(
                slug=slug, name=name[:300], ministry=jurisdiction_field[:300] or ('Government of India' if central else 'State Government'),
                category=category, jurisdiction=jurisdiction[:100], states=[] if central else ([matched_state] if matched_state else []),
                summary=pick(row, 'Description', 'Summary', 'description') or 'See the linked scheme page for the official description.',
                benefits=pick(row, 'Benefits', 'benefits') or 'Refer to the official scheme page for current benefit details.',
                eligibility=elig_items, documents=split_items(pick(row, 'Documents Required', 'documents')) or ['Check the official scheme page for required documents.'],
                application_steps=split_items(pick(row, 'Application Process', 'application_process')) or ['Follow the application instructions on the official scheme page.'],
                official_url=official_url[:1000], source_name='MyScheme-derived public dataset; verify with official source',
                source_checked=str(date.today()), active=True, provenance='third_party_myscheme_extract'
            )
            if existing:
                for key, value in values.items(): setattr(existing, key, value)
                updated += 1
            else:
                db.add(Scheme(**values)); inserted += 1
            if (inserted + updated) % 200 == 0: db.commit(); print(f'Processed {inserted+updated}/{len(rows)}')
        db.commit()
        total = db.query(Scheme).filter_by(active=True).count()
        print(f'Import complete. CSV rows: {len(rows)} | inserted: {inserted} | updated: {updated} | active DB records: {total}')
        if total < 1500: raise SystemExit('Import finished but active database count is below 1,500. Review CSV mapping and duplicate scheme names.')
    finally: db.close()

if __name__ == '__main__': main()

