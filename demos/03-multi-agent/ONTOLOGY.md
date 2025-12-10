# Knowledge Graph Ontology Reference

## Graph Structure

### Node Types

```
System (4 nodes)
  ├─ name: string
  ├─ description: string
  └─ status: operational|degraded|down

Component (8 nodes)
  ├─ name: string
  ├─ description: string
  └─ version: string

Problem (6 nodes)
  ├─ name: string
  ├─ description: string
  ├─ severity: critical|high|medium|low
  ├─ symptoms: list
  └─ common_causes: list

Solution (7 nodes)
  ├─ name: string
  ├─ description: string
  ├─ steps: list
  ├─ estimated_time: string
  └─ success_rate: string
```

### Relationships

```
System -[HAS_COMPONENT]-> Component
Problem -[AFFECTS]-> Component
Solution -[FIXES]-> Problem
Solution -[REQUIRES]-> Component
Problem -[RELATED_TO]-> Problem
```

## Current Data

### Systems
1. **Authentication** - User login system
2. **Payment** - Billing and payments
3. **Email** - Notification delivery
4. **Database** - Data storage

### Problems
1. **LoginFailure** (high) - Can't log in
2. **PasswordResetNotReceived** (medium) - No reset email
3. **PaymentDeclined** (high) - Payment failed
4. **SlowPerformance** (medium) - App is slow
5. **EmailNotSent** (medium) - Missing emails
6. **TwoFactorCodeInvalid** (high) - 2FA not working

### Solutions
1. **ResetPassword** - Reset via email (95% success)
2. **CheckSpamFolder** - Check spam (70% success)
3. **VerifyPaymentMethod** - Update payment (85% success)
4. **ClearBrowserCache** - Clear cache (60% success)
5. **RetryEmailDelivery** - Retry email (80% success)
6. **SyncDeviceTime** - Fix time sync (90% success)
7. **UnlockAccount** - Unlock locked account (100% success)

## Example Cypher Queries

### Find all login problems
```cypher
MATCH (p:Problem)-[:AFFECTS]->(c:Component {name: 'LoginService'})
RETURN p.name, p.severity, p.symptoms
```

### Get solutions for a problem
```cypher
MATCH (s:Solution)-[:FIXES]->(p:Problem {name: 'LoginFailure'})
RETURN s.name, s.steps, s.estimated_time
```

### Find related problems
```cypher
MATCH (p1:Problem {name: 'LoginFailure'})-[:RELATED_TO]-(p2:Problem)
RETURN p2.name, p2.description
```

### Get system components
```cypher
MATCH (s:System {name: 'Authentication'})-[:HAS_COMPONENT]->(c:Component)
RETURN c.name, c.version
```

## Adding New Data

### Add a Problem
```yaml
problems:
  - name: NewProblem
    description: Description of the issue
    severity: high
    symptoms:
      - "Symptom 1"
      - "Symptom 2"
    common_causes:
      - "Cause 1"
      - "Cause 2"
    affects: ComponentName
```

### Add a Solution
```yaml
solutions:
  - name: NewSolution
    description: How to fix it
    steps:
      - "Step 1"
      - "Step 2"
      - "Step 3"
    estimated_time: "5-10 minutes"
    success_rate: "85%"
    fixes: ProblemName
    requires: ComponentName
```

### Link Related Problems
```yaml
problem_relationships:
  - source: Problem1
    target: Problem2
    type: RELATED_TO
    reason: "Why they're related"
```
