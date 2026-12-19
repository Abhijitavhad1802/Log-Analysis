# MITRE ATT&CK and Cyber Kill Chain mapping

Every stored event, every alert and every IOC row carries three derived fields:
`technique_id`, `tactic` and `kill_chain`. They are produced in one place,
`core/mitre.py`, so the logic is identical for file uploads, tailed files and
SIEM pushes.

## How a technique is chosen

1. A detection rule lists explicit technique IDs in its `mitre` key
   (`data/playbooks/playbooks_enterprise.json`), or a signature carries one, or a
   SIEM supplies it (Wazuh `rule.mitre.id`, Elastic `threat.technique.id`,
   QRadar/Sentinel technique or tactic fields).
2. `mitre.resolve()` validates IDs against the catalog `data/mitre/techniques.txt`
   (336 techniques, each assigned to its ATT&CK tactic(s)).
3. Tactic hints from a SIEM (`InitialAccess`, `initial-access`, `TA0001`) are
   normalised and added, never allowed to override the catalog.
4. If there is no technique evidence and no hint, the event stays **unmapped**.
   Nothing is guessed.

Legacy playbook rules without a `mitre` key fall back to the base-name map in
`data/mitre/rule_technique_map.json`. A rule with an empty `mitre` list is
deliberately untagged (for example operational OCFS rules).

## ATT&CK tactic to Kill Chain phase

ATT&CK is finer grained than the 2011 Kill Chain, so several tactics share a phase.
The mapping lives in `TACTIC_TO_KILL_CHAIN` in `core/mitre.py` and can be tuned there.

| ATT&CK tactic (14) | Kill Chain phase |
|---|---|
| Reconnaissance | Reconnaissance |
| Resource Development | Weaponization |
| Initial Access | Delivery |
| Execution, Privilege Escalation | Exploitation |
| Persistence, Defense Evasion | Installation |
| Command and Control | Command & Control |
| Credential Access, Discovery, Lateral Movement, Collection, Exfiltration, Impact | Actions on Objectives |

## Enterprise rule pack

`data/playbooks/playbooks_enterprise.json` holds 128 rules. It is always loaded
and always evaluated **first**, so a precise technique-tagged rule wins over a
legacy generic one (matching is first-match). Each rule has `tests.match` and
`tests.no_match` samples; the generator validates that regexes compile, technique
IDs exist in the catalog, positives match, negatives do not, and no pattern is
slow on hostile input.

| Tactic | Rules touching it |
|---|---|
| Reconnaissance | 7 |
| Resource Development | 4 |
| Initial Access | 14 |
| Execution | 14 |
| Persistence | 23 |
| Privilege Escalation | 26 |
| Defense Evasion | 26 |
| Credential Access | 13 |
| Discovery | 7 |
| Lateral Movement | 8 |
| Collection | 6 |
| Command and Control | 13 |
| Exfiltration | 5 |
| Impact | 8 |

A rule can touch several tactics, so the counts add up to more than 128. Eight
`ENT-SIEM-*` rules cover SIEM-originated text (Wazuh rootcheck/FIM, QRadar
high-magnitude offenses, Sentinel Fusion, Elastic credential-dump alerts,
threat-intel matches, IdP risk detections, phishing alerts).

Coverage caveat: Reconnaissance and Resource Development are mostly external
activity, so detection from internal telemetry is lower fidelity than the other
twelve tactics.

## Where it shows up

- Logs table, log detail view and "copy log": technique, tactic, kill chain.
- Alerts list and alert detail.
- Threats feed and TTP detection page.
- IOC detection: every indicator row (IPs, scans, brute force, malware, URLs,
  exfiltration) is enriched with the tactics, techniques and kill-chain stages
  observed for its source IP within the configured look-back window
  (`IOC_LOOKBACK_DAYS`).
- Correlation engine: incidents are built from the stored tactic, not a re-guess.
