"""Selenium functional tests for the deployed Task Tracker app."""
import os
import uuid

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

APP_URL = os.getenv("APP_URL", "http://localhost:5000")


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.binary_location = "/usr/bin/chromium"
    for arg in ("--headless=new", "--no-sandbox",
                "--disable-dev-shm-usage", "--window-size=1280,900"):
        options.add_argument(arg)
    drv = webdriver.Chrome(service=Service("/usr/bin/chromedriver"), options=options)
    yield drv
    drv.quit()


def add_task(driver, title):
    driver.get(APP_URL)
    box = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "task-input")))
    box.send_keys(title)
    driver.find_element(By.ID, "add-btn").click()
    WebDriverWait(driver, 10).until(
        EC.text_to_be_present_in_element((By.ID, "task-list"), title))


def test_home_page_loads(driver):
    """TC1: the home page opens and shows the add-task form."""
    driver.get(APP_URL)
    assert "Task Tracker" in driver.title
    assert driver.find_element(By.TAG_NAME, "h1").text == "Task Tracker"
    assert driver.find_element(By.ID, "task-input").is_displayed()
    assert driver.find_element(By.ID, "add-btn").is_displayed()


def test_add_task_is_saved(driver):
    """TC2: a new task is stored in MySQL and still shows after a reload."""
    title = f"Selenium task {uuid.uuid4().hex[:8]}"
    add_task(driver, title)
    driver.refresh()
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "task-title")]
    assert title in titles


def test_delete_task(driver):
    """TC3: deleting a task removes it from the list."""
    title = f"Delete me {uuid.uuid4().hex[:8]}"
    add_task(driver, title)
    button = driver.find_element(
        By.XPATH,
        f"//li[span[@class='task-title' and text()='{title}']]//button")
    button.click()
    WebDriverWait(driver, 10).until(EC.staleness_of(button))
    titles = [e.text for e in driver.find_elements(By.CLASS_NAME, "task-title")]
    assert title not in titles
