# fqhc-map-data

Weekly cached copy of HRSA health center sites for the Proactive FQHC map.

- Source: HRSA bulk file `Health_Center_Service_Delivery_and_LookAlike_Sites.csv` (data.hrsa.gov).
- `.github/workflows/weekly.yml` runs every Monday at 06:00 UTC, and on demand (Actions → Run workflow).
- `scripts/build.py` (Python standard library only) writes `data/sites-<STATE>.json` (one slim record per active
  site: name, address, city, state, zip, phone, url, location_type, site_type, hcc_type, health_center, lat, lon) and
  `data/meta.json` (source last-modified, build time, totals per state, the CSV columns used).
- Safety: the build stops and keeps the old files if a required column is missing, if there are fewer than
  15,000 active sites, or fewer than 90% of the previous total. The workflow commits only when data changed.

Not wired into the site yet: the repository is private, so visitors' browsers cannot read it directly.
