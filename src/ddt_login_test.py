import argparse
import csv
import os
import time
from datetime import datetime

from openpyxl import load_workbook
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "https://practicetestautomation.com/practice-test-login/"
DEFAULT_SHEET = "LoginData"


def load_test_data(excel_path, sheet_name):
    wb = load_workbook(excel_path)
    if sheet_name not in wb.sheetnames:
        raise ValueError(f"Sheet '{sheet_name}' not found in {excel_path}")
    ws = wb[sheet_name]
    rows = ws.iter_rows(values_only=True)
    headers = next(rows)
    data = []
    for row in rows:
        if not any(row):
            continue
        entry = {headers[i]: row[i] for i in range(len(headers))}
        data.append(entry)
    return data


def build_local_driver(browser, headless):
    if browser == "chrome":
        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--window-size=1280,800")
        return webdriver.Chrome(options=options)
    if browser == "firefox":
        options = webdriver.FirefoxOptions()
        if headless:
            options.add_argument("-headless")
        return webdriver.Firefox(options=options)
    if browser == "edge":
        options = webdriver.EdgeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--window-size=1280,800")
        return webdriver.Edge(options=options)
    raise ValueError(f"Unsupported browser: {browser}")


def build_browserstack_driver(browser):
    username = os.getenv("BROWSERSTACK_USERNAME")
    access_key = os.getenv("BROWSERSTACK_ACCESS_KEY")
    if not username or not access_key:
        raise EnvironmentError("Set BROWSERSTACK_USERNAME and BROWSERSTACK_ACCESS_KEY")

    if browser == "chrome":
        options = webdriver.ChromeOptions()
    elif browser == "firefox":
        options = webdriver.FirefoxOptions()
    elif browser == "edge":
        options = webdriver.EdgeOptions()
    else:
        raise ValueError(f"Unsupported browser: {browser}")

    bstack_options = {
        "os": "Windows",
        "osVersion": "11",
        "sessionName": f"QA6 DDT Login - {browser}",
        "buildName": f"QA6 DDT {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC",
    }

    options.set_capability("browserVersion", "latest")
    options.set_capability("bstack:options", bstack_options)

    remote_url = f"https://{username}:{access_key}@hub.browserstack.com/wd/hub"
    return webdriver.Remote(command_executor=remote_url, options=options)


def determine_outcome(driver):
    deadline = time.time() + 8
    while time.time() < deadline:
        if "logged-in-successfully" in driver.current_url:
            header = WebDriverWait(driver, 4).until(
                EC.visibility_of_element_located((By.TAG_NAME, "h1"))
            )
            return "SUCCESS", header.text.strip()
        try:
            error_elem = driver.find_element(By.ID, "error")
            if error_elem.is_displayed() and error_elem.text.strip():
                return "ERROR", error_elem.text.strip()
        except Exception:
            pass
        time.sleep(0.2)
    raise RuntimeError("Could not determine outcome within timeout")


