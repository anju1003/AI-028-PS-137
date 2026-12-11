# Git guide - get the repo online in ~15 minutes

The brief requires: a repo named **AI-028-PS-137**, regular commits from **all three** members, shared on the email thread.
Each member runs the commands for THEIR modules from their own laptop/account so the history shows real authorship.
(Do not fake or backdate commits - evaluators and the viva can tell.)

## 1. One person (e.g. Anjana) creates the empty repo
GitHub -> New repository -> name `AI-028-PS-137` -> Private (add mentor + teammates as collaborators) or Public -> no README.
```bash
cd AI-028-PS-137          # the unzipped folder
git init -b main
git config user.name "Anjana Thomas"; git config user.email "anjana.thomas@btech.christuniversity.in"
git add README.md requirements.txt pytest.ini .gitignore docs/design_document.pdf DECISION_LOG.md PROJECT_PLAN.md
git commit -m "Week 1: design document, decision log, project plan"
git remote add origin https://github.com/<user>/AI-028-PS-137.git
git push -u origin main
```

## 2. Each member clones and commits their own modules
```bash
git clone https://github.com/<user>/AI-028-PS-137.git && cd AI-028-PS-137   # teammates
git config user.name "<Your Name>"; git config user.email "<your college email>"
```
**Alvin V Tharian**
```bash
git add matching_engine/__init__.py matching_engine/money.py matching_engine/models.py matching_engine/book.py
git commit -m "Domain models, money helpers and order-book data structure"
git add matching_engine/matching.py
git commit -m "Matching core: price-time priority, passive price, STP, market protection, tranches"
git add tests/helpers.py tests/test_business_rules.py   # your BR groups; whole file is fine
git commit -m "Tests for BR-01/02/08/09/10/16/17/18"
git push
```
**Anjana Thomas**
```bash
git pull
git add matching_engine/parser.py matching_engine/validator.py
git commit -m "Parser and validator with reason codes R01-R13"
git add matching_engine/engine.py
git commit -m "Engine: dispatch, modify, cancel, precedence and SL drain"
git add tests/test_cli.py tests/test_expected_output.py data/expected
git commit -m "CLI and golden-output tests"
git push
```
**Ann Liya Santu**
```bash
git pull
git add matching_engine/circuit.py matching_engine/stoploss.py
git commit -m "Circuit halt and stop-loss managers"
git add matching_engine/reports.py matching_engine/cli.py matching_engine/__main__.py run.py
git commit -m "Reports and CLI"
git add scripts data/securities.csv data/orders_*.txt data/demo_edge_cases.txt tests/test_invariants.py
git commit -m "Sample data generator, demo scenario, invariant tests"
git add DEMO_SCRIPT.md VIVA_PREP.md docs/demo_video.mp4 docs/project_summary.pdf
git commit -m "Demo video, demo script, viva notes, project summary"
git push
```
Afterwards keep committing small real changes (e.g. adapting to the Week-2 sample files) so history continues across weeks.

## 3. Verify
```bash
git log --format="%an | %s" | head -20     # all three names appear
python -m pytest                            # 69 passed
```
