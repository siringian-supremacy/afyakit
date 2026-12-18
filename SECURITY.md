# Security & Privacy Policy

AfyaKit is designed so that patient data never leaves the user's machine:

- **No network calls.** The library and CLI contain no HTTP client usage.
  DHIS2 payloads are written to a local file for the user to upload
  through their own authorised channel.
- **No telemetry, no accounts, no cloud.**
- Sample data in this repository is entirely synthetic.

## Handling real data
Users are responsible for following their facility, county and national
data-protection procedures (in Kenya, the Data Protection Act, 2019).
Do not commit register exports to version control; `.gitignore` excludes
cleaned outputs as a safety net, not a guarantee.

## Reporting a vulnerability
Open a GitHub issue labelled `security` (without patient data) or contact
the maintainer directly. We aim to acknowledge within 7 days.
