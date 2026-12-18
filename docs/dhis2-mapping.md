# DHIS2 mapping guide

AfyaKit builds a [DHIS2 `dataValueSets`](https://docs.dhis2.org/en/develop/using-the-api/dhis-core-version-master/data.html)
payload offline. You upload it through your own authorised DHIS2/KHIS
account when connectivity allows — AfyaKit never connects anywhere.

## 1. Get your UIDs
From your DHIS2 instance (or your sub-county health records officer):
- **orgUnit UID** for your facility (11 characters)
- **dataElement UIDs** for each indicator you report

## 2. Write a mapping file
Indicator names are the ones AfyaKit generates: `total_attendances`,
`diagnosis_<ICD10>`, `sex_M`, `sex_F`.

```json
{
  "total_attendances": "TotAttend01",
  "diagnosis_B54": "MalariaUnsp",
  "diagnosis_J18": "Pneumonia01",
  "sex_F": "AttendFem01",
  "sex_M": "AttendMal01"
}
```
(Placeholder UIDs above — replace with your instance's real UIDs.
Unmapped indicators cause an explicit error, never a silent skip.)

## 3. Build the payload
```bash
afyakit dhis2 register.csv --org-unit JujaHC00001 --period 2026-11 \
        --map mapping.json -o payload-2026-11.json
```

## 4. Upload (when online, with your own credentials)
```bash
curl -u "$DHIS2_USER:$DHIS2_PASS" -H "Content-Type: application/json" \
     -d @payload-2026-11.json \
     "https://your-dhis2-instance/api/dataValueSets"
```
Always dry-run first with `?dryRun=true` appended to the URL, and verify
totals against your paper tally before submitting.
