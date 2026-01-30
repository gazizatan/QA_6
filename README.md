# Assignment 6 - Data-Driven and Cross-Browser Automated Testing

## Primary Website
- URL: https://practicetestautomation.com/practice-test-login/
- Interactive feature: Login form

> Note: If your class already uses this site, change `BASE_URL` in `src/ddt_login_test.py` and update `data/test_data.xlsx` expected messages accordingly.

## Test Data (Excel)
- File: `data/test_data.xlsx`
- Sheet: `LoginData`
- Columns:
  - `test_id`
  - `username`
  - `password`
  - `expected_outcome` (SUCCESS or ERROR)
  - `expected_message` (substring to assert)

## Positive and Negative Test Cases
- **TC01 (Positive):** Valid credentials -> SUCCESS, message contains "Logged In Successfully"
- **TC02 (Negative):** Invalid username -> ERROR, message contains "Your username is invalid!"
- **TC03 (Negative):** Invalid password -> ERROR, message contains "Your password is invalid!"

## How It Works
- Reads input and expected data from Excel using `openpyxl`
- Runs the same login test for each row
- Asserts actual outcome and message against expected values
- Logs PASS/FAIL per dataset
- Writes results to `reports/results_<timestamp>.csv`

## Setup
```bash
python3 -m pip install -r requirements.txt
```

## Run Locally (Selenium)
```bash
python3 src/ddt_login_test.py --run-env local --browser chrome --headless
```
Other browsers:
```bash
python3 src/ddt_login_test.py --run-env local --browser firefox
python3 src/ddt_login_test.py --run-env local --browser edge
```

## Run on BrowserStack (Cross-Browser)
1. Set credentials:
```bash
export BROWSERSTACK_USERNAME="your_username"
export BROWSERSTACK_ACCESS_KEY="your_access_key"
```
2. Run at least two browsers:
```bash
python3 src/ddt_login_test.py --run-env browserstack --browser chrome
python3 src/ddt_login_test.py --run-env browserstack --browser firefox
```

## Evidence to Submit (Task 2)
- Screenshot(s) from BrowserStack/Sauce Labs dashboard
- Video recording of execution
- Execution logs or test results from the dashboard

## Files to Submit
- `src/ddt_login_test.py`
- `data/test_data.xlsx`
- `reports/results_<timestamp>.csv`
- Screenshots + videos from the cloud platform
- This README (or PDF/DOC report)
- GitHub repository link or compressed archive
# QA_6