def run_tests(args):
    data = load_test_data(args.excel, args.sheet)
    if not data:
        raise ValueError("No test data found in the Excel sheet")
    results = []

    driver = None
    try:
        if args.run_env == "browserstack":
            driver = build_browserstack_driver(args.browser)
        else:
            driver = build_local_driver(args.browser, args.headless)

        wait = WebDriverWait(driver, 10)
        for entry in data:
            test_id = entry.get("test_id")
            username = entry.get("username")
            password = entry.get("password")
            expected_outcome = str(entry.get("expected_outcome")).strip()
            expected_message = str(entry.get("expected_message")).strip()

            actual_outcome = ""
            actual_message = ""
            status = "FAILED"
            error_details = ""

            try:
                driver.get(BASE_URL)
                user_input = wait.until(
                    EC.visibility_of_element_located((By.ID, "username"))
                )
                pass_input = driver.find_element(By.ID, "password")

                user_input.clear()
                user_input.send_keys(username)
                pass_input.clear()
                pass_input.send_keys(password)

                driver.find_element(By.ID, "submit").click()

                actual_outcome, actual_message = determine_outcome(driver)

                assert actual_outcome == expected_outcome
                assert expected_message in actual_message
                status = "PASSED"
            except AssertionError as exc:
                error_details = f"Assertion failed: {exc}"
                status = "FAILED"
            except Exception as exc:
                error_details = f"Error: {exc}"
                status = "FAILED"

            results.append(
                {
                    "test_id": test_id,
                    "username": username,
                    "password": password,
                    "expected_outcome": expected_outcome,
                    "expected_message": expected_message,
                    "actual_outcome": actual_outcome,
                    "actual_message": actual_message,
                    "status": status,
                    "error_details": error_details,
                }
            )

            print(
                f"{test_id} | {username} | expected={expected_outcome} | actual={actual_outcome} | {status}"
            )
    finally:
        if driver:
            driver.quit()

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_path = os.path.join("reports", f"results_{timestamp}.csv")
    os.makedirs("reports", exist_ok=True)
    with open(results_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    write_html_report(results, results_path)

    passed = sum(1 for r in results if r["status"] == "PASSED")
    failed = len(results) - passed
    print(f"\nResults saved to {results_path}")
    print(f"Summary: {passed} passed, {failed} failed")


def write_html_report(results, source_csv_path):
    def esc(value):
        text = "" if value is None else str(value)
        return (
            text.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    source_name = os.path.basename(source_csv_path)

    lines = [
        "<!doctype html>",
        "<html lang=\"en\">",
        "<head>",
        "  <meta charset=\"utf-8\">",
        "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">",
        "  <title>DDT Test Report</title>",
        "  <style>",
        "    body{font-family:Arial,Helvetica,sans-serif;margin:24px;color:#111;}",
        "    h1{font-size:20px;margin:0 0 8px;}",
        "    .meta{color:#555;font-size:13px;margin-bottom:16px;}",
        "    table{border-collapse:collapse;width:100%;font-size:14px;}",
        "    th,td{border:1px solid #ddd;padding:8px;vertical-align:top;}",
        "    th{background:#f5f5f5;text-align:left;}",
        "    .pass{color:#0a6a0a;font-weight:600;}",
        "    .fail{color:#b00020;font-weight:600;}",
        "  </style>",
        "</head>",
        "<body>",
        "  <h1>DDT Test Report</h1>",
        f"  <div class=\"meta\">Source: {esc(source_name)} | Generated: {esc(generated_at)}</div>",
        "  <table>",
        "    <thead>",
        "      <tr>",
        "        <th>Test</th>",
        "        <th>Expected Result</th>",
        "        <th>Actual Result</th>",
        "        <th>Pass/Failed</th>",
        "        <th>Comments</th>",
        "      </tr>",
        "    </thead>",
        "    <tbody>",
    ]

    for row in results:
        expected = f"{row.get('expected_outcome','')} | {row.get('expected_message','')}"
        actual = f"{row.get('actual_outcome','')} | {row.get('actual_message','')}"
        status = (row.get("status") or "").upper()
        status_class = "pass" if status == "PASSED" else "fail"
        comments = row.get("error_details") or row.get("actual_message") or ""

        lines.extend(
            [
                "      <tr>",
                f"        <td>{esc(row.get('test_id'))}</td>",
                f"        <td>{esc(expected)}</td>",
                f"        <td>{esc(actual)}</td>",
                f"        <td class=\"{status_class}\">{esc(status)}</td>",
                f"        <td>{esc(comments)}</td>",
                "      </tr>",
            ]
        )

    lines.extend(
        [
            "    </tbody>",
            "  </table>",
            "</body>",
            "</html>",
        ]
    )

    report_path = os.path.join("reports", "report_latest.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="DDT login test")
    parser.add_argument("--excel", default="data/test_data.xlsx")
    parser.add_argument("--sheet", default=DEFAULT_SHEET)
    parser.add_argument("--run-env", choices=["local", "browserstack"], default="local")
    parser.add_argument("--browser", choices=["chrome", "firefox", "edge"], default="chrome")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()

    run_tests(args)
