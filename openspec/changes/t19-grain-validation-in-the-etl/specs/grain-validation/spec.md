## ADDED Requirements

### Requirement: T19 Grain validation in the ETL
The project SHALL deliver T19 (issue #19): Grain validation in the ETL.

#### Scenario: T19 acceptance criteria are met
- WHEN T19 is reviewed against its acceptance criteria
- THEN All checks implemented
- AND Test proving a deliberately duplicated join makes the ETL fail
- AND Messages say which check failed and by how much
