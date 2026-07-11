# Internal Threat Intel Notes (RAG Knowledge Base Seed)

## Ransomware playbook baseline
Modern ransomware intrusions typically follow initial access via phishing or
exposed RDP, followed by credential dumping, lateral movement via remote
services, disabling of backups/shadow copies (Inhibit System Recovery), and
finally mass file encryption (Data Encrypted for Impact). Fast containment
(host isolation within minutes of detonation indicators) is the single
biggest factor in limiting blast radius.

## Phishing indicators worth escalating automatically
Newly registered domains, lookalike domains (typosquatting of company brand),
attachments with macro-enabled Office documents, and links using URL
shorteners in unsolicited emails to finance or executive staff are
high-confidence phishing indicators that should bypass low-priority queues.

## Credential theft and brute force correlation
A single failed login is noise. Failed logins from the same source IP across
more than 5 distinct accounts within 10 minutes, or any successful login
immediately following a burst of failures ("impossible travel" or brute
force success pattern), should be treated as credential compromise until
proven otherwise.

## Insider threat behavioral baseline
Insider threat indicators are rarely single alerts - they are patterns:
after-hours access to sensitive repositories, unusually large data exports
just before a resignation date, or access to systems outside an employee's
normal role. Correlate HR events (resignation, termination) with data access
logs when available.

## Command and control detection notes
Beaconing traffic (regular-interval outbound connections to a small set of
destinations, especially over uncommon ports or with encoded DNS queries) is
a strong C2 indicator even without a known-bad IOC match, because it
indicates automated agent behavior distinct from human browsing patterns.

## Cloud attack patterns
Common cloud attack chains start with a leaked or overly permissive service
account key, followed by IAM enumeration, privilege escalation via
misconfigured roles, and finally either data exfiltration from storage
buckets or resource hijacking (cryptomining). Excessive IAM policy
enumeration API calls in a short window is an early warning sign.
